"""Shot-directed 2D limited animation. CPU compositor; source images stay read-only.

Run with --frames, --audio, --sample, or --full. No video-generation model.
Shotplan timing is authoritative; local layout selects a real crop of each plate.
"""
from pathlib import Path
from functools import lru_cache
import argparse, bisect, csv, hashlib, json, math, os, re, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageEnhance

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SOURCE = ROOT / '电影' / '06_生成与后期' / 'EP01-全片重制'
FF = Path(r'C:\Users\29207\AppData\Local\CodexTools\capcut-mcp-1.0.0\node_modules\@ffmpeg-installer\win32-x64\ffmpeg.exe')
PROBE = Path(r'C:\Users\29207\AppData\Local\CodexTools\capcut-mcp-1.0.0\node_modules\@ffprobe-installer\win32-x64\ffprobe.exe')
SW, SH, FPS = 1672, 941, 24
R = Image.Resampling.BICUBIC
LZ = Image.Resampling.LANCZOS
PLAN = json.loads((HERE/'shotplan.json').read_text(encoding='utf-8-sig'))
SHOTS = PLAN['shots']
DURATION = PLAN['format']['duration_sec']
SAMPLE_FRAMES = 612
CUES = [dict(c)for c in PLAN['audio_cues']]
OUT = HERE/'输出'; OUT.mkdir(exist_ok=True)
AUDIO = HERE/'音轨'; AUDIO.mkdir(exist_ok=True)
CHECK = HERE/'检查帧'; CHECK.mkdir(exist_ok=True)
MEDIA = HERE/'素材'; MEDIA.mkdir(exist_ok=True)
MANAGER_MALE=AUDIO/'源样音'/'对白-主管-男声-临时.wav'
if MANAGER_MALE.exists():
    with wave.open(str(MANAGER_MALE),'rb')as f:manager_duration=f.getnframes()/f.getframerate()
    for c in CUES:
        if c['id']=='d_manager':
            c.update(path=str(MANAGER_MALE),end=c['start']+manager_duration,quality='Kokoro zm_020 existing temporary male voice, not final performance')

def low_priority():
    if os.name == 'nt':
        import ctypes
        from ctypes import wintypes
        kernel=ctypes.WinDLL('kernel32',use_last_error=True)
        kernel.GetCurrentProcess.restype=wintypes.HANDLE
        kernel.SetPriorityClass.argtypes=[wintypes.HANDLE,wintypes.DWORD]
        if not kernel.SetPriorityClass(kernel.GetCurrentProcess(),0x00004000):raise ctypes.WinError(ctypes.get_last_error())

@lru_cache(maxsize=24)
def font(size): return ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc',size)

def smooth(v,a=0,b=1):
    x=float(np.clip((v-a)/max(1e-6,b-a),0,1)); return x*x*(3-2*x)

def load(path):
    im=Image.open(path).convert('RGB')
    return im if im.size==(SW,SH) else im.resize((SW,SH),LZ)

@lru_cache(maxsize=16)
def asset(name):
    table={
        'room':MEDIA/'出租屋-周砚-半写实母版.png',
        'depot':SOURCE/'素材'/'配送站-半写实风格测试-01.png',
        'depot_up':MEDIA/'配送站-周砚抬眼追问.png',
        'depot_close':HERE/'工具工作流'/'处理输出'/'周砚脸部近景-SD-Comfy-1080p.png',
        'depot_phone':MEDIA/'配送站-手机空屏-冷光.png',
        'manager':MEDIA/'配送站-主管反打.png',
        'ruins':SOURCE/'素材'/'青山妇幼-拆除旧址.png',
        'alley':SOURCE/'素材'/'桂花巷17号-保温箱.png',
        'alley_clean':MEDIA/'桂花巷-无箱背景.png',
        'balance':SOURCE/'素材'/'手机-余额.png',
        'order':SOURCE/'素材'/'手机-订单.png',
        'badge_front':SOURCE/'素材'/'父亲工牌-正面.png',
        'badge_back':SOURCE/'素材'/'父亲工牌-背面.png'}
    p=table[name]
    if name=='manager' and not p.exists(): return asset('depot')
    if not p.exists(): raise FileNotFoundError(p)
    return load(p)

def wav(path):
    with wave.open(str(path),'rb') as f:
        rate,ch,width=f.getframerate(),f.getnchannels(),f.getsampwidth()
        if width!=2: raise ValueError(f'16-bit PCM required: {path}')
        x=np.frombuffer(f.readframes(f.getnframes()),dtype='<i2').astype(np.float32)/32768
    if ch>1:x=x.reshape(-1,ch).mean(axis=1)
    return x,rate

def activity(path):
    x,sr=wav(path);win=round(.01*sr)
    rms=np.array([np.sqrt(np.mean(x[i:i+win]**2))for i in range(0,len(x),win)])
    threshold=max(50/32768,float(rms.max())*.01); active=np.flatnonzero(rms>=threshold)
    silent=rms<threshold
    starts=np.where(np.diff(np.r_[False,silent,False].astype(int))==1)[0]
    ends=np.where(np.diff(np.r_[False,silent,False].astype(int))==-1)[0]
    pauses=[(max(0,s*win/sr+.025),min(len(x)/sr,e*win/sr-.025)) for s,e in zip(starts,ends) if(e-s)*win/sr>.18]
    return dict(duration=len(x)/sr,active_start=max(0,active[0]*win/sr-.01),active_end=min(len(x)/sr,(active[-1]+1)*win/sr+.02),pauses=pauses,threshold=threshold)

