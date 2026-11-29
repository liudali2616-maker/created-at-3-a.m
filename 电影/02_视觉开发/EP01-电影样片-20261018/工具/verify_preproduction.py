"""Read back the saved project and render a packed image reference on CPU."""
from pathlib import Path
import json
import bpy

root = Path(__file__).resolve().parents[1]
scene = bpy.data.scenes["02_ART_前倾追问"]
bpy.context.window.scene = scene
images = [image for image in bpy.data.images if image.source == "FILE"]
expected_images = 5 if "-v2-手绘" in bpy.data.filepath else 4
assert len(images) == expected_images
assert all(image.packed_file is not None for image in images)
assert all(image.size[0] > 0 and image.size[1] > 0 for image in images)
assert len([obj for obj in bpy.data.scenes["00_LAYOUT_摄影空间草模"].objects if obj.type == "CAMERA"]) == 3
scene.render.resolution_x = 640
scene.render.resolution_y = 360
scene.render.resolution_percentage = 100
scene.render.threads_mode = "FIXED"
scene.render.threads = 2
scene.cycles.device = "CPU"
scene.cycles.samples = 1
scene.render.filepath = str(root / "检查" / "美术参考-工程回读.png")
bpy.ops.render.render(write_still=True)
report = {
    "opened_project": bpy.data.filepath,
    "saved_project_reopened": True,
    "packed_images": [{"name": image.name, "size": list(image.size)} for image in images],
    "layout_cameras": 3,
    "reference_render": scene.render.filepath,
    "render_device": "CPU",
    "threads": 2,
    "production_animation_verified": False,
}
(root / "检查" / "Blender-工程回读.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
print("SAVED_PROJECT_READBACK_OK")
