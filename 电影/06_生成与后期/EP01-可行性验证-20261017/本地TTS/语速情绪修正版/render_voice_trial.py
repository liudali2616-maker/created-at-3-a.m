"""12s depot limited-animation trial. Read-only source assets; CPU only.
Usage: D:\\environment\\python\\python.exe render_feasibility.py [--frames]
Face states: ../本地生成/角色测试/state_{small,open,round,blink,thinking}.png
"""
from pathlib import Path
import argparse,csv,hashlib,json,math,subprocess,wave
from functools import lru_cache
import numpy as np
from PIL import Image,ImageDraw,ImageFilter,ImageFont
HERE=Path(__file__).resolve().parent
SOURCE=HERE.parent.parent.parent/'EP01-全片重制'
STATES=HERE.parent.parent/'本地生成'/'角色测试'
VO=HERE/'对白'
PREVIEW=HERE/'试听'
MASTER=SOURCE/'素材'/'配送站-半写实风格测试-01.png'
FF=Path(r'C:\Users\29207\AppData\Local\CodexTools\capcut-mcp-1.0.0\node_modules\@ffmpeg-installer\win32-x64\ffmpeg.exe')
FFPROBE=Path(r'C:\Users\29207\AppData\Local\CodexTools\capcut-mcp-1.0.0\node_modules\@ffprobe-installer\win32-x64\ffprobe.exe')
W,H,FPS,DURATION=1672,941,24,9
FACEBOX=(810,150,1082,456);FACE_SIZE=(272,306)
R=Image.Resampling.BICUBIC
FONT=ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc',32)
base=Image.open(MASTER).convert('RGB')
if base.size!=(W,H):raise ValueError('Unexpected master dimensions')
face_base=base.crop(FACEBOX)

def smooth(v,a,b):
    x=np.clip((v-a)/(b-a),0,1);return x*x*(3-2*x)

def wave_data(path):
    with wave.open(str(path),'rb')as w:
        sr,nch=w.getframerate(),w.getnchannels()
        pcm=np.frombuffer(w.readframes(w.getnframes()),dtype='<i2').astype(float)
        if nch>1:pcm=pcm.reshape(-1,nch).mean(axis=1)
    return pcm,sr

def activity(path):
    pcm,sr=wave_data(path);win=round(.01*sr)
    rms=np.array([np.sqrt(np.mean(pcm[i:i+win]**2))for i in range(0,len(pcm),win)])
    threshold=max(50.,rms.max()*.01);active=np.flatnonzero(rms>=threshold)
    silent=rms<threshold
    starts=np.where(np.diff(np.r_[False,silent,False].astype(int))==1)[0]
    ends=np.where(np.diff(np.r_[False,silent,False].astype(int))==-1)[0]
    pauses=[(max(0,s*win/sr+.025),min(len(pcm)/sr,e*win/sr-.025))for s,e in zip(starts,ends)if(e-s)*win/sr>.18]
    return dict(duration=len(pcm)/sr,activeStart=max(0,active[0]*win/sr-.01),activeEnd=min(len(pcm)/sr,(active[-1]+1)*win/sr+.02),thresholdPcm=float(threshold),windowSeconds=win/sr,pauses=pauses)

zhou=activity(VO/'对白-周砚.wav');manager=activity(VO/'对白-主管.wav')
ZHOU_START=2.62
raw=[dict(offset=float(r[0]),duration=float(r[1]),viseme=int(r[2]))for r in csv.reader((SOURCE/'配音'/'对白-周砚.visemes.csv').read_text(encoding='utf-8-sig').splitlines())]
voice_meta=json.loads((HERE/'dialogue_timing.json').read_text(encoding='utf-8'))
line_meta=voice_meta['dialogue'][1:]
voiced=[e for e in raw if e['viseme']]
csv_groups=[]
for e in voiced:
    if not csv_groups or e['offset']-(csv_groups[-1][-1]['offset']+csv_groups[-1][-1]['duration'])>.6:csv_groups.append([])
    csv_groups[-1].append(e)