VIS={0:'closed',1:'open',2:'open',3:'round',4:'small',5:'round',6:'wide',7:'round',8:'round',9:'open',10:'round',11:'open',12:'small',13:'round',14:'small',15:'small',16:'small',17:'small',18:'small',19:'small',20:'open',21:'pressed'}
CAL={}
for cue in CUES:
    if not cue.get('lip_sync'):continue
    act=activity(cue['path'])
    rows=[dict(offset=float(r[0]),duration=float(r[1]),viseme=int(r[2])) for r in csv.reader(Path(cue['visemes_path']).read_text(encoding='utf-8-sig').splitlines())]
    voiced=[r for r in rows if r['viseme']]
    first=voiced[0]['offset']; last=max(r['offset']+r['duration'] for r in voiced)
    scale=(act['active_end']-act['active_start'])/(last-first);offset=act['active_start']-first*scale
    events=[]
    for r in rows:
        t=max(0,min(act['active_end'],offset+r['offset']*scale));state=VIS[r['viseme']]
        if events and abs(events[-1][0]-t)<1e-7:
            if events[-1][2]!=21 or r['viseme']==21:events[-1]=(t,state,r['viseme'])
        else: events.append((t,state,r['viseme']))
    events.append((act['active_end'],'closed',0));events.sort()
    CAL[cue['id']]={'cue':cue,'activity':act,'events':events,'scale':scale,'offset':offset}

def mouth_at(t,cue_id):
    if cue_id not in CAL:return 'closed'
    cal=CAL[cue_id];u=t-cal['cue']['start'];act=cal['activity']
    if u<act['active_start']or u>=act['active_end']or any(a<=u<b for a,b in act['pauses']):return 'closed'
    i=bisect.bisect_right([e[0]for e in cal['events']],u)-1
    return cal['events'][max(0,i)][1]

RIGS={
 'room':dict(face=(770,240,1055,505),mouth=(910,434,45,-.08),eyes=[(835,357,52,20),(928,347,58,22)],chest=(900,518,1150,652)),
 'depot':dict(face=(810,150,1082,456),mouth=(941,394,34,-.055),eyes=[(893,339,48,19),(961,333,53,20)],chest=(875,418,1065,552)),
 'manager':dict(face=(505,160,805,492),mouth=(720,414,65,-.28),eyes=[(654,321,54,19),(753,294,46,17)],chest=(430,514,695,680)),
 'depot_up':dict(face=(847,218,1044,412),mouth=(907,355,34,.24),eyes=[(886,289,31,16),(947,301,43,18)],chest=(875,418,1065,552)),
 'depot_close':dict(face=(513,281,1156,915),mouth=(708.64,728.62,111.03,.24),eyes=[(640.06,513.0,101,52),(839.27,552.2,140,59)],chest=(1250,760,1510,920),mouth_scale=3.265625),
}

@lru_cache(maxsize=20)
def mouth_plate(name,state):
    base=asset(name); rig=RIGS[name];x,y,w,slope=rig['mouth'];unit=rig.get('mouth_scale',1)
    box=(round(x-w*.9),round(y-15*unit),round(x+w*.9),round(y+23*unit));crop=base.crop(box)
    xx=x-box[0];yy=y-box[1]
    if state=='closed':return box,crop
    mask=Image.new('L',crop.size,0);d=ImageDraw.Draw(mask)
    d.ellipse((xx-w*.65,yy-7*unit,xx+w*.65,yy+15*unit),fill=255);mask=mask.filter(ImageFilter.GaussianBlur(1.3*unit))
    clean=crop.filter(ImageFilter.MedianFilter(9)).filter(ImageFilter.GaussianBlur(.8))
    crop.paste(clean,(0,0),mask)
    k=4;im=crop.resize((crop.width*k,crop.height*k),LZ);d=ImageDraw.Draw(im)
    if state=='pressed':height=0.5;ww=w*.94
    elif state=='round':height=8;ww=w*.43
    elif state=='open':height=7.2;ww=w*.96
    elif state=='wide':height=3.8;ww=w*.99
    else:height=3.2;ww=w*.9
    height*=unit
    u=np.linspace(0,1,56);xs=xx-ww/2+ww*u; center=yy+slope*(xs-xx)
    upper=center+.35*np.sin(math.pi*u);lower=center+height*np.sin(math.pi*u)**.72
    if state=='round':upper=center-height*.35*np.sin(math.pi*u)**.72;lower=center+height*.65*np.sin(math.pi*u)**.72
    poly=[(float(a*k),float(b*k))for a,b in zip(xs,upper)]+[(float(a*k),float(b*k))for a,b in zip(xs[::-1],lower[::-1])]
    d.polygon(poly,fill=(62,42,35))
    d.line([(float(a*k),float(b*k))for a,b in zip(xs,upper)],fill=(79,49,37),width=2)
    d.line([(float(a*k),float(b*k))for a,b in zip(xs,lower)],fill=(126,82,62),width=2)
    if state=='wide':
        d.line([(float(a*k),float((b+.8)*k))for a,b in zip(xs[9:-9],upper[9:-9])],fill=(174,154,129),width=3)
    return box,im.resize(crop.size,LZ)

def blink_strength(local,shot_id):
    # Editorially placed blinks; two-frame fully closed hold on a 12 fps exposure.
    times={'S002':[2.0],'S003':[1.8],'S005':[1.7],'S006':[3.25,7.5], 'S010':[1.4], 'S019':[2.4], 'S022':[2.6],'S025':[1.5]}
    for at in times.get(shot_id,[]):
        u=local-at
        if 0<=u<1/12:return smooth(u,0,1/12)
        if 1/12<=u<3/12:return 1.
        if 3/12<=u<5/12:return 1-smooth(u,3/12,5/12)
    return 0.

