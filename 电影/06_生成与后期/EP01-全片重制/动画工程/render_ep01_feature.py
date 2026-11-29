"""Render a 2D cutout-animation review cut of episode 1, chapter 1."""
from pathlib import Path
import csv, json, math, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
AS = ROOT / '素材'
VO = ROOT / '配音'
OUT = ROOT
FPS = 24
W, H = 1672, 941
RESAMPLE = Image.Resampling.BICUBIC
FF = Path(r'C:\Users\29207\AppData\Local\CodexTools\capcut-mcp-1.0.0\node_modules\@ffmpeg-installer\win32-x64\ffmpeg.exe')
TIMELINE_SOURCE = ROOT / '动画工程' / '源时间线.json'
STORY_SOURCE = ROOT / '动画工程' / '源剧本数据.json'
SRT_SOURCE = ROOT / '动画工程' / '源中文字幕.srt'

FONT_FILE = r'C:\Windows\Fonts\msyh.ttc'
def font(n): return ImageFont.truetype(FONT_FILE, n)

old = json.loads(TIMELINE_SOURCE.read_text(encoding='utf-8'))
story = json.loads(STORY_SOURCE.read_text(encoding='utf-8'))
shots = old['shots']

def wav_duration(path):
    with wave.open(str(path), 'rb') as f: return f.getnframes() / f.getframerate()

supervisor_duration = wav_duration(VO / '对白-主管.wav')
zhou_duration = wav_duration(VO / '对白-周砚.wav')
driver_duration = wav_duration(VO / '对白-司机.wav')
dialogue_gap = .42 + supervisor_duration + .38 + zhou_duration + .42
driver_gap = .45 + driver_duration + .42
total = old['duration'] + dialogue_gap + driver_gap

def offset_for(old_t):
    return (dialogue_gap if old_t >= 14.24 else 0) + (driver_gap if old_t >= 128.4 else 0)

def mapped(t): return t + offset_for(t)

def image(name):
    im = Image.open(AS / name).convert('RGBA')
    return im.resize((W,H), RESAMPLE)

room = image('出租屋-背景.png')
depot = image('配送站-退单回忆.png')
hospital = image('青山妇幼-拆除旧址.png')
alley = image('桂花巷17号-保温箱.png')
bank = image('手机-余额.png')
order = image('手机-订单.png')
box_foreground = Image.open(AS / '桂花巷17号-保温箱.png').convert('RGBA')

# This dedicated transparent walking pose carries the approved v3 face and slim casual outfit.
standing=Image.open(AS/'周砚-巷口行走.png').convert('RGBA')
alpha=standing.getchannel('A').point(lambda v:0 if v<18 else min(255,round((v-18)*255/222)))
standing.putalpha(alpha)
sb = standing.getchannel('A').getbbox()
if sb: standing = standing.crop(sb)
standing.save(AS / '周砚-站立透明.png')

# Exact, legible badge text is composited in the artwork pass rather than delegated to image generation.
def make_badge(back=False):
    bw,bh=760,460
    y,x=np.mgrid[0:bh,0:bw]
    grain=np.random.default_rng(12 if back else 9).normal(0,2.2,(bh,bw))
    base=np.zeros((bh,bw,3),dtype=np.uint8)
    for c,(a,b) in enumerate(zip((130,136,138),(57,61,63))):
        base[:,:,c]=np.clip(a-(a-b)*(y/bh)+grain,0,255).astype(np.uint8)
    im=Image.fromarray(base,'RGB').convert('RGBA')
    d=ImageDraw.Draw(im)
    d.rounded_rectangle((9,9,bw-10,bh-10),radius=28,outline=(194,166,112,255),width=5)
    d.rounded_rectangle((23,23,bw-24,bh-24),radius=21,outline=(70,73,71,255),width=2)
    for cx in (62,bw-62):
        d.ellipse((cx-13,43,cx+13,69),fill=(42,44,44,255),outline=(176,150,104,255),width=3)
    if not back:
        d.text((bw/2,125),'夜班配送组',font=font(38),anchor='mm',fill=(218,202,166,255))
        d.line((120,177,bw-120,177),fill=(177,156,117,220),width=2)
        d.text((bw/2,246),'周远山',font=font(88),anchor='mm',fill=(232,224,199,255),stroke_width=1,stroke_fill=(35,37,36,255))
        d.text((bw/2,322),'夜班配送组',font=font(37),anchor='mm',fill=(205,197,174,255))
        d.text((bw/2,389),'旧  工  牌',font=font(25),anchor='mm',fill=(159,150,129,255))
    else:
        d.text((bw/2,139),'有些单，',font=font(53),anchor='mm',fill=(219,211,188,255))
        d.text((bw/2,226),'送到就回不来了。',font=font(53),anchor='mm',fill=(219,211,188,255))
        d.line((150,293,bw-150,293),fill=(177,156,117,220),width=2)
        d.text((bw/2,356),'周远山',font=font(33),anchor='mm',fill=(168,160,140,255))
    # Scuffs and small hairline scratches keep the surface aged without obscuring lettering.
    rng=np.random.default_rng(51 if back else 44)
    for _ in range(24):
        x0=int(rng.integers(35,bw-35));y0=int(rng.integers(75,bh-35))
        d.line((x0,y0,x0+int(rng.integers(8,45)),y0+int(rng.integers(-2,3))),fill=(221,208,175,35),width=1)
    im.save(AS / ('父亲工牌-背面.png' if back else '父亲工牌-正面.png'))
    return im

