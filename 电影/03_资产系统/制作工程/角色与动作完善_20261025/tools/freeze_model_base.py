import bpy,json
from pathlib import Path
P=Path(r"G:\创作\凌晨三点\电影\03_资产系统\制作工程\角色与动作完善_20261025")
bpy.ops.wm.save_as_mainfile(filepath=str(P/'assets/周砚_造型基底_v021.blend'),copy=True)
print(json.dumps({'model_base_frozen':True}))
