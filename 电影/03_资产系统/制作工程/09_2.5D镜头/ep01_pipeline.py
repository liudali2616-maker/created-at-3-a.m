"""EP01 第一章成片管线（2.5D 电影化后期版）。

与旧流程的差别：
- 旧流程：分层动画 → 直接 x264 ultrafast 压成 mp4（14.8 Mbps，crf20），环境声是纯正弦。
- 新流程：分层动画抽帧 → GPU 统一电影化后期（泛光/暗角/冷调分离/色差/颗粒，
  与镜头 01 v5 同一套参数）→ 直接推给 ffmpeg 用 NVENC 高质量编码，
  烧字幕、混程序化环境床并让环境在对白时自动闪避。

整章不再产生中间 mp4，也不落 4000 张 PNG，省掉二次压缩和大量磁盘 IO。

用法：
    python ep01_pipeline.py                 # 全流程
    python ep01_pipeline.py --stage audio   # 只做声音
    python ep01_pipeline.py --stage video   # 只做画面与编码
"""

import argparse
import importlib.util
import json
import math
import multiprocessing as mp
import os
import subprocess
import sys
import time
import types
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]                      # 凌晨三点项目
OLD_ENGINE = ROOT / "电影" / "06_生成与后期" / "EP01-全片重制" / "动画工程" / "render_ep01_feature.py"
OUTDIR = HERE / "EP01"
FRAMES = OUTDIR / "frames"                   # 只存抽检帧
FF = "ffmpeg"


def load_old():
    """导入旧渲染引擎但不执行它的主流程。"""
    src = OLD_ENGINE.read_text(encoding="utf-8")
    src = src.split("if '--frames' in sys.argv")[0]
    mod = types.ModuleType("old_engine")
    mod.__file__ = str(OLD_ENGINE)
    sys.modules["old_engine"] = mod
    exec(compile(src, str(OLD_ENGINE), "exec"), mod.__dict__)
    return mod


