"""Technical validation and inspection frames for the single cloud render."""
import hashlib, json, os, shutil, subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
STATE=ROOT/'任务/EP01_开场15秒_v1.json'
state=json.loads(STATE.read_text(encoding='utf-8'))
video=Path(state['output'])
assert video.exists()
flags=0x08000000 if os.name=='nt' else 0
def run(cmd):
    result=subprocess.run(cmd,capture_output=True,text=True,creationflags=flags)
    if result.returncode:raise RuntimeError(result.stderr[-1500:])
    return result
info=json.loads(run([shutil.which('ffprobe'),'-v','error','-show_streams','-show_format','-of','json',str(video)]).stdout)
stream=next(s for s in info['streams'] if s['codec_type']=='video')
duration=float(info['format']['duration'])
frame_dir=ROOT/'检查帧/v1'
frame_dir.mkdir(parents=True,exist_ok=True)
times=[0.3,2,3.8,4.3,7,9.8,10.3,12.5,14.5]
paths=[]
for timestamp in times:
    target=frame_dir/(f'{timestamp:04.1f}s.png')
    if not target.exists():
        run([shutil.which('ffmpeg'),'-v','error','-nostdin','-ss',str(timestamp),'-i',str(video),'-frames:v','1','-threads','2',str(target)])
    paths.append({'time':timestamp,'path':str(target)})
report={'status':'TECHNICALLY_PROBED_VISUAL_REVIEW_PENDING','task_id':state['genTaskId'],'video':str(video),'sha256':hashlib.sha256(video.read_bytes()).hexdigest(),'duration':duration,'duration_ok':14.5<=duration<=15.5,'width':stream['width'],'height':stream['height'],'ratio_16_9_ok':abs(stream['width']/stream['height']-16/9)<0.02,'avg_frame_rate':stream.get('avg_frame_rate'),'frames':stream.get('nb_frames'),'has_audio':any(s['codec_type']=='audio' for s in info['streams']),'watermarked':state.get('watermarked'),'frames_for_review':paths,'art_approved':False}
(ROOT/'日志/媒体技术核验_v1.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(report,ensure_ascii=False),flush=True)

