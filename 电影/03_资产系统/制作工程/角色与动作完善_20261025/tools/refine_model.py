"""Candidate-only face material repair and asymmetrical hair, run through MCP."""
import bpy, math, json, sys
from pathlib import Path
import numpy as np
from mathutils import Vector

ROOT=Path(r"G:\创作\凌晨三点\电影\03_资产系统\制作工程\角色与动作完善_20261025")
sys.path.insert(0,str(ROOT.parent/'08_脚本'))
import v011_core as C
bpy.ops.wm.open_mainfile(filepath=str(ROOT/'assets/source_v020_snapshot.blend'),load_ui=False,use_scripts=False)
sc=bpy.context.scene
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'assets/周砚_造型与动作候选_v021.blend'))
body=bpy.data.objects['SKIN_周砚_焊接连续人体']; face=bpy.data.objects['FACE_动漫拓扑五官']; rig=body.parent
rig.data.pose_position='REST'
for ob in [rig,body.data.shape_keys]:
    if ob.animation_data:
        ob.animation_data.action=None
        for t in ob.animation_data.nla_tracks:t.mute=True
for k in body.data.shape_keys.key_blocks:
    if k.name.startswith('ACT_'):k.value=0

skin=C.toon('V021_SKIN_稳定色块','E5B58E','D6A17F','B47E62')
body.data.materials[0]=skin
for mod in body.modifiers:
    if mod.type=='SOLIDIFY':mod.show_render=False;mod.show_viewport=False

# Restore native, expression-following eyes and brows instead of projecting the
# frontal guide onto eyelids. The imported object remains unlinked and is removed.
ref=ROOT.parent/'02_资产/角色/周砚/分件精修_v011/动漫基础拓扑参考.blend'
with bpy.data.libraries.load(str(ref),link=False) as (src,dst):dst.objects=['Face']
ref_face=dst.objects[0]
original_slots=[m.name for m in ref_face.data.materials]
face.data.materials.clear()
for idx,old in enumerate(ref_face.data.materials):
    m=old.copy();m.name='V021_FACE_'+old.name
    image=next((n.image for n in m.node_tree.nodes if n.type=='TEX_IMAGE' and n.image),None)
    nt=m.node_tree;nt.nodes.clear();n=nt.nodes;l=nt.links
    out=n.new('ShaderNodeOutputMaterial');em=n.new('ShaderNodeEmission')
    tex=n.new('ShaderNodeTexImage');tex.image=image
    uv=n.new('ShaderNodeUVMap');uv.uv_map=next(u.name for u in face.data.uv_layers if u.name!='ZY_FACIAL_PAINT')
    l.new(uv.outputs['UV'],tex.inputs['Vector'])
    color=tex.outputs['Color']
    if any(s in old.name for s in ('FaceBrow','Eyeline','Eyelash')):
        rgb=n.new('ShaderNodeRGB');rgb.outputs[0].default_value=(*C.rgb('292725'),1);color=rgb.outputs[0]
    elif 'EyeIris' in old.name:
        bw=n.new('ShaderNodeRGBToBW');l.new(color,bw.inputs[0]);r=n.new('ShaderNodeValToRGB')
        r.color_ramp.elements[0].position=.08;r.color_ramp.elements[0].color=(*C.rgb('282321'),1)
        r.color_ramp.elements[1].position=.7;r.color_ramp.elements[1].color=(*C.rgb('A08058'),1)
        e=r.color_ramp.elements.new(.35);e.color=(*C.rgb('63513C'),1)
        l.new(bw.outputs[0],r.inputs[0]);color=r.outputs[0]
    l.new(color,em.inputs[0])
    trans=n.new('ShaderNodeBsdfTransparent');mix=n.new('ShaderNodeMixShader')
    l.new(tex.outputs['Alpha'],mix.inputs[0]);l.new(trans.outputs[0],mix.inputs[1]);l.new(em.outputs[0],mix.inputs[2]);l.new(mix.outputs[0],out.inputs['Surface'])
    m.surface_render_method='DITHERED';face.data.materials.append(m)
    m['provenance']='Existing CC0 HairSample Male native textures, no frontal projection'
