import bpy,sys,json
from pathlib import Path
P=Path(r"G:\创作\凌晨三点\电影\03_资产系统\制作工程\角色与动作完善_20261025")
sys.path.insert(0,str(P/'tools'));sys.path.insert(0,str(P.parent/'08_脚本'))
import native_face
import importlib;importlib.reload(native_face)
body=bpy.data.objects['SKIN_周砚_焊接连续人体'];rig=body.parent
bpy.data.objects['FACE_动漫拓扑五官'].hide_render=True
bpy.data.objects['FACE_动漫拓扑五官'].hide_viewport=True
old=bpy.data.collections.get('V021_FACE_原生眉眼')
if old:
 for o in list(old.objects):bpy.data.objects.remove(o,do_unlink=True)
 bpy.data.collections.remove(old)
col=native_face.make(body,rig)
sc=bpy.context.scene
for label,name in [('front','V019_CAM_正面'),('threequarter','V019_CAM_四分之三'),('side','V019_CAM_侧面')]:
 sc.camera=bpy.data.objects[name];sc.render.filepath=str(P/'renders'/('zhouyan_v021_'+label+'.png'));bpy.ops.render.render(write_still=True)
sc.camera=bpy.data.objects['V019_CAM_四分之三']
bpy.ops.wm.save_as_mainfile(filepath=str(P/'assets/周砚_造型与动作候选_v021.blend'))
print(json.dumps({'native_eye_objects':len(col.objects),'old_projected_eye_geometry_hidden':True}))
