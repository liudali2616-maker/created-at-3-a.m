"""Match audition playback loudness; retain the newly generated voices and pacing."""
import hashlib
import json
import math
import struct
import subprocess
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "配音" / "周砚-声线选角-v4"
FF = r"E:\AI_Train\sd-webui-aki-v4\.ext\Library\bin\ffmpeg.exe"
manifest_path = OUT / "声线设计记录.json"
manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
for row in manifest["takes"]:
    dest = OUT / (row["name"] + "-试听.wav")
    subprocess.run([FF, "-hide_banner", "-loglevel", "error", "-y", "-threads", "2", "-i", row["file"],
                    "-af", "loudnorm=I=-18:TP=-2:LRA=7", "-ar", "24000", "-ac", "1", "-c:a", "pcm_s16le", str(dest)], check=True)
    with wave.open(str(dest), "rb") as wav:
        duration = wav.getnframes() / wav.getframerate()
        pcm = struct.unpack("<" + "h" * wav.getnframes(), wav.readframes(wav.getnframes()))
    peak = max(abs(v) for v in pcm)
    rms = math.sqrt(sum(v * v for v in pcm) / len(pcm))
    assert rms > 100 and peak < 32767 and duration > 2
    row["review_file"] = str(dest)
    row["review_sha256"] = hashlib.sha256(dest.read_bytes()).hexdigest()
    row["review_duration"] = duration
    row["review_peak_dbfs"] = 20 * math.log10(peak / 32768)
    row["processing"] = "Whole-track loudness normalized; no pitch shifting, tempo rescaling or silence surgery."
    row["transcript_review"] = "Requested text recorded; listening review remains pending."
manifest["quality_approved"] = False
manifest["casting_decision"] = "pending user listening"
manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps({"takes": [{k: row[k] for k in ("name", "review_file", "review_duration", "review_peak_dbfs")} for row in manifest["takes"]]}, ensure_ascii=True))
