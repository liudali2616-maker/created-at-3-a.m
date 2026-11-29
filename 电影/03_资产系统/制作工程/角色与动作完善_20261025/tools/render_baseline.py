import bpy
import json
from pathlib import Path

ROOT = Path(r"G:\创作\凌晨三点\电影\03_资产系统\制作工程\角色与动作完善_20261025")
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT / "assets/source_v020_snapshot.blend"), copy=True)
sc = bpy.context.scene
sc.render.engine = "BLENDER_EEVEE"
sc.render.resolution_x = sc.render.resolution_y = 640
sc.render.resolution_percentage = 100
sc.eevee.taa_render_samples = 16
sc.render.image_settings.file_format = "PNG"
sc.render.film_transparent = False
bpy.context.view_layer.update()
files = []
for suffix, name in [("front", "V019_CAM_正面"), ("threequarter", "V019_CAM_四分之三"),
                     ("side", "V019_CAM_侧面")]:
    sc.camera = bpy.data.objects[name]
    sc.render.filepath = str(ROOT / "renders" / ("baseline_" + suffix + ".png"))
    bpy.ops.render.render(write_still=True)
    files.append(sc.render.filepath)
print(json.dumps({"renders": files, "baseline_only": True}))
