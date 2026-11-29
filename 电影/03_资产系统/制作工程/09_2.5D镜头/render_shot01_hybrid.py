"""镜头 01 混合渲染：CPU 多进程出子帧，GPU 做后期与合成。

为什么这样分工：
- 单帧的几何（网格形变、仿射、贴脸）是 PIL 的强项，且已验证，留在 CPU 并且多进程并行；
- 逐像素的泛光/调色/色差/颗粒在 1080p 上是几亿次浮点运算，正好交给显卡；
- 每个输出帧由 4 个子帧平均而成，得到真实的 180 度快门运动模糊——
  这是 2.5D 最容易露出"假"的地方，也是以前 CPU 单线程做不起的部分。

用法（必须用带 CUDA 的 Python）：
    E:\\AI_Train\\sd-webui-aki-v4\\py310\\python.exe render_shot01_hybrid.py --subframes 4 --workers 6
"""

import argparse
import importlib.util
import json
import math
import multiprocessing as mp
import os
import sys
import time
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F
from PIL import Image, ImageFilter

HERE = Path(__file__).resolve().parent

def _load(name, filename):
    spec = importlib.util.spec_from_file_location(name, HERE / filename)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


cs = _load("cs", "compose_shot01.py")
gs = _load("gs", "compose_shot01_gpu.py")

DEV = "cuda" if torch.cuda.is_available() else "cpu"
OUT = HERE
FRAMES = OUT / "frames_hybrid"
W, H = cs.W, cs.H


# ---------------------------------------------------------------- 合成（无后期）


def compose_at(t, assets, mouth_idx, blink_w, expr_w, cam):
    """给定（可为小数的）帧时间，返回合成后的 RGB float32 图，未做后期。"""
    tex = cs.apply_face(
        assets["atlas"], assets["head"], assets["blink"], assets["expr"],
        expr_w, assets["mouths"], mouth_idx, blink_w,
    )

    ft = t / cs.NFRAMES
    breath = 1.15 * math.sin(2 * math.pi * ft / 2.9)
    sway = 1.35 * math.sin(2 * math.pi * ft / 5.4 + 0.7)
    nod = 0.55 * math.sin(2 * math.pi * ft / 3.7 + 1.9)
    head_cx, head_cy = 818.0, 392.0
    theta = math.radians(nod + sway * 0.45)
    ct, st = math.cos(theta), math.sin(theta)

    def disp(gx, gy):
        chest = np.clip(1 - (gy - 620) / 260, 0, 1) * np.clip((gx - 400) / 200, 0, 1) * np.clip(1 - (gx - 1300) / 250, 0, 1)
        head_w = np.clip(1 - (gy - head_cy) / 190, 0, 1) * np.clip(1 - np.abs(gx - head_cx) / 340, 0, 1)
        head_w = np.clip(head_w, 0, 1)
        dx0, dy0 = gx - head_cx, gy - head_cy
        rx = ct * dx0 - st * dy0 - dx0
        ry = st * dx0 + ct * dy0 - dy0
        return gx + head_w * rx + sway * 0.9, gy + head_w * ry - breath * chest

    warped = cs.warp_mesh(tex, disp)

    bbox = cs.figure_bbox(tex)
    scale, tx, ty = cs.placement(bbox)
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    small = warped.resize((int(warped.width * scale), int(warped.height * scale)), Image.LANCZOS)
    canvas.alpha_composite(small, (int(round(tx)), int(round(ty))))

    plate = assets["plate_rgb"]
    bg_cam = cs.apply_camera(plate, cam, 0.35)
    bg = np.asarray(bg_cam, dtype=np.float32) / 255.0

    char_cam = cs.apply_camera(canvas, cam, 1.0)
    arr = np.asarray(char_cam, dtype=np.float32) / 255.0
    char_rgb = cs.light_wrap(arr[..., :3], arr[..., 3], bg)
    a = arr[..., 3:4]
    return char_rgb * a + bg * (1 - a)


# ---------------------------------------------------------------- 子进程


_W = {}


