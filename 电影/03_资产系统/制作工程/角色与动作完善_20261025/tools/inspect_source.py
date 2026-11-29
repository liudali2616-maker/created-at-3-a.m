"""Read-only inspection, submitted through execute_blender_code over MCP."""
import bpy
import json
from pathlib import Path

ROOT = Path(r"G:\创作\凌晨三点\电影\03_资产系统\制作工程")
source = ROOT / "02_资产/角色/周砚/在制/周砚_头部重建工作稿_v020.blend"
bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=False, use_scripts=False)
result = {
    "blender": bpy.app.version_string, "source": str(source),
    "scene": bpy.context.scene.name, "frame": bpy.context.scene.frame_current,
    "cameras": [{"name": o.name, "location": list(o.location),
                 "rotation": list(o.rotation_euler), "ortho": o.data.ortho_scale}
                for o in bpy.data.objects if o.type == "CAMERA"],
    "meshes": [{"name": o.name, "vertices": len(o.data.vertices),
                "dimensions": list(o.dimensions), "parent": o.parent.name if o.parent else None,
                "materials": [m.name for m in o.data.materials if m],
                "shapes": [k.name for k in o.data.shape_keys.key_blocks] if o.data.shape_keys else []}
               for o in bpy.data.objects if o.type == "MESH" and
               any(t in o.name for t in ("SKIN", "FACE", "外套", "眼", "头发", "发帽"))][:45],
    "rigs": [{"name": o.name, "pose": o.data.pose_position,
              "props": {k: str(o[k]) for k in o.keys()},
              "bones": [b.name for b in o.pose.bones if not b.name.startswith(("MCH-", "ORG-", "DEF-"))]}
             for o in bpy.data.objects if o.type == "ARMATURE"],
    "actions": [{"name": a.name, "range": list(a.frame_range)} for a in bpy.data.actions],
    "collections": [c.name for c in bpy.data.collections],
}
(ROOT / "角色与动作完善_20261025/checks/source_scene.json").write_text(
    json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8"
)
print(json.dumps(result, ensure_ascii=False))
