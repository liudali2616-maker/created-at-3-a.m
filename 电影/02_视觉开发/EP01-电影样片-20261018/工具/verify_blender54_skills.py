"""Exercise only the skill APIs needed by this production, in a separate file."""
import importlib
import json
import sys
from pathlib import Path

import bpy
from bpy_extras.anim_utils import action_get_channelbag_for_slot


ROOT = Path(__file__).resolve().parents[1]
CHECK = ROOT / "检查" / "Blender54-技能兼容验证"
SKILLS = Path(r"C:\Users\29207\.codex\skills")


def main():
    CHECK.mkdir(parents=True, exist_ok=True)
    modules = {}
    for skill, name in [
        ("blender-expert", "bx_audit"),
        ("blender-expert", "bx_review"),
        ("blender-rigging", "bx_rig"),
        ("blender-animation", "bx_anim"),
        ("blender-grease-pencil", "bx_gp"),
        ("blender-previs-storyboard", "bx_previs"),
        ("blender-lighting-rendering", "bx_light"),
    ]:
        sys.path.insert(0, str(SKILLS / skill / "scripts"))
        modules[name] = importlib.import_module(name)
    G = modules["bx_gp"]
    # This process starts from factory settings; the live user's file is untouched.
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    G.scene_2d(res=(480, 270), fps=24, frame_range=(1, 24),
               ortho_scale=4.0, background="#dad7d0", engine="BLENDER_WORKBENCH")
    obj = G.new_object("COMPAT_GP_only_not_a_character", layers=("Fills", "Lines"))
    obj["purpose"] = "API compatibility diagnostic only; not Zhou Yan animation"
    fill = G.material(obj, "Compat navy", fill="#354450")
    ink = G.material(obj, "Compat ink", stroke="#151f28")
    shape = [(-.5, 0, -.5), (.5, 0, -.5), (.4, 0, .4), (-.4, 0, .4)]
    for frame, scale in [(1, 1.0), (13, 1.2)]:
        pts = [(x * scale, y, z) for x, y, z in shape]
        G.add_shape(G.key(obj, "Fills", frame), pts, material=fill)
        G.add_stroke(G.key(obj, "Lines", frame), pts + [pts[0]], radius=.012,
                     material=ink)
    a = obj.data.layers["Fills"].get_frame_at(1).drawing
    b = obj.data.layers["Fills"].get_frame_at(13).drawing
    match = G.match(a, b)
    G.inbetween(obj, "Fills", 1, 13, frames=(5, 9), ease="EASE_IN_OUT")
    G.inbetween(obj, "Lines", 1, 13, frames=(5, 9), ease="EASE_IN_OUT")
    for frame, x in [(1, -.4), (9, 0), (17, .4), (24, .4)]:
        obj.location.x = x
        obj.keyframe_insert(data_path="location", frame=frame)
    ad = obj.animation_data
    curves = list(action_get_channelbag_for_slot(ad.action, ad.action_slot).fcurves)
    for curve in curves:
        for key in curve.keyframe_points:
            key.interpolation = "CONSTANT"
    bpy.context.scene.render.threads_mode = "FIXED"
    bpy.context.scene.render.threads = 2
    for frame in (1, 13):
        G.render_frame(str(CHECK / f"api-check-{frame:03d}.png"), frame)
    report = {
        "blender_version": bpy.app.version_string,
        "skill_source_commit": "2c03822b33152cebe2f8fce2dded39de4ad8265c",
        "imported_modules": list(modules),
        "drawing_match": match,
        "fcurve_count": len(curves),
        "gp_report": G.report(obj),
        "scope": "Module imports, GP fills/lines, data inbetweens, action slots, Workbench stills, save/reopen only.",
        "not_verified": ["Rigify production binding", "Full helper API surface", "Final character animation", "Final film rendering"],
    }
    bpy.context.scene.frame_set(1)
    obj_name = obj.name
    bpy.ops.wm.save_as_mainfile(filepath=str(CHECK / "blender54-api-check.blend"))
    bpy.ops.wm.open_mainfile(filepath=str(CHECK / "blender54-api-check.blend"))
    assert bpy.data.objects.get(obj_name) is not None
    report["saved_file_reopened"] = True
    (CHECK / "result.json").write_text(json.dumps(report, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    print("RESULT " + json.dumps(report, ensure_ascii=True, default=str))


if __name__ == "__main__":
    main()
