"""Editable visual proposals derived from the protected common body/rig."""
import bpy,sys,math,json,importlib
from pathlib import Path
import numpy as np
from mathutils import Vector
P=Path(r"G:\创作\凌晨三点\电影\03_资产系统\制作工程\角色与动作完善_20261025")
sys.path.insert(0,str(P.parent/'08_脚本'));sys.path.insert(0,str(P/'tools'))
import v011_core as C
import native_face

CAST={
 'ZY':{'name':'周砚','file':'周砚_造型与动作候选_v021.blend','scale':1.0,'eye':1.,'brow':1.},
 'JC':{'name':'姜迟','file':'姜迟_角色与动作候选_v001.blend','scale':.97,'eye':1.02,'brow':.78},
 'MCG':{'name':'马长贵','file':'马长贵_角色与动作候选_v001.blend','scale':.97,'eye':.87,'brow':1.25},
 'ZJS':{'name':'赵嘉树','file':'赵嘉树_角色与动作候选_v001.blend','scale':1.025,'eye':1.03,'brow':.88},
}

def deform(a,actor):
 a=np.array(a,dtype=np.float32,copy=True);x=a[:,0].copy();y=a[:,1].copy();z=a[:,2].copy()
 head=np.clip((z-1.39)/.04,0,1)
 if actor=='JC':a[:,0]*=1-.07*head
 if actor=='ZJS':a[:,0]*=1-.025*head
 if actor=='MCG':
  a[:,0]*=1+.11*head
  waist=np.exp(-((z-1.02)/.23)**4)*np.exp(-(x/.23)**6)
  a[:,0]*=1+.16*waist
  a[:,1]+=(y-.025)*.32*waist
  a[:,0]*=1+.09*np.exp(-((z-1.45)/.035)**4)*head
 return a

def tube(name,pts,r,mat,col,rig):
 pts=[Vector(p) for p in pts];v=[];f=[];N=8
 for j,p in enumerate(pts):
  t=(pts[min(j+1,len(pts)-1)]-pts[max(0,j-1)]).normalized()
  n=Vector((0,-1,0));s=t.cross(n).normalized()
  for q in range(N):
   a=math.tau*q/N;v.append(p+n*(r*math.cos(a))+s*(r*math.sin(a)))
 for j in range(len(pts)-1):
  for q in range(N):a=j*N+q;b=j*N+(q+1)%N;f.append((a,b,b+N,a+N))
 return C.mesh(name,v,f,mat,col,rig)

def hair_style(actor,body,rig):
 if actor=='ZJS':
  for o in bpy.data.collections['V021_HAIR_非对称分区'].objects:
   if o.type=='MESH':
    for v in o.data.vertices:v.co.z+=.003+max(0,v.co.z-1.58)*.06
  return
 if actor not in {'JC','MCG'}:return
 old=bpy.data.collections['V021_HAIR_非对称分区'];old.hide_render=True;old.hide_viewport=True
 col=C.collection(actor+'_HAIR_独立发型')
 dark=C.toon(actor+'_头发','343533','252A2D','1C232B')
 gray=C.toon(actor+'_鬓角灰发','75746B','52554F','3C4243')
 src=bpy.data.objects['V021_HAIR_发型体积'];cap=src.copy();cap.data=src.data.copy();cap.name=actor+'_HAIR_发型体积'
 col.objects.link(cap);cap.hide_render=False;cap.hide_viewport=False;cap.data.materials[0]=dark
 if actor=='JC':
  for j in range(28):
   phi=-.25+(math.tau-1.0)*j/27
   if math.sin(phi)<-.55:continue
   x=.088*math.cos(phi);y=-.010+.102*math.sin(phi)
   end=1.445+.020*max(0,-math.sin(phi))+.006*math.sin(j*1.7)
   pts=[(x*.60,y*.60,1.639),(x*1.07,y,1.593),(x*1.14,y*.94,1.491),(x*.95,y*.81,end)]
   C.guide(actor+'_HAIR_短发_%02d'%j,pts,.012,.0014,dark,col,rig,24)
  for s in [-1,1]:
   for j in range(5):
    x=s*(.029+j*.012)
    pts=[(-.012,-.018,1.658),(x*.6,-.105,1.637),(x,-.134,1.583),(x+s*.008,-.116,1.544-j*.012)]
    C.guide(actor+'_HAIR_侧分_%s_%s'%(s,j),pts,.011,.0012,dark,col,rig,22)
 else:
  for v in cap.data.vertices:
   if v.co.y<-.035 and v.co.z<1.624:v.co.z=1.624+(v.co.z-1.624)*.08
   v.co.x*=1.08;v.co.z=1.57+(v.co.z-1.57)*.92
  for s in [-1,1]:
   for j in range(8):
    phi=(-.10+j*.23) if s==1 else math.pi+.10-j*.23
    pts=[]
    for t in [.85,1.10,1.47,1.9]:pts.append((.1*math.sin(t)*math.cos(phi),-.01+.105*math.sin(t)*math.sin(phi),1.568+.084*math.cos(t)))
    C.guide(actor+'_HAIR_灰鬓_%s_%s'%(s,j),pts,.010,.0015,gray if j<4 else dark,col,rig)
  for j in range(10):
   x=-.055+.012*j
   C.guide(actor+'_HAIR_稀疏冠发_%02d'%j,[(x,.0,1.645),(x-.01,-.04,1.661),(x-.02,-.065,1.656),(x-.029,-.083,1.64)],.005,.0008,dark,col,rig)

