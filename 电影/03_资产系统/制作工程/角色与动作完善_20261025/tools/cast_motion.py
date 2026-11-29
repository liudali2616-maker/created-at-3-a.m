"""Per-character acting blocking, standard Rigify controls and slotted actions."""
import bpy,sys,math,json
from pathlib import Path
from mathutils import Vector,Euler,Matrix,Quaternion
P=Path(r"G:\创作\凌晨三点\电影\03_资产系统\制作工程\角色与动作完善_20261025")
sys.path.insert(0,r'C:\Users\29207\.codex\skills\blender-animation\scripts')
import bx_anim as A
import cast_build as B
C=B.C

# Positions are normalized to the existing rig's rest scale, not character lore.
BASE={'left':(.20,-.075,.91),'right':(-.20,-.065,.91),'head':(0,0,0),'chest':(0,0,0),'prop':0}
RECIPES={
 'ZY':[
  ('待机观察',{'head':(2,0,4),'chest':(1,0,1)},'呼吸、轻微侧看；先眼神注意，再抬头'),
  ('查看手机',{'left':(.16,-.27,1.17),'head':(13,0,-5),'chest':(3,0,-2),'prop':1,'gripL':.48},'抬手机后低头，停留读屏，收回'),
  ('警觉转头',{'head':(-2,-2,24),'chest':(1,0,5)},'先察觉，再转头，肩部随后跟进'),
  ('伸手接物',{'right':(-.17,-.38,1.16),'head':(5,0,-5),'chest':(3,0,-2),'palmR':'up'},'前伸与短暂停留；手指不夸张弹跳'),
 ],
 'JC':[
  ('克制观察',{'head':(0,1,-18),'chest':(0,0,-2)},'小幅扫视与确认，肩部稳定'),
  ('抬册查阅',{'left':(.14,-.29,1.17),'right':(-.08,-.31,1.18),'head':(12,0,0),'prop':2,'gripL':.25},'抬起册子，低头确认，再抬眼'),
  ('记录示意',{'left':(.15,-.26,1.13),'right':(-.035,-.28,1.17),'head':(10,0,-3),'prop':3,'gripL':.25,'gripR':.4},'册子保持稳定，持笔手小幅记录；需后续指尖精修'),
  ('掌心示停',{'right':(-.25,-.27,1.29),'head':(0,0,-4),'chest':(0,0,-2),'palmR':'front'},'抬手、稳停、撤回，避免持续怒目'),
 ],
 'MCG':[
  ('熟络招呼',{'right':(-.28,-.18,1.20),'head':(-2,-3,-7),'chest':(-1,0,-2),'palmR':'front'},'柔和招呼，肩肘较松'),
  ('侧身回望',{'head':(0,2,28),'chest':(1,0,9)},'听见动静，先停手，后回头'),
  ('扶台试姿',{'left':(.17,-.29,1.02),'right':(-.20,-.28,1.02),'head':(2,0,0),'chest':(6,0,0),'palmL':'down','palmR':'down'},'双掌接近检查平面；柜台高度需在剧情场景匹配'),
  ('伸手拦阻',{'right':(-.27,-.31,1.24),'head':(0,0,-8),'chest':(3,0,-3),'palmR':'front'},'笑意收住，抬掌阻止；表情仍待表演精修'),
 ],
 'ZJS':[
  ('专注观察',{'head':(7,0,5),'chest':(2,0,0)},'观察设备，停留和复核'),
  ('推眼镜',{'right':(-.052,-.17,1.505),'head':(3,0,-2),'gripR':.4},'手靠近镜桥后收回；指尖接触列入精修项'),
  ('检查设备',{'left':(.12,-.26,1.10),'right':(-.08,-.27,1.12),'head':(15,0,0),'chest':(4,0,0),'prop':4,'gripL':.25},'稳定托举设备，另一手进行小幅操作'),
  ('缩肩解释',{'left':(.20,-.18,1.12),'right':(-.23,-.19,1.15),'head':(-3,3,-7),'chest':(-2,0,0),'shrug':.018,'palmL':'up','palmR':'up'},'先收缩肩部，再摊手解释，动作幅度有对比'),
 ],
}