badge_front=make_badge(False); badge_back=make_badge(True)

# Reusable face/mouth textures from the approved character atlas.
LAY=OUT/'动画工程'/'角色图层'
atlas=Image.open(AS/'周砚-蒙皮.png').convert('RGBA').resize((W,H),RESAMPLE)
head=Image.open(LAY/'head_neutral.png').convert('RGBA')
head_blink=Image.open(LAY/'head_blink.png').convert('RGBA').resize(head.size,RESAMPLE)
expr_thought=Image.open(LAY/'head_thinking.png').convert('RGBA').resize(head.size,RESAMPLE)
expr_wary=Image.open(LAY/'head_wary.png').convert('RGBA').resize(head.size,RESAMPLE)
mouths=[Image.open(LAY/f'mouth_{i}.png').convert('RGBA') for i in range(6)]

def T(x,y): return np.array([[1,0,x],[0,1,y],[0,0,1]],float)
def S(s): return np.array([[s,0,0],[0,s,0],[0,0,1]],float)
def R(deg):
    a=math.radians(deg);return np.array([[math.cos(a),-math.sin(a),0],[math.sin(a),math.cos(a),0],[0,0,1]],float)
def blit(canvas,src,m):
    corners=np.array([[0,src.width,src.width,0],[0,0,src.height,src.height],[1,1,1,1]])
    q=m@corners
    x0,y0=math.floor(q[0].min()),math.floor(q[1].min());x1,y1=math.ceil(q[0].max()),math.ceil(q[1].max())
    if x1<=x0 or y1<=y0:return
    inv=np.linalg.inv(m)@T(x0,y0)
    tile=src.transform((x1-x0,y1-y0),Image.Transform.AFFINE,tuple(inv[:2].ravel()),RESAMPLE)
    canvas.alpha_composite(tile,(x0,y0))

def smooth(t,a,b):
    x=min(1,max(0,(t-a)/(b-a)));return x*x*(3-2*x)
def point(m,p):
    v=m@np.array([p[0],p[1],1]);return float(v[0]),float(v[1])
def ease_curve(t,keys):
    for (a,va),(b,vb) in zip(keys,keys[1:]):
        if a<=t<b:return va+(vb-va)*smooth(t,a,b)
    return keys[0][1] if t<keys[0][0] else keys[-1][1]

# Rig registration carried forward from the 30-second face/mesh sample.
src_landmarks=np.array([[109,259,1],[207,245,1],[177,341,1]],float)
dst_landmarks=np.array([[763,345],[873,327],[845,442]],float)
face_m=np.eye(3);face_m[:2,:]=np.linalg.solve(src_landmarks,dst_landmarks).T
control_path=Path(__file__).resolve().parents[1]/'EP01-重制开头'/'动画工程'/'动画控制.json'
if control_path.exists():
    face_m=np.array(json.loads(control_path.read_text(encoding='utf-8')).get('faceRegistration',face_m.tolist()),float)
CHAR_M=T(230,12)@S(.90)
MESH_X,MESH_Y=24,16
xs=np.linspace(0,W,MESH_X+1);ys=np.linspace(0,H,MESH_Y+1)
gx,gy=np.meshgrid(xs,ys);dest_grid=np.stack([gx,gy],axis=-1)
head_landmark=(950,554)
mouth_map={0:0,1:1,2:1,3:3,4:2,5:3,6:2,7:4,8:3,9:1,10:3,11:1,12:1,13:3,14:2,15:2,16:2,17:2,18:2,19:2,20:1,21:5}

def speech_events(path, start):
    rows=[]
    p=Path(path)
    if not p.exists(): return rows
    for row in csv.reader(p.read_text(encoding='utf-8-sig').splitlines()):
        if len(row)==3:
            try:
                a,d,v=float(row[0]),float(row[1]),int(row[2])
                rows.append((start+a,start+a+max(d,1/FPS),mouth_map.get(v,1)))
            except ValueError: pass
    return rows

manager_start=14.24+.16
zhou_start=manager_start+supervisor_duration+.38
driver_start=128.4+dialogue_gap+.18
zhou_events=speech_events(VO/'对白-周砚.visemes.csv',zhou_start)
speech_windows=[(zhou_start,zhou_start+zhou_duration)]
blink_times=[2.5,7.8,12.7,19.3,25.7,31.1,37.0,44.3,51.9,57.2,63.7,70.4,76.7,82.5,89.4,94.7,101.1,108.0,116.4,123.8,130.0,138.2,145.0,152.4,157.0]

def active_mouth(t):
    for a,b,v in zhou_events:
        if a<=t<b:return v
    return 0

