import bpy, json
from pathlib import Path
from mathutils import Vector
ROOT=Path(r"G:\创作\凌晨三点\电影\03_资产系统\制作工程\角色与动作完善_20261025")
bpy.context.view_layer.update()
body=bpy.data.objects['SKIN_周砚_焊接连续人体']; face=bpy.data.objects['FACE_动漫拓扑五官']; rig=body.parent
def bounds(ob):
    v=[ob.matrix_world@x.co for x in ob.data.vertices]
    return [[min(p[i] for p in v),max(p[i] for p in v)] for i in range(3)]
report={'objects':[{'name':o.name,'bounds':bounds(o),'modifiers':[(m.name,m.type,m.show_render) for m in o.modifiers],
                   'materials':[(i,m.name) for i,m in enumerate(o.data.materials) if m],
                   'facecounts':{str(i):sum(p.material_index==i for p in o.data.polygons) for i in range(len(o.data.materials))}}
                   for o in [body,face]],
        'bones':{n:{'head':list(rig.data.bones[n].head_local),'tail':list(rig.data.bones[n].tail_local),
                    'rotation_mode':rig.pose.bones[n].rotation_mode,'props':{k:str(rig.pose.bones[n][k]) for k in rig.pose.bones[n].keys()}}
                 for n in ['root','torso','hips','chest','head','neck','upper_arm_fk.L','forearm_fk.L','hand_fk.L','upper_arm_parent.L','thigh_parent.L']},
        'meshes':[(o.name,len(o.data.vertices),o.hide_render,[c.name for c in o.users_collection]) for o in bpy.data.objects if o.type=='MESH' and not o.name.startswith(('WGT','HAIR'))],
        'images':[(i.name,i.size[:]) for i in bpy.data.images],
        'ref_materials':[]}
ref=ROOT.parent/'02_资产/角色/周砚/分件精修_v011/动漫基础拓扑参考.blend'
with bpy.data.libraries.load(str(ref),link=False) as (src,dst):
    report['ref_materials']=list(src.materials)
(ROOT/'checks/geometry_detail.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(report,ensure_ascii=False))