bpy.data.objects.remove(ref_face,do_unlink=True)

def fit(co):
    a=np.asarray(co,dtype=np.float32).copy();x,y,z=a[:,0].copy(),a[:,1].copy(),a[:,2].copy()
    front=np.clip((-.035-y)/.04,0,1)
    jaw=np.exp(-((z-1.438)/.023)**4)*front
    a[:,0]=x*(1-.075*jaw)
    # Reduce the hollow between lower lip and chin in profile.
    a[:,1]-=.0018*np.exp(-((z-1.443)/.008)**2)*np.exp(-(x/.024)**4)*front
    ear=np.clip((abs(x)-.072)/.019,0,1)*np.exp(-((z-1.522)/.036)**4)
    a[:,0]*=(1-.065*ear)
    return a
for ob in [body,face]:
    blocks=ob.data.shape_keys.key_blocks
    for k in blocks:
        co=np.empty(len(k.data)*3,np.float32);k.data.foreach_get('co',co)
        k.data.foreach_set('co',fit(co.reshape(-1,3)).ravel())
    co=np.empty(len(blocks[0].data)*3,np.float32);blocks[0].data.foreach_get('co',co)
    ob.data.vertices.foreach_set('co',co);ob.data.update();C.rest_attribute(ob)

# Existing eye surfaces had sunk into the remodeled skin. Match their depth to
# the skin at the same x/z instead of hiding this with a painted eye.
skin_co=np.array([v.co[:] for v in body.data.vertices],np.float32)
eye_vertices={vi for p in face.data.polygons if p.material_index in {0,2,3,4,6,7,8} for vi in p.vertices}
eye_offsets={}
for vi in eye_vertices:
    p=face.data.vertices[vi].co
    nearest=np.argmin((skin_co[:,0]-p.x)**2+(skin_co[:,2]-p.z)**2+
                     np.where(skin_co[:,1]<-.05,0,100))
    target_y=float(skin_co[nearest,1])-.0015
    eye_offsets[vi]=min(0,target_y-p.y)
for k in face.data.shape_keys.key_blocks:
    for vi,dy in eye_offsets.items():k.data[vi].co.y+=dy
for vi,dy in eye_offsets.items():face.data.vertices[vi].co.y+=dy
face.data.update();C.rest_attribute(face)

# Keep the complete old hair as a hidden edit reference inside the candidate.
old_hair=bpy.data.collections['03_HAIR_头发']
old_hair.hide_render=True;old_hair.hide_viewport=True
hair=C.collection('V021_HAIR_非对称分区')
dark=C.toon('V021_HAIR_墨黑','383532','292A2B','1C2228')
soft=C.toon('V021_HAIR_灰黑','403B35','30302E','22272B')
cap0=bpy.data.objects['HAIR_v019_发型体积大形']
cap=cap0.copy();cap.data=cap0.data.copy();cap.name='V021_HAIR_发型体积';hair.objects.link(cap)
cap.hide_render=False;cap.hide_viewport=False;cap.data.materials[0]=dark
for v in cap.data.vertices:
    v.co.x*=.97;v.co.y=-.012+(v.co.y+.012)*.95
cap['candidate_stage']='V021'
for ob in [cap]:C.rest_attribute(ob)
tips=[(-.085,1.526),(-.073,1.540),(-.060,1.557),(-.049,1.572),(-.036,1.545),
      (-.023,1.558),(-.010,1.590),(.008,1.602),(.027,1.552),(.043,1.536),(.060,1.543),(.076,1.522)]
for j,(x,z) in enumerate(tips):
    root=.012+x*.45
    points=[(root,-.042,1.652),(x*.6-.006,-.110,1.642),
            (x-.010,-.150,1.601),(x,-.147+.033*(abs(x)/.085)**2,z)]
    o=C.guide('V021_HAIR_额前_%02d'%j,points,.010 if j%3 else .014,.0011,soft if j%5==0 else dark,hair,rig,segments=20)
    o['candidate_stage']='V021'
