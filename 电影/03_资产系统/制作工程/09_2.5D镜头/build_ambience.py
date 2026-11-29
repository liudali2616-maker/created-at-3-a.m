"""为镜头合成环境音床：荧光灯电流声 + 室外远处车流 + 极低频房间底噪。

全部程序化合成，不依赖外部素材。分层叠加后与对白混合，
让 6 秒的画面有"空间感"，而不是干声浮在静音上。

    python build_ambience.py --duration 6 --out ambience.wav
"""

import argparse
import wave
from pathlib import Path

import numpy as np

SR = 48000


def to_wav(path, data):
    data = np.clip(data, -1, 1)
    stereo = np.stack([data, data], axis=1) if data.ndim == 1 else data
    pcm = (stereo * 32767).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())


def bandpass(x, lo, hi):
    """简单二阶带通：FFT 掩码，长度固定时足够稳。"""
    spec = np.fft.rfft(x)
    freqs = np.fft.rfftfreq(len(x), 1 / SR)
    mask = np.ones_like(freqs)
    mask[freqs < lo] = 0
    mask[freqs > hi] = 0
    # 边界做 1/3 倍频程软过渡，避免金属味
    for edge in (lo, hi):
        width = edge * 0.25
        band = (freqs > edge - width) & (freqs < edge + width)
        mask[band] *= 0.5 - 0.5 * np.cos(np.pi * (freqs[band] - (edge - width)) / (2 * width))
    return np.fft.irfft(spec * mask, n=len(x))


def fluorescent_hum(n, seed=3):
    """老式荧光灯：100 Hz 基波 + 200/300 Hz 泛音 + 轻微不稳定。"""
    t = np.arange(n) / SR
    rng = np.random.default_rng(seed)
    wobble = 1.0 + 0.04 * np.sin(2 * np.pi * 0.7 * t + 1.1)
    hum = (
        0.9 * np.sin(2 * np.pi * 100 * t)
        + 0.35 * np.sin(2 * np.pi * 200 * t + 0.6)
        + 0.18 * np.sin(2 * np.pi * 300 * t + 1.9)
        + 0.06 * np.sin(2 * np.pi * 400 * t + 2.7)
    ) * wobble
    # 偶尔的镇流器嗡声
    buzz = bandpass(rng.normal(0, 1, n), 150, 900) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.23 * t))
    return hum * 0.010 + buzz * 0.006


def room_tone(n, seed=5):
    rng = np.random.default_rng(seed)
    base = rng.normal(0, 1, n)
    low = bandpass(base, 30, 220) * 0.020
    mid = bandpass(base, 220, 2000) * 0.006
    return low + mid


def street_traffic(n, seed=9):
    """室外远处车流：低频隆隆 + 缓慢起伏，透过卷帘门传来。"""
    rng = np.random.default_rng(seed)
    t = np.arange(n) / SR
    base = bandpass(rng.normal(0, 1, n), 40, 400)
    swell = 0.55 + 0.45 * (0.5 + 0.5 * np.sin(2 * np.pi * 0.11 * t + 0.4))
    swell *= 0.7 + 0.3 * np.sin(2 * np.pi * 0.037 * t + 2.2)
    return base * swell * 0.016


def distant_voice(n, seed=13):
    """远处另一个分拣员的模糊说话声：带通噪声 + 音节起伏，听不清内容。"""
    rng = np.random.default_rng(seed)
    t = np.arange(n) / SR
    base = bandpass(rng.normal(0, 1, n), 260, 900)
    syllable = np.zeros(n)
    pos = 0
    while pos < n:
        length = int(rng.uniform(0.08, 0.22) * SR)
        gap = int(rng.uniform(0.05, 0.35) * SR)
        seg = slice(pos, min(n, pos + length))
        env = np.hanning(max(2, seg.stop - seg.start))
        syllable[seg] = env[: seg.stop - seg.start]
        pos += length + gap
    return base * syllable * 0.007


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--duration", type=float, default=6.0)
    ap.add_argument("--out", required=True)
    ap.add_argument("--traffic", type=float, default=1.0)
    args = ap.parse_args()

    n = int(round(args.duration * SR))
    bed = (
        fluorescent_hum(n)
        + room_tone(n)
        + street_traffic(n) * args.traffic
        + distant_voice(n)
    )

    # 首尾 0.25 秒淡入淡出，避免爆音
    fade = int(0.25 * SR)
    env = np.ones(n)
    env[:fade] = np.linspace(0, 1, fade)
    env[-fade:] = np.linspace(1, 0, fade)
    bed = bed * env

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    to_wav(out, bed)

    peak = float(np.abs(bed).max())
    print("AMBIENCE_DONE", out)
    print("peak %.4f (%.1f dBFS)  rms %.4f" % (peak, 20 * np.log10(max(peak, 1e-9)), float(np.sqrt((bed ** 2).mean()))))


if __name__ == "__main__":
    main()
