import bpy,bmesh,pathlib,sys,math,random,json,numpy as np
from mathutils import Vector
S=pathlib.Path(__file__).resolve().parent;sys.path.insert(0,str(S));from v011_core import *
P=S.parent;SRC=P/'02_资产/角色/周砚/分件精修_v013/周砚_分件精修与连续皮肤_v013.blend'
OUT=P/'06_渲染/角色造型/分件精修_v014';OUT.mkdir(parents=True,exist_ok=True)
DST=P/'02_资产/角色/周砚/分件精修_v014';DST.mkdir(exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(SRC));sc=bpy.context.scene;body=bpy.data.objects['SKIN_周砚_焊接连续人体'];rig=body.parent;rig.data.pose_position='REST';sc.frame_set(1)
key=body.data.shape_keys;action=key.animation_data.action;slot=key.animation_data.action_slot;key.animation_data.action=None
for k in key.key_blocks:k.value=0
face=bpy.data.objects['FACE_动漫拓扑五官'];hair=bpy.data.objects['HAIR_分区黑色发束']
# Repair the circular skin connection in rest space. All expression shapes
# receive the same neck coordinates (expressions do not deform this band).
for k in key.key_blocks:
 for v in k.data:
  x,y,z=v.co
  if 1.378<z<1.414 and abs(x)<.085:
   t=max(0,min(1,(z-1.384)/.030));cy=-.028+.004*t
   angle=math.atan2((y-cy)/.040,x/.048)
   target=Vector(((.048-.011*t)*math.cos(angle),cy+(.040-.005*t)*math.sin(angle),z))
   v.co.x=v.co.x*.35+target.x*.65;v.co.y=v.co.y*.35+target.y*.65
body.data.vertices.foreach_set('co',np.array([list(v.co) for v in key.key_blocks[0].data],np.float32).ravel());body.data.update()
# Shaping normals serves the drawing: avoid a blotch on the nose and let the
# outer cheek define the shadow plane. The actual sculpted nose is retained.
col=bpy.data.collections['01_SKIN_皮肤'];target=bpy.data.objects.new('SKIN_面部明暗设计',None);col.objects.link(target);target.location=(0,.18,1.535)
target.parent=rig;target.parent_type='BONE';target.parent_bone='DEF-spine.006';rest=rig.data.bones['DEF-spine.006'].matrix_local.copy();rest.translation=rig.data.bones['DEF-spine.006'].tail_local;target.matrix_parent_inverse=rest.inverted()
grp=body.vertex_groups.new(name='SKIN_面部阴影控制')
for v in body.data.vertices:
 x,y,z=v.co;w=max(0,min(1,(z-1.375)/.035))*max(0,min(1,(-y-.015)/.04))
 if w:grp.add([v.index],w,'REPLACE')
normal=body.modifiers.new('SKIN_简化明暗','NORMAL_EDIT');normal.mode='RADIAL';normal.target=target;normal.mix_factor=.88;normal.vertex_group=grp.name
body.modifiers.move(len(body.modifiers)-1,len(body.modifiers)-2)
body.modifiers['SKIN_连续皮肤细分'].levels=body.modifiers['SKIN_连续皮肤细分'].render_levels=2
# Shorter, slightly asymmetric hair with no isolated ahoge.
bm=bmesh.new();bm.from_mesh(hair.data);seen=set();rng=random.Random(118)
for start in bm.verts:
 if start in seen:continue
 todo=[start];seen.add(start);verts=[]
 while todo:
  v=todo.pop();verts.append(v)
  for e in v.link_edges:
   other=e.other_vert(v)
   if other not in seen:seen.add(other);todo.append(other)
 if min(v.co.z for v in verts)>1.668:
  for v in verts:v.co.z=1.668+(v.co.z-1.668)*.15
 jitter=rng.uniform(-.006,.006)
 for v in verts:
  x,y,z=v.co;front=max(0,min(1,(-y-.06)/.055));low=max(0,min(1,(1.620-z)/.09))
  v.co.z+=.030*front*low
  v.co.x+=jitter*front*low
bm.to_mesh(hair.data);bm.free();hair.data.update();rest_attribute(hair)
# Restore the shoulder yoke removed by an over-broad cut in the earlier
# clothing pass. All added collar/placket/pocket pieces remain independent.
source=P/'02_资产/角色/周砚/周砚_角色主资产_v010.blend'
with bpy.data.libraries.load(str(source),link=False) as (src,dst):dst.objects=['COSTUME_敞开修身外套']
ref=dst.objects[0];outer=bpy.data.objects['SHIRT_主体裁片'];outer.data=ref.data.copy();navy=bpy.data.materials['SHIRT_藏蓝棉布'];assign(outer,navy)
bpy.data.objects.remove(ref,do_unlink=True)
# Slim cotton structure: restrain the anatomical chest imprint.
bm=bmesh.new();bm.from_mesh(outer.data)
for _ in range(5):
 update={v:sum((e.other_vert(v).co for e in v.link_edges),Vector())/len(v.link_edges) for v in bm.verts if not v.is_boundary and v.link_edges and abs(v.co.x)<.23 and .93<v.co.z<1.34}
 for v,p in update.items():v.co=v.co.lerp(p,.18)
bm.to_mesh(outer.data);bm.free();outer.data.update();rest_attribute(outer)
# A subtle nose turn is inked on the surface, as in the hand-drawn benchmark.
for m in body.modifiers:
 if '轮廓' in m.name:m.show_viewport=False
bpy.context.view_layer.update();tree=skin_tree(body);ink=emission('FACE_鼻部结构墨','8C5E46')
pts=[]
for i in range(12):
 t=i/11;x=-.0045-.0025*math.sin(math.pi*t);z=1.492-.012*t
 pts.append(surface(tree,x,z,.0005))
line('FACE_鼻梁简线',pts,.00023,ink,bpy.data.collections['02_FACE_五官表情'],rig)
for m in body.modifiers:
 if '轮廓' in m.name:m.show_viewport=True
key.animation_data.action=action;key.animation_data.action_slot=slot;rig.data.pose_position='POSE';sc.frame_set(1)
file=DST/'周砚_皮肤头发服装独立精修_v014.blend';sc.camera=bpy.data.objects['V012_CAM_头肩三分之四']
bpy.ops.wm.save_as_mainfile(filepath=str(file),relative_remap=False)
for label,cam in [('头肩三分之四','V012_CAM_头肩三分之四'),('头部正面','V012_CAM_头部正面'),('头部侧面','V012_CAM_头部侧面'),('半身','CAM_04_半身')]:
 sc.camera=bpy.data.objects[cam];sc.render.filepath=str(OUT/(label+'.png'));bpy.ops.render.render(write_still=True)
sc.camera=bpy.data.objects['V012_CAM_头肩三分之四'];bpy.ops.wm.save_as_mainfile(filepath=str(file),relative_remap=False)
print('RESULT '+json.dumps({'file':str(file),'status':'LOOKDEV_CANDIDATE'},ensure_ascii=False),flush=True)
