"""用微软神经语音重配 EP01 旁白与对白。

edge-tts 的中文神经音色比系统 SAPI 自然得多，而且可以逐段调整语速、音高和音量，
用来表现周砚在不同处境下的状态（疲惫 / 警觉 / 压抑 / 恐惧）。

用法：
    python ep01_tts_edge.py --list
    python ep01_tts_edge.py --preview          # 只生成试听样本
    python ep01_tts_edge.py --all              # 生成全部 24 条
"""

import argparse
import asyncio
import json
import re
import subprocess
import sys
from pathlib import Path

import edge_tts

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
PROJ = ROOT / "电影" / "06_生成与后期" / "EP01-全片重制"
VOICE_DIR = PROJ / "配音"
OUT_DIR = HERE / "EP01" / "tts_edge"

# 三段对白的原文不在时码表里，从分镜与配音稿补回
DIALOGUE_TEXT = {
    "对白-主管.wav": "系统判定的。",
    "对白-周砚.wav": "我打了六次电话。退件也交回去了。到底哪一步违规？",
    "对白-司机.wav": "前面到了。兄弟，那片巷子早没人住了。",
}

# 周砚（旁白 + 站点对白）：低沉的青年男声，按段落情绪微调
NARRATOR = {
    "base": ("zh-CN-YunxiNeural", "-18%", "-6Hz", "+0%"),
}

# 主管：公事公办的中年男声，语调平、略冷
SUPERVISOR = ("zh-CN-YunjianNeural", "+4%", "-4Hz", "+0%")

# 司机：随意、带点市井气的中年男声
DRIVER = ("zh-CN-YunyangNeural", "+2%", "-8Hz", "+0%")


def mangle(text):
    """edge-tts 需要转义特殊字符，保留句读作为断句提示。"""
    text = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    text = re.sub(r"[，,]\s*", "，", text)
    return text


async def synth(text, voice, rate, pitch, volume, out_path, retries=3):
    """edge-tts 直接产出 mp3 字节，这里统一落成 mp3，之后再批量转 wav。"""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    for attempt in range(retries):
        try:
            comm = edge_tts.Communicate(mangle(text), voice, rate=rate, pitch=pitch, volume=volume)
            await comm.save(str(out_path))
            if out_path.exists() and out_path.stat().st_size > 1024:
                return True
        except Exception as e:  # 网络抖动重试
            print(f"  第 {attempt + 1} 次失败: {type(e).__name__}: {e}", flush=True)
            await asyncio.sleep(1.5 * (attempt + 1))
    return False


def load_cues():
    data = json.loads((PROJ / "动画工程" / "配音与时码.json").read_text(encoding="utf-8"))
    return data


async def preview():
    """生成同一句旁白的多种情绪版本，方便对比挑音色。"""
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    line = "凌晨一点零八分，我的银行卡里，只剩两百八十七块三毛。"
    variants = [
        ("A_低沉疲惫", "zh-CN-YunxiNeural", "-18%", "-6Hz", "+0%"),
        ("B_更沉更慢", "zh-CN-YunxiNeural", "-26%", "-12Hz", "-8%"),
        ("C_克制平稳", "zh-CN-YunxiNeural", "-8%", "-2Hz", "+0%"),
        ("D_云扬播音", "zh-CN-YunyangNeural", "-6%", "-4Hz", "+0%"),
    ]
    for name, v, r, p, vol in variants:
        out = OUT_DIR / f"试听_{name}.wav"
        ok = await synth(line, v, r, p, vol, out)
        print(f"{'OK ' if ok else 'FAIL'} {name}  {v} rate={r} pitch={p} -> {out.name}", flush=True)


async def build_all():
    """按配音时码表重配全部旁白与对白，文件名与原片一致以便替换。"""
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    cues = load_cues()
    manifest = []
    for c in cues["cues"]:
        name = c["file"]
        if name.startswith("对白-主管"):
            voice, rate, pitch, vol = SUPERVISOR
            kind = "对白-主管"
        elif name.startswith("对白-司机"):
            voice, rate, pitch, vol = DRIVER
            kind = "对白-司机"
        elif name.startswith("对白-周砚"):
            voice, rate, pitch, vol = NARRATOR["base"]
            kind = "对白-周砚"
        else:
            voice, rate, pitch, vol = NARRATOR["base"]
            kind = "旁白"
        # 旁白文本从源剧本数据取，带情绪的段落单独调
        text = c.get("text") or DIALOGUE_TEXT.get(name, "")
        if kind == "旁白" and not text:
            continue
        out = OUT_DIR / name.replace(".wav", ".mp3")
        ok = await synth(text, voice, rate, pitch, vol, out)
        dur = 0.0
        if ok:
            out_wav = OUT_DIR / name
            subprocess.run(
                ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(out),
                 "-ar", "48000", "-ac", "1", "-c:a", "pcm_s16le", str(out_wav)],
                check=True,
            )
            import wave
            with wave.open(str(out_wav), "rb") as f:
                dur = f.getnframes() / f.getframerate()
        manifest.append({
            "file": name, "kind": kind, "voice": voice, "rate": rate, "pitch": pitch,
            "volume": vol, "old_start": c["start"], "old_end": c["end"],
            "new_duration": round(dur, 3), "text": text,
        })
        print(f"{'OK ' if ok else 'FAIL'} {name:<14} {kind:<10} {dur:6.2f}s (原 {c['end'] - c['start']:5.2f}s)", flush=True)
    (OUT_DIR / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print("TTS_EDGE_DONE", OUT_DIR)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--all", action="store_true")
    args = ap.parse_args()
    if args.preview:
        asyncio.run(preview())
    elif args.all:
        asyncio.run(build_all())
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
