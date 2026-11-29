"""Targeted correction after the v008 pose renders, preserving its main mesh."""
import bpy,bmesh,pathlib,json,math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
P=pathlib.Path(__file__).resolve().parents[1]
SRC=P/'02_资产'/'角色'/'周砚'/'周砚_角色主资产_v008.blend'
DST=SRC.with_name('周砚_角色主资产_v009.blend')
bpy.ops.wm.open_mainfile(filepath=str(SRC));sc=bpy.context.scene
body=bpy.data.objects['GEO_ZhouYan_连续人体'];rig=bpy.data.objects['RIG_ZhouYan_3D'];key=body.data.shape_keys
action=key.animation_data.action;slot=key.animation_data.action_slot
key.animation_data.action=None;rig.data.pose_position='REST'
for k in key.key_blocks:
    if k.name.startswith('ACT_'):k.value=0
pants=bpy.data.objects['COSTUME_炭灰长裤'];bm=bmesh.new();bm.from_mesh(pants.data)
top={v for e in bm.edges if e.is_boundary for v in e.verts if v.co.z>.80}
assert len(top)>4
for v in top:v.co.z=.917
bm.to_mesh(pants.data);bm.free();pants.data.update()
# The brows are rigid ink over the forehead; eyelid displacement must never
# drag their individual samples. Only the matching brow channel raises them.
for side in [-1,1]:
    ob=bpy.data.objects['FACE_眉_'+str(side)];base=ob.data.shape_keys.key_blocks[0]
    for k in ob.data.shape_keys.key_blocks[1:]:
        for v,b in zip(k.data,base.data):v.co=b.co
        if k.name=='ACT_brow.'+('L' if side==1 else 'R'):
            for v in k.data:v.co.z+=.004
    ob.vertex_groups.clear();g=ob.vertex_groups.new(name='DEF-spine.006');g.add(list(range(len(ob.data.vertices))),1,'REPLACE')
# Smooth closed-lid ink is fitted to the actual closed 3D skin surface.
# Sample-wise nearest-vertex deltas had made a jagged closed-eye line.
key.key_blocks['ACT_blink.L'].value=1;key.key_blocks['ACT_blink.R'].value=1
for m in body.modifiers:
    if m.name=='ZY_轮廓墨线':m.show_viewport=False
bpy.context.view_layer.update();tree=BVHTree.FromObject(body,bpy.context.evaluated_depsgraph_get())
for side in [-1,1]:
    ob=bpy.data.objects['FACE_上眼线_'+str(side)];base=ob.data.shape_keys.key_blocks[0];n=len(base.data)//6
    for k in ob.data.shape_keys.key_blocks[1:]:
        for v,b in zip(k.data,base.data):v.co=b.co
    k=ob.data.shape_keys.key_blocks['ACT_blink.'+('L' if side==1 else 'R')]
    for j in range(n):
        t=j/(n-1);x=side*(.012+.038*t);z=1.514+.004*t-.005*math.sin(math.pi*t)
        hit,normal,idx,d=tree.ray_cast(Vector((x,-.4,z)),Vector((0,1,0)))
        assert hit is not None
        center=Vector((x,hit.y-.0006,z));oldcenter=sum((base.data[j*6+q].co for q in range(6)),Vector())/6
        for q in range(6):k.data[j*6+q].co=center+(base.data[j*6+q].co-oldcenter)
    ob.vertex_groups.clear();g=ob.vertex_groups.new(name='DEF-spine.006');g.add(list(range(len(ob.data.vertices))),1,'REPLACE')
for m in body.modifiers:
    if m.name=='ZY_轮廓墨线':m.show_viewport=True
key.animation_data.action=action;key.animation_data.action_slot=slot
rig.data.pose_position='POSE';sc.frame_set(1);sc.camera=bpy.data.objects['CAM_02_三分之四']
sc.render.resolution_x=sc.render.resolution_y=1080
out=P/'06_渲染'/'角色造型'/'v009';out.mkdir(parents=True,exist_ok=True)
for name,cam in [('threequarter','CAM_02_三分之四'),('front','CAM_01_正面'),('side','CAM_03_侧面'),('body','CAM_04_半身')]:
    sc.camera=bpy.data.objects[cam];sc.render.filepath=str(out/('周砚_'+name+'.png'));bpy.ops.render.render(write_still=True)
sc.camera=bpy.data.objects['CAM_02_三分之四'];bpy.ops.wm.save_as_mainfile(filepath=str(DST),relative_remap=False)
(P/'07_检查'/'针对性修正_v009.json').write_text(json.dumps({'source':str(SRC),'output':str(DST),'pants_waist_boundary_vertices':len(top),'brow_blink_coupling':'removed','closed_lid_ink':'analytic curve fitted to closed body surface','status':'POSE_RENDER_RECHECK_REQUIRED'},ensure_ascii=False,indent=2),encoding='utf-8')
print('REFINED '+str(DST),flush=True)