if len(csv_groups)!=len(line_meta):raise ValueError(f'Expected {len(line_meta)} source viseme groups, found {len(csv_groups)}')
VISEME_STATE={0:'closed',1:'open',2:'open',3:'round',4:'small',5:'round',6:'wide',7:'round',8:'round',9:'open',10:'round',11:'open',12:'small',13:'round',14:'small',15:'small',16:'small',17:'small',18:'small',19:'small',20:'open',21:'pressed'}
events=[];line_ranges=[];line_calibration=[]
for group,item in zip(csv_groups,line_meta):
    line_audio=activity(PREVIEW/item['preview'])
    line_start=item['relativeStartSeconds']+line_audio['activeStart']
    line_end=item['relativeStartSeconds']+line_audio['activeEnd']
    source_first=group[0]['offset'];source_end=max(e['offset']+e['duration']for e in group)
    scale=(line_end-line_start)/(source_end-source_first)
    local_events=[]
    for e in group:
        start=max(line_start,min(line_end,line_start+(e['offset']-source_first)*scale))
        event=dict(start=start,state=VISEME_STATE[e['viseme']],viseme=e['viseme'])
        if local_events and abs(local_events[-1]['start']-start)<1e-7:
            if local_events[-1]['viseme']!=21 or event['viseme']==21:local_events[-1]=event
        else:local_events.append(event)
    local_events.append(dict(start=line_end,state='closed',viseme=0));local_events.sort(key=lambda e:e['start'])
    events.extend(local_events);line_ranges.append((line_start,line_end,local_events,line_audio['pauses']))
    line_calibration.append(dict(text=item['text'],sourceFirst=source_first,sourceLastEnd=source_end,scale=scale,
                                 start=line_start,end=line_end,eventCount=len(local_events),audioActivity=line_audio))
events.sort(key=lambda e:e['start'])

def mouth_at(t):
    relative=t-ZHOU_START
    for start,end,line_events,pauses in line_ranges:
        if start<=relative<end:
            if any(a<=relative-start<b for a,b in pauses):return 'closed'
            state='closed'
            for e in line_events:
                if e['start']<=relative:state=e['state']
                else:break
            return state
    return 'closed'

def blink_at(t):
    strength=0.
    # Starts on the 12fps exposure grid. Close one exposure, hold closed two,
    # then reopen over two exposures; every blink has an actual closed frame.
    for at in [1.083333333333,5.0,8.0]:
        d=t-at
        if 0<=d<1/12:strength=max(strength,float(smooth(d,0,1/12)))
        elif 1/12<=d<3/12:strength=1.
        elif 3/12<=d<5/12:strength=max(strength,1-float(smooth(d,3/12,5/12)))
    return strength

def ellipse_mask(boxes,blur=2):
    mask=Image.new('L',FACE_SIZE,0);d=ImageDraw.Draw(mask)
    for box in boxes:d.ellipse(box,fill=255)
    return mask.filter(ImageFilter.GaussianBlur(blur))

mouth_mask=ellipse_mask([(105,229,161,264)],2)
eye_mask=ellipse_mask([(62,179,113,206),(121,169,177,199)],1.1)
loaded={}

