"""换配音后的整章时码重排。

新配音的语速和停顿跟旧样音不同，每一段长度都变了，镜头时长和字幕时码必须一起重排，
否则画面切换和声音会对不上。

旧结构（源时间线）：
    21 个镜头首尾相接，每个镜头配一段旁白，旁白从镜头起点 +0.12s 开始；
    源 14.24s 处插入主管与周砚的站点对白，源 128.40s 处插入司机对白；
    旧引擎用 wav 时长自动算出这两段插入的偏移量，所以这里只要改源时间线。

重排规则：
    镜头尾部留白沿用原设计值（限制在 0.35 ~ 1.2 秒，避免短配音把画面拖长）；
    字幕按旁白内部的相对位置等比缩放。

用法：
    python ep01_retime.py --source tts_cosy --apply
    python ep01_retime.py --source tts_edge --dry-run
"""

import argparse
import json
import shutil
import wave
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
PROJ = ROOT / "电影" / "06_生成与后期" / "EP01-全片重制"
TIMELINE = PROJ / "动画工程" / "源时间线.json"
VOICE_DIR = PROJ / "配音"

HEAD_OFFSET = 0.12      # 旁白相对镜头起点的偏移
TAIL_MIN = 0.35         # 镜头尾部最小留白
TAIL_MAX = 1.20         # 镜头尾部最大留白


def wav_seconds(path):
    with wave.open(str(path), "rb") as f:
        return f.getnframes() / f.getframerate()


def collect_durations(src_dir):
    """读取新配音时长，键为 01.wav 这种文件名。"""
    out = {}
    for p in sorted(src_dir.glob("*.wav")):
        if p.name.startswith("对白-") or p.name.startswith("试听_"):
            continue
        out[p.name] = wav_seconds(p)
    return out


def collect_dialogue(src_dir):
    out = {}
    for name in ("对白-主管.wav", "对白-周砚.wav", "对白-司机.wav"):
        p = src_dir / name
        if p.exists():
            out[name] = wav_seconds(p)
    return out


def retime(timeline, narration, dialogue):
    shots = timeline["shots"]
    new_shots = []
    cursor = 0.0
    for s in shots:
        name = f"{s['index']:02d}.wav"
        old_voice = s["voiceDuration"]
        new_voice = narration.get(name, old_voice)
        tail = s["duration"] - HEAD_OFFSET - old_voice
        tail = min(max(tail, TAIL_MIN), TAIL_MAX)
        new_dur = HEAD_OFFSET + new_voice + tail
        new_shots.append({
            "index": s["index"],
            "scene": s["scene"],
            "start": round(cursor, 3),
            "duration": round(new_dur, 3),
            "voiceDuration": round(new_voice, 3),
            "text": s["text"],
            "screen": s.get("screen", ""),
            "video": s.get("video", ""),
            "audio": s.get("audio", ""),
        })
        cursor += new_dur

    # 字幕：在所属镜头的旁白区间内按比例缩放
    starts = [s["start"] for s in new_shots]
    ends = [s["start"] + s["duration"] for s in new_shots]
    new_subs = []
    for st in timeline["subtitles"]:
        t = st["start"]
        idx = None
        for i in range(len(new_shots)):
            if starts[i] <= t < ends[i] or (i == len(new_shots) - 1 and t >= starts[i]):
                idx = i
                break
        if idx is None:
            idx = len(new_shots) - 1
        old = shots[idx]
        new = new_shots[idx]
        base = old["start"] + HEAD_OFFSET
        rel = (t - base) / max(old["voiceDuration"], 1e-6)
        rel = min(max(rel, 0.0), 1.0)
        ns = new["start"] + HEAD_OFFSET + rel * new["voiceDuration"]
        dur_src = st["end"] - st["start"]
        ne = ns + dur_src * (new["voiceDuration"] / max(old["voiceDuration"], 1e-6))
        new_subs.append({"start": round(ns, 3), "end": round(min(ne, new["start"] + new["duration"]), 3), "text": st["text"]})

    out = dict(timeline)
    out["shots"] = new_shots
    out["subtitles"] = new_subs
    out["duration"] = round(cursor, 3)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", default="tts_cosy", help="新配音目录名（相对 EP01/）")
    ap.add_argument("--apply", action="store_true", help="真正写回源时间线并替换配音文件")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    src_dir = HERE / "EP01" / args.source
    narration = collect_durations(src_dir)
    dialogue = collect_dialogue(src_dir)
    if not narration:
        raise SystemExit(f"没找到配音文件：{src_dir}")

    timeline = json.loads(TIMELINE.read_text(encoding="utf-8"))
    old_total = timeline["duration"]
    new = retime(timeline, narration, dialogue)

    dg = 0.42 + dialogue.get("对白-主管.wav", 0) + 0.38 + dialogue.get("对白-周砚.wav", 0) + 0.42
    dr = 0.45 + dialogue.get("对白-司机.wav", 0) + 0.42
    final_total = new["duration"] + dg + dr

    print(f"源时间轴 {old_total:.2f}s -> {new['duration']:.2f}s")
    print(f"站点对白插入 {dg:.2f}s，司机对白插入 {dr:.2f}s")
    print(f"成片总时长 {final_total:.2f}s（旧片 169.67s）")
    print()
    print("镜头 | 场景 | 旧时长 | 新时长 | 新旁白")
    for o, n in zip(timeline["shots"], new["shots"]):
        flag = "" if abs(o["duration"] - n["duration"]) < 0.05 else "  <-"
        print(f"  {n['index']:2d} | {n['scene']:<6} | {o['duration']:6.2f} | {n['duration']:6.2f} | {n['voiceDuration']:5.2f}{flag}")

    if args.dry_run:
        print("\n[dry-run] 未写回")
        return

    if args.apply:
        TIMELINE.write_text(json.dumps(new, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"\n已写回 {TIMELINE}")
        copied = 0
        for p in sorted(src_dir.glob("*.wav")):
            if p.name.startswith("试听_"):
                continue
            shutil.copy2(p, VOICE_DIR / p.name)
            copied += 1
        print(f"已替换 {copied} 条配音到 {VOICE_DIR}")


if __name__ == "__main__":
    main()
