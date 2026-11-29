"""Reusable 2D cutout rig renderer. AI draws assets; this animates joints and faces."""
from pathlib import Path
import math,json,wave,array,csv,subprocess,sys
import numpy as np
from PIL import Image,ImageDraw,ImageFilter,ImageChops,ImageFont
EP=Path(__file__).resolve().parent.parent
AS=EP/'素材';LAY=EP/'动画工程/角色图层';LAY.mkdir(exist_ok=True)
CONTROL_PATH=EP/'动画工程/动画控制.json'
control=json.loads(CONTROL_PATH.read_text(encoding='utf-8')) if CONTROL_PATH.exists() else {}
TMP=EP.parents[1]/'work/ep01-remake';TMP.mkdir(parents=True,exist_ok=True)
FF=Path(r'C:\Users\29207\AppData\Local\CodexTools\capcut-mcp-1.0.0\node_modules\@ffmpeg-installer\win32-x64\ffmpeg.exe')
W,H=1672,941;FPS=24;SECONDS=30
RESAMPLE=Image.Resampling.BICUBIC
boxes={}
def extract(im,name,rect):
 part=im.crop(rect)
 box=part.getchannel('A').point(lambda a:255 if a>180 else 0).getbbox()
 if box is None:raise ValueError(name)
 boxes[name]=[rect[0]+box[0],rect[1]+box[1],rect[0]+box[2],rect[1]+box[3]]
 part=part.crop(box);part.save(LAY/(name+'.png'));return part
