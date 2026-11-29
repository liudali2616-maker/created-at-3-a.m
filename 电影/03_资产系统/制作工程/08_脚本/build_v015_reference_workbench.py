"""Camera-aligned reference workbench and a bounded head-fitting pass.
Reference planes are excluded from all 3D review renders. No 2D proxy actor.
"""
import bpy,bmesh,pathlib,sys,math,json,random,numpy as np
from mathutils import Vector
S=pathlib.Path(__file__).resolve().parent;sys.path.insert(0,str(S));from v011_core import *
P=S.parent;SRC=P/'02_资产/角色/周砚/分件精修_v014/周砚_皮肤头发服装独立精修_v014.blend'
DST=P/'02_资产/角色/周砚/造型重建_v015';DST.mkdir(exist_ok=True)
OUT=P/'06_渲染/角色造型/造型重建_v015';OUT.mkdir(parents=True,exist_ok=True)
REF=P/'01_参考/周砚_建模三视图_v015.png'
bpy.ops.wm.open_mainfile(filepath=str(SRC));sc=bpy.context.scene;sc.name='周砚_按三视图重建工作台'
body=bpy.data.objects['SKIN_周砚_焊接连续人体'];face=bpy.data.objects['FACE_动漫拓扑五官'];hair=bpy.data.objects['HAIR_分区黑色发束'];rig=body.parent
rig.data.pose_position='REST';sc.frame_set(1);keys=body.data.shape_keys;action=keys.animation_data.action;slot=keys.animation_data.action_slot;keys.animation_data.action=None;action.use_fake_user=True
for k in keys.key_blocks:k.value=0
for k in face.data.shape_keys.key_blocks:k.value=0
# The reference's angular jaw has a short chin plane, rather than the donor's
# sharp V. Widen the low jaw consistently over every speaking/blinking shape.
for k in keys.key_blocks:
 for v in k.data:
  x,y,z=v.co
  if z>1.405 and y<-.04:
   w=math.exp(-((z-1.430)/.023)**4)*max(0,min(1,(-y-.04)/.04))
   v.co.x+=x*.22*w
body.data.vertices.foreach_set('co',np.array([list(v.co) for v in keys.key_blocks[0].data],np.float32).ravel());body.data.update();rest_attribute(body)
# Stronger eyebrows and smaller irises reproduce the adult, awake eye read.
parts={kind:{v for p in face.data.polygons if p.material_index==mi for v in p.vertices} for kind,mi in [('brow',0),('iris',2),('highlight',3),('eyelash',6)]}
for k in face.data.shape_keys.key_blocks:
 for i in parts['brow']:
  v=k.data[i];x,y,z=v.co;cx=.041 if x>=0 else -.041
  v.co.z=1.546+(z-1.546)*1.65-.0040*math.exp(-((abs(x)-.019)/.018)**2)
 for i in parts['iris']|parts['highlight']:
  v=k.data[i];cx=.034 if v.co.x>=0 else -.034
  v.co.x=cx+(v.co.x-cx)*.80;v.co.z=1.520+(v.co.z-1.520)*.90
 for i in parts['eyelash']:
  v=k.data[i];v.co.z=1.521+(v.co.z-1.521)*.85
face.data.vertices.foreach_set('co',np.array([list(v.co) for v in face.data.shape_keys.key_blocks[0].data],np.float32).ravel());face.data.update();rest_attribute(face)
# Split the previously monolithic groom into true independently editable locks.
hc=bpy.data.collections['03_HAIR_头发'];bm=bmesh.new();bm.from_mesh(hair.data);seen=set();islands=[]
for start in bm.verts:
 if start in seen:continue
 todo=[start];seen.add(start);island=[]
 while todo:
  v=todo.pop();island.append(v)
  for e in v.link_edges:
   other=e.other_vert(v)
   if other not in seen:seen.add(other);todo.append(other)
 islands.append([v.index for v in island])
bm.free();source_mat=hair.data.materials[0]
for num,inds in enumerate(islands):
 valid=set(inds);polys=[p for p in hair.data.polygons if all(i in valid for i in p.vertices)]
 if not polys:continue
 used=sorted({i for p in polys for i in p.vertices});remap={vi:j for j,vi in enumerate(used)}
 vs=[hair.data.vertices[i].co.copy() for i in used];fs=[tuple(remap[i] for i in p.vertices) for p in polys]
 ob=mesh('HAIR_基础发束_%03d'%num,vs,fs,source_mat,hc,rig)
 if num%9==0:
  sys.path.append(r'C:\Users\29207\.codex\skills\blender-lighting-rendering\scripts');import bx_light as BL
  BL.outline_hull(ob,thickness=.00025,color=rgb('252326'),name='ZY_发束轮廓')
bpy.data.objects.remove(hair,do_unlink=True)
# Add asymmetrical fine locks based on the working sheet's crown and fringe.
rng=random.Random(1518);warm=toon('HAIR_局部暖黑','44382F','302A28','1E2228');dark=toon('HAIR_主黑','342F2C','25272B','1A2027')
for i in range(26):
 endx=-.089+i*.0068;endz=1.554+.016*math.sin(i*2.2)
 root=(.020+rng.uniform(-.012,.012),-.030+rng.uniform(-.01,.015),1.674+rng.uniform(-.004,.007))
 midx=root[0]*.3+endx*.7
 points=[root,(midx+.008,-.085,1.686+rng.uniform(-.004,.012)),(endx-.009,-.153,1.603),(endx,-.144+rng.uniform(-.005,.008),endz)]
 guide('HAIR_额前错落短发_%02d'%i,points,.004+rng.random()*.0025,.0018,warm if i%7==0 else dark,hc,rig,segments=17)
