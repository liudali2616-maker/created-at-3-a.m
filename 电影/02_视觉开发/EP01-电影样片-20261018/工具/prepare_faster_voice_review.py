"""Make a slightly faster listening candidate without changing pitch or pauses."""
import json
import subprocess
import wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "配音" / "CosyVoice3-配送站-v3-提速"
OUT = ROOT / "配音" / "CosyVoice3-配送站-v3-提速复核"
FFMPEG = Path(r"E:\AI_Train\sd-webui-aki-v4\.ext\Library\bin\ffmpeg.exe")
FACTOR = 1.12


def read_pcm(path):
    with wave.open(str(path), "rb") as wav:
        assert wav.getnchannels() == 1 and wav.getsampwidth() == 2
        return wav.getframerate(), np.frombuffer(wav.readframes(wav.getnframes()), dtype="<i2").copy()


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    source = json.loads((SOURCE / "对白实际时间轴.json").read_text(encoding="utf-8-sig"))
    sr = source["sample_rate"]
    parts = [np.zeros(round(.35 * sr), dtype=np.int16)]
    cursor, rows = .35, []
    for i, item in enumerate(source["segments"]):
        dest = OUT / (Path(item["file"]).stem.replace("-清理", "") + "-提速.wav")
        subprocess.run([str(FFMPEG), "-hide_banner", "-loglevel", "error", "-y", "-threads", "2",
                        "-i", item["file"], "-af", f"atempo={FACTOR}", "-ar", str(sr),
                        "-ac", "1", "-c:a", "pcm_s16le", str(dest)], check=True)
        rate, pcm = read_pcm(dest)
        assert rate == sr
        duration = len(pcm) / sr
        rows.append({**item, "start": cursor, "end": cursor + duration, "duration": duration,
                     "file": str(dest), "characters_per_second": len(item["text"].strip("。？！")) / duration,
                     "source_duration": item["duration"]})
        parts.append(pcm)
        pause = (.34, .26, .90)[i]
        parts.append(np.zeros(round(pause * sr), dtype=np.int16))
        cursor += duration + pause
    raw = OUT / "周砚-提速三句-原电平.wav"
    with wave.open(str(raw), "wb") as wav:
        wav.setparams((1, 2, sr, 0, "NONE", "not compressed"))
        wav.writeframes(np.concatenate(parts).tobytes())
    final = OUT / "周砚-提速三句-试听.wav"
    subprocess.run([str(FFMPEG), "-hide_banner", "-loglevel", "error", "-y", "-threads", "2",
                    "-i", str(raw), "-af", "loudnorm=I=-18:TP=-2:LRA=7", "-ar", str(sr),
                    "-ac", "1", "-c:a", "pcm_s16le", str(final)], check=True)
    _, track = read_pcm(final)
    result = {"track": str(final), "sample_rate": sr, "duration": len(track) / sr,
              "native_model_speed": source["native_model_speed"], "post_speech_speed_changed": True,
              "post_tempo_factor": FACTOR, "pitch_shift": 0, "pauses_changed": False,
              "processing": "Pitch-preserving tempo change on speech only; original silence gaps retained; track loudness normalized.",
              "voice_approval": "pending listening", "quality_approved": False,
              "alignment": "Measured utterance boundaries; internal phoneme alignment is an animation draft.",
              "segments": rows}
    (OUT / "对白实际时间轴.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=True))


if __name__ == "__main__":
    main()
