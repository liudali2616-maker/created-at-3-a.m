import bpy,pathlib,json,shutil
from mathutils import Vector
P=pathlib.Path(__file__).resolve().parents[1];SRC=pathlib.Path(r'E:\AI_Train\VRoid_CC0_Components\hairsample_male\HairSample_Male.vrm')
GLB=SRC.with_suffix('.glb')
if not GLB.exists():shutil.copy2(SRC,GLB)
bpy.ops.import_scene.gltf(filepath=str(GLB),merge_vertices=False,import_shading='NORMALS',bone_heuristic='BLENDER')
bpy.context.view_layer.update();report={'blender':bpy.app.version_string,'objects':[]}
for ob in bpy.context.scene.objects:
    d={'name':ob.name,'type':ob.type,'parent':ob.parent.name if ob.parent else None}
    if ob.type=='MESH':
        vs=[ob.matrix_world@v.co for v in ob.data.vertices];d.update({'verts':len(vs),'bounds':[[min(v[i] for v in vs),max(v[i] for v in vs)] for i in range(3)],'materials':[m.name for m in ob.data.materials],'keys':[k.name for k in ob.data.shape_keys.key_blocks] if ob.data.shape_keys else []})
    if ob.type=='ARMATURE':d['bones']=[{'name':b.name,'head':list(b.head_local),'tail':list(b.tail_local)} for b in ob.data.bones]
    report['objects'].append(d)
OUT=P/'02_资产'/'角色'/'周砚'/'分件精修_v011';OUT.mkdir(exist_ok=True)
bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'动漫基础拓扑参考.blend'))
(P/'07_检查'/'动漫基础拓扑参考.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print('RESULT '+json.dumps(report,ensure_ascii=False),flush=True)