def controlled_mouth(name):
    """Preserve the master skin/light; draw 4 bounded mouth openings at 4x.
    This is deterministic limited-animation art, not diffusion mouth success.
    """
    erase=ellipse_mask([(108,234,155,260)],1.25)
    if name=='pressed':
        # Preserve the actual lip drawing; compress its height slightly and
        # lift by .3px inside a feathered local mask.
        patch=face_base.crop((106,232,158,263))
        moved=patch.transform(patch.size,Image.Transform.AFFINE,(1,0,0,0,1/.88,13-13/.88+.3),R)
        face=face_base.copy();face.paste(moved,(106,232),erase.crop((106,232,158,263)))
        return face
    # Local median cleanup removes only the 1-2px original closed lip line.
    # It avoids extending nose/jaw edge pixels into vertical mouth artifacts.
    cleaned=face_base.filter(ImageFilter.MedianFilter(9)).filter(ImageFilter.GaussianBlur(1.0))
    face=face_base.copy();face.paste(cleaned,(0,0),erase)
    k=4;im=face.resize((272*k,306*k),Image.Resampling.LANCZOS)
    if name=='round':left,right,height=123.8,138.2,8.0
    elif name=='open':left,right,height=113.8,146.0,7.2
    elif name=='wide':left,right,height=113.3,146.3,3.8
    else:left,right,height=115.2,144.5,3.4
    u=np.linspace(0,1,64);xx=left+(right-left)*u
    center=242.25-.055*(xx-130)
    upper=center+.45*np.sin(math.pi*u)
    lower=center+height*np.sin(math.pi*u)**.72
    if name=='round':
        upper=center-height*.40*np.sin(math.pi*u)**.72
        lower=center+height*.60*np.sin(math.pi*u)**.72
    poly=[(float(x*k),float(y*k))for x,y in zip(xx,upper)]+[(float(x*k),float(y*k))for x,y in zip(xx[::-1],lower[::-1])]
    d=ImageDraw.Draw(im);d.polygon(poly,fill=(61,43,36))
    if name in ('open','round'):
        # Muted tongue in the bottom fifth, no bright white tooth block.
        us=np.linspace(.20,.80,32);tx=left+(right-left)*us
        by=242.25-.055*(tx-130)+height*np.sin(math.pi*us)**.72
        tongue=[(float(x*k),float((y-.8)*k))for x,y in zip(tx,by)]+[(float(x*k),float(y*k))for x,y in zip(tx[::-1],by[::-1])]
        d.polygon(tongue,fill=(113,69,59))
    if name=='wide':
        tooth=[(float(x*k),float((y+.45)*k))for x,y in zip(xx[9:-9],upper[9:-9])]+[(float(x*k),float((y+1.15)*k))for x,y in zip(xx[9:-9][::-1],upper[9:-9][::-1])]
        d.polygon(tooth,fill=(178,159,138))
    d.line([(float(x*k),float(y*k))for x,y in zip(xx,upper)],fill=(74,49,37),width=2)
    d.line([(float(x*k),float(y*k))for x,y in zip(xx,lower)],fill=(130,88,66),width=2)
    # Move the existing lower-lip shadow by a few pixels with the opening.
    shadow=Image.new('RGBA',im.size,(0,0,0,0));sd=ImageDraw.Draw(shadow)
    sy=250.0+height*.45
    sd.ellipse(((125 if name=='round' else 119)*k,(sy-1.0)*k,(139 if name=='round' else 143)*k,(sy+1.3)*k),fill=(111,76,57,86))
    shadow=shadow.filter(ImageFilter.GaussianBlur(.85*k));im=Image.alpha_composite(im.convert('RGBA'),shadow).convert('RGB')
    return im.resize(FACE_SIZE,Image.Resampling.LANCZOS)

def state(name):
    if name in loaded:return loaded[name]
    if name in ('small','open','round','wide','pressed'):
        loaded[name]=controlled_mouth(name);return loaded[name]
    if name=='thinking':return None
    path=STATES/f'state_{name}.png'
    if not path.exists():return None
    im=Image.open(path).convert('RGB')
    if im.size!=(512,576):raise ValueError(f'Expected 512x576 state: {path}')
    im=im.resize(FACE_SIZE,Image.Resampling.LANCZOS);loaded[name]=im
    return im

def facial(t):
    face=face_base.copy();s=mouth_at(t)
    if s!='closed':
        im=state(s)
        if im is None:raise FileNotFoundError(f'Missing accepted state_{s}.png')
        face.paste(im,(0,0),mouth_mask)
    # Rejected diffusion thinking state is intentionally not used.
    blink=blink_at(t);im=state('blink')if blink else None
    if im is not None:face.paste(im,(0,0),eye_mask.point(lambda p:round(p*blink)))
    # Local mesh gives less than one pixel of eyebrow tension and gaze motion.
    # Head/hair outline stays locked: the plate has no transparent character.
    nx,ny=17,20;xs=np.rint(np.linspace(0,272,nx+1));ys=np.rint(np.linspace(0,306,ny+1))
    gx,gy=np.meshgrid(xs,ys)
    brow=np.exp(-((gy-173)/12)**2)*np.exp(-((gx-124)/64)**4)
    gaze=np.exp(-((gy-190)/10)**2)*np.exp(-((gx-124)/60)**4)
    tension=.45*float(smooth(t,2.55,3.2))-.45*float(smooth(t,7.7,8.5))
    source=np.stack([gx-.22*math.sin(t*.82)*gaze,gy+tension*brow],axis=-1)
    mesh=[]
    for row in range(ny):
        for col in range(nx):
            bbox=(round(xs[col]),round(ys[row]),round(xs[col+1]),round(ys[row+1]))
            quad=tuple(source[[row,row+1,row+1,row],[col,col,col+1,col+1]].ravel())
            mesh.append((bbox,quad))
    return face.transform(FACE_SIZE,Image.Transform.MESH,mesh,R)

