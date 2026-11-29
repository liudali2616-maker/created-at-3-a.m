"""Export a fixed-camera structural repair review with the unchanged selected B voice."""
import hashlib
import json
import subprocess
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
CHECK=ROOT/"检查"/"人体结构重建-v4"
FF=r"C:\Users\29207\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.0.2-full_build\bin\ffmpeg.exe"
FP=Path(FF).with_name("ffprobe.exe")
frames=[CHECK/"sequence"/f"frame_{f:04d}.png" for f in range(1,145,2)]
assert all(p.is_file() for p in frames)
concat=CHECK/"frames.ffconcat"
items=["ffconcat version 1.0"]
for p in frames: items.extend([f"file '{p.as_posix()}'","duration 0.0833333333333333"])
items.append(f"file '{frames[-1].as_posix()}'")
concat.write_text("\n".join(items)+"\n",encoding="utf-8")
plate=CHECK/"人体结构修正版-v4-无声画面.mp4"
review=ROOT/"周砚-人体结构修正版-6秒-v4.mp4"
wav=CHECK/"周砚-B声线-对白独立轨.wav"
common=[FF,"-hide_banner","-loglevel","error","-y"]
subprocess.run(common+["-f","concat","-safe","0","-i",str(concat),"-t","6","-r","24","-fps_mode","cfr",
                      "-c:v","libx264","-threads","2","-crf","18","-pix_fmt","yuv420p","-an","-movflags","+faststart",str(plate)],check=True)
subtitles="subtitles=filename=对白字幕.srt:force_style='Fontname=Microsoft YaHei,Fontsize=14,Outline=1.1,Shadow=0.2,MarginV=14'"
subprocess.run(common+["-i",str(plate),"-i",str(wav),"-vf",subtitles,"-map","0:v:0","-map","1:a:0","-t","6",
                      "-c:v","libx264","-threads","2","-crf","18","-pix_fmt","yuv420p","-c:a","aac","-b:a","128k",
                      "-movflags","+faststart",str(review)],cwd=str(CHECK),check=True)
sheet=CHECK/"视频抽帧总览.png"
subprocess.run(common+["-i",str(review),"-vf","fps=4,scale=320:180,tile=6x4","-frames:v","1",str(sheet)],check=True)
result=json.loads(subprocess.run([str(FP),"-v","error","-count_frames","-show_streams","-show_format","-of","json",str(review)],
                                check=True,capture_output=True,encoding="utf-8").stdout)
v=next(s for s in result["streams"] if s["codec_type"]=="video")
assert v["nb_read_frames"]=="144" and v["r_frame_rate"]=="24/1" and float(result["format"]["duration"])==6
report={"video":str(review),"silent_plate":str(plate),"duration":6,"frames":144,"fps":24,"resolution":[1280,720],
        "sha256":hashlib.sha256(review.read_bytes()).hexdigest(),"audio_sha256":hashlib.sha256(wav.read_bytes()).hexdigest(),
        "scope":"Structural repair candidate; fixed medium camera, common-scale continuous anatomy and original B voice.",
        "pose_approved_by_user":False,"final_quality_approved":False,"frame_sheet":str(sheet)}
(CHECK/"视频校验.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
print(json.dumps(report,ensure_ascii=True))