for s in [-1,1]:
    for j in range(6):
        phi=(-.25+j*.38) if s==1 else math.pi+.25-j*.38
        def p(t,out=0):
            return Vector(((.091+out)*math.sin(t)*math.cos(phi),-.012+(.108+out)*math.sin(t)*math.sin(phi),1.572+.090*math.cos(t)))
        points=[p(.8),p(1.05,.002),p(1.45,.005),p(1.95,.009)]
        if j<2:points[-1].z=1.510+j*.014
        C.guide('V021_HAIR_侧后_%s_%s'%(s,j),points,.011,.0013,dark,hair,rig)
for source in list(old_hair.objects):
    if source.type!='MESH' or not source.name.startswith('HAIR_v019_顶区层次'):continue
    o=source.copy();o.data=source.data.copy();o.name='V021_'+source.name
    hair.objects.link(o);o.hide_render=False;o.hide_viewport=False
    o.data.materials[0]=dark;C.rest_attribute(o)

# A small pigment line follows rest coordinates through the existing mouth
# shape keys. It is attached to the skin and contains no reference image.
nt=skin.node_tree;n=nt.nodes;l=nt.links
em=next(x for x in n if x.type=='EMISSION');base=em.inputs[0].links[0].from_socket
a=n.new('ShaderNodeAttribute');a.attribute_name='ZY_rest'
xyz=n.new('ShaderNodeSeparateXYZ');l.new(a.outputs['Vector'],xyz.inputs[0])
def mn(op,x,y):
    k=n.new('ShaderNodeMath');k.operation=op
    for idx,v in enumerate([x,y]):
        if hasattr(v,'is_output'):l.new(v,k.inputs[idx])
        else:k.inputs[idx].default_value=v
    return k.outputs[0]
xabs=mn('ABSOLUTE',xyz.outputs['X'],0)
zdist=mn('ABSOLUTE',mn('SUBTRACT',xyz.outputs['Z'],1.464),0)
mask=mn('MULTIPLY',mn('LESS_THAN',xabs,.021),mn('LESS_THAN',zdist,.00060))
mask=mn('MULTIPLY',mask,mn('LESS_THAN',xyz.outputs['Y'],-.080))
mix=n.new('ShaderNodeMixRGB');l.new(mask,mix.inputs[0]);l.new(base,mix.inputs[1]);mix.inputs[2].default_value=(*C.rgb('88634E'),1);l.new(mix.outputs[0],em.inputs[0])

sc.name='周砚_造型与动作候选_v021_待美术验收'
sc.render.engine='BLENDER_EEVEE';sc.eevee.taa_render_samples=16
sc.render.resolution_x=sc.render.resolution_y=640;sc.render.resolution_percentage=100
sc.render.image_settings.file_format='PNG';sc.view_settings.view_transform='Standard';sc.view_settings.look='None'
bpy.context.view_layer.update()
for suffix,name in [('front','V019_CAM_正面'),('threequarter','V019_CAM_四分之三'),('side','V019_CAM_侧面')]:
    sc.camera=bpy.data.objects[name];sc.render.filepath=str(ROOT/'renders'/('zhouyan_v021_'+suffix+'.png'))
    bpy.ops.render.render(write_still=True)
sc.camera=bpy.data.objects['V019_CAM_四分之三']
for t in bpy.data.texts:t.use_module=False
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'assets/周砚_造型与动作候选_v021.blend'))
report={'status':'MODEL_CANDIDATE_REQUIRES_VISUAL_REVIEW','restored_face_slots':original_slots,
        'new_hair_meshes':len(hair.objects),'reference_projection_removed':True,
        'source_modified':False,'full_animation_checked':False}
(ROOT/'checks/zhouyan_model_stage.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(report,ensure_ascii=False))