def facial_texture(t, mood):
    tex=atlas.copy()
    target=expr_thought if mood in ('sad','thinking') else expr_wary if mood in ('alarm','fear') else None
    if target is not None:
        mask=Image.new('L',head.size,0);md=ImageDraw.Draw(mask)
        md.polygon([(68,238),(90,227),(132,238),(145,251),(142,278),(108,286),(77,273)],fill=255)
        md.polygon([(150,229),(180,209),(234,199),(250,215),(242,252),(221,269),(177,270),(151,254)],fill=255)
        mask=mask.filter(ImageFilter.GaussianBlur(4))
        patch=target.copy();patch.putalpha(ImageChops.multiply(patch.getchannel('A'),mask))
        blit(tex,patch,face_m)
    if any(0<=t-at<.14 for at in blink_times):
        mask=Image.new('L',head.size,0);md=ImageDraw.Draw(mask)
        md.polygon([(68,238),(90,227),(132,238),(145,251),(142,278),(108,286),(77,273)],fill=255)
        md.polygon([(150,229),(180,209),(234,199),(250,215),(242,252),(221,269),(177,270),(151,254)],fill=255)
        mask=mask.filter(ImageFilter.GaussianBlur(4))
        patch=head_blink.copy();patch.putalpha(ImageChops.multiply(patch.getchannel('A'),mask))
        blit(tex,patch,face_m)
    if any(a<=t<b for a,b in speech_windows):
        m=mouths[active_mouth(t)].resize((84,60),RESAMPLE)
        blit(tex,m,face_m@T(177-42,341-30))
    return tex

def deformation_field(points,t):
    x,y=points[...,0],points[...,1]
    headweight=(1-np.clip((y-475)/130,0,1)) * np.clip((x-460)/160,0,1) * (1-np.clip((x-1070)/120,0,1))
    handweight=np.clip((x-385)/120,0,1)*(1-np.clip((x-925)/420,0,1))*np.clip((y-585)/75,0,1)*(1-np.clip((y-914)/27,0,1))
    chest=(1-np.clip((y-750)/220,0,1))*np.clip((x-350)/250,0,1)*(1-np.clip((x-1200)/300,0,1))
    breath=1.25*math.sin(math.tau*t/4.8)
    deg=1.2*math.sin(math.tau*t/7.8)+ (1.8 if any(a<=t<b for a,b in speech_windows) else 0)
    theta=math.radians(deg);dx,dy=x-950,y-554
    rx=math.cos(theta)*dx-math.sin(theta)*dy-dx
    ry=math.sin(theta)*dx+math.cos(theta)*dy-dy
    lift=0.0
    # Phone pickup, surprised hold, and the small tap to accept are staged actions.
    late=t-54.64-offset_for(54.64)
    lift += -7*smooth(late,0,.28)+38*smooth(late,.28,.78)-10*smooth(late,.78,1.10)
    accept=t-mapped(92.0)
    tap=6*smooth(accept,0,.08)-6*smooth(accept,.08,.19)
    outx=x+headweight*rx+handweight*(lift*.13)
    outy=y+headweight*ry-handweight*(lift+tap)-breath*chest
    if any(a<=t<b for a,b in speech_windows):
        outy -= np.exp(-((x-851)/110)**2-((y-474)/45)**2)*np.clip((y-424)/29,0,1)*1.6
    return np.stack([outx,outy],axis=-1)

def skinned(tex,t):
    src=dest_grid.copy()
    for _ in range(5): src += dest_grid-deformation_field(src,t)
    mesh=[]
    for row in range(MESH_Y):
        for col in range(MESH_X):
            bbox=(round(xs[col]),round(ys[row]),round(xs[col+1]),round(ys[row+1]))
            quad=tuple(src[[row,row+1,row+1,row],[col,col,col+1,col+1]].ravel())
            mesh.append((bbox,quad))
    return tex.transform((W,H),Image.Transform.MESH,mesh,RESAMPLE)

_PUPPET_CACHE_KEY=None
_PUPPET_CACHE_FRAME=None
def puppet(bg,t,mood,foreground=True):
    global _PUPPET_CACHE_KEY,_PUPPET_CACHE_FRAME
    # Character acting is exposed on twos (12 drawings per second); camera and titles remain at 24 fps.
    body_t=round(t*12)/12
    key=(id(bg),round(body_t*12),mood,foreground)
    if key==_PUPPET_CACHE_KEY and _PUPPET_CACHE_FRAME is not None:
        return _PUPPET_CACHE_FRAME.copy()
    frame=bg.copy()
    deform=skinned(facial_texture(body_t,mood),body_t)
    blit(frame,deform,CHAR_M)
    if foreground:
        table=bg.crop((0,858,W,H))
        frame.alpha_composite(table,(0,858))
    _PUPPET_CACHE_KEY=key
    _PUPPET_CACHE_FRAME=frame.copy()
    return frame

def camera(im,cx,cy,scale):
    cw=W/scale;ch=H/scale
    cx=min(W-cw/2,max(cw/2,cx));cy=min(H-ch/2,max(ch/2,cy))
    return im.transform((W,H),Image.Transform.AFFINE,(cw/W,0,cx-cw/2,0,ch/H,cy-ch/2),RESAMPLE)

