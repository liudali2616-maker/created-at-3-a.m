"""Reopen the native asset; inspect weights/topology and render acting samples.
This is a limited technical check, not a character-design approval.
"""
import bpy, pathlib, json, math
from mathutils import Vector
from mathutils.kdtree import KDTree
P=pathlib.Path(__file__).resolve().parents[1]
SRC=P/'02_资产'/'角色'/'周砚'/'周砚_角色主资产_v010.blend'
OUT=P/'06_渲染'/'动作检查'/'v010';OUT.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(SRC))
sc=bpy.context.scene;body=bpy.data.objects['GEO_ZhouYan_连续人体'];rig=bpy.data.objects['RIG_ZhouYan_3D']
def curves(action):
    return [f for layer in action.layers for strip in layer.strips for bag in strip.channelbags for f in bag.fcurves]
face_actions=[a for a in bpy.data.actions if any('key_blocks["ACT_' in f.data_path for f in curves(a))]
assert len(face_actions)==1, [a.name for a in face_actions]
face_action=face_actions[0];key=body.data.shape_keys
key.animation_data_create();key.animation_data.action=face_action
slots=[s for s in face_action.slots if s.target_id_type=='KEY']
assert len(slots)==1
key.animation_data.action_slot=slots[0]
key.animation_data.action.use_fake_user=True
report={'native':str(SRC),'version':bpy.app.version_string,'face_action':face_action.name,'checks':{},'samples':[]}
dn={b.name for b in rig.data.bones if b.use_deform}
for ob in sc.objects:
    if ob.type!='MESH' or ob.parent!=rig:continue
    used={v for f in ob.data.polygons for v in f.vertices}
    if ob==body:
        bi=body.vertex_groups['body'].index
        used={v.index for v in body.data.vertices if v.index in used and any(g.group==bi and g.weight>.5 for g in v.groups)}
    if not used:continue
    names={g.index:g.name for g in ob.vertex_groups};zero=0;maxdev=0
    for v in ob.data.vertices:
        if v.index not in used:continue
        total=sum(g.weight for g in v.groups if names[g.group] in dn)
        zero+=total<1e-7;maxdev=max(maxdev,abs(total-1))
    report['checks'][ob.name]={'surface_vertices':len(used),'unweighted':zero,'max_def_weight_sum_error':maxdev}
    assert zero==0,(ob.name,zero)
    assert maxdev<1e-4,(ob.name,maxdev)
# Shared topology, rather than overlapping pieces, links the visible anatomy.
idx=body.vertex_groups['body'].index
skin={v.index for v in body.data.vertices if any(g.group==idx and g.weight>.5 for g in v.groups)}
adj={i:[] for i in skin}
for e in body.data.edges:
    a,b=e.vertices
    if a in skin and b in skin:adj[a].append(b);adj[b].append(a)
component={};sizes=[]
for start in skin:
    if start in component:continue
    ci=len(sizes);pending=[start];count=0;component[start]=ci
    while pending:
        i=pending.pop();count+=1
        for j in adj[i]:
            if j not in component:component[j]=ci;pending.append(j)
    sizes.append(count)
kd=KDTree(len(skin))
for i in skin:kd.insert(body.data.vertices[i].co,i)
kd.balance()
points={'head':(0,-.10,1.53),'neck':(0,-.035,1.40),'torso':(0,-.06,1.23)}
for side in ['L','R']:
    for part in ['upper_arm','forearm','hand']:
        b=rig.data.bones.get('DEF-'+part+'.'+side)
        if b:points[part+'.'+side]=b.head_local.lerp(b.tail_local,.5)
landmarks={name:{'vertex':kd.find(Vector(p))[1],'component':component[kd.find(Vector(p))[1]]} for name,p in points.items()}
assert len({v['component'] for v in landmarks.values()})==1,landmarks
report['topology']={'skin_vertices':len(skin),'components':sizes,'landmark_components':landmarks,'head_neck_torso_arms_hands_same_component':True}
report['old_cutout_objects']=[o.name for o in sc.objects if o.name.startswith('ART_')]
assert not report['old_cutout_objects']
sc.render.resolution_x=900;sc.render.resolution_y=900
def render(name,frame,cam):
    sc.frame_set(frame);sc.camera=bpy.data.objects[cam];bpy.context.view_layer.update()
    sc.render.filepath=str(OUT/(name+'.png'));bpy.ops.render.render(write_still=True)
    report['samples'].append({'image':str(OUT/(name+'.png')),'frame':frame,'face':{k.name:round(k.value,4) for k in key.key_blocks if k.name.startswith('ACT_')}})
render('01_陈述与手势',31,'CAM_04_半身')
render('02_追问与转头',101,'CAM_04_半身')
key.animation_data.action=None
for k in key.key_blocks:
    if k.name.startswith('ACT_'):k.value=0
key.key_blocks['ACT_blink.L'].value=1;key.key_blocks['ACT_blink.R'].value=1
render('03_双眼闭合',1,'CAM_02_三分之四')
# Inspect a flexed elbow with the real garment, then restore the acting action.
render('04_闭眼侧面',1,'CAM_03_侧面')
key.animation_data.action=face_action;key.animation_data.action_slot=slots[0]
sc.frame_set(1);sc.camera=bpy.data.objects['CAM_02_三分之四'];sc.render.resolution_x=sc.render.resolution_y=1080
bpy.context.view_layer.update()
report['invalid_face_drivers']=[{'object':o.name,'path':f.data_path} for o in sc.objects if o.type=='MESH' and o.data.shape_keys and o.data.shape_keys.animation_data for f in o.data.shape_keys.animation_data.drivers if not f.driver.is_valid]
assert not report['invalid_face_drivers']
report['audio']=[{'filepath':s.sound.filepath,'exists':pathlib.Path(bpy.path.abspath(s.sound.filepath)).exists(),'packed':s.sound.packed_file is not None} for s in sc.sequence_editor.strips_all if s.type=='SOUND'] if sc.sequence_editor else []
assert report['audio'] and all(a['exists'] or a['packed'] for a in report['audio'])
report['status']='TECHNICAL_SAMPLE_CHECKED_VISUAL_REVIEW_REQUIRED'
report['limits']=['Only four acting/eye frames sampled; no full-range deformation approval.','Visual likeness and hand-drawn quality remain unapproved.','GUI rig panel and live currently-open Blender scene not verified.']
bpy.ops.wm.save_as_mainfile(filepath=str(SRC),relative_remap=False)
(P/'07_检查'/'角色结构与动作检查_v010.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print('RESULT '+json.dumps({'status':report['status'],'report':str(P/'07_检查'/'角色结构与动作检查_v010.json')},ensure_ascii=False),flush=True)