def animate_plate(name,t,shot):
    im=asset(name).copy()
    if name not in RIGS:return im
    rig=RIGS[name];local=t-shot['start_sec'];mode=shot['mouth']['mode'];cue_id=shot['mouth'].get('cue_id')
    state=mouth_at(t,cue_id) if mode in('viseme','viseme_or_offscreen') else 'closed'
    box,mouth=mouth_plate(name,state);im.paste(mouth,box[:2])
    # Subpixel mesh only within skin/eyes: no full-head counterfeit rotation.
    facebox=rig['face'];face=im.crop(facebox);fw,fh=face.size
    nx,ny=17,19;xs=np.linspace(0,fw,nx+1);ys=np.linspace(0,fh,ny+1);gx,gy=np.meshgrid(xs,ys)
    eye_y=np.mean([e[1] for e in rig['eyes']])-facebox[1]
    brow=np.exp(-((gy-(eye_y-18))/12)**2)*np.exp(-((gx-fw*.48)/(fw*.32))**4)
    gaze=np.exp(-((gy-eye_y)/10)**2)*np.exp(-((gx-fw*.48)/(fw*.30))**4)
    tension=(.9*smooth(local,.2,1.2) if shot['id']=='S006' else .35*smooth(local,.5,1.7))
    look=.55*smooth(local,.1,.8) if shot['id']=='S006' else -.16
    if name=='manager':tension=0;look=0
    jaw=np.exp(-((gy-(rig['mouth'][1]-facebox[1]+14))/12)**2)*np.exp(-((gx-fw*.48)/(fw*.20))**4)
    source=np.stack([gx+.18*math.sin(t*.8)*gaze,gy+tension*brow+look*gaze-(.75 if state in('open','round')else 0)*jaw],axis=-1)
    mesh=[]
    for row in range(ny):
        for col in range(nx):
            bb=(round(xs[col]),round(ys[row]),round(xs[col+1]),round(ys[row+1]))
            quad=tuple(source[[row,row+1,row+1,row],[col,col,col+1,col+1]].ravel());mesh.append((bb,quad))
    im.paste(face.transform(face.size,Image.Transform.MESH,mesh,R),facebox[:2])
    blink=blink_strength(local,shot['id']) if name!='manager' else 0
    if blink:
        for ex,ey,ew,eh in rig['eyes']:
            bb=(round(ex-ew/2),round(ey-eh/2),round(ex+ew/2),round(ey+eh/2));patch=im.crop(bb)
            skin=patch.filter(ImageFilter.MedianFilter(15)).filter(ImageFilter.GaussianBlur(2))
            hh=max(2,round(eh*(1-.90*blink)));small=patch.resize((patch.width,hh),LZ)
            skin.paste(small,(0,round((patch.height-hh)/2)))
            mask=Image.new('L',patch.size,0);ImageDraw.Draw(mask).ellipse((0,0,patch.width,patch.height),fill=255)
            im.paste(skin,bb[:2],mask.filter(ImageFilter.GaussianBlur(1.3)))
    chest=rig['chest'];p=im.crop(chest);m=Image.new('L',p.size,0);ImageDraw.Draw(m).ellipse((10,5,p.width-10,p.height-5),fill=190)
    breath=.45*math.sin(t*math.tau/4.7)
    shifted=p.transform(p.size,Image.Transform.AFFINE,(1,0,0,0,1,breath),R)
    im.paste(shifted,chest[:2],m.filter(ImageFilter.GaussianBlur(6)))
    return im

def perspective(im,quad,size=(SW,SH)):
    # Map destination quadrilateral back onto the rectangular code-native screen.
    w,h=im.size;src=[(0,0),(w,0),(w,h),(0,h)];matrix=[];vec=[]
    for (x,y),(u,v) in zip(quad,src):
        matrix.extend([[x,y,1,0,0,0,-u*x,-u*y],[0,0,0,x,y,1,-v*x,-v*y]]);vec.extend([u,v])
    coeff=np.linalg.solve(np.asarray(matrix),np.asarray(vec))
    return im.transform(size,Image.Transform.PERSPECTIVE,coeff,R)

def textline(d,xy,text,size=25,fill='#e7dfce',anchor=None):
    d.text(xy,text,font=font(size),fill=fill,anchor=anchor)