def alpha_panel(im, rect, fill=(9,15,24,228), radius=26, outline=(206,169,96,170), width=2):
    panel=Image.new('RGBA',(W,H),(0,0,0,0));d=ImageDraw.Draw(panel)
    d.rounded_rectangle(rect,radius=radius,fill=fill,outline=outline,width=width)
    im.alpha_composite(panel)

def draw_top_tag(im, text, tint=(220,190,140,255)):
    d=ImageDraw.Draw(im);d.rounded_rectangle((72,50,420,113),radius=24,fill=(8,13,22,190),outline=(230,195,140,95),width=1)
    d.text((98,82),text,font=font(27),fill=tint,anchor='lm')

def draw_order_card(im, kind, phase):
    x0,y0,x1,y1=74,132,600,817
    alpha_panel(im,(x0,y0,x1,y1),(7,13,22,232),25,(224,184,113,170),2)
    d=ImageDraw.Draw(im)
    d.text((112,178),'夜行配送',font=font(39),fill=(233,202,145,255))
    d.text((112,225),'NY-2026-0001    灰单',font=font(22),fill=(171,183,194,255))
    d.line((110,255,557,255),fill=(207,173,113,110),width=2)
    if kind=='details':
        d.text((112,291),'高薪异常单',font=font(26),fill=(232,235,239,255))
        d.text((112,333),'预计报酬',font=font(21),fill=(166,181,194,255))
        d.text((112,381),'¥ 3,800',font=font(47),fill=(246,205,135,255))
        rows=[('取件','桂花巷 17 号'),('物品','旧式保温箱 ×1'),('送达','青山妇幼医院 · 四楼404'),('期限','凌晨 03:00 前')]
        yy=462
        for label,value in rows:
            d.text((112,yy),label,font=font(20),fill=(151,166,180,255))
            d.text((217,yy),value,font=font(21),fill=(229,233,237,255))
            yy+=58
    elif kind=='receipt':
        d.text((112,293),'接单后不可取消',font=font(29),fill=(240,231,216,255))
        d.rounded_rectangle((110,344,554,486),radius=18,fill=(48,30,32,205),outline=(158,76,69,160),width=2)
        d.text((142,382),'死亡回执 ×1',font=font(28),fill=(241,201,173,255))
        d.text((142,434),'来源：周远山',font=font(25),fill=(247,227,207,255))
        d.text((112,535),'收货人：',font=font(20),fill=(151,166,180,255))
        d.text((217,535),'（空白）',font=font(23),fill=(236,225,210,255))
        d.text((112,608),'人工客服',font=font(20),fill=(151,166,180,255))
        d.text((244,608),'无',font=font(23),fill=(236,225,210,255))
    elif kind=='accepted':
        d.text((112,325),'01:12',font=font(57),fill=(248,218,159,255))
        d.text((112,395),'订单已接受',font=font(30),fill=(239,239,230,255))
        d.rounded_rectangle((110,485,555,565),radius=22,fill=(99,64,34,220),outline=(233,197,125,200),width=2)
        d.text((332,525),'配送守则已下发',font=font(24),fill=(255,240,211,255),anchor='mm')
        d.text((112,633),'本订单期限：03:00',font=font(22),fill=(163,175,185,255))
    elif kind=='warning':
        d.text((112,311),'部分规则可能由异常编写',font=font(25),fill=(247,206,169,255))
        d.text((112,373),'配送员需自行判断真伪',font=font(22),fill=(230,232,232,255))
        d.line((112,425,553,425),fill=(176,77,68,170),width=2)
        d.text((112,479),'订单失败',font=font(21),fill=(185,170,160,255))
        d.text((112,529),'异常扩散至三个街区',font=font(25),fill=(238,162,145,255))
        d.text((112,630),'请谨慎确认',font=font(20),fill=(155,164,169,255))

def draw_rule_card(im,which,phase):
    alpha_panel(im,(490,116,1570,824),(5,10,17,229),30,(220,182,111,150),2)
    d=ImageDraw.Draw(im)
    d.text((552,162),'配送守则',font=font(37),fill=(239,205,150,255))
    d.text((1355,174),'NY-2026-0001',font=font(19),fill=(148,162,174,255),anchor='ra')
    rows=([
        '01  不要回应护士的询问',
        '02  保温箱全程不得打开',
        '03  电梯到四楼后立即左转',
        '04  404病房门为红色，敲门三次'
    ] if which==1 else [
        '05  签收人在箱上签字后方可离开',
        '06  遇穿红鞋的小女孩，立即闭眼',
        '07  凌晨04:00前必须离开建筑'
    ])
    step=min(len(rows),max(1,int(phase*len(rows)/5.7)+1))
    yy=260
    for i,row in enumerate(rows[:step]):
        color=(238,232,214,255) if i==0 or phase>i*1.2+.9 else (173,184,190,255)
        d.rounded_rectangle((544,yy-22,1512,yy+45),radius=12,fill=(30,38,45,190),outline=(200,172,121,75),width=1)
        d.text((578,yy+11),row,font=font(29),fill=color,anchor='lm')
        yy+=105
    d.text((552,767),'请保持保温箱关闭',font=font(18),fill=(149,162,169,255))

