"""Encode the silent native animation review and extract a frame sheet."""
import hashlib
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CHECK = ROOT / "检查" / "周砚-面部手势-v2"
SEQ = CHECK / "sequence"
FF = r"E:\AI_Train\sd-webui-aki-v4\.ext\Library\bin\ffmpeg.exe"
PROBE = r"E:\AI_Train\sd-webui-aki-v4\.ext\Library\bin\ffprobe.exe"
paths = [SEQ / f"frame_{frame:04d}.png" for frame in range(1, 145, 2)]
assert all(path.is_file() for path in paths)
playlist = CHECK / "frames.ffconcat"
lines = ["ffconcat version 1.0"]
for path in paths:
    lines += [f"file '{path.as_posix()}'", "duration 0.0833333333333333"]
lines += [f"file '{paths[-1].as_posix()}'"]
playlist.write_text("\n".join(lines) + "\n", encoding="utf-8")
video = ROOT / "周砚-面部手势控制检查-6秒-v2.mp4"
subprocess.run([FF, "-hide_banner", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(playlist),
                "-t", "6", "-r", "24", "-fps_mode", "cfr", "-c:v", "libx264", "-threads", "2",
                "-crf", "18", "-pix_fmt", "yuv420p", "-an", "-movflags", "+faststart", str(video)], check=True)
sheet = CHECK / "视频抽帧总览.png"
subprocess.run([FF, "-hide_banner", "-loglevel", "error", "-y", "-i", str(video), "-vf",
                "fps=4,scale=320:180,tile=6x4", "-frames:v", "1", str(sheet)], check=True)
probe = subprocess.run([PROBE, "-v", "error", "-count_frames", "-show_streams", "-show_format", "-of", "json", str(video)],
                       check=True, capture_output=True, encoding="utf-8")
metadata = json.loads(probe.stdout)
stream = metadata["streams"][0]
assert stream["nb_read_frames"] == "144" and stream["width"] == 1280 and stream["height"] == 720
assert not any(s["codec_type"] == "audio" for s in metadata["streams"])
result = {"video": str(video), "sha256": hashlib.sha256(video.read_bytes()).hexdigest(),
          "duration": metadata["format"]["duration"], "fps": stream["r_frame_rate"], "frames": stream["nb_read_frames"],
          "resolution": [stream["width"], stream["height"]], "audio": False,
          "scope": "Silent native facial/hand control-range review; no dialogue synchronization or film completion claim.",
          "source_unique_drawings": 72, "frame_sheet": str(sheet)}
(CHECK / "视频校验.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(result, ensure_ascii=True))