def _init_worker():
    assets = cs.build_assets()
    plate = assets["plate"].convert("RGB")
    pr = plate.resize((int(W * 1.06), int(H * 1.06)), Image.LANCZOS)
    pr = pr.crop(((pr.width - W) // 2, (pr.height - H) // 2, (pr.width - W) // 2 + W, (pr.height - H) // 2 + H))
    assets["plate_rgb"] = pr.filter(ImageFilter.GaussianBlur(2.6))
    _W["assets"] = assets
    data, sr = cs.read_wav_mono(cs.VOICE)
    rms, centroid, flux = cs.audio_features(data, sr)
    _W["mouths"] = cs.mouth_curve(rms, centroid, flux)


def _work(job):
    """一个输出帧：N 个子帧合成后平均，返回 uint16 数组（省带宽，量化误差远低于 8bit 成品）。"""
    frame, subframes = job
    assets = _W["assets"]
    mouths = _W["mouths"]
    mouth_idx = int(mouths[frame])
    acc = None
    for k in range(subframes):
        # 180 度快门：曝光覆盖 [frame, frame + 0.5)
        t = frame + 0.5 * (k + 0.5) / subframes
        img = compose_at(
            t, assets, mouth_idx,
            cs.blink_weight(t), cs.expression_weight(t), cs.camera_state(t),
        )
        acc = img if acc is None else acc + img
    acc /= subframes
    return frame, (np.clip(acc, 0, 1) * 65535).round().astype(np.uint16)


# ---------------------------------------------------------------- GPU 后期


def gpu_post(batch_uint16, frames):
    """批处理后期：泛光 → 暗角 → 调色 → 色差 → 颗粒。"""
    x = torch.from_numpy(batch_uint16).to(DEV)  # N,H,W,3
    x = x.permute(0, 3, 1, 2).float() / 65535.0

    lum = x[:, 0:1] * 0.2126 + x[:, 1:2] * 0.7152 + x[:, 2:3] * 0.0722
    hi = torch.clamp(lum - 0.78, 0, 1)
    bloom = gs.blur(hi, 24)
    x = torch.clamp(x + bloom * 0.28, 0, 1)

    x = x * gs.vignette_mask()

    lum = x[:, 0:1] * 0.2126 + x[:, 1:2] * 0.7152 + x[:, 2:3] * 0.0722
    shadow = torch.clamp(1.0 - lum * 1.9, 0, 1)
    high = torch.clamp((lum - 0.55) * 2.2, 0, 1)
    tint = torch.tensor([0.92, 1.0, 1.06], device=DEV).view(1, 3, 1, 1)
    warm = torch.tensor([1.05, 1.0, 0.95], device=DEV).view(1, 3, 1, 1)
    x = x * (1 + shadow * (tint - 1) * 0.55 + high * (warm - 1) * 0.35)
    x = torch.clamp(x * 0.94 + 0.03, 0, 1)

    x = torch.cat([torch.roll(x[:, 0:1], 1, 3), x[:, 1:2], torch.roll(x[:, 2:3], -1, 3)], 1)

    n = x.shape[0]
    gen = torch.Generator(device=DEV).manual_seed(7000 + frames[0])
    g = torch.randn(n, 1, H, W, device=DEV, generator=gen) * 0.016
    x = torch.clamp(x + g, 0, 1)

    return (x.permute(0, 2, 3, 1) * 255).round().clamp(0, 255).to(torch.uint8).cpu().numpy()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--subframes", type=int, default=4)
    ap.add_argument("--workers", type=int, default=0)
    ap.add_argument("--batch", type=int, default=8)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--bench", action="store_true")
    args = ap.parse_args()

    FRAMES.mkdir(parents=True, exist_ok=True)
    n_frames = args.limit or cs.NFRAMES
    workers = args.workers or max(1, min(6, (os.cpu_count() or 8) - 2))
    print(f"[hybrid] device={DEV} subframes={args.subframes} workers={workers} frames={n_frames}", flush=True)

    jobs = [(i, args.subframes) for i in range(n_frames)]
    t0 = time.time()
    pending = []
    written = 0

    def flush():
        nonlocal pending, written
        if not pending:
            return
        idxs = [p[0] for p in pending]
        arrs = np.stack([p[1] for p in pending])
        out = gpu_post(arrs, idxs)
        for k, i in enumerate(idxs):
            Image.fromarray(out[k]).save(FRAMES / f"f{i:04d}.png")
        written += len(idxs)
        pending = []
        el = time.time() - t0
        print(f"  {written}/{n_frames}  {el:.1f}s  {el / written * 1000:.0f} ms/frame", flush=True)

    with mp.Pool(processes=workers, initializer=_init_worker) as pool:
        for frame, arr in pool.imap_unordered(_work, jobs, chunksize=1):
            pending.append((frame, arr))
            if len(pending) >= args.batch:
                flush()
    flush()

    el = time.time() - t0
    print(f"HYBRID_DONE {n_frames} frames in {el:.1f}s ({el / n_frames * 1000:.0f} ms/frame)", flush=True)


if __name__ == "__main__":
    main()