def draw_caption(im,t,subtitles):
    active=[s for s in subtitles if s['start']<=t<s['end']]
    if not active:return
    text=active[-1]['text']
    d=ImageDraw.Draw(im);f=font(31)
    maxw=W-180
    if d.textlength(text,font=f)>maxw:
        chars=[];line='';lines=[]
        for ch in text:
            if d.textlength(line+ch,font=f)>maxw:
                lines.append(line);line=ch
            else:line+=ch
        if line:lines.append(line)
        text='\n'.join(lines[:2])
    bb=d.multiline_textbbox((0,0),text,font=f,spacing=8,stroke_width=3)
    ww,hh=bb[2]-bb[0],bb[3]-bb[1]
    d.rounded_rectangle(((W-ww)/2-23,H-hh-53,(W+ww)/2+23,H-20),radius=13,fill=(5,7,12,155))
    d.multiline_text((W/2,H-38),text,font=f,fill=(255,255,255,255),anchor='ms',align='center',spacing=8,stroke_width=3,stroke_fill=(13,16,20,255))

def new_subtitles():
    # Preserve the timing and wording of the approved chapter voice stems, shifted only for added dialogue.
    raw=SRT_SOURCE.read_text(encoding='utf-8-sig')
    out=[]
    for block in raw.strip().split('\n\n'):
        rows=block.splitlines()
        if len(rows)<3:continue
        times=rows[1].split(' --> ')
        def sec(s):
            hh,mm,rest=s.split(':');ss,ms=rest.split(',');return int(hh)*3600+int(mm)*60+int(ss)+int(ms)/1000
        a,b=sec(times[0]),sec(times[1]);out.append({'start':mapped(a),'end':mapped(b),'text':'\n'.join(rows[2:])})
    out += [
        {'start':manager_start,'end':manager_start+supervisor_duration,'text':'主管：系统判定的。'},
        {'start':zhou_start,'end':zhou_start+zhou_duration,'text':'周砚：我打了六次电话，退件也交回去了。到底哪一步违规？'},
        {'start':driver_start,'end':driver_start+driver_duration,'text':'司机：前面到了。兄弟，那片巷子早没人住了。'}
    ]
    return sorted(out,key=lambda s:s['start'])

subtitles=new_subtitles()

def standing_overlay(t,phase):
    im=Image.new('RGBA',(W,H),(0,0,0,0))
    appear=smooth(phase,2.0,2.85)
    walk=min(1,max(0,(phase-2.0)/5.0))
    scale=.54+.07*smooth(phase,1.0,6.5)
    sw,sh=standing.size
    new=standing.resize((round(sw*scale),round(sh*scale)),RESAMPLE)
    x=round(-new.width+W*.45*walk)
    bob=round(round(3*math.sin((phase-2.0)*math.tau*1.8))*min(1,walk))
    y=H-new.height-4+bob
    if appear<1:
        alpha=new.getchannel('A').point(lambda v:round(v*appear));new.putalpha(alpha)
    im.alpha_composite(new,(x,y))
    return im

def grade(im,amount=1.0):
    if amount>=.999:return im
    rgb=im.convert('RGB')
    rgb=ImageEnhance.Brightness(rgb).enhance(amount)
    return rgb.convert('RGBA')

def room_foreground(frame,bg):
    # Keep the desk edge in front of the rig exactly as in the keyed room plate.
    frame.alpha_composite(bg.crop((0,858,W,H)),(0,858))

