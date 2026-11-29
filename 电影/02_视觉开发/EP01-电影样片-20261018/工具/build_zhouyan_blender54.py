"""Build a small, editable, art-based 2D acting rig; never alter the live session."""
import argparse
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / "生产素材" / "Blender54-角色绑定"
OUT = ROOT / "动画工程"
CHECK = ROOT / "检查" / "周砚-绑定初检"
for folder in (OUT, CHECK):
    folder.mkdir(parents=True, exist_ok=True)
SKILLS = Path(r"C:\Users\29207\.codex\skills")
for name in ("blender-expert", "blender-animation", "blender-rigging", "blender-grease-pencil"):
    sys.path.insert(0, str(SKILLS / name / "scripts"))
import bx_anim as A
import bx_gp as G
import bx_rig as R


def tex_material(name, image):
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    if nt is None:
        mat.use_nodes = True
        nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = image
    tex.interpolation = "Linear"
    emission = nt.nodes.new("ShaderNodeEmission")
    emission.inputs["Strength"].default_value = 1.0
    transparent = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    alpha = nt.nodes.new("ShaderNodeMath")
    alpha.operation = "MULTIPLY"
    # The generated art's opaque interiors are 250..254, not 255. Normalize
    # those nearly opaque values to avoid Eevee dither speckle on flat clothes.
    alpha.inputs[1].default_value = 255 / 250
    alpha.use_clamp = True
    nt.links.new(tex.outputs["Color"], emission.inputs["Color"])
    nt.links.new(tex.outputs["Alpha"], alpha.inputs[0])
    nt.links.new(alpha.outputs[0], mix.inputs[0])
    nt.links.new(transparent.outputs[0], mix.inputs[1])
    nt.links.new(emission.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    if hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "DITHERED"
    return mat


def image_mesh(name, filename, point_map, collection, nx=2, ny=2):
    image = bpy.data.images.load(str(filename), check_existing=True)
    image.pack()
    width, height = image.size
    vertices, faces, pixels = [], [], []
    for j in range(ny + 1):
        for i in range(nx + 1):
            x, y = i * width / nx, j * height / ny
            vertices.append(point_map(x, y))
            pixels.append((x, y))
    for j in range(ny):
        for i in range(nx):
            a = j * (nx + 1) + i
            faces.append((a, a + 1, a + nx + 2, a + nx + 1))
    mesh = bpy.data.meshes.new(name + "_mesh")
    mesh.from_pydata(vertices, [], faces)
    mesh.validate()
    mesh.update()
    uv = mesh.uv_layers.new(name="Original_art_UV")
    for poly in mesh.polygons:
        for loop_id in poly.loop_indices:
            x, y = pixels[mesh.loops[loop_id].vertex_index]
            uv.data[loop_id].uv = (x / width, 1.0 - y / height)
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    obj["agent_task"] = "zhouyan_2d_acting_v1"
    obj["source_art"] = str(filename)
    obj.data.materials.append(tex_material(name + "_art", image))
    return obj, pixels


def point_map(anchor_px, anchor_world, scale, offset=(0, 0)):
    def mapper(x, y):
        x, y = x + offset[0], y + offset[1]
        return (anchor_world[0] + (x - anchor_px[0]) * scale,
                anchor_world[1], anchor_world[2] - (y - anchor_px[1]) * scale)
    return mapper


def bone_bind(obj, rig, bone, pixels=None, torso=False):
    obj.parent = rig
    modifier = obj.modifiers.new("Native_armature_deformation", "ARMATURE")
    modifier.object = rig
    if not torso:
        obj.vertex_groups.new(name=bone).add(list(range(len(obj.data.vertices))), 1.0, "REPLACE")
        return
    root_group = obj.vertex_groups.new(name="DEF_torso_base")
    chest_group = obj.vertex_groups.new(name=bone)
    for i, (_, y) in enumerate(pixels):
        t = max(0.0, min(1.0, (510 - y) / 290))
        t = t * t * (3 - 2 * t)
        root_group.add([i], 1 - t, "REPLACE")
        chest_group.add([i], t, "REPLACE")


def smoothstep(a, b, frame):
    if b == a:
        return float(frame >= b)
    t = max(0.0, min(1.0, (frame - a) / (b - a)))
    return t * t * (3 - 2 * t)


def make_face_controls(head, pixels):
    head.shape_key_add(name="Basis")
    # Localized deformation of the original head art, no pasted mouth plate.
    # This first test stays silent: a proper phoneme library is a later asset pass.
    for name in ("Blink_test", "Brow_focus", "Jaw_set", "Eye_aim"):
        key = head.shape_key_add(name=name)
        key.value = 0
        for index, (x, y) in enumerate(pixels):
            dx = dz = 0.0
            if name == "Blink_test":
                for cx, cy, rx in ((109, 353, 30), (198, 375, 36)):
                    wx = math.exp(-((x - cx) / rx) ** 6)
                    wy = math.exp(-((y - cy) / 18) ** 6)
                    dz += (y - cy) * .0036 * .92 * wx * wy
            elif name == "Brow_focus":
                for cx, cy in ((110, 327), (211, 348)):
                    w = math.exp(-((x - cx) / 45) ** 4 - ((y - cy) / 15) ** 4)
                    dz -= .011 * w
            elif name == "Jaw_set":
                w = math.exp(-((x - 140) / 75) ** 4 - ((y - 474) / 50) ** 4)
                dz += .008 * w
            else:
                for cx, cy, rx in ((109, 353, 25), (198, 375, 29)):
                    w = math.exp(-((x - cx) / rx) ** 6 - ((y - cy) / 11) ** 6)
                    dx -= .005 * w
            key.data[index].co.x += dx
            key.data[index].co.z += dz
    return head.data.shape_keys


def build(render_sequence=False):
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    scene = bpy.context.scene
    scene.name = "SH020_周砚_固定机位绑定初检"
    coll = bpy.data.collections.new("ZY_可编辑分层角色")
    scene.collection.children.link(coll)
    set_coll = bpy.data.collections.new("SET_可复用配送站")
    scene.collection.children.link(set_coll)
    cam = G.scene_2d(res=(1280, 720), fps=24, frame_range=(1, 96),
                     ortho_scale=8, background="#d5d5d0", engine="BLENDER_EEVEE")
    cam.name = "CAM_locked_acting_review"
    cam.data.passepartout_alpha = 1
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 2
    scene.render.film_transparent = False
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    if hasattr(scene, "eevee") and hasattr(scene.eevee, "taa_render_samples"):
        scene.eevee.taa_render_samples = 16
    # The same background texture is reused by the foreground counter occluder.
    bg_image = ART / "配送站-可复用空场-v1.png"
    background, _ = image_mesh("BG_delivery_depot", bg_image,
        lambda x, y: (x / 1672 * 8 - 4, 1.0, 2.25 - y / 941 * 4.5), set_coll)
    bg = background.data.materials[0]
    coords = [(0, 678), (530, 746), (1672, 840), (1672, 941), (0, 941)]
    mesh = bpy.data.meshes.new("Counter_occlusion_mesh")
    mesh.from_pydata([(x / 1672 * 8 - 4, -.32, 2.25 - y / 941 * 4.5) for x, y in coords], [],
                     [(0, 1, 2, 3, 4)])
    uv = mesh.uv_layers.new(name="Shared_background_UV")
    for loop in mesh.loops:
        x, y = coords[loop.vertex_index]
        uv.data[loop.index].uv = (x / 1672, 1 - y / 941)
    counter = bpy.data.objects.new("FG_counter_same_background", mesh)
    set_coll.objects.link(counter)
    mesh.materials.append(bg)

    rig = R.new_armature("RIG_周砚_分层动作_v1", collection=coll)
    R.activate(rig, "EDIT")
    eb = rig.data.edit_bones
    R.new_bone(eb, "CTRL_root", (1.1, 0, -1.8), (1.1, 0, -1.5))
    R.new_bone(eb, "DEF_torso_base", (1.1, 0, -1.8), (1.1, 0, -.7), "CTRL_root", deform=True)
    R.new_bone(eb, "CTRL_chest", (1.1, 0, -.7), (1.1, 0, .5), "DEF_torso_base", deform=True)
    R.new_bone(eb, "CTRL_head", (1.1, -.21, .37), (1.1, -.21, 1.21), "CTRL_chest", deform=True)
    shoulder_r = Vector((0, -.08, .2))
    elbow_r = shoulder_r + Vector((-.432, 0, -1.04))
    wrist_r = elbow_r + Vector((-.5373, 0, -.4779))
    shoulder_l = Vector((2.2, -.07, .12))
    elbow_l = shoulder_l + Vector((.6475, 0, -1.141))
    wrist_l = elbow_l + Vector((-.7875, 0, .343))
    for side, sh, el, wr in (("R", shoulder_r, elbow_r, wrist_r), ("L", shoulder_l, elbow_l, wrist_l)):
        R.new_bone(eb, "CTRL_upper_arm." + side, sh, el, "CTRL_chest", deform=True, roll_z=(0, -1, 0))
        R.new_bone(eb, "CTRL_forearm." + side, el, wr, "CTRL_upper_arm." + side,
                   connect=True, deform=True, roll_z=(0, -1, 0))
    R.new_bone(eb, "CTRL_wrist_contact.R", wrist_r, wrist_r + Vector((0, 0, .2)))
    R.activate(rig, "OBJECT")
    for pb in rig.pose.bones:
        pb.rotation_mode = "XYZ"
    constraint, _ = R.ik_chain(rig, "CTRL_forearm.R", "CTRL_wrist_contact.R", lock_hinge=False, solve=False)
    constraint.use_stretch = False
    # Constrain the right IK chain to the XZ drawing plane.
    for name in ("CTRL_upper_arm.R", "CTRL_forearm.R"):
        pb = rig.pose.bones[name]
        pb.lock_ik_x = True
        pb.lock_ik_y = True
        pb.lock_ik_z = False

    torso, pix = image_mesh("ART_torso", ART / "torso.png",
        point_map((330, 430), (1.1, 0, -1.25), .005), coll, 45, 50)
    bone_bind(torso, rig, "CTRL_chest", pix, torso=True)
    head, hp = image_mesh("ART_head", ART / "head.png",
        point_map((890, 508), (1.1, -.21, .37), .0036, (625, 0)), coll, 118, 142)
    bone_bind(head, rig, "CTRL_head")
    face = make_face_controls(head, hp)
    definitions = [
        ("upper_arm_R", (1325, 130), shoulder_r, .0032, (1095, 0), "CTRL_upper_arm.R", .04),
        ("forearm_hand_R", (484, 673), elbow_r, .0027, (0, 565), "CTRL_forearm.R", -.47),
        ("upper_arm_L", (735, 600), shoulder_l, .0035, (625, 565), "CTRL_upper_arm.L", .04),
        ("forearm_hand_L", (1445, 893), elbow_l, .0035, (1040, 565), "CTRL_forearm.L", -.4),
    ]
    pieces = [torso, head]
    for name, px, anchor, scale, offset, bone, depth in definitions:
        world = (anchor.x, depth, anchor.z)
        obj, _ = image_mesh("ART_" + name, ART / (name + ".png"), point_map(px, world, scale, offset), coll, 14, 18)
        bone_bind(obj, rig, bone)
        pieces.append(obj)
    # Draw the static phone as an editable, inked GP prop rather than a third-party render.
    phone = G.new_object("PROP_phone_counter", layers=("Fills", "Lines"), collection=set_coll)
    fill = G.material(phone, "Phone graphite", fill="#202731")
    line = G.material(phone, "Phone ink", stroke="#111820")
    shape = [(-1.55, -.44, -1.64), (-1.08, -.44, -1.55), (-.82, -.44, -1.7), (-1.3, -.44, -1.79)]
    G.add_shape(G.key(phone, "Fills", 1), shape, material=fill)
    G.add_stroke(G.key(phone, "Lines", 1), shape + [shape[0]], radius=.008, material=line)

    key_frames = list(range(1, 97, 2)) + [96]
    for frame in key_frames:
        raise_hand = smoothstep(21, 47, frame)
        settle = smoothstep(49, 65, frame)
        release = smoothstep(77, 95, frame)
        lean = smoothstep(27, 47, frame) - .45 * smoothstep(65, 91, frame)
        pb = rig.pose.bones
        pb["CTRL_chest"].rotation_euler[2] = math.radians(-1.2 * lean)
        pb["CTRL_head"].rotation_euler[2] = math.radians(-1.0 + 2.6 * smoothstep(9, 23, frame) - .6 * settle)
        pb["CTRL_upper_arm.L"].rotation_euler[2] = math.radians(2.5 * raise_hand - 1.2 * settle)
        pb["CTRL_forearm.L"].rotation_euler[2] = math.radians(26 - 33 * raise_hand + 3 * settle + 14 * release)
        for name in ("CTRL_chest", "CTRL_head", "CTRL_upper_arm.L", "CTRL_forearm.L"):
            pb[name].keyframe_insert("rotation_euler", frame=frame, group=name)
        # Closed-mouth reaction with eyes leading the head; no dialogue timing claim.
        blink = max(0.0, 1 - abs(frame - 11) / 3) * .98
        for name, val in {
            "Blink_test": blink, "Brow_focus": .2 + .5 * smoothstep(29, 45, frame),
            "Jaw_set": .55 * smoothstep(51, 65, frame),
            "Eye_aim": smoothstep(7, 9, frame),
        }.items():
            face.key_blocks[name].value = val
            face.key_blocks[name].keyframe_insert("value", frame=frame, group="Face_reaction")
    A.set_interpolation(rig, "CONSTANT")
    A.set_interpolation(face, "CONSTANT")
    for frame, name in [(1, "观察"), (7, "目光先行"), (11, "眨眼转头"), (23, "准备抬手"),
                        (47, "掌心追问姿态"), (65, "压住情绪"), (95, "收势等待")]:
        scene.timeline_markers.new(name, frame=frame)
    rig["test_scope"] = "Silent 4-second fixed-camera rig review; no final dialogue or lipsync."
    rig["control_note"] = "Left arm FK; right wrist IK contact; head art mesh has localized facial shape keys."
    text = bpy.data.texts.new("READ_ME_当前阶段")
    text.write("周砚二维分层绑定初检，24 fps，96帧，固定机位。\n六部件独立贴图网格、真实骨骼和右腕IK接触。\n面部目前为局部变形验证，尚需替换眼睑原画与完整口型库。\n无正式对白，不属于动画电影成片。背景为固定复用资产。\n")
    scene.frame_set(1)
    # A measured contact and weight report complements, but does not replace, the render review.
    contact = []
    for frame in range(1, 97):
        scene.frame_set(frame)
        current = rig.pose.bones["CTRL_forearm.R"].tail.copy()
        target = rig.pose.bones["CTRL_wrist_contact.R"].head.copy()
        contact.append((current - target).length)
    report = {"blender": bpy.app.version_string, "stage": "rig assembly review",
        "frames": 96, "fps": 24, "parts": [obj.name for obj in pieces],
        "armature_bones": len(rig.data.bones), "right_wrist_contact_max_error": max(contact),
        "unweighted_vertices": {obj.name: sum(not v.groups for v in obj.data.vertices) for obj in pieces},
        "full_phoneme_lipsync": False, "final_quality_approved": False,
        "limitations": ["Face is a local texture deformation prototype", "Fingers are not independently rigged", "Cloth seams and overlap require visual review", "No final dialogue track"]}
    (CHECK / "rig-report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    scene.frame_set(1)
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                area.spaces.active.region_3d.view_perspective = "CAMERA"
                area.spaces.active.shading.type = "MATERIAL"
                area.spaces.active.overlay.show_overlays = False
    for obj in bpy.context.selected_objects:
        obj.select_set(False)
    rig.select_set(True)
    bpy.context.view_layer.objects.active = rig
    path = OUT / "周砚-二维分层绑定初检-v1-Blender54.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(path))
    review_frames = (1, 11, 47, 95)
    if render_sequence:
        scene.render.resolution_percentage = 75
        for frame in range(1, 97, 2):
            G.render_frame(str(CHECK / "sequence" / f"frame_{frame:04d}.png"), frame)
    else:
        for frame in review_frames:
            G.render_frame(str(CHECK / f"review-{frame:03d}.png"), frame, res_pct=75)
    print("RESULT " + json.dumps({"file": str(path), "report": report}, ensure_ascii=True))


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--sequence", action="store_true")
    build(parser.parse_args(args).sequence)
