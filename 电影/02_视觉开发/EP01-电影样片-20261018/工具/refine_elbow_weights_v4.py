import json
import sys
from pathlib import Path
import bpy

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"工具"))
import rebuild_anatomy_v4 as V

ob=bpy.data.objects["ART_V4_continuous_arm.L"]
collection=ob.users_collection[0]
bpy.data.objects.remove(ob,do_unlink=True)
ob,xy=V.create_part("ART_V4_continuous_arm.L",V.ART/"周砚-整体原画-v4.png",V.ARM_L,-.12,collection,step=3)
V.bind(ob,xy,bpy.data.objects["RIG_ZhouYan_V4"],lambda x,y:V.arm_weights("L",x,y))
scene=bpy.context.scene; scene.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=str(V.FILE))
V.B.G.render_frame(str(V.CHECK/"review-103.png"),103)
wide=scene.camera
close=wide.copy(); close.data=wide.data.copy(); scene.collection.objects.link(close)
close.name="QA_left_elbow_v4"; close.location.x=2.25; close.location.z=-1.1; close.data.ortho_scale=2.4
scene.camera=close
for frame in (1,103,139): V.B.G.render_frame(str(V.CHECK/f"elbow-{frame:03d}.png"),frame)
scene.camera=wide
print("RESULT "+json.dumps({"refined":"Left elbow uses a broad, explicit two-bone transition; palm has a separate distal blend."}))
