"""为新配音生成嘴型时间轴（viseme CSV）。

旧配音是 SAPI 合成音，附带 viseme 事件表，引擎靠它驱动周砚的六种嘴型。
换成神经网络配音后这份表就没了，如果不补，周砚说台词时嘴会一直是闭的。

做法：用短时能量包络找音节核，在每个音节内让嘴型从闭到开到闭，
不同音节给不同的张开档位，听感和画面上都能看出在说话。

输出格式与旧引擎一致：start, duration, viseme_id
"""

import argparse
import csv
import wave
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
PROJ = ROOT / "电影" / "06_生成与后期" / "EP01-全片重制"
VOICE_DIR = PROJ / "配音"

# 与旧引擎 mouth_map 对应的六个嘴型图
MOUTH_SHAPES = 6
FRAME = 0.010          # 10 毫秒一帧
SILENCE_FLOOR = 0.035  # 低于此能量视为静音


def read_wav(path):
    with wave.open(str(path), "rb") as f:
        n = f.getnframes()
        sr = f.getframerate()
        width = f.getsampwidth()
        raw = f.readframes(n)
    if width == 2:
        data = np.frombuffer(raw, dtype="<i2").astype(np.float64) / 32768.0
    elif width == 1:
        data = (np.frombuffer(raw, dtype=np.uint8).astype(np.float64) - 128.0) / 128.0
    else:
        data = np.frombuffer(raw, dtype="<i4").astype(np.float64) / 2147483648.0
    if f.getnchannels() > 1:
        data = data.reshape(-1, f.getnchannels()).mean(axis=1)
    return data, sr


def syllable_events(data, sr):
    """短时能量 + 峰值检测，找出音节核。"""
    hop = int(sr * FRAME)
    if len(data) < hop:
        return [], hop
    frames = len(data) // hop
    energy = np.array([
        float(np.sqrt((data[i * hop:(i + 1) * hop] ** 2).mean())) for i in range(frames)
    ])
    peak = float(energy.max()) if frames else 0.0
    if peak <= 0:
        return [], hop
    env = energy / peak
    # 平滑一下，避免瞬态噪声被当成音节
    kernel = np.ones(3) / 3.0
    env = np.convolve(env, kernel, mode="same")
    voiced = env > SILENCE_FLOOR

    events = []
    i = 0
    while i < frames:
        if not voiced[i]:
            i += 1
            continue
        # 从静音进入发声，视为一个音节起点
        start = i
        j = i
        while j < frames and voiced[j]:
            j += 1
        seg = env[start:j]
        if len(seg) >= 2:
            # 音节核取能量最高的帧
            core = start + int(np.argmax(seg))
            events.append((start * FRAME, core * FRAME, j * FRAME))
        i = j
    return events, hop


def build_visemes(wav_path):
    data, sr = read_wav(wav_path)
    events, hop = syllable_events(data, sr)
    rows = []
    if not events:
        return rows

    # 给音节分配不同的嘴型档位，循环使用并错开，避免看起来机械重复。
    # 旧引擎读取这张表后还会经过一次 mouth_map（按 SAPI viseme 语义），
    # 所以这里必须写 SAPI viseme id，而不是嘴型编号，否则会被二次映射。
    # 下面的映射关系保证能落到六个嘴型图上：
    #   嘴型 0 闭口 ← 0
    #   嘴型 1     ← 1
    #   嘴型 2     ← 4
    #   嘴型 3     ← 3
    #   嘴型 4     ← 7
    #   嘴型 5     ← 21
    SAPI_FOR_SHAPE = {0: 0, 1: 1, 2: 4, 3: 3, 4: 7, 5: 21}
    shape_cycle = [2, 4, 1, 3, 5, 2, 4, 3]
    prev_end = 0.0
    for idx, (s, core, e) in enumerate(events):
        if s > prev_end + 0.02:
            rows.append((prev_end, s - prev_end, 0))       # 音节间隙：闭口
        dur = max(e - s, FRAME)
        shape = shape_cycle[idx % len(shape_cycle)]
        # 音节内分三段：起音小开、核心最大、收尾小开
        seg1 = (core - s) * 0.55
        seg2 = (core - s) * 0.45
        seg3 = (e - core) * 0.6
        seg4 = (e - core) * 0.4
        rows.append((s, seg1, SAPI_FOR_SHAPE[max(1, shape - 2)]))
        rows.append((s + seg1, seg2, SAPI_FOR_SHAPE[shape]))
        rows.append((core + seg2, seg3, SAPI_FOR_SHAPE[max(1, shape - 1)]))
        rows.append((core + seg2 + seg3, seg4, SAPI_FOR_SHAPE[max(1, shape - 2)]))
        prev_end = e
    if prev_end < len(data) / sr:
        rows.append((prev_end, len(data) / sr - prev_end, 0))
    return rows


def write_csv(path, rows):
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        for a, d, v in rows:
            w.writerow([round(a, 4), round(max(d, 0.02), 4), int(v)])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", default="tts_edge", help="配音目录名（相对 EP01/）")
    ap.add_argument("--voices", nargs="*", default=["对白-周砚.wav"])
    args = ap.parse_args()

    src = HERE / "EP01" / args.source
    for name in args.voices:
        wav = src / name
        if not wav.exists():
            print(f"跳过 {name}（不存在）")
            continue
        rows = build_visemes(wav)
        out = VOICE_DIR / name.replace(".wav", ".visemes.csv")
        write_csv(out, rows)
        spoken = sum(1 for r in rows if r[2] > 0)
        print(f"{name}: {len(rows)} 条事件，其中 {spoken} 条发声 -> {out.name}")


if __name__ == "__main__":
    main()