# Patch stays clear of hands, smartphone and table.
CHEST=(875,418,1065,552);chest_base=base.crop(CHEST)
HAND_PHONE=(755,510,1135,662)
chest_mask=Image.new('L',chest_base.size,0)
ImageDraw.Draw(chest_mask).polygon([(32,6),(115,17),(160,110),(44,114),(8,64)],fill=255)
chest_mask=chest_mask.filter(ImageFilter.GaussianBlur(5))

@lru_cache(maxsize=2)
def scene_at(t):
    scene=base.copy();scene.paste(facial(t),FACEBOX[:2])
    breath=.5*math.sin(t*math.tau/4.6)
    moved=chest_base.transform(chest_base.size,Image.Transform.AFFINE,(1,0,0,0,1,breath),R)
    scene.paste(moved,CHEST[:2],chest_mask)
    # Exact holdout prevents even a feathered chest mask touching the prop.
    scene.paste(base.crop(HAND_PHONE),HAND_PHONE[:2])
    return scene

SUBS=[(s['startSeconds'],s['endSeconds'],s['text'])for s in voice_meta['subtitles']]

def frame_at(t,caption=False):
    # Character on twos (12 drawings per second), camera and subtitles at 24.
    scene=scene_at(math.floor(t*12+1e-8)/12)
    if t<2.8:
        scale=1.015+.005*float(smooth(t,0,2.7));cw,ch=W/scale,H/scale
        cx=W/2+(W-cw)*.40;cy=H/2-(H-ch)*.08
    else:
        scale=1.58+.035*float(smooth(t,2.8,8.5));cw,ch=W/scale,H/scale
        cx,cy=950,392
    scene=scene.transform((W,H),Image.Transform.AFFINE,(cw/W,0,cx-cw/2,0,ch/H,cy-ch/2),R)
    if caption:
        d=ImageDraw.Draw(scene)
        for a,b,text in SUBS:
            if a<=t<b:
                tw=d.textlength(text,font=FONT)
                d.text(((W-tw)/2,H-82),text,font=FONT,fill='white',stroke_width=2,stroke_fill='#15171c')
    return scene

def sha(path):
    h=hashlib.sha256()
    with path.open('rb')as f:
        for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
    return h.hexdigest()

def stamp(t):
    ms=round(t*1000)
    return f'{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}'

def data():
    present={'blink':str(STATES/'state_blink.png')}if(STATES/'state_blink.png').exists()else{}
    return dict(scene='配送站',source=str(MASTER),sourceSha256=sha(MASTER),durationSeconds=DURATION,width=1920,height=1080,fps=FPS,expectedFrames=FPS*DURATION,
        style='两镜头控制性面部绑定验证：母版原唇控制点、暗部内腔、眼睑局部补丁、衣料轻呼吸、宽景转中近景',shots=[dict(start=0,end=2.8,camera='wide establishing',scale=[1.015,1.02]),dict(start=2.8,end=9,camera='medium closeup',center=[950,392],scale=[1.58,1.615])],sourceFaceBox=FACEBOX,acceptedLocalFaceStates=present,controlledMouthStates=['closed','small','open','round','wide','pressed'],mouthAssetMethod='deterministic_master_lip_controls',localDiffusionMouthProductionPassed=False,acceptedDiffusionUsage='blink lower eyelid mask only; generated mouth/thinking states rejected',
        dialogue=[dict(start=.3,file='对白-主管.wav',duration=manager['duration'],voice='zm_020',onScreenMouth=False),dict(start=ZHOU_START,file='对白-周砚.wav',duration=zhou['duration'],voice='zm_010',onScreenMouth=True)],
        visemeCalibration=dict(audioActivity=zhou,source='SAPI viseme events mapped separately to each Kokoro phrase active interval',lines=line_calibration,eventCount=len(events),rawEvents=raw,calibratedEvents=events,policy='10ms RMS activity; 10ms/20ms guards; phrase-wise endpoint mapping; true audio pauses close mouth; same timestamp closure viseme21 has priority'),
        backgroundRegenerated=False,handsPhoneAnimated=False,rendererUsesGPU=False,ffmpegThreads=2,characterExposureFps=12,cameraFps=24,
        voiceEngine='Kokoro-82M-v1.1-zh local neural TTS; male voices zm_010/zm_020; CPU',
        limitations=['静态合成稿尚未分离透明人物；只做局部嘴眼和衣料表演','没有独立头/手臂/手指骨骼，不验证行走或抬手机','声音为本地神经TTS试听版，不等同真人配音；嘴型来自SAPI viseme并按句映射，未逐音素人工精修','输出1080p来自1672x941母版，不增加原画细节'])

