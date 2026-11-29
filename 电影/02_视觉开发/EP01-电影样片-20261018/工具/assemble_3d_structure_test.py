"""Deterministic local assembly. Reuses approved B audio; never regenerates media."""
import pathlib, subprocess, json, shutil, hashlib

ROOT=pathlib.Path(__file__).resolve().parent.parent
OUT=ROOT/'三维角色验证-v1';CHECK=OUT/'动作检查';SEQ=CHECK/'sequence'
BIN=pathlib.Path(r'C:\Users\29207\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.0.2-full_build\bin')
wav=ROOT/'检查'/'周砚-B声线表演-v3'/'周砚-B声线-对白独立轨.wav'
src_srt=ROOT/'检查'/'周砚-B声线表演-v3'/'周砚-B声线-对白字幕.srt'
if not src_srt.exists():
    candidates=list((ROOT/'检查'/'周砚-B声线表演-v3').glob('*.srt'))
    assert len(candidates)==1,candidates
    src_srt=candidates[0]
shutil.copy2(src_srt,CHECK/'dialogue.srt')
lines=[]
for f in range(1,145,2):
    p=SEQ/('frame_%04d.png'%f);assert p.exists(),p
    lines.extend(["file '"+p.as_posix()+"'",'duration 0.0833333333333333'])
lines.append("file '"+(SEQ/'frame_0143.png').as_posix()+"'")
(CHECK/'frames.ffconcat').write_text('\n'.join(lines)+'\n',encoding='utf-8')
video=OUT/'周砚-三维结构与动作测试-6秒-v3.mp4'
cmd=[str(BIN/'ffmpeg.exe'),'-hide_banner','-loglevel','error','-y','-f','concat','-safe','0','-i','frames.ffconcat',
     '-i',str(wav),'-vf',"subtitles=dialogue.srt:force_style='FontName=Microsoft YaHei,FontSize=24,Outline=1.5,MarginV=23'",
     '-r','24','-frames:v','144','-t','6','-c:v','libx264','-preset','fast','-crf','18','-pix_fmt','yuv420p',
     '-c:a','aac','-b:a','160k','-movflags','+faststart',str(video)]
subprocess.run(cmd,cwd=CHECK,check=True)
probe=json.loads(subprocess.check_output([str(BIN/'ffprobe.exe'),'-v','error','-count_frames','-show_streams','-show_format','-of','json',str(video)],encoding='utf-8'))
vs=next(s for s in probe['streams'] if s['codec_type']=='video')
audio=next(s for s in probe['streams'] if s['codec_type']=='audio')
assert (vs['width'],vs['height'],vs['r_frame_rate'],int(vs['nb_read_frames']))==(1280,720,'24/1',144),vs
assert abs(float(probe['format']['duration'])-6)<.05
native=OUT/'周砚-三维动作底模-v3.blend'
summary={'video':str(video),'width':1280,'height':720,'fps':24,'frames':144,'duration':6.0,
         'audio_codec':audio['codec_name'],'B_audio_sha256':hashlib.sha256(wav.read_bytes()).hexdigest(),
         'video_sha256':hashlib.sha256(video.read_bytes()).hexdigest(),
         'native_file':str(native),'native_sha256':hashlib.sha256(native.read_bytes()).hexdigest(),
         'status':'3D structure and motion proof; no final character appearance approval',
         'source_frame_count':72,'audio_regenerated':False}
(OUT/'交付与校验.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(summary,ensure_ascii=False,indent=2))
