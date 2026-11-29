"""Prepare a natural-speed review track and explicit draft articulation timings."""
import json
import sys
import wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "配音" / (sys.argv[1] if len(sys.argv) > 1 else "CosyVoice3-配送站-v1")


def main():
    manifest = json.loads((OUT / "声音生成记录.json").read_text(encoding="utf-8"))
    sr = manifest["sample_rate"]
    segments, pcm_parts = [], [np.zeros(round(.35 * sr), dtype=np.int16)]
    cursor = .35
    for i, line in enumerate(manifest["lines"]):
        with wave.open(line["file"], "rb") as wav:
            assert wav.getnchannels() == 1 and wav.getframerate() == sr and wav.getsampwidth() == 2
            pcm = np.frombuffer(wav.readframes(wav.getnframes()), dtype="<i2").copy()
        # Trim only clearly silent margins, never rescale speech or force a fixed video duration.
        win = round(.01 * sr)
        rms = np.array([np.sqrt(np.mean(pcm[j:j + win].astype(np.float64) ** 2)) for j in range(0, len(pcm), win)])
        active = np.flatnonzero(rms > max(110, .04 * rms.max()))
        assert len(active)
        first = max(0, active[0] * win - round(.04 * sr))
        last = min(len(pcm), (active[-1] + 1) * win + round(.08 * sr))
        pcm = pcm[first:last]
        duration = len(pcm) / sr
        path = OUT / (line["name"] + "-清理.wav")
        with wave.open(str(path), "wb") as wav:
            wav.setparams((1, 2, sr, 0, "NONE", "not compressed"))
            wav.writeframes(pcm.tobytes())
        text = line["text"].strip("。？！")
        segments.append({"index": i, "text": line["text"], "start": cursor, "end": cursor + duration,
                         "file": str(path), "duration": duration,
                         "characters_per_second": len(text) / duration,
                         "source_instruction": line["instruction"]})
        pcm_parts.append(pcm)
        cursor += duration
        pause = (.34, .26, .90)[i]
        pcm_parts.append(np.zeros(round(pause * sr), dtype=np.int16))
        cursor += pause
    track = np.concatenate(pcm_parts)
    path = OUT / "周砚-克制追问-三句试听.wav"
    with wave.open(str(path), "wb") as wav:
        wav.setparams((1, 2, sr, 0, "NONE", "not compressed"))
        wav.writeframes(track.tobytes())
    data = {"track": str(path), "sample_rate": sr, "duration": len(track) / sr,
            "post_speech_speed_changed": False, "native_model_speed": manifest.get("speed", 1.0), "segments": segments,
            "voice_approval": "pending listening", "alignment": "utterance boundaries measured; phoneme timing requires later review"}
    (OUT / "对白实际时间轴.json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(data, ensure_ascii=True))


if __name__ == "__main__":
    main()