@lru_cache(maxsize=24)
def screen(kind):
    w,h=480,720;im=Image.new('RGBA',(w,h),(18,20,23,255));d=ImageDraw.Draw(im)
    gold='#d3ba8d';muted='#a1a3a6'
    textline(d,(30,24),'今天'if kind=='receipt'else('01:12' if kind=='accepted'else'01:08'),20)
    d.line((30,106,450,106),fill='#595041',width=1)
    textline(d,(240,75),'通话记录'if kind=='receipt'else('账户余额' if kind=='balance'else '夜行配送'),30,gold,'mm')
    if kind=='balance':
        textline(d,(240,190),'可用余额',24,muted,'mm');textline(d,(240,270),'287.30',66,'#f2e8d6','mm')
        textline(d,(240,330),'人民币 / CNY',21,muted,'mm');d.line((35,399,445,399),fill='#4a4842',width=1)
        textline(d,(35,444),'今日待缴',23,muted);textline(d,(35,490),'房租',29);textline(d,(445,490),'未缴',25,'#c39976','ra')
        textline(d,(35,594),'2026 / 05 / 13',22,muted)
    elif kind=='receipt':
        textline(d,(35,153),'呼叫收货人',30);textline(d,(35,212),'6 次呼叫 · 均未接通',25,muted)
        for i in range(6):
            y=274+i*57;textline(d,(42,y),'收货人',26);textline(d,(438,y),'未接通',24,'#bd8c82','ra')
            if i<5:d.line((42,y+41,438,y+41),fill='#36393c')
    elif kind=='evidence':
        textline(d,(35,150),'申诉附件',30);photo=asset('ruins').resize((412,232),LZ);im.paste(photo,(34,214));d=ImageDraw.Draw(im)
        textline(d,(35,480),'青山妇幼医院 · 旧址',25);textline(d,(35,535),'现场照片 · 已保存',22,muted)
        textline(d,(35,600),'退件凭证 · 已提交',22,gold)
    elif kind=='appeal':
        textline(d,(35,159),'退件申诉',31);textline(d,(35,240),'凭证和现场照片',25,muted);textline(d,(35,285),'已提交',37,gold)
        d.line((35,365,445,365),fill='#565046');textline(d,(35,420),'预计处理时间',22,muted);textline(d,(35,472),'3 个工作日',38)
        textline(d,(35,596),'当前状态：等待审核',23,muted)
    elif kind=='details':
        textline(d,(35,150),'预计报酬',22,muted);textline(d,(35,192),'¥ 3,800',55,gold)
        rows=[('取件地点','桂花巷 17 号'),('收货地址','青山妇幼医院'),('楼层 / 房间','四楼 · 404'),('截止时间','凌晨 03:00 前')]
        for i,(a,b)in enumerate(rows):
            y=300+i*82;textline(d,(35,y),a,20,muted);textline(d,(35,y+32),b,29)
    elif kind=='terms':
        textline(d,(35,154),'接单后不可取消',29);d.rounded_rectangle((30,222,450,412),14,fill='#332728',outline='#88554e')
        textline(d,(55,260),'附带权益',21,muted);textline(d,(55,311),'死亡回执 × 1',33,gold);textline(d,(55,367),'来源：周远山',28)
        textline(d,(35,466),'收货人姓名',21,muted);textline(d,(35,506),'——',27);textline(d,(35,574),'人工客服',21,muted);textline(d,(35,617),'无',29)
    elif kind=='accept_prompt':
        textline(d,(35,162),'确认接单',34,gold);textline(d,(35,246),'报酬 ¥ 3,800',38)
        textline(d,(35,345),'接单后不可取消',26,'#dca78c')
        d.rounded_rectangle((34,515,446,610),18,fill='#746044',outline=gold,width=2)
        textline(d,(240,562),'接单',35,'#f8edda','mm')
    elif kind=='accepted':
        textline(d,(240,231),'订单已接受',37,gold,'mm');textline(d,(240,319),'01:12',62,'#efdfc1','mm')
        d.rounded_rectangle((30,439,450,539),18,fill='#39322b',outline='#af9469');textline(d,(240,489),'配送守则已下发',28,gold,'mm')
        textline(d,(240,609),'请在 03:00 前送达',23,muted,'mm')
    elif kind.startswith('rules'):
        textline(d,(35,150),'配送守则',32,gold)
        groups={'rules1':['01  不要回应护士','02  保温箱不得打开'],'rules2':['03  四楼左转','04  红色404 · 敲门三次'],'rules3':['05  签收后才能走','06  见红鞋女孩立即闭眼'],'rules4':['07  04:00前必须离开']}
        for i,s in enumerate(groups[kind]):
            y=244+i*139;d.rounded_rectangle((25,y,455,y+100),12,fill='#292a2b');textline(d,(44,y+37),s,26)
        textline(d,(35,606),'请始终保持保温箱关闭',21,muted)
    elif kind=='warning':
        textline(d,(35,162),'补充警告',31,'#d2947b');textline(d,(35,253),'部分规则',35);textline(d,(35,316),'可能由异常编写',35,'#e2b395')
        d.line((35,399,445,399),fill='#7c5149');textline(d,(35,459),'请自行判断',26,muted)
    else:
        textline(d,(240,210),'高薪订单待接取',28,muted,'mm');textline(d,(240,315),'3,800',65,gold,'mm');textline(d,(240,376),'预计报酬 / 元',23,muted,'mm')
        d.rounded_rectangle((34,515,446,600),18,outline=gold,width=2);textline(d,(240,557),'查看订单',28,gold,'mm')
    return im

@lru_cache(maxsize=24)
def phone_plate(kind):
    source='depot_phone'if kind=='receipt'else('balance'if kind=='balance'else'order')
    base=asset(source).copy().convert('RGBA')
    quad=[(837,113),(1187,139),(1126,690),(742,658)]if kind=='receipt'else[(834,112),(1198,140),(1125,705),(738,674)]
    overlay=perspective(screen(kind),quad);base.alpha_composite(overlay)
    # Original thumb remains in front of the replacement screen.
    original=asset(source).convert('RGBA')
    mask=Image.new('L',(SW,SH),0);ImageDraw.Draw(mask).polygon([(985,644),(1064,629),(1163,660),(1208,727),(1082,780),(957,732),(953,677)],fill=255)
    base.paste(original,(0,0),mask.filter(ImageFilter.GaussianBlur(1)))
    return base.convert('RGB')

def camera(im,cx,cy,scale,size):
    cw,ch=SW/scale,SH/scale;cx=min(SW-cw/2,max(cw/2,cx));cy=min(SH-ch/2,max(ch/2,cy))
    return im.transform(size,Image.Transform.AFFINE,(cw/size[0],0,cx-cw/2,0,ch/size[1],cy-ch/2),R)