def build(actor):
 info=CAST[actor]
 bpy.ops.wm.open_mainfile(filepath=str(P/'assets/周砚_造型基底_v021.blend'),load_ui=False,use_scripts=False)
 bpy.ops.wm.save_as_mainfile(filepath=str(P/'assets'/info['file']))
 body=bpy.data.objects['SKIN_周砚_焊接连续人体'];rig=body.parent
 rig['asset_id']=actor;rig['character_name']=info['name'];rig['production_approved']=False
 rig.scale=(info['scale'],)*3
 if actor!='ZY':
  old=bpy.data.collections.get('V021_FACE_原生眉眼')
  for o in list(old.objects):bpy.data.objects.remove(o,do_unlink=True)
  bpy.data.collections.remove(old)
  for o in list(bpy.data.objects):
   if o.type!='MESH' or o.hide_render or o.name.startswith(('WGT','REF','V021_HAIR','HAIR')):continue
   if o.data.shape_keys:
    for k in o.data.shape_keys.key_blocks:
     a=np.empty(len(k.data)*3,np.float32);k.data.foreach_get('co',a);k.data.foreach_set('co',deform(a.reshape(-1,3),actor).ravel())
    a=np.array([v.co[:] for v in o.data.shape_keys.key_blocks[0].data]);o.data.vertices.foreach_set('co',a.ravel())
   else:
    a=np.array([v.co[:] for v in o.data.vertices]);o.data.vertices.foreach_set('co',deform(a,actor).ravel())
   o.data.update();C.rest_attribute(o)
  importlib.reload(native_face);native_face.make(body,rig,prefix=actor,eye_scale=info['eye'],brow_width=info['brow'])
 hair_style(actor,body,rig)
 if actor in {'MCG','ZJS','JC'}:
  colors={'MCG':('6C5845','584636','3D3731'),'ZJS':('727B68','5E685B','3D4A46'),'JC':('4B5660','3D4852','29343F')}[actor]
  mat=C.toon(actor+'_服装色块',*colors)
  for o in bpy.data.collections['04_COSTUME_服装'].objects:
   if o.type=='MESH' and o.name.startswith('SHIRT_') and not any(s in o.name for s in ['前扣','缝线']):o.data.materials[0]=mat
 extra=C.collection(actor+'_ACCESSORY_可编辑道具')
 if actor=='ZJS':
  ink=C.emission('ZJS_黑框眼镜','252A2C')
  for s in [-1,1]:
   pts=[]
   for j in range(49):
    a=math.tau*j/48;x=s*.037+.030*math.copysign(abs(math.cos(a))**.55,math.cos(a));z=1.521+.016*math.copysign(abs(math.sin(a))**.55,math.sin(a))
    pts.append((x,-.139+abs(x)*.19,z))
   tube('ZJS_眼镜框_'+str(s),pts,.0013,ink,extra,rig)
   tube('ZJS_镜腿_'+str(s),[(s*.067,-.126,1.528),(s*.085,-.07,1.528),(s*.088,-.004,1.52)],.0012,ink,extra,rig)
  tube('ZJS_镜桥',[(-.007,-.14,1.526),(0,-.146,1.529),(.007,-.14,1.526)],.0013,ink,extra,rig)
 if actor=='JC':
  ink=C.emission('JC_人物自身左眼尾小痣','463B33')
  cx,cy,cz=.069,-.094,1.510
  v=[(cx,cy-.001,cz)]+[(cx+.00085*math.cos(t),cy,cz+.00085*math.sin(t)) for t in [math.tau*j/16 for j in range(16)]]
  C.mesh('JC_左眼尾小痣_人物自身左侧',v,[(0,j+1,(j+1)%16+1) for j in range(16)],ink,extra,rig)
 if actor=='MCG':
  m=C.toon('MCG_深橄榄围裙','666650','4E5546','38433C');v=[];f=[]
  for row in range(12):
   t=row/11;z=1.11-.61*t;w=.15+.04*min(1,t*2)
   for j in range(9):
    x=w*(2*j/8-1);y=-.175+.045*(x/w)**2
    v.append((x,y,z))
  for row in range(11):
   for j in range(8):a=row*9+j;f.append((a,a+1,a+10,a+9))
  ob=C.mesh('MCG_围裙_独立网格',v,f,m,extra,rig,[{'DEF-spine.001':1} for _ in v])
  sol=ob.modifiers.new('围裙厚度','SOLIDIFY');sol.thickness=.002
  sub=ob.modifiers.new('围裙细分','SUBSURF');sub.levels=sub.render_levels=1
 sc=bpy.context.scene;sc.name=info['name']+'_角色与动作候选_未验收'
 if sc.sequence_editor:
  for strip in sc.sequence_editor.strips:strip.mute=True
 tx=bpy.data.texts.new(actor+'_README_候选范围')
 tx.write('本文件为角色建模与动作技术候选，未通过角色相似度及最终美术验收。\n人物事实沿用角色资料；新增外观比例和道具细节属于视觉提案。\n未改小说正文、台账或生产入口。\n')
 bpy.context.view_layer.update();bpy.ops.file.pack_all()
 bpy.ops.wm.save_as_mainfile(filepath=str(P/'assets'/info['file']))
 print(json.dumps({'actor':actor,'file':info['file'],'art_status':'CANDIDATE_NOT_APPROVED'},ensure_ascii=False))
 return rig,body