def load_gpu():
    """导入 GPU 后期模块（与镜头 01 v5 同一套后期参数，保证整章风格一致）。"""
    spec = importlib.util.spec_from_file_location("hybrid_gpu", HERE / "render_shot01_hybrid.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["hybrid_gpu"] = mod
    spec.loader.exec_module(mod)
    return mod


def gpu_post_ep01(gpu, batch_uint8, frames, src_hw, dst_hw):
    """旧引擎内部是 1672x941，后期后直接在 GPU 上放大到 1080p，避免二次插值。"""
    import torch
    import torch.nn.functional as F

    gs = gpu.gs
    sh, sw = src_hw
    dh, dw = dst_hw

    x = torch.from_numpy(batch_uint8).to(gpu.DEV)
    x = x.permute(0, 3, 1, 2).float() / 255.0

    lum = x[:, 0:1] * 0.2126 + x[:, 1:2] * 0.7152 + x[:, 2:3] * 0.0722
    hi = torch.clamp(lum - 0.78, 0, 1)
    x = torch.clamp(x + gs.blur(hi, 18) * 0.28, 0, 1)

    yy, xx = torch.meshgrid(
        torch.arange(sh, dtype=torch.float32, device=gpu.DEV),
        torch.arange(sw, dtype=torch.float32, device=gpu.DEV),
        indexing="ij",
    )
    r = torch.sqrt(((xx - sw / 2) / (sw / 2)) ** 2 + ((yy - sh / 2) / (sh / 2)) ** 2) / math.sqrt(2)
    vmask = torch.clamp(1 - 0.34 * (r ** 2.1), 0, 1).view(1, 1, sh, sw)
    x = x * vmask

    lum = x[:, 0:1] * 0.2126 + x[:, 1:2] * 0.7152 + x[:, 2:3] * 0.0722
    shadow = torch.clamp(1.0 - lum * 1.9, 0, 1)
    high = torch.clamp((lum - 0.55) * 2.2, 0, 1)
    tint = torch.tensor([0.92, 1.0, 1.06], device=gpu.DEV).view(1, 3, 1, 1)
    warm = torch.tensor([1.05, 1.0, 0.95], device=gpu.DEV).view(1, 3, 1, 1)
    x = x * (1 + shadow * (tint - 1) * 0.55 + high * (warm - 1) * 0.35)
    x = torch.clamp(x * 0.94 + 0.03, 0, 1)

    x = torch.cat([torch.roll(x[:, 0:1], 1, 3), x[:, 1:2], torch.roll(x[:, 2:3], -1, 3)], 1)

    gen = torch.Generator(device=gpu.DEV).manual_seed(7000 + frames[0])
    g = torch.randn(x.shape[0], 1, sh, sw, device=gpu.DEV, generator=gen) * 0.016
    x = torch.clamp(x + g, 0, 1)

    if (dh, dw) != (sh, sw):
        x = F.interpolate(x, size=(dh, dw), mode="bicubic", align_corners=False, antialias=True)
        x = x.clamp(0, 1)

    return (x.permute(0, 2, 3, 1) * 255).round().clamp(0, 255).to(torch.uint8).cpu().numpy()


# ---------------------------------------------------------------- 抽帧

_W = {}


def _init_worker():
    _W["old"] = load_old()


def _frame_bytes(job):
    idx, fps = job
    old = _W["old"]
    im = old.frame_at(idx / fps, False)
    return idx, np.asarray(im, dtype=np.uint8).tobytes(), im.size


# ---------------------------------------------------------------- 声音


def stage_audio():
    old = load_old()
    master = old.synth_audio()
    print("[audio] base mix:", master, flush=True)

    voice = ROOT / "电影" / "06_生成与后期" / "EP01-全片重制" / "配音" / "EP01-参考混音-22050.wav"
    amb = OUTDIR / "ambience_ep01.wav"
    if not amb.exists():
        subprocess.run(
            [sys.executable, str(HERE / "build_ambience.py"), "--duration", str(old.total), "--out", str(amb)],
            check=True,
        )

    out = OUTDIR / "EP01-第一章_混音_48k.wav"
    OUTDIR.mkdir(parents=True, exist_ok=True)
    # 环境床走旁链压缩：对白出现时自动闪避，台词始终在前
    cmd = [
        FF, "-hide_banner", "-loglevel", "error", "-y",
        "-i", str(voice),
        "-i", str(amb),
        "-filter_complex",
        "[0:a]aresample=48000,aformat=channel_layouts=stereo[vo];"
        "[1:a]aresample=48000,aformat=channel_layouts=stereo[amb];"
        "[amb][vo]sidechaincompress=threshold=0.035:ratio=8:attack=25:release=450:makeup=1[ambd];"
        "[vo][ambd]amix=inputs=2:duration=first:normalize=0,"
        "highpass=f=35,lowpass=f=15000,loudnorm=I=-16:TP=-1.5:LRA=11[aout]",
        "-map", "[aout]", "-c:a", "pcm_s16le", "-ar", "48000", "-ac", "2", str(out),
    ]
    subprocess.run(cmd, check=True)
    print("[audio] master:", out, flush=True)
    return out


# ---------------------------------------------------------------- 画面与编码


def stage_video(workers, gpu, audio_path, limit=0):
    old = load_old()
    total = old.total
    fps = old.FPS
    n_frames = math.ceil(total * fps)
    if limit:
        n_frames = min(n_frames, limit)

    OUTDIR.mkdir(parents=True, exist_ok=True)
    FRAMES.mkdir(parents=True, exist_ok=True)

    # 字幕：复用旧引擎生成的精确时码。
    # libass 以 384x288 为基准，再按 1080/288 = 3.75 倍放大，
    # 所以这里的字号和边距要按 1080p 目标值反除 3.75，否则字会大到离谱。
    srt_text = old.write_srt()
    (OUTDIR / "中文字幕.srt").write_text(srt_text, encoding="utf-8")
    style = (
        "FontName=Microsoft YaHei,FontSize=12,"
        "PrimaryColour=&H00FFFFFF,OutlineColour=&HB4000000,BorderStyle=1,Outline=0.6,"
        "Shadow=0,MarginV=14,Alignment=2"
    )

    out = OUTDIR / "EP01-第一章_成片_v2.mp4"
    cmd = [
        FF, "-hide_banner", "-loglevel", "error", "-y",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1920x1080", "-r", str(fps), "-i", "pipe:0",
        "-i", str(audio_path),
        "-vf", f"subtitles=中文字幕.srt:force_style='{style}',format=yuv420p",
        "-c:v", "h264_nvenc", "-preset", "p7", "-tune", "hq", "-rc", "vbr",
        "-cq", "17", "-b:v", "0", "-maxrate", "50M", "-bufsize", "100M",
        "-spatial-aq", "1", "-temporal-aq", "1", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
        "-frames:v", str(n_frames), "-shortest", "-movflags", "+faststart", str(out),
    ]
    log = (OUTDIR / "ffmpeg-encode.log").open("wb")
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=log, cwd=str(OUTDIR))

    jobs = [(i, fps) for i in range(n_frames)]
    pending = []
    done = 0
    t0 = time.time()

    def flush():
        nonlocal pending, done
        if not pending:
            return
        idxs = [p[0] for p in pending]
        arrs = np.stack([np.frombuffer(p[1], dtype=np.uint8).reshape(p[2][1], p[2][0], 3) for p in pending])
        out_batch = gpu_post_ep01(gpu, arrs, idxs, (old.H, old.W), (1080, 1920))
        for k in range(len(idxs)):
            proc.stdin.write(out_batch[k].tobytes())
            if idxs[k] % 240 == 0:      # 每 10 秒存一张抽检帧
                Image.fromarray(out_batch[k]).save(FRAMES / f"check_{idxs[k]:05d}.png", compress_level=3)
        done += len(idxs)
        pending = []
        el = time.time() - t0
        print(f"  {done}/{n_frames}  {el:.0f}s  {el / done * 1000:.0f} ms/frame  eta {el / done * (n_frames - done):.0f}s", flush=True)

    try:
        with mp.Pool(processes=workers, initializer=_init_worker) as pool:
            for idx, data, size in pool.imap_unordered(_frame_bytes, jobs, chunksize=4):
                pending.append((idx, data, size))
                if len(pending) >= 8:
                    flush()
        flush()
        proc.stdin.close()
        code = proc.wait()
    finally:
        log.close()
    if code:
        raise RuntimeError(f"ffmpeg 编码失败，返回码 {code}，日志见 {OUTDIR / 'ffmpeg-encode.log'}")
    print(f"[video] {n_frames} frames in {time.time() - t0:.0f}s -> {out}", flush=True)
    return out, n_frames


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", choices=["audio", "video", "all"], default="all")
    ap.add_argument("--workers", type=int, default=0)
    ap.add_argument("--limit", type=int, default=0, help="只处理前 N 帧，用于试跑")
    args = ap.parse_args()

    workers = args.workers or max(1, min(8, (os.cpu_count() or 8)))
    OUTDIR.mkdir(parents=True, exist_ok=True)

    if args.stage == "audio":
        stage_audio()
        return

    audio_path = OUTDIR / "EP01-第一章_混音_48k.wav"
    if args.stage == "all":
        audio_path = stage_audio()
    elif not audio_path.exists():
        audio_path = stage_audio()

    gpu = load_gpu()
    stage_video(workers, gpu, audio_path, args.limit)
    print("EP01_PIPELINE_DONE")


if __name__ == "__main__":
    main()