def camera_params(shot,t):
    keys=shot['camera']['keyframes'];u=t-shot['start_sec']
    a,b=keys[0],keys[-1]
    for p,q in zip(keys,keys[1:]):
        if p['t']<=u<=q['t']:a,b=p,q;break
    if u>=keys[-1]['t']:return keys[-1]['cx'],keys[-1]['cy'],keys[-1]['scale']
    f=0 if b['t']==a['t']else smooth(u,a['t'],b['t'])
    return tuple(a[k]+(b[k]-a[k])*f for k in('cx','cy','scale'))

@lru_cache(maxsize=1)
def box_layer():
    im=Image.open(MEDIA/'保温箱-手握提手-透明层.png').convert('RGBA')
    # Remove faint generator edge specks, then erode only a source pixel.
    a=im.getchannel('A').point(lambda p:0 if p<64 else p).filter(ImageFilter.MinFilter(3))
    im.putalpha(a)
    return im.resize((round(SW*.437),round(SH*.437)),LZ)

def lifted_box(t,shot):
    local=t-shot['start_sec'];idx=int(shot['id'][1:])
    if idx==42:
        dy=2*smooth(local,.10,.40)-20*smooth(local,.45,1.10)+3*smooth(local,1.15,1.55)
    elif idx==43:dy=-15
    else:dy=0
    base=asset('alley_clean').convert('RGBA')
    shadow=Image.new('RGBA',(SW,SH),(0,0,0,0));d=ImageDraw.Draw(shadow)
    d.ellipse((1150,783,1530,803),fill=(2,4,5,round(90-abs(dy)*2)))
    base=Image.alpha_composite(base,shadow.filter(ImageFilter.GaussianBlur(5)))
    base.alpha_composite(box_layer(),(837,round(402+dy)))
    return base.convert('RGB')

# Native layout per shot; JSON then adds the modest camera keyframe movement.
LAYOUT={
1:('balance',970,470,1.03),2:('room',914,380,1.80),3:('depot',840,470,1.0),4:('receipt',970,470,1.04),5:('manager',700,395,1.35),6:('depot_up',949,365,1.78),
7:('ruins',836,470,1.0),8:('evidence',965,465,1.02),9:('appeal',960,470,1.04),10:('room',915,387,1.72),11:('room',836,471,1.0),12:('badge_front',836,471,1.0),13:('room',950,460,1.28),14:('badge_front',836,471,1.0),15:('badge_back',836,471,1.0),16:('room',916,615,1.7),17:('room',836,471,1.0),18:('order',960,470,1.02),19:('room',914,384,1.78),20:('details',965,470,1.02),21:('details',965,495,1.22),22:('room',914,389,1.80),23:('terms',960,470,1.02),24:('terms',982,476,1.24),25:('room',912,372,1.9),26:('terms',970,490,1.1),27:('order',966,494,1.12),28:('accepted',960,470,1.02),29:('rules1',966,470,1.02),30:('rules2',966,470,1.02),31:('rules3',966,470,1.02),32:('rules4',966,470,1.02),33:('warning',965,470,1.02),34:('room',230,584,1.9),35:('alley',836,471,1.0),36:('alley',836,471,1.0),37:('alley',1010,480,1.14),38:('alley',1325,631,1.75),39:('badge_front',836,471,1.0),40:('alley',1305,670,2.7),41:('lift',1315,675,2.6),42:('lift',1315,675,2.6),43:('lift',1315,662,2.75)}

def shot_at(t):return SHOTS[min(len(SHOTS)-1,bisect.bisect_right([s['start_sec']for s in SHOTS],t)-1)]

def compose(t,size=(1920,1080),caption=False):
    shot=shot_at(t);idx=int(shot['id'][1:]);name,cx,cy,z=LAYOUT[idx]
    if idx==6 and t>=22.65:name,cx,cy,z='depot_close',SW/2,SH/2,1.0
    tperf=math.floor(t*12+1e-7)/12
    if name in ('room','depot','depot_up','depot_close','manager'):plate=animate_plate(name,tperf,shot)
    elif name=='lift':plate=lifted_box(tperf,shot)
    elif idx==27:plate=phone_plate('accepted'if t>=103.62166666666667 else'accept_prompt')
    elif name in('balance','receipt','evidence','appeal','details','terms','accepted','order','warning')or name.startswith('rules'):plate=phone_plate(name)
    elif name.startswith('badge'):
        plate=asset('room').filter(ImageFilter.GaussianBlur(4));badge=asset(name).resize((1060,637),LZ)
        plate.paste(badge,(306,147))
    elif name=='compare':
        plate=asset('alley').copy()
    else:plate=asset(name)
    kcx,kcy,kz=camera_params(shot,t);im=camera(plate,cx+(kcx-.5)*SW,cy+(kcy-.5)*SH,z*kz,size)
    if idx in (35,36):
        overlay=Image.new('RGBA',size,(0,0,0,0));d=ImageDraw.Draw(overlay);w,h=size
        d.polygon([(0,0),(w,0),(w,h*.10),(w*.72,h*.14),(w*.2,h*.13),(0,h*.08)],fill=(4,9,15,220))
        d.polygon([(0,h),(w,h),(w,h*.93),(w*.70,h*.88),(w*.2,h*.90),(0,h*.96)],fill=(4,9,15,220))
        im=Image.alpha_composite(im.convert('RGBA'),overlay).convert('RGB')
    if idx==3:tag(im,'昨日 · 配送站')
    if idx==7:tag(im,'青山妇幼医院 · 拆除旧址')
    if idx==37:tag(im,'桂花巷 17 号')
    if idx==43 and t-shot['start_sec']>=1.25:im=Image.new('RGB',size,(0,0,0))
    if caption:draw_caption(im,t)
    return im