def frames():
    folder=HERE/'检查帧';folder.mkdir(exist_ok=True)
    times=[.8,1.25,3.1,4.7,6.3,8.5];tiles=[]
    for t in times:
        im=frame_at(t,True).resize((1920,1080),R);im.save(folder/f'配送站-{t:05.2f}s.png')
        thumb=im.resize((640,360),Image.Resampling.LANCZOS)
        ImageDraw.Draw(thumb).text((12,10),f'{t:.2f}s / {mouth_at(math.floor(t*12+1e-8)/12)}',fill='white',stroke_width=2,stroke_fill='black');tiles.append(thumb)
    sheet=Image.new('RGB',(1280,1080))
    for i,im in enumerate(tiles):sheet.paste(im,((i%2)*640,(i//2)*360))
    sheet.save(HERE/'配送站-检查帧总览.jpg',quality=94)
    designs=Image.new('RGB',(1632,306))
    for i,name in enumerate(['closed','small','open','round','wide','pressed']):
        design=face_base.copy()if name=='closed'else controlled_mouth(name)
        designs.paste(design,(i*272,0))
        ImageDraw.Draw(designs).text((i*272+8,6),name,fill='white')
        design.save(HERE/f'控制嘴型-{name}.png')
    designs.resize((2448,459),R).save(HERE/'控制嘴型-设计检查.png')
    report=HERE/('检查帧记录.json'if(HERE/'配送站-情绪快节奏男声试听-9秒.mp4').exists()else'验证记录.json')
    report.write_text(json.dumps(data(),ensure_ascii=False,indent=2),encoding='utf-8')
    print(HERE/'配送站-检查帧总览.jpg',flush=True)

def audio():
    sr=48000;mix=np.zeros(sr*DURATION,dtype=float)
    for start,name,gain in [(.3,'对白-主管.wav',.86),(ZHOU_START,'对白-周砚.wav',.95)]:
        pcm,rate=wave_data(VO/name);n=round(len(pcm)*sr/rate)
        pcm=np.interp(np.arange(n)/sr,np.arange(len(pcm))/rate,pcm)
        at=round(start*sr);mix[at:at+len(pcm)]+=gain*pcm
    peak=float(np.max(np.abs(mix)))
    if peak>32768*10**(-3/20):mix*=32768*10**(-3/20)/peak
    path=HERE/'配送站-情绪快节奏-独立音轨-48k.wav'
    with wave.open(str(path),'wb')as w:
        w.setnchannels(2);w.setsampwidth(2);w.setframerate(sr);w.writeframes(np.repeat(mix[:,None],2,axis=1).clip(-32767,32767).astype('<i2').tobytes())
    srt='\n\n'.join(f'{i}\n{stamp(a)} --> {stamp(b)}\n{text}'for i,(a,b,text)in enumerate(SUBS,1))+'\n'
    for name in ['配送站-情绪快节奏字幕.srt','captions.srt']:(HERE/name).write_text(srt,encoding='utf-8')
    return path

def validate_outputs():
    """Decode/count the actual exports, not only intended renderer settings."""
    reports={}
    for name in ['配送站-情绪快节奏男声试听-9秒.mp4','配送站-情绪快节奏-无字幕画面.mp4']:
        output=subprocess.check_output([str(FFPROBE),'-v','error','-count_frames','-show_entries','format=duration,size:stream=index,codec_name,codec_type,width,height,r_frame_rate,nb_read_frames,sample_rate,channels','-of','json',str(HERE/name)],text=True,encoding='utf-8')
        reports[name]=json.loads(output)
        video=next(s for s in reports[name]['streams']if s['codec_type']=='video')
        assert(video['width'],video['height'],video['r_frame_rate'],int(video['nb_read_frames']))==(1920,1080,'24/1',216)
        assert abs(float(reports[name]['format']['duration'])-9)<.001
    pcm,sr=wave_data(HERE/'配送站-情绪快节奏-独立音轨-48k.wav')
    reports['audioPeakDbFS']=20*math.log10(max(1.,float(np.abs(pcm).max()))/32768)
    assert sr==48000 and abs(len(pcm)/sr-9)<.0001
    record=HERE/'情绪快节奏试听-验证记录.json'
    result=json.loads(record.read_text(encoding='utf-8'))
    result['actualOutputProbe']=reports
    result['decodedVideoChecksPassed']=True
    result['fullPlaybackReviewComplete']=False
    result['visualReview']='六张角色/构图检查帧及成片3.50秒抽帧；需继续完整动态审片'
    result['blinkFullyClosedCharacterFrames']=[round(i/12,4)for i in range(DURATION*12)if blink_at(i/12)>.999]
    result['pressedCharacterFrames']=[round(i/12,4)for i in range(DURATION*12)if mouth_at(i/12)=='pressed']
    record.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    return result

def render():
    missing=[s for s in ['small','open','round','blink']if state(s)is None]
    if missing:raise FileNotFoundError('Missing approved face states: '+','.join(missing))
    clean=HERE/'配送站-情绪快节奏-无字幕画面.mp4'
    cmd=[str(FF),'-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','pipe:0','-vf','scale=1920:1080','-filter_threads','1','-c:v','libx264','-threads','2','-preset','fast','-crf','18','-pix_fmt','yuv420p','-an','-movflags','+faststart',str(clean)]
    with(HERE/'渲染日志.log').open('wb')as log:
        proc=subprocess.Popen(cmd,stdin=subprocess.PIPE,stderr=log)
        for i in range(FPS*DURATION):
            proc.stdin.write(frame_at(i/FPS).tobytes())
            if i%48==0:print(f'rendered {i/FPS:.0f}/{DURATION}s',flush=True)
        proc.stdin.close()
        if proc.wait():raise RuntimeError('FFmpeg render failed')
    track=audio();final=HERE/'配送站-情绪快节奏男声试听-9秒.mp4'
    subprocess.run([str(FF),'-hide_banner','-loglevel','error','-y','-i',str(clean),'-i',str(track),'-vf',"subtitles=captions.srt:force_style='FontName=Microsoft YaHei,FontSize=12,Outline=0.6,Shadow=0,MarginV=18'",'-filter_threads','1','-c:v','libx264','-threads','2','-preset','fast','-crf','18','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-ar','48000','-ac','2','-t',str(DURATION),'-movflags','+faststart',str(final)],cwd=HERE,check=True)
    result=data();result.update(renderComplete=True,videoFile=final.name,videoSha256=sha(final),audioSampleRate=48000,audioChannels=2,finalBytes=final.stat().st_size)
    delta=np.asarray(scene_at(3.3)).astype(np.int16)-np.asarray(base).astype(np.int16)
    allowed=np.zeros((H,W),dtype=bool)
    for x0,y0,x1,y1 in [FACEBOX,CHEST]:allowed[y0:y1,x0:x1]=True
    result['outsideFaceChestMaxPixelChange']=int(np.abs(delta[~allowed]).max())
    x0,y0,x1,y1=HAND_PHONE
    result['handsPhoneMaxPixelChangeBeforeCamera']=int(np.abs(delta[y0:y1,x0:x1]).max())
    result['closedMouthDuringSupervisor']=all(mouth_at(float(t))=='closed'for t in np.arange(.3,.3+manager['duration'],1/FPS))
    result['closedMouthAfterDialogue']=all(mouth_at(float(t))=='closed'for t in np.arange(ZHOU_START+zhou['duration'],DURATION,1/FPS))
    (HERE/'情绪快节奏试听-验证记录.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    validate_outputs();print(final,flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--frames',action='store_true');args=p.parse_args()
    if args.frames:frames()
    else:render()
