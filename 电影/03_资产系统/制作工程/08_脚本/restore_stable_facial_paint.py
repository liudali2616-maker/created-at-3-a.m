"""Restore the less distorted pigment pass; keep later geometry changes."""
import bpy,pathlib,json
P=pathlib.Path(__file__).resolve().parent.parent
file=P/'02_资产/角色/周砚/在制/周砚_头部重建工作稿_v020.blend'
source=P/'02_资产/角色/周砚/头部定型研究_v018/周砚_按确认三视图校形_v018.blend'
bpy.ops.wm.open_mainfile(filepath=str(file));sc=bpy.context.scene;body=bpy.data.objects['SKIN_周砚_焊接连续人体']
with bpy.data.libraries.load(str(source),link=False) as (src,dst):dst.materials=['SKIN_v018_清晰肤色']
body.data.materials[0]=dst.materials[0]
for m in body.modifiers:
 if m.type=='SUBSURF':m.uv_smooth='PRESERVE_BOUNDARIES'
sc.camera=bpy.data.objects['V019_CAM_四分之三'];bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str(file),relative_remap=False)
out=P/'06_渲染/角色造型/当前头部工作稿'
for label,cam in [('正面','V019_CAM_正面'),('四分之三','V019_CAM_四分之三'),('侧面','V019_CAM_侧面')]:
 sc.camera=bpy.data.objects[cam];sc.render.filepath=str(out/(label+'.png'));bpy.ops.render.render(write_still=True)
sc.camera=bpy.data.objects['V019_CAM_四分之三'];bpy.ops.wm.save_as_mainfile(filepath=str(file),relative_remap=False)
print('RESULT '+json.dumps({'file':str(file),'art_status':'REWORK_NOT_APPROVED','remaining':'facial paint and model still require artistic rebuild'},ensure_ascii=False),flush=True)
