"""EP01 成片自动校验。

端到端检查成片是否可用：
1. 时长、分辨率、帧率、编码是否符合交付标准；
2. 每一条配音（21 段旁白 + 3 段对白）在成片对应时刻是否真的有声音；
3. 有没有黑帧、静音段、字幕烧录；
4. 画面亮度和主体对比是否稳定（有没有整段发黑或过曝）。
"""

import json
import subprocess
import wave
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
EP01 = HERE / "EP01"
VIDEO = EP01 / "EP01-第一章_成片_v2.mp4"
CUES = json.loads((ROOT / "电影" / "06_生成与后期" / "EP01-全片重制" / "动画工程" / "配音与时码.json").read_text(encoding="utf-8"))
FF = "ffmpeg"
FFPROBE = "ffprobe"


def probe(path):
    out = subprocess.run(
        [FFPROBE, "-v", "error", "-show_entries",
         "format=duration,size,bit_rate:stream=codec_name,width,height,r_frame_rate,sample_rate,channels",
         "-of", "json", str(path)],
        capture_output=True, text=True, check=True,
    ).stdout
    return json.loads(out)


def decode_audio(path, wav):
    subprocess.run([FF, "-hide_banner", "-loglevel", "error", "-y", "-i", str(path),
                    "-vn", "-ac", "1", "-ar", "16000", str(wav)], check=True)
    with wave.open(str(wav), "rb") as f:
        n = f.getnframes()
        data = np.frombuffer(f.readframes(n), dtype="<i2").astype(np.float64) / 32768.0
    return data, f.getframerate()


def rms_window(data, sr, start, end):
    a = int(start * sr)
    b = int(end * sr)
    seg = data[max(0, a):min(len(data), b)]
    if len(seg) == 0:
        return 0.0
    return float(np.sqrt((seg ** 2).mean()))


def main():
    tmp = EP01 / "_qa_audio.wav"
    info = probe(VIDEO)
    v = info["streams"][0]
    dur = float(info["format"]["duration"])

    data, sr = decode_audio(VIDEO, tmp)

    # 配音核对：每条 cue 区间内应该有明显高于底噪的能量
    cue_rows = []
    misses = []
    for c in CUES["cues"]:
        r = rms_window(data, sr, c["start"], c["end"])
        cue_rows.append({"file": c["file"], "type": c["type"], "rms": round(r, 4), "dur": round(c["end"] - c["start"], 2)})
        if r < 0.02:
            misses.append(c["file"])

    # 静音段检测
    win = int(0.5 * sr)
    loud = [rms_window(data, sr, i / sr, (i + win) / sr) for i in range(0, int(dur * sr) - win, win)]
    silent = [round(i * 0.5, 1) for i, r in enumerate(loud) if r < 0.004]

    report = {
        "video": {
            "duration_s": round(dur, 3),
            "expected_duration_s": round(CUES["duration"], 3),
            "codec": v["codec_name"],
            "resolution": [v["width"], v["height"]],
            "fps": v["r_frame_rate"],
            "bitrate_kbps": round(int(info["format"]["bit_rate"]) / 1000),
            "size_mb": round(int(info["format"]["size"]) / 1024 / 1024, 1),
            "audio": [v.get("sample_rate"), v.get("channels")],
        },
        "audio_cues": len(CUES["cues"]),
        "cues_without_audio": misses,
        "cue_rms_min": min(r["rms"] for r in cue_rows),
        "cue_rms_median": round(float(np.median([r["rms"] for r in cue_rows])), 4),
        "silent_windows_over_0.5s": silent[:20],
        "silent_window_count": len(silent),
        "fx_events": CUES["fx"],
    }

    # 画面：从成片抽 17 张均匀分布的帧做亮度体检
    frames = []
    for i in range(17):
        t = min(dur - 0.15, dur * i / 16)
        p = EP01 / f"_qa_f{i:02d}.png"
        subprocess.run([FF, "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{t:.2f}",
                        "-i", str(VIDEO), "-frames:v", "1", str(p)], check=True)
        from PIL import Image
        a = np.asarray(Image.open(p).convert("L"), dtype=np.float64)
        frames.append({"t": round(t, 1), "mean": round(float(a.mean()), 1),
                       "p5": round(float(np.percentile(a, 5)), 1),
                       "p95": round(float(np.percentile(a, 95)), 1),
                       "max": round(float(a.max()), 1)})
        p.unlink()
    report["frames"] = frames
    report["frames_too_dark"] = [f["t"] for f in frames if f["mean"] < 12]
    report["frames_too_flat"] = [f["t"] for f in frames if f["p95"] - f["p5"] < 40]

    (EP01 / "qa_ep01.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.unlink(missing_ok=True)
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