atlas_path=AS/'周砚-分层图集-v2.png'
if not atlas_path.exists():atlas_path=AS/'周砚-分层图集.png'
atlas=Image.open(atlas_path).convert('RGBA')
head=extract(atlas,'head_neutral',(0,0,512,475))
head_open=extract(atlas,'head_speaking',(512,0,1024,475)).resize(head.size,RESAMPLE)
head_blink=extract(atlas,'head_blink',(1024,0,1536,475)).resize(head.size,RESAMPLE)
torso=extract(atlas,'torso',(0,475,577,1024))
phonearm=extract(atlas,'phone_arm',(577,475,1024,1024))
restarm=extract(atlas,'rest_arm',(1024,475,1536,1024)).transpose(Image.Transpose.FLIP_LEFT_RIGHT)
expression=Image.open(AS/'周砚-思考与警觉.png').convert('RGBA')
ew,eh=expression.size
worried=extract(expression,'head_thinking',(0,0,ew//2,eh)).resize(head.size,RESAMPLE)
wary=extract(expression,'head_wary',(ew//2,0,ew,eh)).resize(head.size,RESAMPLE)
def segment(src,name,poly):
 m=Image.new('L',src.size,0);ImageDraw.Draw(m).polygon(poly,fill=255)
 part=src.copy();part.putalpha(ImageChops.multiply(src.getchannel('A'),m));part.save(LAY/(name+'.png'));return part
pw,ph=phonearm.size;rw,rh=restarm.size
phone_upper=segment(phonearm,'phone_upper',[(pw*.60,0),(pw,0),(pw,ph*.82),(pw*.65,ph*.85),(pw*.57,ph*.60)])
phone_lower=segment(phonearm,'phone_forearm',[(0,ph*.35),(pw*.60,ph*.35),(pw*.60,ph*.60),(pw,ph*.62),(pw,ph),(0,ph)])
rest_upper=segment(restarm,'rest_upper',[(0,0),(rw*.40,0),(rw*.40,rh*.68),(rw*.33,rh*.84),(0,rh*.84)])
rest_lower=segment(restarm,'rest_forearm',[(0,rh*.60),(rw*.35,rh*.60),(rw*.43,rh*.46),(rw,rh*.46),(rw,rh),(0,rh)])
mouthsheet=Image.open(AS/'周砚-六嘴型图集.png').convert('RGBA')
centers=[(247,270),(773,280),(1282,273),(248,753),(771,750),(1288,742)]
mouths=[]
for i,(cx,cy) in enumerate(centers):
 patch=mouthsheet.crop((cx-140,cy-100,cx+140,cy+100))
 mask=Image.new('L',patch.size,0);ImageDraw.Draw(mask).ellipse((3,3,277,197),fill=255);mask=mask.filter(ImageFilter.GaussianBlur(12))
 patch.putalpha(ImageChops.multiply(patch.getchannel('A'),mask));patch.save(LAY/f'mouth_{i}.png');mouths.append(patch)
def T(x,y):return np.array([[1,0,x],[0,1,y],[0,0,1]],float)
def S(s):return np.array([[s,0,0],[0,s,0],[0,0,1]],float)
def R(deg):
 a=math.radians(deg);return np.array([[math.cos(a),-math.sin(a),0],[math.sin(a),math.cos(a),0],[0,0,1]],float)
def point(m,p):
 q=m@np.array([p[0],p[1],1]);return (float(q[0]),float(q[1]))
def blit(canvas,src,m):
 corners=np.array([[0,src.width,src.width,0],[0,0,src.height,src.height],[1,1,1,1]])
 q=m@corners
 x0,y0=math.floor(q[0].min()),math.floor(q[1].min());x1,y1=math.ceil(q[0].max()),math.ceil(q[1].max())
 inv=np.linalg.inv(m)@T(x0,y0)
 tile=src.transform((x1-x0,y1-y0),Image.Transform.AFFINE,tuple(inv[:2].ravel()),RESAMPLE)
 canvas.alpha_composite(tile,(x0,y0))
def ease(t,a,b):
 x=min(1,max(0,(t-a)/(b-a)));return x*x*(3-2*x)
events=[]
voice_cues=[(3.15,'01-内心',False,'两百八十七块三。'),(6.0,'02-低声',True,'房租等不了三个工作日。'),(20.1,'03-疑问',True,'我没下载过这个软件。'),(26.15,'04-内心',False,'三千八，够交房租了。')]
durations={}
for start,name,speaks,line in voice_cues:
 with wave.open(str(EP/'配音'/f'{name}.wav'),'rb') as w:durations[name]=w.getnframes()/w.getframerate()
 if not speaks:continue
 rows=list(csv.reader((EP/'配音'/f'{name}.visemes.csv').read_text(encoding='utf-8-sig').splitlines()))
 for row in rows:
  if len(row)!=3:continue
  off,dur,vis=float(row[0]),float(row[1]),int(row[2]);events.append(dict(start=start+off,end=start+off+max(dur,1/FPS),viseme=vis))
events.sort(key=lambda e:e['start'])
mapping={0:0,1:1,2:1,3:3,4:2,5:3,6:2,7:4,8:3,9:1,10:3,11:1,12:1,13:3,14:2,15:2,16:2,17:2,18:2,19:2,20:1,21:5}
def mouth_at(t):
 active=[e for e in events if e['start']<=t<e['end']]
 return mapping[active[-1]['viseme']] if active else 0
blink_times=control.get('blinkTimes',[4.65,10.3,11.95,17.1,22.9,27.0])
bg=Image.open(AS/'出租屋-复用背景.png').convert('RGBA').resize((W,H),RESAMPLE)
bank=Image.open(AS/'手机-余额特写.png').convert('RGBA').resize((W,H),RESAMPLE)
order=Image.open(AS/'手机-订单特写.png').convert('RGBA').resize((W,H),RESAMPLE)
foreground=bg.crop((0,858,W,H))
# Source atlas has an adult-sized torso. Joints are registered in sprite pixels.
tw,th=torso.size;hw,hh=head.size
neck=(tw*.45,th*.195);left_shoulder=(tw*.04,th*.18);right_shoulder=(tw*.95,th*.18)
head_pivot=(hw*.78,hh*.965)
phone_shoulder=(pw*.87,ph*.065);phone_elbow=(pw*.85,ph*.74)
rest_shoulder=(rw*.11,rh*.06);rest_elbow=(rw*.20,rh*.74)
rig={'canvas':[1920,1080],'fps':FPS,'duration':SECONDS,'sourceBoxes':boxes,'joints':{'neck':neck,'leftShoulder':left_shoulder,'rightShoulder':right_shoulder,'phoneElbow':phone_elbow,'restElbow':rest_elbow},'blinkTimes':blink_times,'mouthEvents':events,'visemeMap':mapping,'voiceCues':voice_cues,'phonemeReference':'https://learn.microsoft.com/en-us/azure/ai-services/speech-service/how-to-speech-synthesis-viseme','shots':[[0,2.8,'phone_balance'],[2.8,5.5,'inner_thought'],[5.5,9.6,'spoken_line'],[9.6,13.3,'thinking'],[13.3,16.3,'phone_order'],[16.3,20.0,'reaction'],[20.0,24.4,'spoken_question'],[24.4,30.0,'inspection']]}
(EP/'动画工程/rig.json').write_text(json.dumps(rig,ensure_ascii=False,indent=2),encoding='utf-8')
def rigid_puppet(t):
 frame=bg.copy()
 breathe=math.sin(t*math.tau/4.8)
 # Collar and neck must overlap. The registration point lies inside the shirt opening.
 body=T(795,300+1.9*breathe)@R(.12*breathe)@S(1.40)
 phone_raise=-9*ease(t,16.4,18.7)+3*ease(t,24.7,27.8)
 rest_turn=7*ease(t,9.5,11.0)-7*ease(t,12.1,13.0)
 pm=T(*point(body,right_shoulder))@R(-.4+phone_raise*.14)@S(1.36)@T(-phone_shoulder[0],-phone_shoulder[1])
 rm=T(*point(body,left_shoulder))@R(.3)@S(1.36)@T(-rest_shoulder[0],-rest_shoulder[1])
 p_lower=pm@T(*phone_elbow)@R(phone_raise)@T(-phone_elbow[0],-phone_elbow[1])
 r_lower=rm@T(*rest_elbow)@R(rest_turn)@T(-rest_elbow[0],-rest_elbow[1])
 blit(frame,phone_upper,pm);blit(frame,rest_upper,rm);blit(frame,torso,body)
 blit(frame,phone_lower,p_lower);blit(frame,rest_lower,r_lower)
 tex=head.copy()
 # Expression changes only the eyes, eyebrows and their immediate facial plane.
 # Hair, jaw, neck and identity stay registered to the same base drawing.
 rect=(int(hw*.13),int(hh*.44),int(hw*.79),int(hh*.67))
 expression_strength=0.0
 if t>=9.6:
  expr=worried if t<16.3 else wary
  expression_strength=ease(t,9.6,9.85) if t<16.3 else ease(t,16.3,16.55)
  patch=expr.crop(rect)
  mask=Image.new('L',patch.size,0)
  ImageDraw.Draw(mask).rounded_rectangle((3,3,patch.width-3,patch.height-3),radius=12,fill=round(255*expression_strength))
  mask=mask.filter(ImageFilter.GaussianBlur(3))
  patch.putalpha(ImageChops.multiply(patch.getchannel('A'),mask));tex.alpha_composite(patch,(rect[0],rect[1]))
 blinking=any(0<=t-at<.15 for at in blink_times)
 if blinking:
  # The eyelid patch changes without popping the hair or neck registration.
  rect=(int(hw*.20),int(hh*.475),int(hw*.76),int(hh*.665))
  patch=head_blink.crop(rect)
  mask=Image.new('L',patch.size,0);ImageDraw.Draw(mask).rectangle((3,3,patch.width-3,patch.height-3),fill=255);mask=mask.filter(ImageFilter.GaussianBlur(3))
  patch.putalpha(ImageChops.multiply(patch.getchannel('A'),mask));tex.alpha_composite(patch,(rect[0],rect[1]))
 speak=any(s<=t<s+durations[n] and talk for s,n,talk,line in voice_cues)
 if speak:
  vis=mouth_at(t);patch=mouths[vis].resize((84,60),RESAMPLE)
  tex.alpha_composite(patch,(int(hw*.48)-42,int(hh*.785)-30))
 tilt=1.0*ease(t,9.7,11.2)-2.0*ease(t,16.3,18.2)+.25*breathe
 hm=T(*point(body,neck))@R(tilt)@S(.98)@T(-head_pivot[0],-head_pivot[1])
 blit(frame,tex,hm)
 frame.alpha_composite(foreground,(0,858))
 return frame
character=Image.open(AS/'周砚-连续蒙皮.png').convert('RGBA').resize((W,H),RESAMPLE)
# Three facial landmarks align the reusable head textures to this seated pose.
# Coordinates are in source drawing pixels, before camera or character placement.
src_landmarks=np.array([[109,259,1],[207,245,1],[177,341,1]],float)
dst_landmarks=np.array([[763,345],[873,327],[845,442]],float)
face_m=np.eye(3);face_m[:2,:]=np.linalg.solve(src_landmarks,dst_landmarks).T
face_m=np.array(control.get('faceRegistration',face_m.tolist()),float)
CHAR_M=np.array(control.get('characterTransform',(T(230,12)@S(.90)).tolist()),float)
MESH_X=32;MESH_Y=20
xs=np.linspace(0,W,MESH_X+1);ys=np.linspace(0,H,MESH_Y+1)
gridx,gridy=np.meshgrid(xs,ys)
dest_grid=np.stack([gridx,gridy],axis=-1)
lift_keys=control.get('phoneLiftKeys',[(0,0),(16.35,0),(16.55,-4),(17.22,42),(17.60,35),(23.8,35),(25.2,30),(28.0,8),(30.0,8)])
head_keys=control.get('headRotationKeys',[(0,-.2),(6,0),(8.7,.6),(9.7,.6),(11.1,2.2),(12.2,2.2),(16.35,2.2),(16.75,-1.8),(17.4,-1.1),(20.1,-1.1),(21.25,-.4),(22.4,-1.2),(24.4,-1.2),(27,1.2),(30,1.2)])
if not CONTROL_PATH.exists():
 CONTROL_PATH.write_text(json.dumps({'version':1,'phoneLiftKeys':lift_keys,'headRotationKeys':head_keys,'blinkTimes':blink_times,'characterTransform':CHAR_M.tolist(),'faceRegistration':face_m.tolist()},ensure_ascii=False,indent=2),encoding='utf-8')
def curve(t,keys):
 for (a,va),(b,vb) in zip(keys,keys[1:]):
  if a<=t<b:return va+(vb-va)*ease(t,a,b)
 return keys[0][1] if t<keys[0][0] else keys[-1][1]
def smooth_array(v,a,b):
 u=np.clip((v-a)/(b-a),0,1);return u*u*(3-2*u)
def field(points,t):
 x,y=points[...,0],points[...,1]
 # Skin weights preserve fabric continuity; hands and phone share a rigid target.
 headweight=(1-smooth_array(y,475,605))*smooth_array(x,460,620)*(1-smooth_array(x,1070,1190))
 handweight=smooth_array(x,385,505)*(1-smooth_array(x,925,1345))*smooth_array(y,585,660)*(1-smooth_array(y,914,941))
 breathing=1.8*math.sin(t*math.tau/4.8)
 theta=math.radians(curve(t,head_keys))
 dx,dy=x-950,y-554
 rx=math.cos(theta)*dx-math.sin(theta)*dy-dx
 ry=math.sin(theta)*dx+math.cos(theta)*dy-dy
 lift=curve(t,lift_keys)
 chest=(1-smooth_array(y,750,970))*smooth_array(x,350,600)*(1-smooth_array(x,1200,1500))
 spoken=any(s<=t<s+durations[n] and talk for s,n,talk,line in voice_cues)
 jaw=[0,2.2,1.1,1.7,.8,0][mouth_at(t)] if spoken else 0
 jawweight=np.exp(-((x-851)/110)**2-((y-474)/45)**2)*smooth_array(y,424,453)
 outx=x+headweight*rx+lift*.13*handweight
 outy=y+headweight*ry-lift*handweight-breathing*chest+jaw*jawweight
 return np.stack([outx,outy],axis=-1)
def skinned(tex,t):
 # Solve inverse deformation at a regular destination lattice, then interpolate.
 # This keeps the alpha contour and all continuous clothing linework intact.
 source_grid=dest_grid.copy()
 for _ in range(5):source_grid+=dest_grid-field(source_grid,t)
 mesh=[]
 for row in range(MESH_Y):
  for col in range(MESH_X):
   bbox=(round(xs[col]),round(ys[row]),round(xs[col+1]),round(ys[row+1]))
   quad=tuple(source_grid[[row,row+1,row+1,row],[col,col,col+1,col+1]].ravel())
   mesh.append((bbox,quad))
 return tex.transform((W,H),Image.Transform.MESH,mesh,RESAMPLE)
def face_tex(t):
 tex=character.copy()
 orbit_mask=Image.new('L',head.size,0)
 md=ImageDraw.Draw(orbit_mask)
 md.polygon([(67,239),(90,229),(132,239),(145,251),(142,277),(108,286),(77,273)],fill=255)
 md.polygon([(150,229),(180,209),(234,199),(250,215),(242,252),(221,269),(177,270),(151,254)],fill=255)
 orbit_mask=orbit_mask.filter(ImageFilter.GaussianBlur(5))
 if t>=9.6:
  # Hold a clean eye drawing per expression; opacity crossfades create double pupils.
  target=worried if t<16.3 else wary
  patch=target.copy()
  patch.putalpha(ImageChops.multiply(patch.getchannel('A'),orbit_mask))
  blit(tex,patch,face_m)
 blink=0
 for at in blink_times:
  dt=t-at
  if 0<=dt<.125:blink=1
 if blink:
  patch=head_blink.copy()
  patch.putalpha(ImageChops.multiply(patch.getchannel('A'),orbit_mask.point(lambda v:round(v*blink))))
  blit(tex,patch,face_m)
 if any(s<=t<s+durations[n] and talk for s,n,talk,line in voice_cues):
  patch=mouths[mouth_at(t)].resize((84,60),RESAMPLE)
  blit(tex,patch,face_m@T(177-42,341-30))
 return tex
def puppet(t):
 frame=bg.copy()
 blit(frame,skinned(face_tex(t),t),CHAR_M)
 # The existing desk acts as a foreground holdout; it is never regenerated.
 frame.alpha_composite(foreground,(0,858))
 return frame
rig.update({'method':'continuous_rgba_skinned_mesh','characterAsset':str(AS/'周砚-连续蒙皮.png'),'characterTransform':CHAR_M.tolist(),'faceRegistration':face_m.tolist(),'meshGrid':[MESH_X,MESH_Y],'headRotationKeys':head_keys,'phoneLiftKeys':lift_keys,'skinWeightDescription':'neck fade 475-605 px; both hands and phone share displacement; sleeve weights fade to fixed elbows'})
(EP/'动画工程/rig.json').write_text(json.dumps(rig,ensure_ascii=False,indent=2),encoding='utf-8')
def camera(im,cx,cy,scale):
 cw=W/scale;ch=H/scale
 cx=min(W-cw/2,max(cw/2,cx));cy=min(H-ch/2,max(ch/2,cy))
 # Subpixel crop produces controlled camera motion while source backgrounds remain fixed.
 return im.transform((W,H),Image.Transform.AFFINE,(cw/W,0,cx-cw/2,0,ch/H,cy-ch/2),RESAMPLE)
font=ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc',32)
def frame_at(t,subtitles=False):
 if t<2.8:im=camera(bank,W*.59,H*.50,1.04+.035*t/2.8)
 elif t<5.5:im=camera(puppet(t),W*.57,H*.50,1.00+.025*(t-2.8)/2.7)
 elif t<9.6:im=camera(puppet(t),1040,360,1.43+.03*(t-5.5)/4.1)
 elif t<13.3:im=camera(puppet(t),1020,430,1.10+.025*(t-9.6)/3.7)
 elif t<16.3:
  shake=2.0*math.sin((t-13.3)*90)*max(0,1-(t-13.3)/.4)
  im=camera(order,W*.60+shake,H*.49,1.075+.025*(t-13.3)/3.0)
 elif t<20:im=camera(puppet(t),W*.59,H*.48,1.06+.04*(t-16.3)/3.7)
 elif t<24.4:im=camera(puppet(t),1040,348,1.43+.02*(t-20)/4.4)
 else:im=camera(puppet(t),W*.61,H*.48,1.12+.025*(t-24.4)/5.6)
 if subtitles:
  for start,name,talk,line in voice_cues:
   if start<=t<start+durations[name]+.3:
    d=ImageDraw.Draw(im);width=d.textlength(line,font=font);d.text(((W-width)/2,H-76),line,font=font,fill='white',stroke_width=2,stroke_fill='#111319')
 return im.convert('RGB')
if '--frames' in sys.argv:
 for t in [3.8,7.0,10.5,17.8,21.1,26.0]:frame_at(t,True).save(EP/'分镜'/f'检查-{t:.1f}s.png')
 print(json.dumps({'atlasBoxes':boxes,'headSize':head.size,'bodySize':torso.size,'phoneArmSize':phonearm.size,'voiceDurations':durations},ensure_ascii=False));sys.exit(0)
if '--mix' not in sys.argv:
 cmd=[str(FF),'-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','pipe:0','-vf','scale=1920:1080','-c:v','libx264','-preset','fast','-crf','19','-pix_fmt','yuv420p','-an',str(EP/'动画画面-无字幕.mp4')]
 with (TMP/'render.log').open('wb') as log:
  proc=subprocess.Popen(cmd,stdin=subprocess.PIPE,stderr=log)
  for i in range(FPS*SECONDS):
   proc.stdin.write(frame_at(i/FPS).tobytes())
   if i%120==0:print(f'rendered {i/FPS:.0f}/{SECONDS}s',flush=True)
  proc.stdin.close()
  if proc.wait()!=0:raise RuntimeError('FFmpeg failed; see render.log')
sr=22050;audio=np.zeros(sr*SECONDS,dtype=np.float64)
for start,name,talk,line in voice_cues:
 with wave.open(str(EP/'配音'/f'{name}.wav'),'rb') as w:
  assert w.getframerate()==sr;data=np.frombuffer(w.readframes(w.getnframes()),dtype='<i2').astype(float)
 at=round(start*sr);audio[at:at+len(data)]+=data*(.92 if talk else .75)
# Sparse original foley and ambiance. Dialogue remains the foreground.
time=np.arange(len(audio))/sr
ambient=(55*np.sin(math.tau*63*time)+30*np.sin(math.tau*95*time))*np.minimum(time/2,1)
audio+=ambient
for at in [13.31,13.61]:
 n=int(.18*sr);t=np.arange(n)/sr;ping=1300*np.sin(math.tau*820*t)*np.exp(-t*28)
 ix=round(at*sr);audio[ix:ix+n]+=ping
# Leave 3 dB of sample-peak headroom and keep dialogue audible in the review mix.
audio*=32768*10**(-3/20)/max(1,float(np.max(np.abs(audio))))
with wave.open(str(EP/'配音/分层动画参考音轨.wav'),'wb') as w:
 w.setnchannels(1);w.setsampwidth(2);w.setframerate(sr);w.writeframes(np.clip(audio,-30000,30000).astype('<i2').tobytes())
def stamp(t):
 ms=round(t*1000);return f'{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}'
srt='\n\n'.join(f'{i}\n{stamp(s)} --> {stamp(s+durations[n]+.25)}\n{line}' for i,(s,n,talk,line) in enumerate(voice_cues,1))+'\n'
(EP/'动画字幕.srt').write_text(srt,encoding='utf-8');(TMP/'captions.srt').write_text(srt,encoding='utf-8')
out=EP/'EP01-分层动画重制-30秒-v2.mp4'
mix=[str(FF),'-hide_banner','-loglevel','error','-y','-i',str(EP/'动画画面-无字幕.mp4'),'-i',str(EP/'配音/分层动画参考音轨.wav'),'-vf',"subtitles=captions.srt:force_style='FontName=Microsoft YaHei,FontSize=16,Outline=0.8,Shadow=0,MarginV=18'",'-c:v','libx264','-preset','fast','-crf','19','-c:a','aac','-b:a','160k','-t','30','-movflags','+faststart',str(out)]
mix[mix.index('160k')]='192k'
mix[-1:-1]=['-ar','48000','-ac','2']
subprocess.run(mix,cwd=TMP,check=True)
subprocess.run([str(FF),'-hide_banner','-loglevel','error','-y','-i',str(EP/'配音/分层动画参考音轨.wav'),'-ar','48000','-ac','2','-c:a','pcm_s16le',str(EP/'配音/动画混音-48k.wav')],check=True)
print(out,flush=True)