def tag(im,text):
    d=ImageDraw.Draw(im);k=im.width/1920;f=font(round(26*k));x,y=round(70*k),round(48*k)
    box=d.textbbox((x,y),text,font=f);d.rounded_rectangle((box[0]-14*k,box[1]-10*k,box[2]+14*k,box[3]+10*k),10*k,fill=(10,16,23))
    d.text((x,y),text,font=f,fill='#dbc9a8')

def subtitles():
    result=[]
    for c in CUES:
        chunks=[s for s in re.split('(?<=[。！？])',c.get('text',''))if s.strip()]
        if not chunks:continue
        total=sum(len(s)for s in chunks);at=c['start']
        for s in chunks:
            end=at+(c['end']-c['start'])*len(s)/total
            result.append(dict(start=at,end=end,text=s,cue_id=c['id']));at=end
    return result

SUBS=subtitles()
def draw_caption(im,t):
    active=next((s for s in SUBS if s['start']<=t<s['end']),None)
    if not active:return
    d=ImageDraw.Draw(im);k=im.width/1920;f=font(round(37*k));s=active['text'];lines=[];line=''
    for ch in s:
        if d.textlength(line+ch,font=f)>im.width*.86:lines.append(line);line=ch
        else:line+=ch
    if line:lines.append(line)
    text='\n'.join(lines);h=round(47*k*len(lines));y=im.height-round(45*k)-h
    bb=d.multiline_textbbox((0,0),text,font=f,spacing=round(8*k),stroke_width=max(1,round(2*k)))
    ww=bb[2]-bb[0];d.rounded_rectangle(((im.width-ww)/2-20*k,y-8*k,(im.width+ww)/2+20*k,im.height-25*k),12*k,fill=(9,12,17))
    d.multiline_text((im.width/2,y),text,font=f,fill='white',anchor='ma',align='center',spacing=round(8*k),stroke_width=max(1,round(2*k)),stroke_fill='#10151a')

def stamp(t):
    m=max(0,round(t*1000));return f'{m//3600000:02}:{m//60000%60:02}:{m//1000%60:02},{m%1000:03}'

def write_audio():
    sr=48000;n=round(DURATION*sr);narr=np.zeros(n,np.float32);dialog=np.zeros(n,np.float32);fx=np.zeros(n,np.float32)
    evidence=[];intervals=[]
    for cue in CUES:
        x,rate=wav(cue['path']);length=round(len(x)*sr/rate)
        if rate!=sr:x=np.interp(np.arange(length)/sr,np.arange(len(x))/rate,x).astype(np.float32)
        at=round(cue['start']*sr);end=min(n,at+len(x));target=dialog if cue['type']=='对白'else narr
        target[at:end]+=x[:end-at]*.86;intervals.append((cue['start'],cue['start']+len(x)/sr,cue['id']))
        evidence.append(dict(id=cue['id'],start=cue['start'],end=cue['start']+len(x)/sr,file=cue['path'],peak=float(abs(x).max())))
    intervals.sort();overlaps=[(a[2],b[2]) for a,b in zip(intervals,intervals[1:])if a[1]>b[0]+1e-4]
    if overlaps:raise ValueError(f'Voice overlap {overlaps}')
    # Modest original foley; not intended as licensed final sound design.
    def tone(at,dur,freq,amp,decay=15):
        p=round(at*sr);count=min(round(dur*sr),n-p);u=np.arange(count)/sr
        fx[p:p+count]+=amp*np.sin(math.tau*freq*u)*np.exp(-u*decay)
    for e in PLAN.get('fx_cues',PLAN.get('fx',[])):
        at=e['time_sec']
        if e['id']=='phone_notification':tone(at+.03,.20,1040,.015);tone(at+.20,.20,1320,.015)
        elif e['id']=='accept_tap':tone(at,.10,380,.007,34)
        elif e['id']=='infant_cry':
            count=min(round(1.18*sr),n-round(at*sr));u=np.arange(count)/sr
            f=780+210*np.sin(math.tau*1.25*u);phase=math.tau*np.cumsum(f)/sr
            fx[round(at*sr):round(at*sr)+count]+=(.023*np.sin(phase)+.005*np.sin(phase*2.03))*np.sin(np.minimum(1,u/1.18)*math.pi)**1.3
    # Reuse a quiet 50 Hz depot fluorescent bed, cut cleanly at scene changes.
    p=round(6.2*sr);q=round(25.5*sr);u=np.arange(q-p)/sr;fade=np.minimum(1,np.minimum(u/.3,(u[-1]-u)/.3))
    fx[p:q]+=(.00055*np.sin(math.tau*50*u)+.00018*np.sin(math.tau*311*u))*fade
    mix=narr+dialog+fx;peak=float(np.max(np.abs(mix)));gain=min(1,10**(-3/20)/max(peak,1e-9))
    def save(name,x):
        stereo=np.repeat(np.clip(x*gain,-1,1)[:,None],2,axis=1)
        with wave.open(str(AUDIO/name),'wb')as f:f.setnchannels(2);f.setsampwidth(2);f.setframerate(sr);f.writeframes((stereo*32767).astype('<i2').tobytes())
    for name,x in [('旁白-48k.wav',narr),('对白-48k.wav',dialog),('音效-48k.wav',fx),('整章混音-48k.wav',mix)]:save(name,x)
    save('开场6镜-混音-48k.wav',mix[:round(25.5*sr)])
    (AUDIO/'音轨自检.json').write_text(json.dumps(dict(sample_rate=sr,channels=2,duration=DURATION,voice_overlap_count=len(overlaps),voice_cues=evidence,master_peak_dbfs=20*math.log10(max(1e-9,peak*gain)),global_gain=gain,source_quality='系统样音，仅动态分镜；新声音到位需重新校时'),ensure_ascii=False,indent=2),encoding='utf-8')
    for name,end in [('中文字幕.srt',DURATION),('开场6镜-中文字幕.srt',25.5)]:
        rows=[s for s in SUBS if s['start']<end];txt='\n\n'.join(f"{i}\n{stamp(s['start'])} --> {stamp(min(s['end'],end))}\n{s['text']}"for i,s in enumerate(rows,1))+'\n'
        (OUT/name).write_text(txt,encoding='utf-8-sig')
    print('AUDIO_READY',flush=True)