for side in [-1,1]:
 for i in range(7):
  x=side*(.059+i*.0038);z=1.652-i*.011
  points=[(side*.025,.002,z+.019),(x,-.027,z+.030),(x+side*.015,-.058,z+.008),(x+side*.014,-.072,z-.011)]
  guide('HAIR_侧区打散_%s_%02d'%(side,i),points,.004,.0017,dark,hc,rig,segments=14)
# Keep neutral model review separate from the preserved six-second test action.
rig_action=rig.animation_data.action;rig_action.use_fake_user=True;rig.animation_data.action=None
for b in rig.pose.bones:
 b.location=(0,0,0);b.rotation_quaternion=(1,0,0,0);b.rotation_euler=(0,0,0);b.scale=(1,1,1)
rig.data.pose_position='REST'
# Front and side orthographic image planes are modeling guides only.
refcol=collection('00_REFERENCE_三视图与测量');refcol.hide_render=True
image=bpy.data.images.load(str(REF),check_existing=True)
def reference_plane(name,verts,uvs):
 me=bpy.data.meshes.new(name+'_mesh');me.from_pydata(verts,[],[(0,1,2,3)]);me.update();ob=bpy.data.objects.new(name,me);refcol.objects.link(ob)
 layer=me.uv_layers.new(name='Reference_UV')
 for li,uv in zip(me.polygons[0].loop_indices,uvs):layer.data[li].uv=uv
 mat=bpy.data.materials.new(name+'_参考图');mat.use_nodes=True;n=mat.node_tree.nodes;n.clear();out=n.new('ShaderNodeOutputMaterial');e=n.new('ShaderNodeEmission');t=n.new('ShaderNodeTexImage');t.image=image;mat.node_tree.links.new(t.outputs['Color'],e.inputs[0]);mat.node_tree.links.new(e.outputs[0],out.inputs[0]);me.materials.append(mat)
 ob.hide_render=True;ob['purpose']='Modeling reference image. Not a rendered 3D character.';return ob
width,height=image.size;scale=.00058
front=reference_plane('REF_正面_眼线315px',[( (px-341)*scale,.15,1.520+(315-py)*scale) for px,py in [(0,height),(660,height),(660,0),(0,0)]],[(0,0),(660/width,0),(660/width,1),(0,1)])
side=reference_plane('REF_侧面_眼线310px',[(.22,(px-1655)*scale,1.520+(310-py)*scale) for px,py in [(1370,height),(1942,height),(1942,0),(1370,0)]],[(1370/width,0),(1,0),(1,1),(1370/width,1)])
refcol.hide_viewport=True
for name,z in [('眼线',1.520),('鼻底工作线',1.474),('口裂工作线',1.451),('下颌工作线',1.414)]:
 ob=bpy.data.objects.new('GUIDE_'+name,None);refcol.objects.link(ob);ob.location=(0,0,z);ob.empty_display_type='PLAIN_AXES';ob.empty_display_size=.12;ob.hide_render=True
tx=bpy.data.texts.new('README_造型返工与参考使用');tx.write('本文件是造型返工工作台。此前 v010-v014 未通过用户造型审阅。\n参考为从原图推导的二维三视图，尚未获用户定稿。\n00_REFERENCE 集合默认隐藏且不参与渲染，打开可在正交视图比较。\n实际皮肤、五官、发束和服装为3D网格。当前还未达到原图的脸型和手绘完成度。\n骨骼与表情动作保留为数据块，默认使用REST造型检查；动作尚待重新验收。\n')
sc.camera=bpy.data.objects['V012_CAM_头肩三分之四'];sc.render.resolution_x=sc.render.resolution_y=1080
for screen in bpy.data.screens:
 for area in screen.areas:
  if area.type=='VIEW_3D':sp=area.spaces.active;sp.region_3d.view_perspective='CAMERA';sp.shading.type='MATERIAL';sp.shading.use_scene_world=True;sp.shading.use_scene_lights=True;sp.overlay.show_overlays=False
image.pack();file=DST/'周砚_按参考重建工作台_v015.blend';bpy.ops.wm.save_as_mainfile(filepath=str(file),relative_remap=False)
for label,cam in [('三维头肩检查','V012_CAM_头肩三分之四'),('三维正面检查','V012_CAM_头部正面'),('三维侧面检查','V012_CAM_头部侧面')]:
 sc.camera=bpy.data.objects[cam];sc.render.filepath=str(OUT/(label+'.png'));bpy.ops.render.render(write_still=True)
sc.camera=bpy.data.objects['V012_CAM_头肩三分之四'];bpy.ops.wm.save_as_mainfile(filepath=str(file),relative_remap=False)
report={'file':str(file),'reference':str(REF),'reference_type':'imagegen-derived 2D modeling guide, not 3D render','reference_not_user_approved':True,'geometry_type':'native 3D','hair_base_locks':len(islands),'additional_directed_locks':40,'default_pose':'REST','status':'REWORK_NOT_APPROVED','pending':['character identity and hand-painted style still require review','pose and expression integration not yet revalidated']}
(P/'07_检查'/'v015_工作台状态.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8');print('RESULT '+json.dumps(report,ensure_ascii=False),flush=True)