def prop_box(name,center,half,mat,col,rig,bone,mode):
 M=rig.data.bones[bone].matrix_local
 v=[M@Vector((center[0]+half[0]*x,center[1]+half[1]*y,center[2]+half[2]*z)) for x,y,z in [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]]
 f=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
 ob=C.mesh(name,v,f,mat,col,rig,[{bone:1} for _ in v])
 bevel=ob.modifiers.new('道具圆角','BEVEL');bevel.width=.0015;bevel.segments=2
 d=ob.driver_add('hide_render').driver;d.expression='not ('+' or '.join('m=='+str(x) for x in mode)+')'
 var=d.variables.new();var.name='m';var.type='SINGLE_PROP';var.targets[0].id=rig;var.targets[0].data_path='["prop_mode"]'
 d=ob.driver_add('hide_viewport').driver;d.expression='not ('+' or '.join('m=='+str(x) for x in mode)+')'
 var=d.variables.new();var.name='m';var.type='SINGLE_PROP';var.targets[0].id=rig;var.targets[0].data_path='["prop_mode"]'
 return ob

def props(actor,rig):
 col=C.collection(actor+'_PROPS_动作道具');rig['prop_mode']=0
 dark=C.toon(actor+'_道具深色','444E52','2D383D','1E2A30');paper=C.emission(actor+'_纸页','CCC6B8');screen=C.emission(actor+'_屏幕','78969E')
 if actor=='ZY':
  prop_box('ZY_旧手机_测试道具',(0,.055,.018),(.031,.060,.004),dark,col,rig,'DEF-hand.L',[1])
  prop_box('ZY_手机屏幕',(0,.055,.023),(.026,.052,.0005),screen,col,rig,'DEF-hand.L',[1])
 if actor=='JC':
  prop_box('JC_小册子_封面',(0,.05,.02),(.046,.066,.006),dark,col,rig,'DEF-hand.L',[2,3])
  prop_box('JC_小册子_纸页',(0,.05,.027),(.042,.063,.0008),paper,col,rig,'DEF-hand.L',[2,3])
  prop_box('JC_记录笔',(0,.065,.012),(.002,.050,.002),dark,col,rig,'DEF-hand.R',[3])
 if actor=='ZJS':
  prop_box('ZJS_设备_占位道具',(0,.06,.025),(.050,.067,.015),dark,col,rig,'DEF-hand.L',[4])
  prop_box('ZJS_设备读数面',(0,.06,.041),(.037,.047,.0008),screen,col,rig,'DEF-hand.L',[4])

def reset(rig):
 ad=rig.animation_data_create();ad.action=None
 rig.data.pose_position='POSE'
 for pb in rig.pose.bones:pb.matrix_basis=Matrix.Identity(4)
 for s in ['L','R']:
  rig.pose.bones['upper_arm_parent.'+s]['IK_FK']=0.
  rig.pose.bones['upper_arm_parent.'+s]['IK_Stretch']=0.
  rig.pose.bones['thigh_parent.'+s]['IK_FK']=0.
  rig.pose.bones['thigh_parent.'+s]['IK_Stretch']=0.
 bpy.context.view_layer.update()

def rotate(rig,bone,degrees):
 pose=A.world_pose(rig,bone,rotate=Euler(tuple(math.radians(x) for x in degrees),'XYZ'))
 pb=rig.pose.bones[bone]
 for k,v in pose[bone].items():setattr(pb,k,v)
 bpy.context.view_layer.update()

