"""Encode silent plate, separate B dialogue, and a subtitled review video."""
import hashlib
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CHECK = ROOT / "检查" / "周砚-B声线表演-v3"
SEQ = CHECK / "sequence"
FF = r"C:\Users\29207\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.0.2-full_build\bin\ffmpeg.exe"
PROBE = r"E:\AI_Train\sd-webui-aki-v4\.ext\Library\bin\ffprobe.exe"
timing = json.loads((CHECK / "对白与逐字时间轴.json").read_text(encoding="utf-8"))
paths = [SEQ / f"frame_{frame:04d}.png" for frame in range(1, 145, 2)]
assert all(path.is_file() for path in paths)
playlist = CHECK / "frames.ffconcat"
lines = ["ffconcat version 1.0"]
for path in paths:
    lines += [f"file '{path.as_posix()}'", "duration 0.0833333333333333"]
lines += [f"file '{paths[-1].as_posix()}'"]
playlist.write_text("\n".join(lines) + "\n", encoding="utf-8")
plate = CHECK / "周砚-B声线-无声画面.mp4"
review = ROOT / "周砚-B温和男声-对白表演候选-v3.mp4"
common = [FF, "-hide_banner", "-loglevel", "error", "-y"]
subprocess.run(common + ["-f", "concat", "-safe", "0", "-i", str(playlist), "-t", "6", "-r", "24", "-fps_mode", "cfr",
                         "-c:v", "libx264", "-threads", "2", "-crf", "18", "-pix_fmt", "yuv420p", "-an", "-movflags", "+faststart", str(plate)], check=True)
subtitles = "subtitles=filename=对白字幕.srt:force_style='Fontname=Microsoft YaHei,Fontsize=14,Outline=1.1,Shadow=0.2,MarginV=14'"
subprocess.run(common + ["-i", str(plate), "-i", timing["track"], "-vf", subtitles, "-t", "6", "-map", "0:v:0", "-map", "1:a:0",
                         "-c:v", "libx264", "-threads", "2", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k",
                         "-movflags", "+faststart", str(review)], cwd=str(CHECK), check=True)
sheet = CHECK / "视频抽帧总览.png"
subprocess.run(common + ["-i", str(review), "-vf", "fps=4,scale=320:180,tile=6x4", "-frames:v", "1", str(sheet)], check=True)
probe = subprocess.run([PROBE, "-v", "error", "-count_frames", "-show_streams", "-show_format", "-of", "json", str(review)],
                       check=True, capture_output=True, encoding="utf-8")
metadata = json.loads(probe.stdout)
video = next(s for s in metadata["streams"] if s["codec_type"] == "video")
audio = next(s for s in metadata["streams"] if s["codec_type"] == "audio")
assert video["nb_read_frames"] == "144" and video["r_frame_rate"] == "24/1"
assert video["width"] == 1280 and video["height"] == 720
assert abs(float(metadata["format"]["duration"]) - 6) < .05
report = {"review": str(review), "silent_plate": str(plate), "audio": timing["track"],
          "subtitles": str(CHECK / "对白字幕.srt"), "duration": metadata["format"]["duration"],
          "fps": video["r_frame_rate"], "frames": video["nb_read_frames"], "resolution": [1280, 720],
          "audio_codec": audio["codec_name"], "sha256": hashlib.sha256(review.read_bytes()).hexdigest(),
          "camera_cut_frame": 91, "voice_pitch_and_pace_changed": False,
          "scope": "Six-second B voice acting candidate with draft character-aligned visemes and two shot sizes; not final phoneme sync or episode completion."}
(CHECK / "视频校验.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(report, ensure_ascii=True))
