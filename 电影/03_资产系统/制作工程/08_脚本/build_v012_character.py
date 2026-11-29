"""CC0 anime topology adapted to the locked Zhou Yan reference; native 3D."""
import bpy,bmesh,pathlib,sys,json,math,numpy as np
from mathutils import Vector
S=pathlib.Path(__file__).resolve().parent;sys.path.insert(0,str(S))
from v011_core import *
import v011_clothes
sys.path.append(r'C:\Users\29207\.codex\skills\blender-lighting-rendering\scripts');import bx_light as BL
P=S.parent;ROOT=P/'02_资产'/'角色'/'周砚'/'分件精修_v012';ROOT.mkdir(exist_ok=True)
OUT=P/'06_渲染'/'角色造型'/'分件精修_v012';OUT.mkdir(parents=True,exist_ok=True)
SRC=P/'02_资产'/'角色'/'周砚'/'周砚_角色主资产_v010.blend'
REF=P/'02_资产'/'角色'/'周砚'/'分件精修_v011'/'动漫基础拓扑参考.blend'
bpy.ops.wm.open_mainfile(filepath=str(SRC));sc=bpy.context.scene;body=bpy.data.objects['GEO_ZhouYan_连续人体'];rig=body.parent
rig.data.pose_position='REST';sc.frame_set(1);keys=body.data.shape_keys;action=keys.animation_data.action;slot=keys.animation_data.action_slot;keys.animation_data.action=None
for k in keys.key_blocks:
 if k.name.startswith('ACT_'):k.value=0
root=collection('ZHOUYAN_分件角色');skincol=collection('01_SKIN_皮肤',root);facecol=collection('02_FACE_五官表情',root);haircol=collection('03_HAIR_头发',root);clothcol=collection('04_COSTUME_服装',root);move(rig,root);move(body,skincol)
for ob in list(bpy.data.objects):
 if ob.name.startswith('ZY_Hair_') or ob.name.startswith('FACE_'):bpy.data.objects.remove(ob,do_unlink=True)
with bpy.data.libraries.load(str(REF),link=False) as (source,dest):dest.objects=['Face','Body','Hair001']
loaded={o.name:o for o in dest.objects if o}
def outline(ob,width):return BL.outline_hull(ob,thickness=width,color=rgb('382A26'),name='ZY_分件轮廓')
def transform(co,hair=False):
 a=np.array(co,dtype=np.float32,copy=True);x=a[:,0].copy()-.0005088;y=a[:,1].copy();z=a[:,2].copy()
 # The mature narrow eye shape is the baseline for all expressions.
 if not hair:
  ew=np.exp(-((abs(x)-.047)/.055)**4-((z-1.606)/.037)**4)*np.clip((y-.045)/.025,0,1)
  z=1.606+(z-1.606)*(1-.24*ew)
  # Avoid the narrow, childlike V chin of the unedited avatar.
  jaw=np.exp(-((z-1.530)/.045)**4);x=x*(1+.12*jaw)
  a[:,0]=-x*.75;a[:,1]=-y*.90-.030;a[:,2]=(z-1.606)*.91+1.520
 else:
  a[:,0]=-x*.66;a[:,1]=-y*.83-.029;a[:,2]=(z-1.606)*.75+1.520
  front=np.clip((y-.02)/.07,0,1)
  # Slightly lift the heaviest central fringe; keep a broken black silhouette.
  a[:,2]+=.018*np.exp(-(x/.06)**4-((z-1.61)/.07)**4)*front
 return a
def adapt(ob,name,col,hair=False):
 mw=ob.matrix_world.copy();original=np.array([list(mw@v.co) for v in ob.data.vertices],np.float32)
 shape_original=[]
 if ob.data.shape_keys:
  for k in ob.data.shape_keys.key_blocks:shape_original.append(np.array([list(mw@v.co) for v in k.data],np.float32))
 ob.parent=None;ob.matrix_world.identity()
 for mod in list(ob.modifiers):ob.modifiers.remove(mod)
 ob.vertex_groups.clear();ob.data.vertices.foreach_set('co',transform(original,hair).ravel())
 for k,co in zip(ob.data.shape_keys.key_blocks if ob.data.shape_keys else [],shape_original):k.data.foreach_set('co',transform(co,hair).ravel());k.value=0
 g=ob.vertex_groups.new(name='DEF-spine.006');g.add(list(range(len(ob.data.vertices))),1,'REPLACE');ob.parent=rig
 arm=ob.modifiers.new('角色头部骨骼','ARMATURE');arm.object=rig;arm.use_deform_preserve_volume=True
 move(ob,col);ob.name=name;ob.data.update();rest_attribute(ob)
 return ob
