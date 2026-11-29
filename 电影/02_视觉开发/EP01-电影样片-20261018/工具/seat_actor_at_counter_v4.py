import sys
from pathlib import Path
import bpy
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"工具"))
import rebuild_anatomy_v4 as V
rig=bpy.data.objects["RIG_ZhouYan_V4"]
rig.location.z=-.07
bpy.context.scene.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=str(V.FILE))
V.B.G.render_frame(str(V.CHECK/"review-103.png"),103)
print("RESULT actor stage Z=-0.07; the waist and elbow settle behind the reused counter edge")
