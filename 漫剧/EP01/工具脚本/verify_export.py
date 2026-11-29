from pathlib import Path
import subprocess,json,wave,hashlib
import numpy as np
root=Path(__file__).resolve().parents[3]
ep=root/'漫剧/EP01/EP01-重制开头'
ff=Path(r'C:\Users\29207\AppData\Local\CodexTools\capcut-mcp-1.0.0\node_modules\@ffmpeg-installer\win32-x64\ffmpeg.exe')
probe=Path(r'C:\Users\29207\AppData\Local\CodexTools\capcut-mcp-1.0.0\node_modules\@ffprobe-installer\win32-x64\ffprobe.exe')
out=ep/'EP01-分层动画重制-30秒-v2.mp4'
info=json.loads(subprocess.check_output([str(probe),'-v','error','-show_streams','-show_format','-of','json',str(out)],encoding='utf-8'))
video=next(s for s in info['streams'] if s['codec_type']=='video')
audio=next(s for s in info['streams'] if s['codec_type']=='audio')
assert video['width']==1920 and video['height']==1080
assert video['r_frame_rate']=='24/1' and int(video['nb_frames'])==720
assert audio['sample_rate']=='48000' and audio['channels']==2
assert abs(float(info['format']['duration'])-30)<.001
decode=subprocess.run([str(ff),'-hide_banner','-loglevel','error','-i',str(out),'-f','null','-'],capture_output=True,encoding='utf-8')
assert decode.returncode==0 and not decode.stderr.strip(),decode.stderr
for t,name in [(1.0,'余额'),(4.75,'眨眼'),(7.25,'对白口型'),(10.0,'思考'),(17.22,'抬手机'),(21.25,'疑问'),(26.75,'内心闭口')]:
 subprocess.run([str(ff),'-hide_banner','-loglevel','error','-y','-ss',str(t),'-i',str(out),'-frames:v','1',str(ep/'分镜'/f'成片检查-{name}.png')],check=True)
with wave.open(str(ep/'配音/动画混音-48k.wav'),'rb') as w:
 pcm=np.frombuffer(w.readframes(w.getnframes()),dtype='<i2').astype(float)
 peak=float(20*np.log10(max(abs(pcm).max(),1)/32768))
 assert abs(pcm).max()<32767
 assert w.getframerate()==48000 and w.getnchannels()==2
rig=json.loads((ep/'动画工程/rig.json').read_text(encoding='utf-8'))
assert len(rig['voiceCues'])==4
assert all(0<=e['start']<e['end']<=30 for e in rig['mouthEvents'])
report={'status':'technical_pass','durationSeconds':30,'width':1920,'height':1080,'fps':24,'decodedFrames':720,'audioHz':48000,'audioChannels':2,'sourceMixPeakDbFS':round(peak,2),'dialogueCues':2,'innerThoughtCues':2,'mouthEvents':len(rig['mouthEvents']),'reusedBackgroundSha256':hashlib.sha256((ep/'素材/出租屋-复用背景.png').read_bytes()).hexdigest(),'videoSha256':hashlib.sha256(out.read_bytes()).hexdigest(),'editorDraftRegistered':False,'formalActingVoiceComplete':False,'fullEpisodeRemade':False,'visualReview':'关键帧检查；整集未审片'}
(ep/'动画工程/导出检查.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({k:v for k,v in report.items() if 'Sha256' not in k},ensure_ascii=False))
