"""Refine the art-based rig with registered eyelids, jaw/corners and hand articulation."""
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_zhouyan_blender54 as B

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / "生产素材" / "面部原画-v2"
CHECK = ROOT / "检查" / "周砚-面部手势-v2"
CHECK.mkdir(parents=True, exist_ok=True)
RIG = "RIG_周砚_分层动作_v1"
OUTPUT = ROOT / "动画工程" / "周砚-面部手势精修-v2-Blender54.blend"


def ramp(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def loaded_image(path):
    image = bpy.data.images.load(str(path), check_existing=True)
    image.pack()
    return image


def add_clavicles(rig):
    B.R.activate(rig, "EDIT")
    bones = rig.data.edit_bones
    for side in ("R", "L"):
        arm = bones["CTRL_upper_arm." + side]
        clavicle = B.R.new_bone(bones, "CTRL_clavicle." + side,
            (1.1, arm.head.y, .15), arm.head.copy(), "CTRL_chest", deform=True, roll_z=(0, -1, 0))
        arm.use_connect = False
        arm.parent = clavicle
    B.R.activate(rig, "OBJECT")
    rig = bpy.data.objects[RIG]
    for pb in rig.pose.bones:
        pb.rotation_mode = "XYZ"
    torso = bpy.data.objects["ART_torso"]
    base = torso.vertex_groups["DEF_torso_base"]
    chest = torso.vertex_groups["CTRL_chest"]
    groups = {side: torso.vertex_groups.new(name="CTRL_clavicle." + side) for side in ("R", "L")}
    for v in torso.data.vertices:
        px = (v.co.x - 1.1) / .005 + 330
        py = 430 - (v.co.z + 1.25) / .005
        weights = {g.group: g.weight for g in v.groups}
        wc = weights.get(chest.index, 0)
        wr = .55 * math.exp(-((px - 110) / 90) ** 4 - ((py - 190) / 80) ** 4) * wc
        wl = .55 * math.exp(-((px - 550) / 90) ** 4 - ((py - 190) / 80) ** 4) * wc
        chest.add([v.index], max(0, wc - wr - wl), "REPLACE")
        groups["R"].add([v.index], wr, "REPLACE")
        groups["L"].add([v.index], wl, "REPLACE")
    return rig


def add_hand_controls(rig):
    old = bpy.data.objects["ART_forearm_hand_L"]
    collection = old.users_collection[0]
    bpy.data.objects.remove(old, do_unlink=True)
    elbow = rig.data.bones["CTRL_forearm.L"].head_local.copy()
    obj, pixels = B.image_mesh("ART_forearm_hand_L_v2", B.ART / "forearm_hand_L.png",
        B.point_map((1445, 893), (elbow.x, -.4, elbow.z), .0035, (1040, 565)),
        collection, 100, 92)
    B.bone_bind(obj, rig, "CTRL_forearm.L")
    obj.shape_key_add(name="Basis")
    for name in ("Thumb_release", "Fingers_relax"):
        key = obj.shape_key_add(name=name)
        key.value = 0
        pivot = (230, 191) if name == "Thumb_release" else (170, 210)
        for i, (x, y) in enumerate(pixels):
            if name == "Thumb_release":
                w = math.exp(-((x - 247) / 43) ** 6) * ramp(222, 133, y)
                angle = math.radians(6) * w
            else:
                w = ramp(198, 75, x) * math.exp(-((y - 172) / 82) ** 6)
                angle = math.radians(-4) * w
            dx, dy = x - pivot[0], y - pivot[1]
            rx = math.cos(angle) * dx - math.sin(angle) * dy
            ry = math.sin(angle) * dx + math.cos(angle) * dy
            key.data[i].co.x += (rx - dx) * .0035
            key.data[i].co.z -= (ry - dy) * .0035
    return obj.data.shape_keys


def add_face(rig):
    head = bpy.data.objects["ART_head"]
    face = head.data.shape_keys
    face.animation_data_clear()
    for key in face.key_blocks:
        key.value = 0
    jaw = head.shape_key_add(name="Jaw_open")
    jaw.value = 0
    basis = face.key_blocks["Basis"]
    for i, v in enumerate(basis.data):
        x = (v.co.x - 1.1) / .0036 + 890 - 625
        y = 508 - (v.co.z - .37) / .0036
        w = ramp(433, 508, y) * (1 - ramp(250, 330, x))
        jaw.data[i].co.z -= .033 * w
        jaw.data[i].co.x -= .004 * w
    material = head.data.materials[0]
    nt = material.node_tree
    original = next(n for n in nt.nodes if n.type == "TEX_IMAGE")
    original.image = loaded_image(ART / "head_underpaint_registered.png")
    closed = nt.nodes.new("ShaderNodeTexImage")
    closed.name = "Drawn_closed_eyelids"
    closed.image = loaded_image(ART / "head_blink_registered.png")
    mix = nt.nodes.new("ShaderNodeMixRGB")
    mix.blend_type = "MIX"
    blink = nt.nodes.new("ShaderNodeValue")
    blink.name = "DRAWN_BLINK"
    blink.outputs[0].default_value = 0
    emission = next(n for n in nt.nodes if n.type == "EMISSION")
    nt.links.new(original.outputs["Color"], mix.inputs[1])
    nt.links.new(closed.outputs["Color"], mix.inputs[2])
    nt.links.new(blink.outputs[0], mix.inputs[0])
    nt.links.new(mix.outputs[0], emission.inputs["Color"])
    # The generated detached head includes a small neck stub below the jaw.
    # Trim it in UV space so only the torso's continuous neck remains visible.
    shader_mix = next(n for n in nt.nodes if n.type == "MIX_SHADER")
    old_alpha = shader_mix.inputs[0].links[0].from_socket
    uv = nt.nodes.new("ShaderNodeTexCoord")
    split = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(uv.outputs["UV"], split.inputs[0])
    def math_node(operation, left, right):
        node = nt.nodes.new("ShaderNodeMath")
        node.operation = operation
        for index, value in enumerate((left, right)):
            if isinstance(value, (int, float)):
                node.inputs[index].default_value = value
            else:
                nt.links.new(value, node.inputs[index])
        return node.outputs[0]
    x = math_node("MULTIPLY", split.outputs["X"], 235)
    y = math_node("MULTIPLY", split.outputs["Y"], 565)
    distance = math_node("ADD", math_node("SUBTRACT", y, x), 10.5)
    feather = nt.nodes.new("ShaderNodeMapRange")
    feather.clamp = True
    feather.inputs["From Min"].default_value = -1.5
    feather.inputs["From Max"].default_value = 1.5
    nt.links.new(distance, feather.inputs["Value"])
    keep_ear = math_node("GREATER_THAN", split.outputs["X"], 300 / 470)
    neck_mask = math_node("MAXIMUM", feather.outputs[0], keep_ear)
    alpha = math_node("MULTIPLY", old_alpha, neck_mask)
    nt.links.new(alpha, shader_mix.inputs[0])
    mouths = []
    anchors = {"REST": (252, 286), "A": (248, 268), "EI": (231, 289),
               "O": (247, 217), "U": (245, 230), "MBP": (238, 238)}
    origin = Vector((.6428, -.235, .5356))
    for name, anchor in anchors.items():
        mouth, pixels = B.image_mesh("FACE_mouth_" + name, ART / ("mouth_" + name + ".png"),
            B.point_map(anchor, origin, .00072), head.users_collection[0], 36, 36)
        B.bone_bind(mouth, rig, "CTRL_head")
        mouth.shape_key_add(name="Basis")
        follow = mouth.shape_key_add(name="Jaw_follow")
        follow.value = 0
        for i, (x, y) in enumerate(pixels):
            w = ramp(anchor[1] - 3, anchor[1] + 85, y)
            follow.data[i].co.z -= .006 * w
        mouth["viseme"] = name
        mouth["usage"] = "Draft articulation control; final timings await an accepted voice take."
        mouths.append(mouth)
    return face, blink, mouths


def active_mouth(frame):
    # Control range inspection, deliberately independent of the rejected voice take.
    for a, b, name, jaw in [(25, 39, "A", .7), (39, 51, "EI", .22),
                             (51, 63, "O", .48), (63, 75, "U", .2),
                             (75, 85, "MBP", 0), (85, 99, "A", .56)]:
        if a <= frame < b:
            return name, jaw
    return "REST", 0


def main(sequence=False):
    scene = bpy.context.scene
    scene.name = "SH020_周砚_面部手势控制v2"
    rig = bpy.data.objects[RIG]
    rig.animation_data_clear()
    rig = add_clavicles(rig)
    torso = bpy.data.objects["ART_torso"]
    for vertex in torso.data.vertices:
        px = (vertex.co.x - 1.1) / .005 + 330
        py = 430 - (vertex.co.z + 1.25) / .005
        overlap = ramp(185, 80, py) * math.exp(-((px - 330) / 75) ** 8)
        vertex.co.z += .36 * overlap
    torso.data.update()
    hand = add_hand_controls(rig)
    face, blink, mouths = add_face(rig)
    scene.frame_end = 144
    scene.timeline_markers.clear()
    for f, label in [(1, "闭口观察"), (11, "原画眨眼"), (25, "A与下颌"), (39, "EI"),
                     (51, "O"), (63, "U"), (75, "闭合MBP"), (99, "收嘴等待"), (111, "眨眼收势")]:
        scene.timeline_markers.new(label, frame=f)
    for frame in list(range(1, 145, 2)) + [144]:
        up = ramp(21, 47, frame)
        settle = ramp(49, 67, frame)
        release = ramp(101, 139, frame)
        chest = .9 * up - .5 * release
        pb = rig.pose.bones
        values = {"CTRL_chest": -.9 * chest,
                  "CTRL_head": -1 + 2.3 * ramp(9, 23, frame) - .6 * release,
                  "CTRL_clavicle.L": 1.6 * ramp(25, 45, frame) - .7 * release,
                  "CTRL_clavicle.R": -.35 * up + .2 * release,
                  "CTRL_upper_arm.L": 2 * ramp(25, 49, frame) - .8 * release,
                  "CTRL_forearm.L": 26 - 32 * ramp(29, 53, frame) + 3 * settle + 19 * release}
        for name, degrees in values.items():
            pb[name].rotation_euler = (0, 0, math.radians(degrees))
            pb[name].keyframe_insert("rotation_euler", frame=frame, group=name)
        name, jaw = active_mouth(frame)
        values = {"Jaw_open": jaw, "Jaw_set": .25 * ramp(99, 117, frame),
                  "Brow_focus": .2 + .32 * ramp(31, 61, frame), "Eye_aim": ramp(5, 7, frame),
                  "Blink_test": .48 if frame in (9, 13, 109, 113) else 0}
        for key, value in values.items():
            face.key_blocks[key].value = value
            face.key_blocks[key].keyframe_insert("value", frame=frame, group="Face")
        blink.outputs[0].default_value = int(frame in (11, 111))
        blink.outputs[0].keyframe_insert("default_value", frame=frame)
        for mouth in mouths:
            hidden = mouth["viseme"] != name
            mouth.hide_render = mouth.hide_viewport = hidden
            mouth.keyframe_insert("hide_render", frame=frame)
            mouth.keyframe_insert("hide_viewport", frame=frame)
            mouth.data.shape_keys.key_blocks["Jaw_follow"].value = jaw
            mouth.data.shape_keys.key_blocks["Jaw_follow"].keyframe_insert("value", frame=frame)
        for key, value in {"Thumb_release": .6 * ramp(29, 49, frame) - .25 * release,
                           "Fingers_relax": .55 * ramp(35, 59, frame) - .4 * release}.items():
            hand.key_blocks[key].value = value
            hand.key_blocks[key].keyframe_insert("value", frame=frame)
    for idb in [rig, face, hand, blink.id_data] + mouths + [m.data.shape_keys for m in mouths]:
        B.A.set_interpolation(idb, "CONSTANT")
    tracked = []
    for frame in range(1, 145):
        scene.frame_set(frame)
        tracked.append((rig.pose.bones["CTRL_forearm.R"].tail - rig.pose.bones["CTRL_wrist_contact.R"].head).length)
    meshes = [o for o in bpy.data.objects if o.type == "MESH" and o.parent == rig]
    report = {"blender": bpy.app.version_string, "bones": len(rig.data.bones),
              "frames": 144, "fps": 24, "duration": 6.0,
              "packed_images": sum(bool(i.packed_file) for i in bpy.data.images),
              "visemes": [m["viseme"] for m in mouths], "drawn_blink": True,
              "jaw_and_lip_follow": True, "hand_shape_controls": list(hand.key_blocks.keys()),
              "right_wrist_contact_max_error": max(tracked),
              "unweighted_vertices": {o.name: sum(not v.groups for v in o.data.vertices) for o in meshes},
              "voice_locked": False, "phoneme_sync_verified": False,
              "scope": "Facial and hand control range inspection; no rejected voice take is attached.",
              "limitations": ["Thumb and finger group deformation, not a complete individual finger rig", "Camera remains fixed for control review", "Final dialogue and timing are not approved"]}
    (CHECK / "rig-report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    rig["test_scope"] = report["scope"]
    notes = bpy.data.texts.new("READ_ME_v2_面部手势")
    notes.write("面部、肩部与手势控制检查，6秒。\n新增绘制闭眼原画、六种口型、下颌及下唇随动、肩部骨骼、拇指与指群微动。\n此处口型逐项展示，不是通过验收的对白口型。首版配音被用户否定，没有混入本测试。\n")
    scene.frame_set(1)
    scene.render.resolution_x, scene.render.resolution_y = 1280, 720
    scene.render.resolution_percentage = 100
    bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT))
    if sequence:
        (CHECK / "sequence").mkdir(exist_ok=True)
        for frame in range(1, 145, 2):
            B.G.render_frame(str(CHECK / "sequence" / f"frame_{frame:04d}.png"), frame)
    else:
        for frame in (1, 11, 31, 55, 79, 137):
            B.G.render_frame(str(CHECK / f"review-{frame:03d}.png"), frame)
        wide = scene.camera
        close = wide.copy()
        close.data = wide.data.copy()
        close.name = "QA_face_closeup"
        scene.collection.objects.link(close)
        close.location.x, close.location.z = 1.06, .97
        close.data.ortho_scale = 2.65
        scene.camera = close
        scene.render.resolution_x = scene.render.resolution_y = 720
        for frame in (1, 11, 31, 55):
            B.G.render_frame(str(CHECK / f"face-{frame:03d}.png"), frame)
        scene.camera = wide
        scene.render.resolution_x, scene.render.resolution_y = 1280, 720
    print("RESULT " + json.dumps({"file": str(OUTPUT), "report": report}, ensure_ascii=True))


if __name__ == "__main__":
    main("--sequence" in sys.argv)
