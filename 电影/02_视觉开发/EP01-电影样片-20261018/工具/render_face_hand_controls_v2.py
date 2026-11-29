"""Render the saved facial/hand control review, independent of rejected dialogue."""
import json
import sys
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "工具"))
import build_zhouyan_blender54 as B

scene = bpy.context.scene
assert bpy.app.version[:2] == (5, 4)
assert scene.frame_end == 144
assert len(bpy.data.objects["RIG_周砚_分层动作_v1"].data.bones) == 11
out = ROOT / "检查" / "周砚-面部手势-v2" / "sequence"
out.mkdir(parents=True, exist_ok=True)
for frame in range(1, 145, 2):
    B.G.render_frame(str(out / f"frame_{frame:04d}.png"), frame)
(out.parent / "sequence-result.json").write_text(json.dumps({"source": bpy.data.filepath,
    "frames_rendered": 72, "frame_step": 2, "fps": 24, "intended_duration": 6,
    "review_type": "Silent control-range review; not dialogue sync or a finished shot"},
    ensure_ascii=False, indent=2), encoding="utf-8")
print("RESULT " + json.dumps({"frames": 72, "out": str(out)}, ensure_ascii=True))
