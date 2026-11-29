import bpy,json
from pathlib import Path
P=Path(r"G:\创作\凌晨三点\电影\03_资产系统\制作工程\角色与动作完善_20261025")
result={}
for name in ['FACE_动漫拓扑五官','SKIN_周砚_焊接连续人体']:
 o=bpy.data.objects[name];keys=o.data.shape_keys
 result[name]={'nonzero':[(k.name,k.value,k.mute) for k in keys.key_blocks if k.value!=0],
               'uv':[(u.name,u.active_render) for u in o.data.uv_layers],
               'materials':[m.name for m in o.data.materials],
               'drivers':[(d.data_path,d.is_valid,d.driver.expression,[(v.name,str(v.targets[0].id),v.targets[0].data_path) for v in d.driver.variables]) for d in keys.animation_data.drivers] if keys.animation_data else [],
               'modifiers':[(m.name,m.type) for m in o.modifiers]}
(P/'checks/face_state.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(result,ensure_ascii=False))