def hand(rig,side,target,palm='front'):
 # Hand local Y follows the fingers, local Z faces out of the palm.
 if palm=='front':q=Matrix(((1,0,0),(0,0,-1),(0,1,0))).to_quaternion()
 elif palm=='up':q=Matrix(((-1,0,0),(0,-1,0),(0,0,1))).to_quaternion()
 elif palm=='down':q=Matrix(((1,0,0),(0,-1,0),(0,0,-1))).to_quaternion()
 else:q=rig.data.bones['hand_ik.'+side].matrix_local.to_quaternion()
 pb=rig.pose.bones['hand_ik.'+side]
 M=Matrix.LocRotScale(Vector(target)*rig.scale.x,q,Vector((1,1,1)))
 local=rig.convert_space(pose_bone=pb,matrix=M,from_space='WORLD',to_space='LOCAL')
 loc,rot,_=local.decompose();pb.location=loc
 if pb.rotation_mode=='QUATERNION':pb.rotation_quaternion=rot
 else:pb.rotation_euler=rot.to_euler(pb.rotation_mode)
 bpy.context.view_layer.update()

CONTROLS=['torso','hips','chest','neck','head','shoulder.L','shoulder.R','eye_common',
          'hand_ik.L','hand_ik.R','upper_arm_ik_target.L','upper_arm_ik_target.R',
          'foot_ik.L','foot_ik.R','upper_arm_parent.L','upper_arm_parent.R','thigh_parent.L','thigh_parent.R']

def pose(rig,data):
 reset(rig)
 rotate(rig,'chest',data.get('chest',(0,0,0)))
 rotate(rig,'head',data.get('head',(0,0,0)))
 if data.get('shrug'):
  for s in ['L','R']:
   p=A.world_pose(rig,'shoulder.'+s,translate=(0,0,data['shrug']))
   for k,v in p['shoulder.'+s].items():setattr(rig.pose.bones['shoulder.'+s],k,v)
  bpy.context.view_layer.update()
 for side,label in [('L','left'),('R','right')]:
  hand(rig,side,data.get(label,BASE[label]),data.get('palm'+side,'front' if data.get(label,BASE[label])[2]>1.05 else 'rest'))
  grip=data.get('grip'+side,0.)
  for f in ['f_index','f_middle','f_ring','f_pinky','thumb']:
   for i in [1,2,3]:
    name=f+'.%02d.'%i+side
    if name not in rig.pose.bones:continue
    pb=rig.pose.bones[name];q=Euler((grip,0,0)).to_quaternion()
    if pb.rotation_mode=='QUATERNION':pb.rotation_quaternion=q
    else:pb.rotation_euler=q.to_euler(pb.rotation_mode)
 rig['prop_mode']=data.get('prop',0)
 bpy.context.view_layer.update()
 names=CONTROLS+[p.name for p in rig.pose.bones if any(p.name.startswith(f+'.') for f in ['f_index','f_middle','f_ring','f_pinky','thumb']) and not p.name.endswith('.001')]
 result=A.capture_pose(rig,names)
 for s in ['L','R']:
  result['upper_arm_parent.'+s].update({'["IK_FK"]':0.,'["IK_Stretch"]':0.})
  result['thigh_parent.'+s].update({'["IK_FK"]':0.,'["IK_Stretch"]':0.})
 result['["prop_mode"]']=rig['prop_mode']
 return result

def blend_data(a,b,t):
 out={}
 for k in set(a)|set(b):
  x=a.get(k,BASE.get(k,0));y=b.get(k,BASE.get(k,0))
  if isinstance(x,(list,tuple)) and isinstance(y,(list,tuple)):out[k]=tuple(p+(q-p)*t for p,q in zip(x,y))
  elif isinstance(x,(int,float)) and isinstance(y,(int,float)) and k!='prop':out[k]=x+(y-x)*t
  else:out[k]=y if t>=.5 else x
 return out