def frame_at(t,with_captions=False):
    # Recover the chapter's original time except during the two added live-dialogue inserts.
    if 14.24<=t<14.24+dialogue_gap:
        local=t-14.24
        action=puppet(depot,t,'alarm',False)
        im=camera(action,980,440,1.36+.04*smooth(local,0,dialogue_gap))
        draw_top_tag(im,'5月12日 · 配送站')
        if local>supervisor_duration+.52:
            d=ImageDraw.Draw(im)
            d.rounded_rectangle((62,160,574,310),radius=18,fill=(9,15,24,218),outline=(193,162,108,150),width=2)
            d.text((100,194),'退单申诉',font=font(25),fill=(212,201,180,255))
            d.text((100,248),'已提交 · 需3个工作日',font=font(26),fill=(244,223,184,255))
        if with_captions:draw_caption(im,t,subtitles)
        return im.convert('RGB')
    driver_begin=128.4+dialogue_gap
    if driver_begin<=t<driver_begin+driver_gap:
        local=t-driver_begin
        im=camera(alley,970+22*math.sin(local*1.2),474,1.18+.015*local)
        # A restrained windshield vignette gives the off-screen driver's line a clear point of view.
        overlay=Image.new('RGBA',(W,H),(0,0,0,0));d=ImageDraw.Draw(overlay)
        d.polygon([(0,0),(W,0),(W,105),(1220,163),(420,159),(0,92)],fill=(7,12,17,195))
        d.polygon([(0,H),(W,H),(W,890),(1200,848),(450,855),(0,902)],fill=(7,12,17,195))
        im.alpha_composite(overlay)
        draw_top_tag(im,'出租车 · 桂花巷')
        if with_captions:draw_caption(im,t,subtitles)
        return im.convert('RGB')
    # Map the edited runtime back onto the source shot list.
    source_t=t
    if t>=driver_begin+driver_gap: source_t-=dialogue_gap+driver_gap
    elif t>=14.24+dialogue_gap: source_t-=dialogue_gap
    shot=next((s for s in shots if s['start']<=source_t<s['start']+s['duration']),shots[-1])
    idx=shot['index'];phase=source_t-shot['start'];scene=shot['scene']
    mood='neutral'
    if idx in (2,4,9,10,12,14,17):mood='thinking'
    if idx in (5,6,7,11,13):mood='sad' if idx in (5,6,7) else 'alarm'
    if idx in (20,21):mood='fear'
    if scene=='phone':
        if idx==1:
            im=camera(bank,990-36*phase,H*.51,1.02+.07*phase/max(phase+.6,1))
        elif idx==9:
            im=camera(order,970+5*math.sin(phase*2),470,1.03+.025*phase)
            draw_order_card(im,'details',phase)
        elif idx==10:
            im=camera(order,970,470,1.07+.02*phase);draw_order_card(im,'details',phase)
        elif idx==12:
            im=camera(order,970,470,1.06+.025*phase);draw_order_card(im,'receipt',phase)
        elif idx==14:
            im=camera(order,970,470,1.05+.02*phase);draw_order_card(im,'accepted',phase)
        elif idx==17:
            im=camera(order,970,470,1.08+.025*phase);draw_order_card(im,'warning',phase)
        else:im=camera(order,970,470,1.04)
    elif scene=='room':
        scene_bg=depot if idx==2 else room
        action=puppet(scene_bg,t,mood,idx!=2)
        if idx in (5,6):
            action.alpha_composite(badge_front.resize((300,181),RESAMPLE),(183,659))
            action=grade(action,.90+.06*math.sin(phase*.8))
        elif idx==8:
            # Notification causes a short, damped camera tremor while the character holds the phone.
            shake=3.2*math.sin(phase*70)*max(0,1-phase/.6) if phase>4.65 else 0
            action=action.transform((W,H),Image.Transform.AFFINE,(1,0,shake,0,1,0),RESAMPLE)
        if idx==13:
            im=camera(action,965,400,1.38+.025*phase)
            draw_order_card(im,'receipt',phase)
        elif idx in (4,5,6,8,11):
            im=camera(action,980,470,1.02+.035*phase)
        else:im=camera(action,920+14*math.sin(phase*.6),480,1.03+.025*phase)
        if idx==4:
            draw_top_tag(im,'申诉已提交 · 3个工作日')
        if idx in (5,6):
            draw_top_tag(im,'2026年5月13日 · 三十岁生日')
    elif scene=='badge':
        bg=room.copy();im=camera(bg,420,715,1.75+.08*phase)
        plate=badge_front if phase<3.05 else badge_back
        frame=Image.new('RGBA',(W,H),(0,0,0,0))
        card=plate.resize((740,447),RESAMPLE).rotate(-4,expand=True,resample=RESAMPLE)
        frame.alpha_composite(card,(W//2-card.width//2,H//2-card.height//2+15))
        im.alpha_composite(frame)
        draw_top_tag(im,'周远山 · 夜班配送组' if phase<3.05 else '工牌背面')
    elif scene=='rules':
        bg=room.copy();action=puppet(bg,t,'alarm',True)
        im=camera(action,790,465,1.02+.012*phase)
        draw_rule_card(im,1 if idx==15 else 2,phase)
    elif scene=='alley':
        drift=10*math.sin(phase*.3)
        im=camera(alley,865+drift,480,1.02+.035*phase)
        if idx==18:
            person=standing_overlay(t,phase)
            im.alpha_composite(person)
            draw_top_tag(im,'桂花巷17号')
    elif scene=='box':
        im=camera(alley,1320,685,1.50+.045*phase)
        if idx==20:
            # Compare the hardware visually; no serial number is invented on the carrier clasp.
            d=ImageDraw.Draw(im)
            d.rounded_rectangle((74,138,585,754),radius=24,fill=(7,12,20,218),outline=(200,169,115,150),width=2)
            d.text((112,177),'父亲的工牌',font=font(28),fill=(236,208,157,255))
            thumb=badge_front.resize((440,266),RESAMPLE)
            im.alpha_composite(thumb,(110,236))
            d=ImageDraw.Draw(im);d.text((112,543),'扣件相似',font=font(27),fill=(236,230,214,255))
            d.text((112,598),'但没有编号，尚不能确认',font=font(21),fill=(169,183,192,255))
        if idx==21 and phase>5.2:
            # Tiny handle vibration before the box remains shut; the baby is not revealed.
            shake=2.5*math.sin((phase-5.2)*32)*min(1,(phase-5.2)*2)
            im=im.transform((W,H),Image.Transform.AFFINE,(1,0,shake,0,1,0),RESAMPLE)
    else:
        im=room.copy()
    if scene=='hospital':pass
    if idx==3:
        im=camera(hospital,835+18*math.sin(phase*.4),492,1.02+.05*phase)
        draw_top_tag(im,'青山妇幼医院 · 旧址')
        # A restrained photo border recalls the evidence Zhou saved for his appeal.
        if phase>2.7:
            d=ImageDraw.Draw(im);d.rounded_rectangle((W-522,118,W-78,364),radius=12,fill=(238,232,215,235),outline=(36,40,44,200),width=3)
            d.rectangle((W-498,142,W-102,340),fill=(25,36,48,210))
            d.text((W-300,228),'照片证据 · 已保存',font=font(26),fill=(223,230,234,255),anchor='mm')
    if scene=='room' and idx==2:
        im=camera(puppet(depot,t,'thinking',False),920,465,1.02+.025*phase)
        draw_top_tag(im,'5月12日 · 配送站')
    if with_captions:draw_caption(im,t,subtitles)
    return im.convert('RGB')

def stamp(t):
    ms=max(0,round(t*1000));return f'{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}'

def write_srt():
    txt='\n\n'.join(f"{i}\n{stamp(s['start'])} --> {stamp(s['end'])}\n{s['text']}" for i,s in enumerate(subtitles,1))+'\n'
    (OUT/'中文字幕.srt').write_text(txt,encoding='utf-8')
    return txt

def synth_audio():
    sr=22050;n=int(math.ceil(total*sr));mix=np.zeros(n,dtype=np.float64)
    voice_rows=[]
    for shot in shots:
        start=mapped(shot['start']);p=VO/f"{shot['index']:02}.wav"
        with wave.open(str(p),'rb') as f:
            channels,rate,width=f.getnchannels(),f.getframerate(),f.getsampwidth()
            raw=f.readframes(f.getnframes())
        arr=np.frombuffer(raw,dtype='<i2').astype(float)
        if channels>1:arr=arr.reshape(-1,channels).mean(axis=1)
        if rate!=sr:
            oldx=np.arange(len(arr))/rate;newx=np.arange(round(len(arr)*sr/rate))/sr
            arr=np.interp(newx,oldx,arr)
        at=int(round(start*sr));mix[at:min(n,at+len(arr))]+=arr[:max(0,min(n,at+len(arr))-at)]*.88
        voice_rows.append({'start':start,'end':start+len(arr)/sr,'file':p.name,'type':'旁白/内心独白','text':shot['text']})
    extra=[(manager_start,'对白-主管.wav',.82,'对白'),(zhou_start,'对白-周砚.wav',.92,'对白'),(driver_start,'对白-司机.wav',.72,'对白')]
    for start,name,gain,kind in extra:
        p=VO/name
        with wave.open(str(p),'rb') as f:
            channels,rate=f.getnchannels(),f.getframerate();arr=np.frombuffer(f.readframes(f.getnframes()),dtype='<i2').astype(float)
        if channels>1:arr=arr.reshape(-1,channels).mean(axis=1)
        if rate!=sr:arr=np.interp(np.arange(round(len(arr)*sr/rate))/sr,np.arange(len(arr))/rate,arr)
        at=round(start*sr);end=min(n,at+len(arr));mix[at:end]+=arr[:end-at]*gain
        voice_rows.append({'start':start,'end':start+len(arr)/sr,'file':p.name,'type':kind})
    t=np.arange(n)/sr
    # Distinct, low-level environmental beds; dialog and narration stay in the foreground.
    room_bed=(24*np.sin(math.tau*58*t)+16*np.sin(math.tau*87*t))
    mix+=room_bed*(np.where(t<54.6+dialogue_gap,1.0,0.55))
    # Depot fluorescent hum and distant rain during the two return-order dialogue beats.
    for a,b in [(6.2,14.24+dialogue_gap)]:
        ix=(t>=a)&(t<b);mix[ix]+=25*np.sin(math.tau*50*t[ix])+9*np.sin(math.tau*311*t[ix])
    # Hospital wind swells softly under the demolition-site shot.
    hs=mapped(14.24);he=mapped(21.72)
    env=np.clip((t-hs)/1.4,0,1)*np.clip((he-t)/1.4,0,1)
    mix+=env*(19*np.sin(math.tau*43*t)+7*np.sin(math.tau*71*t))
    # Phone alert: two-note sine with a short, soft tail.
    alert=mapped(54.64)
    for k,freq in enumerate((1040,1320)):
        a=alert+.03+k*.17;dur=.19;ix=(t>=a)&(t<a+dur);u=t[ix]-a
        mix[ix]+=500*np.sin(math.tau*freq*u)*np.exp(-u*19)
    # Taps when accepting the order and soft shoe/metal clicks at the alley.
    for a0 in (mapped(92.0),mapped(92.18),mapped(136.7),mapped(137.2)):
        ix=(t>=a0)&(t<a0+.11);u=t[ix]-a0
        mix[ix]+=150*np.sin(math.tau*380*u)*np.exp(-u*34)
    # A restrained original synthesized infant-cry cue, timed at the final closed-box reveal.
    cry_at=total-1.62;dur=1.18;ix=(t>=cry_at)&(t<cry_at+dur);u=t[ix]-cry_at
    carrier=780+210*np.sin(math.tau*1.25*u)
    phase=math.tau*np.cumsum(carrier)/sr
    envelope=np.sin(np.minimum(1,u/dur)*math.pi)**1.3
    cry=760*np.sin(phase)+180*np.sin(phase*2.03)
    mix[ix]+=cry*envelope
    # Preserve headroom; final limiter is applied before PCM conversion.
    peak=max(1,float(np.max(np.abs(mix))))
    mix*=32768*10**(-4.0/20)/peak
    pcm=np.clip(mix,-30000,30000).astype('<i2')
    master=VO/'EP01-参考混音-22050.wav'
    with wave.open(str(master),'wb') as f:
        f.setnchannels(1);f.setsampwidth(2);f.setframerate(sr);f.writeframes(pcm.tobytes())
    (OUT/'动画工程'/'配音与时码.json').write_text(json.dumps({'duration':total,'sampleRate':sr,'dialogueGap':dialogue_gap,'driverGap':driver_gap,'cues':voice_rows,'fx':[{'type':'phone-notification','time':alert},{'type':'accept-tap','time':mapped(92.0)},{'type':'infant-cry','time':cry_at}]},ensure_ascii=False,indent=2),encoding='utf-8')
    return master

def save_story_frames():
    times=[3.5,8.5,16.0,21.0,30.0,44.0,49.0,62.0,73.0,82.0,92.0,100.0,106.0,114.0,122.0,129.0,136.0,141.0,148.0,154.0,total-1]
    tiles=[]
    for t in times:
        im=frame_at(t,True)
        p=OUT/'分镜'/f'审片帧-{t:06.2f}s.png';im.save(p)
        tile=im.resize((420,236),RESAMPLE)
        d=ImageDraw.Draw(tile);d.rectangle((0,0,150,29),fill=(4,8,13,200));d.text((9,5),f'{t:05.1f}s',font=font(18),fill='white')
        tiles.append(tile)
    cols=3;rows=math.ceil(len(tiles)/cols)
    sheet=Image.new('RGB',(cols*420,rows*236),(14,17,22))
    for i,tile in enumerate(tiles):sheet.paste(tile,((i%cols)*420,(i//cols)*236))
    sheet.save(OUT/'分镜'/'整集关键帧总览.jpg',quality=92)
    print('saved',len(times),'keyframes')

def render():
    if not FF.exists():raise FileNotFoundError(f'FFmpeg missing: {FF}')
    raw=OUT/'动画工程'/'画面中间件.mp4'
    cmd=[str(FF),'-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','pipe:0','-vf','scale=1920:1080','-c:v','libx264','-preset','ultrafast','-crf','20','-pix_fmt','yuv420p','-an',str(raw)]
    log=(OUT/'动画工程'/'ffmpeg-render.log').open('wb')
    proc=subprocess.Popen(cmd,stdin=subprocess.PIPE,stderr=log)
    total_frames=math.ceil(total*FPS)
    for i in range(total_frames):
        proc.stdin.write(frame_at(i/FPS,False).tobytes())
        if i%(FPS*10)==0:print(f'rendered {i/FPS:.0f}/{total:.1f}s',flush=True)
    proc.stdin.close();code=proc.wait();log.close()
    if code:raise RuntimeError(f'FFmpeg video pass failed: {code}')
    master=synth_audio()
    ffdir=OUT/'动画工程'
    # Always export a clean plate and a separate bilingual-free Chinese subtitle SRT.
    clean=OUT/'EP01-第一章动画-无字幕画面.mp4'
    subprocess.run([str(FF),'-hide_banner','-loglevel','error','-y','-i',str(raw),'-c','copy','-movflags','+faststart',str(clean)],check=True)
    audio48=VO/'EP01-参考混音-48k双声道.wav'
    subprocess.run([str(FF),'-hide_banner','-loglevel','error','-y','-i',str(master),'-ar','48000','-ac','2','-c:a','pcm_s16le',str(audio48)],check=True)
    caption=write_srt()
    sub=ffdir/'captions.srt';sub.write_text(caption,encoding='utf-8')
    final=OUT/'EP01-第一章动画预览-带字幕.mp4'
    vf="subtitles=captions.srt:force_style='FontName=Microsoft YaHei,FontSize=16,Outline=0.8,Shadow=0,MarginV=18'"
    subprocess.run([str(FF),'-hide_banner','-loglevel','error','-y','-i',str(raw),'-i',str(master),'-vf',vf,'-c:v','libx264','-preset','veryfast','-crf','19','-c:a','aac','-b:a','192k','-ar','48000','-ac','2','-t',f'{total:.3f}','-movflags','+faststart',str(final)],cwd=ffdir,check=True)
    meta={'resolution':'1920x1080','fps':FPS,'durationSeconds':total,'expectedFrames':total_frames,'video':'h264','audio':'aac 48kHz stereo','subtitleCount':len(subtitles),'addedDialogue':{'manager':manager_start,'zhouYan':zhou_start,'driver':driver_start},'music':'no copyrighted source music; original low-level ambience and generated foley','sourceNarration':'existing 21 chapter voice stems','visualReview':'keyframe overview generated; full playback review pending'}
    (ffdir/'导出检查.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2),encoding='utf-8')
    print('FINAL',final,flush=True)

if '--frames' in sys.argv:save_story_frames()
elif '--audio' in sys.argv:
    print('AUDIO',synth_audio())
else:render()