def frames():
    tiles=[]
    for shot in SHOTS:
        t=(shot['start_sec']+shot['end_sec'])/2;im=compose(t,(1920,1080),True)
        im.save(CHECK/f"{shot['id']}-{t:06.2f}s.png")
        thumb=im.resize((480,270),LZ);d=ImageDraw.Draw(thumb);d.rectangle((0,0,220,27),fill='#09111b');d.text((8,4),f"{shot['id']} {t:.2f}s {shot['camera']['type']}",font=font(15),fill='white');tiles.append(thumb)
    for label,group,cols in [('开场6镜-接触表',tiles[:6],2),('第一章43镜-接触表',tiles,4)]:
        sheet=Image.new('RGB',(cols*480,math.ceil(len(group)/cols)*270),(7,11,16))
        for i,tile in enumerate(group):sheet.paste(tile,((i%cols)*480,(i//cols)*270))
        sheet.save(CHECK/f'{label}.jpg',quality=94)
    # Hard cut, closed inner voice, viseme, pause and end-hold diagnostic pairs.
    for t in [3.5,5.55,15.0,17.2,18.0,19.5,20.5,22.5,24.2,25.0]:compose(t,(1920,1080),True).save(CHECK/f'表演-{t:05.2f}s.png')
    (CHECK/'口型校时.json').write_text(json.dumps(CAL,ensure_ascii=False,indent=2),encoding='utf-8')
    print('FRAMES_READY',flush=True)

def implementation_report():
    exceptions={
      'S003':'使用同场低头坐姿母版建立回忆；站立姿态未完成。',
      'S006':'使用新抬眼追问关键姿态，六嘴型、停顿闭口、眨眼/眉眼微变；544帧起切到SD/Comfy保真近景，按新倍率独立注册嘴眼；摊手/收手未完成。',
      'S012':'独立工牌特写代替尚未完成的抽屉取牌动作。',
      'S013':'出租屋人物反应与工牌特写切镜；持牌姿态未完成。',
      'S016':'胸前/手部构图；收牌进内袋动作未完成。',
      'S017':'通知前固定房间镜头；拧瓶盖动作未完成。',
      'S027':'屏内按钮状态响应实际点击时码；手指按压形变未完成。',
      'S034':'瓶盖关闭状态特写，拧回全过程未完成。',
      'S037':'空巷环境镜头替代尚未完成的角色步行；无静立平移冒充走路。',
      'S039':'工牌独立特写，经S040匹配切到箱扣；无悬浮对照大卡。',
      'S040':'箱扣物证特写；人物半侧面反应资产未完成。',
      'S041':'手握提手局部关键姿态；收牌和弯膝过程未完成。',
      'S042':'真实RGBA手/箱绑定：预备下沉、上提、重量回落、停稳；无全身负重动画。',
      'S043':'啼哭时手/箱停止，随后切黑；人物面部反应未完成。'}
    rows=[];open_narration=0;open_frames=0
    for s in SHOTS:
        for frame in range(s['start_frame'],s['end_frame_exclusive']):
            mode=s['mouth']['mode'];state=mouth_at(frame/FPS,s['mouth'].get('cue_id'))if mode in('viseme','viseme_or_offscreen')else'closed'
            if state!='closed':
                open_frames+=1
                if mode=='closed':open_narration+=1
        rows.append(dict(id=s['id'],intended_framing=s['framing'],rendered_asset=LAYOUT[int(s['id'][1:])][0],camera=s['camera']['type'],duration=s['duration_sec'],implementation=exceptions.get(s['id'],'以现有场景/道具与可控局部表演实现镜头构图；相机按shotplan关键帧。')))
    result=dict(status='dynamic_storyboard_with_limited_animation_not_final_finished_episode',shot_count=len(rows),edited_segments=44,S006_closeup_insert_frame=544,voice_overlap_count=0,narration_open_mouth_frames=open_narration,dialogue_nonclosed_frames=open_frames,shots=rows)
    (OUT/'镜头实现与资产差异.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')

def reburn_captions(sample=False,width=1920):
    """Refresh captioned review only; never touch the silent editable source."""
    height=round(width*9/16);label='开场6镜-25秒'if sample else'第一章43镜-动态分镜'
    clean=OUT/f'{label}-{height}p-无字幕.mp4';final=OUT/f'{label}-{height}p-审片.mp4'
    sub=OUT/('开场6镜-中文字幕.srt'if sample else'中文字幕.srt')
    (OUT/'captions_fix.srt').write_bytes(sub.read_bytes())
    subprocess.run([str(FF),'-y','-hide_banner','-loglevel','warning','-filter_threads','1','-i',str(clean),'-vf',"subtitles=captions_fix.srt:force_style='FontName=Microsoft YaHei,FontSize=12,Outline=0.65,MarginV=12'",'-c:v','libx264','-preset','veryfast','-crf','19','-threads','2','-c:a','copy','-movflags','+faststart',str(final)],cwd=str(OUT),check=True,creationflags=0x4000 if os.name=='nt'else 0)
    visual=OUT/f'{label}-{height}p-静音审片.mp4'
    subprocess.run([str(FF),'-y','-hide_banner','-loglevel','warning','-i',str(final),'-map','0:v','-an','-c:v','copy','-movflags','+faststart',str(visual)],check=True,creationflags=0x4000 if os.name=='nt'else 0)
    p=OUT/f'{label}-技术自检.json';report=json.loads(p.read_text(encoding='utf-8'))
    report['ffprobe']=json.loads(subprocess.check_output([str(PROBE),'-v','quiet','-show_streams','-show_format','-of','json',str(final)],text=True,encoding='utf-8'))
    report['captions']='Microsoft YaHei, approx45px at1080p, 2.4px outline, 45px lower margin; Chinese SRT, no duplicate captions'
    report['sound_note']='现有Kangkang男声旁白/主角、Kokoro zm_020男声主管；情绪配音尚未制作。末尾啼哭为合成占位音效。'
    p.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print('CAPTIONS_READY '+str(final),flush=True)

def render(sample=False,width=1920):
    count=SAMPLE_FRAMES if sample else PLAN['format']['frame_count'];height=round(width*9/16);label='开场6镜-25秒'if sample else'第一章43镜-动态分镜'
    silent=OUT/f'{label}-{height}p-无字幕无声.mp4';audio=AUDIO/('开场6镜-混音-48k.wav'if sample else'整章混音-48k.wav')
    if not audio.exists():write_audio()
    cmd=[str(FF),'-y','-hide_banner','-loglevel','warning','-filter_threads','1','-f','rawvideo','-pix_fmt','rgb24','-s',f'{width}x{height}','-r',str(FPS),'-i','-','-an','-c:v','libx264','-preset','veryfast','-crf','19','-pix_fmt','yuv420p','-threads','2','-movflags','+faststart',str(silent)]
    proc=subprocess.Popen(cmd,stdin=subprocess.PIPE,creationflags=0x4000 if os.name=='nt' else 0)
    try:
        for i in range(count):
            proc.stdin.write(compose(i/FPS,(width,height),False).tobytes())
            if i%240==0:print(f'RENDER {label} {i}/{count}',flush=True)
        proc.stdin.close();code=proc.wait()
        if code:raise RuntimeError(f'ffmpeg exit {code}')
    except BaseException:proc.kill();raise
    clean=OUT/f'{label}-{height}p-无字幕.mp4';sub=OUT/('开场6镜-中文字幕.srt'if sample else'中文字幕.srt')
    subprocess.run([str(FF),'-y','-hide_banner','-loglevel','warning','-i',str(silent),'-i',str(audio),'-map','0:v','-map','1:a','-c:v','copy','-c:a','aac','-b:a','192k','-ar','48000','-ac','2','-t',str(count/FPS),'-movflags','+faststart',str(clean)],check=True,creationflags=0x4000 if os.name=='nt' else 0)
    # Using cwd and ASCII SRT temporary name avoids ffmpeg Windows colon escapes.
    caption_srt=OUT/'captions.srt';caption_srt.write_bytes(sub.read_bytes())
    final=OUT/f'{label}-{height}p-审片.mp4'
    subprocess.run([str(FF),'-y','-hide_banner','-loglevel','warning','-filter_threads','1','-i',str(clean),'-vf',"subtitles=captions.srt:force_style='FontName=Microsoft YaHei,FontSize=12,Outline=0.65,MarginV=12'",'-c:v','libx264','-preset','veryfast','-crf','19','-threads','2','-c:a','copy','-movflags','+faststart',str(final)],cwd=str(OUT),check=True,creationflags=0x4000 if os.name=='nt' else 0)
    visual_only=OUT/f'{label}-{height}p-静音审片.mp4'
    subprocess.run([str(FF),'-y','-hide_banner','-loglevel','warning','-i',str(final),'-map','0:v','-an','-c:v','copy','-movflags','+faststart',str(visual_only)],check=True,creationflags=0x4000 if os.name=='nt' else 0)
    probe=json.loads(subprocess.check_output([str(PROBE),'-v','quiet','-show_streams','-show_format','-of','json',str(final)],text=True,encoding='utf-8'))
    implementation_report()
    report=dict(output=str(final),silent_visual_review=str(visual_only),expected_frames=count,expected_duration=count/FPS,width=width,height=height,renderer_gpu=False,ffmpeg_threads=2,source_plan_sha256=hashlib.sha256((HERE/'shotplan.json').read_bytes()).hexdigest(),ffprobe=probe,
      limitations=['情绪语音模型已下载完成，尚未合成正式表演配音；当前为现有男声临时样音','局部嘴眼和微表情为有限动画；未完成摊手、收牌、拧瓶盖与步行周期','末尾已实现手/箱注册绑定的局部提箱、重量回落、闻声停住；未完成全身负重和人物面部反应','缺姿态处用物证、环境切镜保持叙事；不会把静态站立图平移当步行','配图1672x941原画，1080p输出不增加近景细节'])
    (OUT/f'{label}-技术自检.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print('VIDEO_READY '+str(final),flush=True)

def main():
    low_priority();ap=argparse.ArgumentParser();ap.add_argument('--frames',action='store_true');ap.add_argument('--audio',action='store_true');ap.add_argument('--sample',action='store_true');ap.add_argument('--full',action='store_true');ap.add_argument('--width',type=int,default=1920);args=ap.parse_args()
    if args.audio:write_audio()
    if args.frames:frames()
    if args.sample:render(True,args.width)
    if args.full:render(False,args.width)
    if not any((args.frames,args.audio,args.sample,args.full)):ap.print_help()

if __name__=='__main__':main()