def build(actor,rig,body):
 sc=bpy.context.scene;sc.render.fps=24;sc.frame_start=1;sc.frame_end=288
 for idb in [rig,body.data.shape_keys]:
  ad=idb.animation_data_create();ad.action=None
  for t in list(ad.nla_tracks):t.mute=True
 props(actor,rig);library=[]
 for index,(label,peak,intent) in enumerate(RECIPES[actor]):
  for idb in [rig,body.data.shape_keys]:
   for t in idb.animation_data.nla_tracks:t.mute=True
  peak=dict(BASE,**peak);start=dict(BASE)
  # Notice before responding: eyes/head lead the hands and torso.
  notice=dict(start,head=tuple(x*.35 for x in peak['head']))
  progression=[(1,start),(9,start),(13,notice),(17,blend_data(start,peak,.30)),
               (23,blend_data(start,peak,.78)),(25,peak),(41,peak),
               (49,blend_data(peak,start,.30)),(57,start),(73,start)]
  poses={f:pose(rig,d) for f,d in progression}
  name=actor+'_%02d_'%(index+1)+label
  action=bpy.data.actions.new(name);action.use_fake_user=True
  rig.animation_data.action=action;rig.animation_data.action_slot=action.slots.new(id_type='OBJECT',name=rig.name)
  rig_slot=rig.animation_data.action_slot
  keys=body.data.shape_keys;keys.animation_data_create().action=action
  keys.animation_data.action_slot=action.slots.new(id_type='KEY',name=keys.name)
  face_slot=keys.animation_data.action_slot
  for f,p in poses.items():A.key_pose(rig,p,f,keytype='EXTREME' if f in [1,13,25,41,57,73] else 'BREAKDOWN')
  # A compact blink on entry and a second blink while settling. No random noise.
  for f in [1,15,17,19,21,23,49,51,53,55,57,73]:
   blink={17:.35,19:1.,21:.25,51:.35,53:1.,55:.25}.get(f,0.)
   face_pose={'key_blocks["'+k.name+'"].value':(blink if k.name.startswith('ACT_blink') else 0.) for k in keys.key_blocks if k.name.startswith('ACT_')}
   A.key_pose(keys,face_pose,f,keytype='BREAKDOWN',interpolation='LINEAR')
  action.asset_mark();action.asset_data.author='凌晨三点制作工程'
  action.asset_data.description=intent+'。24fps、73帧、Blocking候选；非剧情成片。'
  action.asset_data.tags.new(actor);action.asset_data.tags.new('Blocking');action.asset_data.tags.new(label)
  action['character_id']=actor;action['status']='BLOCKING_NOT_APPROVED';action['intent']=intent
  library.append({'name':name,'label':label,'frames':[1,73],'timeline':[index*72+1,index*72+73],
                  'intent':intent,'rig_slot':rig_slot.identifier,'face_slot':face_slot.identifier})
  rig.animation_data.action=None;keys.animation_data.action=None
  for idb,slot in [(rig,rig_slot),(keys,face_slot)]:
   track=idb.animation_data.nla_tracks.get(actor+'_动作试镜') or idb.animation_data.nla_tracks.new()
   track.name=actor+'_动作试镜'
   strip=track.strips.new(name,index*72+1,action);strip.action_slot=slot
   strip.action_frame_start=1;strip.action_frame_end=73;strip.blend_type='REPLACE';strip.extrapolation='NOTHING'
  marker=sc.timeline_markers.new(label,frame=index*72+1)
 # Active actions are cleared; the paired NLA strips play on opening the file.
 rig.animation_data.action=None;body.data.shape_keys.animation_data.action=None
 for idb in [rig,body.data.shape_keys]:
  for t in idb.animation_data.nla_tracks:t.mute=(t.name!=actor+'_动作试镜')
 sc.frame_set(1);bpy.context.view_layer.update()
 path=P/'checks'/(actor+'_action_library.json');path.write_text(json.dumps(library,ensure_ascii=False,indent=2),encoding='utf-8')
 tx=bpy.data.texts.new(actor+'_动作索引');tx.write(json.dumps(library,ensure_ascii=False,indent=2))
 bpy.ops.wm.save_as_mainfile(filepath=str(P/'assets'/B.CAST[actor]['file']))
 print(json.dumps({'actor':actor,'actions':len(library),'timeline':[1,288],'fps':24,'stage':'BLOCKING'}))
 return library