face=adapt(loaded['Face'],'FACE_动漫拓扑五官',facecol)
cap=adapt(loaded['Body'],'SKIN_后脑与颈部',skincol)
hair=adapt(loaded['Hair001'],'HAIR_分区黑色发束',haircol,True)
# Keep only the actual skin covering the back of the skull and the neck.
bm=bmesh.new();bm.from_mesh(cap.data)
kill=[f for f in bm.faces if f.material_index!=0 or f.calc_center_median().z<1.409]
bmesh.ops.delete(bm,geom=kill,context='FACES');loose=[v for v in bm.verts if not v.link_faces]
if loose:bmesh.ops.delete(bm,geom=loose,context='VERTS')
bm.to_mesh(cap.data);bm.free();cap.data.update();rest_attribute(cap)
keep=body.vertex_groups.new(name='ZY_改造头部覆盖区')
keep.add([v.index for v in body.data.vertices if v.co.z<1.406],1,'REPLACE')
mask=body.modifiers.new('ZY_替换旧通用头型','MASK');mask.vertex_group=keep.name
idx=list(body.modifiers).index(mask);sub=next(i for i,m in enumerate(body.modifiers) if m.type=='SUBSURF');body.modifiers.move(idx,sub)
skinmat=toon('SKIN_手绘肤色','E6B185','D39A76','A8755C');assign(body,skinmat)
def textured(mat,kind):
 image=next(n.image for n in mat.node_tree.nodes if n.type=='TEX_IMAGE' and n.image)
 nt=mat.node_tree;n=nt.nodes;l=nt.links;n.clear();out=n.new('ShaderNodeOutputMaterial');em=n.new('ShaderNodeEmission');tex=n.new('ShaderNodeTexImage');tex.image=image
 color=tex.outputs['Color']
 if kind=='skin':
  tint=n.new('ShaderNodeMixRGB');tint.blend_type='MULTIPLY';tint.inputs[0].default_value=1;tint.inputs[2].default_value=(*rgb('EBC49C'),1);l.new(color,tint.inputs[1]);color=tint.outputs[0]
  geo=n.new('ShaderNodeNewGeometry');dot=n.new('ShaderNodeVectorMath');dot.operation='DOT_PRODUCT';dot.inputs[1].default_value=tuple(Vector((-.6,-.75,.3)).normalized());l.new(geo.outputs['Normal'],dot.inputs[0])
  ramp=n.new('ShaderNodeValToRGB');r=ramp.color_ramp;r.interpolation='LINEAR';r.elements[0].position=.05;r.elements[0].color=(.66,.51,.43,1);r.elements[1].position=.50;r.elements[1].color=(1,1,1,1);e=r.elements.new(.22);e.color=(.86,.75,.65,1)
  l.new(dot.outputs['Value'],ramp.inputs[0]);mul=n.new('ShaderNodeMixRGB');mul.blend_type='MULTIPLY';mul.inputs[0].default_value=1;l.new(color,mul.inputs[1]);l.new(ramp.outputs[0],mul.inputs[2]);color=mul.outputs[0]
 elif kind=='iris':
  bw=n.new('ShaderNodeRGBToBW');l.new(color,bw.inputs[0]);ramp=n.new('ShaderNodeValToRGB');r=ramp.color_ramp
  r.elements[0].position=.02;r.elements[0].color=(*rgb('221B17'),1);r.elements[1].position=.65;r.elements[1].color=(*rgb('B28A58'),1);e=r.elements.new(.24);e.color=(*rgb('6B492C'),1);l.new(bw.outputs[0],ramp.inputs[0]);color=ramp.outputs[0]
 elif kind in ['line','brow']:
  color_node=n.new('ShaderNodeRGB');color_node.outputs[0].default_value=(*rgb('30231D' if kind=='brow' else '493026'),1);color=color_node.outputs[0]
 l.new(color,em.inputs[0])
 if kind in ['line','brow','highlight','iris','white','extra']:
  trans=n.new('ShaderNodeBsdfTransparent');mix=n.new('ShaderNodeMixShader');l.new(tex.outputs['Alpha'],mix.inputs[0]);l.new(trans.outputs[0],mix.inputs[1]);l.new(em.outputs[0],mix.inputs[2]);l.new(mix.outputs[0],out.inputs['Surface']);mat.surface_render_method='DITHERED'
 else:l.new(em.outputs[0],out.inputs['Surface'])
 for i,node in enumerate(n):node.location=((i%5)*240-600,-(i//5)*240)
 return mat
for m in face.data.materials:
 name=m.name
 kind='skin' if '_SKIN' in name else 'iris' if 'EyeIris' in name else 'highlight' if 'EyeHighlight' in name else 'white' if 'EyeWhite' in name else 'brow' if 'FaceBrow' in name else 'line' if ('Eyelash' in name or 'Eyeline' in name) else 'extra' if 'EyeExtra' in name else 'mouth'
 textured(m,kind);m.name='FACE_'+kind+'_'+m.name
assign(cap,skinmat)
assign(hair,toon('HAIR_暖黑手绘','3C3430','29282B','1B2028'));outline(hair,.00045)
outline(cap,.0004)
# Eye, mouth and brow parts retain their original real 3D expression deltas.
mapping={28:('ACT_A',1),29:('ACT_EI',.7),30:('ACT_U',1),31:('ACT_EI',.3),32:('ACT_O',1),13:('ACT_blink.L',1),12:('ACT_blink.R',1)}
fk=face.data.shape_keys
for index,(source,gain) in mapping.items():
 k=fk.key_blocks['target_'+str(index)];k.name='ZY_'+source+'_'+str(index);driver=k.driver_add('value').driver;driver.expression='min(1,max(0,face*'+str(gain)+'))'
 var=driver.variables.new();var.name='face';var.type='SINGLE_PROP';var.targets[0].id_type='KEY';var.targets[0].id=keys;var.targets[0].data_path='key_blocks["'+source+'"].value'
info=v011_clothes.build(body,rig,clothcol,outline)
keys.animation_data.action=action;keys.animation_data.action_slot=slot;rig.data.pose_position='POSE';sc.frame_set(1)
sc.render.resolution_x=sc.render.resolution_y=1000;sc.eevee.taa_render_samples=48
def camera(name,loc,target,scale):
 ob=bpy.data.objects.new(name,bpy.data.cameras.new(name));sc.collection.objects.link(ob);ob.location=loc;ob.rotation_euler=(Vector(target)-ob.location).to_track_quat('-Z','Y').to_euler();ob.data.type='ORTHO';ob.data.ortho_scale=scale;ob.data.clip_start=.01;return ob
cams=[('头肩三分之四',camera('V012_CAM_头肩三分之四',(.95,-3.6,1.56),(0,-.025,1.445),.63)),('头部正面',camera('V012_CAM_头部正面',(0,-4,1.54),(0,-.025,1.51),.43)),('头部侧面',camera('V012_CAM_头部侧面',(3.5,-.20,1.55),(0,-.025,1.51),.43)),('半身',bpy.data.objects['CAM_04_半身'])]
sc.name='周砚_分件角色造型工作台';sc.camera=cams[0][1]
file=ROOT/'周砚_皮肤头发服装分件_v012.blend';bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str(file),relative_remap=False)
for name,cam in cams:
 sc.camera=cam;sc.render.filepath=str(OUT/(name+'.png'));bpy.ops.render.render(write_still=True)
sc.camera=cams[0][1];bpy.ops.wm.save_as_mainfile(filepath=str(file),relative_remap=False)
report={'file':str(file),'costume':info,'source':'VRoid HairSample_Male (CC0), original MPFB body and original clothing development','pending':['head-neck seam must be welded before production','pose and expression visual review','art direction likeness review'],'status':'WORKING_CANDIDATE'}
(P/'07_检查'/'v012_分件重建.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8');print('RESULT '+json.dumps(report,ensure_ascii=False),flush=True)
