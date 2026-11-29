"""Create a native preproduction file; reference art is not character animation."""
from pathlib import Path
import json
import math
import sys
import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / "美术基准"
OUT = ROOT / "动画工程"
CHECK = ROOT / "检查"
OUT.mkdir(exist_ok=True)
CHECK.mkdir(exist_ok=True)
HANDDRAWN = "--handdrawn-v2" in sys.argv
SUFFIX = "-v2-手绘" if HANDDRAWN else ""
bpy.ops.wm.read_factory_settings(use_empty=True)


def activate(scene):
    bpy.context.window.scene = scene


def setup(scene, x=1920, y=1080):
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 4
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 2
    scene.render.resolution_x = x
    scene.render.resolution_y = y
    scene.render.resolution_percentage = 100
    scene.render.fps = 24
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.view_settings.view_transform = "Standard"
    world = bpy.data.worlds.new(scene.name + "_world")
    scene.world = world
    world.use_nodes = True
    world.node_tree.nodes.get("Background").inputs[0].default_value = (0.08, 0.09, 0.11, 1)
    world.node_tree.nodes.get("Background").inputs[1].default_value = 0.3
    scene["stage"] = "PREPRODUCTION — art references and provisional camera blocking only"


def camera(scene, name, position, target, lens=40, ortho=None):
    data = bpy.data.cameras.new(name)
    obj = bpy.data.objects.new(name, data)
    scene.collection.objects.link(obj)
    obj.location = position
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()
    data.lens = lens
    if ortho:
        data.type = "ORTHO"
        data.sensor_fit = "HORIZONTAL"
        data.ortho_scale = ortho
    return obj


def color_material(name, color):
    material = bpy.data.materials.new(name)
    material.diffuse_color = (*color, 1)
    material.use_nodes = True
    shader = material.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*color, 1)
    shader.inputs["Roughness"].default_value = 0.8
    return material


def emission_material(name, color):
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    nodes = material.node_tree.nodes
    nodes.clear()
    output = nodes.new("ShaderNodeOutputMaterial")
    emission = nodes.new("ShaderNodeEmission")
    emission.inputs["Color"].default_value = (*color, 1)
    material.node_tree.links.new(emission.outputs[0], output.inputs["Surface"])
    return material


def image_plane(scene, path, width):
    image = bpy.data.images.load(str(path), check_existing=True)
    image.pack()
    height = width * image.size[1] / image.size[0]
    mesh = bpy.data.meshes.new(path.stem + "_reference_mesh")
    mesh.from_pydata([(-width/2, -height/2, 0), (width/2, -height/2, 0),
                      (width/2, height/2, 0), (-width/2, height/2, 0)], [], [(0, 1, 2, 3)])
    uv = mesh.uv_layers.new(name="UVMap")
    for loop, coordinates in zip(mesh.polygons[0].loop_indices, [(0, 0), (1, 0), (1, 1), (0, 1)]):
        uv.data[loop].uv = coordinates
    obj = bpy.data.objects.new(path.stem + "_REFERENCE_ONLY", mesh)
    scene.collection.objects.link(obj)
    material = bpy.data.materials.new(path.stem + "_image")
    material.use_nodes = True
    nodes = material.node_tree.nodes
    nodes.clear()
    output = nodes.new("ShaderNodeOutputMaterial")
    emission = nodes.new("ShaderNodeEmission")
    texture = nodes.new("ShaderNodeTexImage")
    texture.image = image
    texture.interpolation = "Linear"
    clear = nodes.new("ShaderNodeBsdfTransparent")
    mix = nodes.new("ShaderNodeMixShader")
    links = material.node_tree.links
    links.new(texture.outputs["Color"], emission.inputs["Color"])
    links.new(texture.outputs["Alpha"], mix.inputs[0])
    links.new(clear.outputs[0], mix.inputs[1])
    links.new(emission.outputs[0], mix.inputs[2])
    links.new(mix.outputs[0], output.inputs["Surface"])
    mesh.materials.append(material)
    obj["role"] = "Reference illustration; not a deformable production character"
    return image


references = [
    ("01_ART_空间关系", ART / f"01-配送站-空间与人物关系{SUFFIX}.png"),
    ("02_ART_前倾追问", ART / f"02-周砚-前倾追问{SUFFIX}.png"),
    ("03_ART_闭口等待", ART / f"03-周砚-追问后等待{SUFFIX}.png"),
    ("04_POSES_关键姿势设计", ROOT / "原画" / f"周砚-六关键姿势-设计稿{SUFFIX}.png"),
]
if HANDDRAWN:
    references.append(("05_COSTUME_场景穿搭", ROOT.parent / "角色资料" / "服装设计" / "周砚-场景穿搭-手绘设定-01.png"))
reference_scenes = []
for name, path in references:
    scene = bpy.data.scenes.new(name)
    setup(scene)
    scene.frame_start = scene.frame_end = 1
    image = image_plane(scene, path, 16)
    if name.startswith(("04", "05")):
        scene.render.resolution_x, scene.render.resolution_y = image.size
        scene.render.film_transparent = True
    scene.camera = camera(scene, name + "_camera", (0, 0, 10), (0, 0, 0), ortho=16)
    scene["source_image"] = str(path)
    reference_scenes.append(scene)


layout = bpy.data.scenes.new("00_LAYOUT_摄影空间草模")
setup(layout)
activate(layout)
layout.frame_start = 1
layout.frame_end = 456
layout["notice"] = "Featureless actor proxies and provisional space only. Not finished animation."
materials = {
    "counter": color_material("proxy_counter", (0.08, 0.09, 0.10)),
    "wall": color_material("proxy_wall", (0.26, 0.29, 0.30)),
    "floor": color_material("proxy_floor", (0.13, 0.15, 0.16)),
    "hero": color_material("proxy_ZhouYan", (0.055, 0.10, 0.18)),
    "supervisor": color_material("proxy_supervisor", (0.22, 0.20, 0.18)),
    "skin": color_material("proxy_skin", (0.58, 0.40, 0.28)),
    "parcel": color_material("proxy_parcel", (0.38, 0.25, 0.12)),
    "window": emission_material("proxy_rain_window", (0.38, 0.46, 0.56)),
}


def box(name, location, dimensions, material):
    bpy.ops.mesh.primitive_cube_add(size=1, location=location)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = dimensions
    obj.data.materials.append(material)
    obj["role"] = "Spatial blocking proxy"
    return obj


box("Floor_PROXY", (0, 0, -0.06), (7, 7, 0.12), materials["floor"])
box("Counter_PROXY", (0, 0, 0.5), (3.5, 1, 1), materials["counter"])
box("Left_back_wall_PROXY", (-1.8, 3.25, 1.5), (3.4, 0.12, 3), materials["wall"])
box("Rainy_entrance_PROXY", (1.65, 3.25, 1.5), (3.4, 0.05, 3), materials["window"])
box("Parcel_PROXY", (-0.35, 0, 1.12), (0.7, 0.4, 0.24), materials["parcel"])
box("Phone_PROXY", (0.8, -0.38, 1.025), (0.075, 0.15, 0.012), materials["counter"])
for z in (0.4, 1.1, 1.8, 2.5):
    box(f"Shelf_PROXY_{z}", (-1.8, 2.8, z), (2.5, 0.6, 0.06), materials["wall"])
    for x in (-2.5, -1.75, -1.0):
        box(f"Stored_parcel_{x}_{z}", (x, 2.8, z + 0.17), (0.5, 0.4, 0.3), materials["parcel"])


def actor_proxy(name, xy, head_height, color):
    body_bottom = 0.65 if head_height < 1.5 else 0.85
    body_top = head_height - 0.18
    box(name + "_torso_PROXY", (*xy, (body_bottom + body_top)/2),
        (0.40, 0.25, body_top-body_bottom), color)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=1,
                                       location=(*xy, head_height))
    head = bpy.context.object
    head.name = name + "_FEATURELESS_HEAD_PROXY"
    head.scale = (0.105, 0.105, 0.135)
    head.data.materials.append(materials["skin"])
    head["role"] = "Eyeline and framing proxy only; no production face or rig"


actor_proxy("ZhouYan", (0.9, -0.8), 1.70, materials["hero"])
actor_proxy("Supervisor", (-0.9, 0.85), 1.30, materials["supervisor"])
cameras = [
    camera(layout, "CAM_01_MASTER", (4, -5, 1.55), (0, 0, 1.1), lens=38),
    camera(layout, "CAM_02_ZHOU_MEDIUM", (0.2, -3.4, 1.5), (0.9, -0.8, 1.42), lens=55),
    camera(layout, "CAM_03_ZHOU_CLOSE", (0.2, -2.9, 1.62), (0.9, -0.8, 1.65), lens=85),
]
for frame, cam in zip((1, 73, 337), cameras):
    marker = layout.timeline_markers.new(cam.name, frame=frame)
    marker.camera = cam
layout.camera = cameras[0]
layout["timing_status"] = "Provisional 19 seconds; final timing awaits accepted acting audio"

# A separate diagnostic checks actual Blender armature evaluation, shape keys,
# CPU background rendering and file saving. It is not Zhou Yan's production rig.
test = bpy.data.scenes.new("DIAGNOSTIC_ONLY")
setup(test, 192, 128)
activate(test)
test.render.film_transparent = True
test.camera = camera(test, "test_camera", (0, 1, 10), (0, 1, 0), ortho=3.6)
vertices = [(x, y, 0) for y in (0, 0.5, 1, 1.5, 2) for x in (-0.18, 0.18)]
faces = [(row*2, row*2+1, row*2+3, row*2+2) for row in range(4)]
mesh = bpy.data.meshes.new("diagnostic_strip")
mesh.from_pydata(vertices, [], faces)
strip = bpy.data.objects.new("DIAGNOSTIC_STRIP_NOT_CHARACTER", mesh)
test.collection.objects.link(strip)
mesh.materials.append(emission_material("diagnostic_blue", (0.05, 0.25, 0.60)))
strip.shape_key_add(name="Basis")
correction = strip.shape_key_add(name="Correction")
for vertex in correction.data:
    if vertex.co.y > 1.0:
        vertex.co.x += 0.08 * (vertex.co.y - 1)
arm_data = bpy.data.armatures.new("diagnostic_armature")
arm = bpy.data.objects.new("DIAGNOSTIC_ARMATURE_NOT_CHARACTER", arm_data)
test.collection.objects.link(arm)
bpy.context.view_layer.objects.active = arm
arm.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")
root = arm_data.edit_bones.new("Root")
root.head, root.tail = (0, -0.1, 0), (0, 0.5, 0)
bone = arm_data.edit_bones.new("Arm")
bone.head, bone.tail = (0, 0.5, 0), (0, 2, 0)
bone.parent = root
bpy.ops.object.mode_set(mode="OBJECT")
root_group, arm_group = strip.vertex_groups.new(name="Root"), strip.vertex_groups.new(name="Arm")
root_group.add([0, 1], 1.0, "REPLACE")
arm_group.add(list(range(2, len(vertices))), 1.0, "REPLACE")
modifier = strip.modifiers.new("DiagnosticArmature", "ARMATURE")
modifier.object = arm
modifier.use_deform_preserve_volume = True
pose = arm.pose.bones["Arm"]
pose.rotation_mode = "XYZ"
for frame, angle, value in ((1, 0, 0), (24, 0.45, 1)):
    pose.rotation_euler.z = angle
    pose.keyframe_insert(data_path="rotation_euler", frame=frame)
    correction.value = value
    correction.keyframe_insert(data_path="value", frame=frame)


def evaluated_coordinates(frame):
    test.frame_set(frame)
    bpy.context.view_layer.update()
    obj = strip.evaluated_get(bpy.context.evaluated_depsgraph_get())
    return [vertex.co.copy() for vertex in obj.data.vertices]


first, last = evaluated_coordinates(1), evaluated_coordinates(24)
base_motion = (last[0] - first[0]).length
tip_motion = (last[-1] - first[-1]).length
assert base_motion < 1e-5 and tip_motion > 0.1, (base_motion, tip_motion)
test.render.filepath = str(CHECK / "Blender-后台渲染-技术验证.png")
bpy.ops.render.render(write_still=True)
render_path = Path(test.render.filepath)
assert render_path.exists() and render_path.stat().st_size > 100
activate(layout)
bpy.data.scenes.remove(test)
for scene in list(bpy.data.scenes):
    if scene not in reference_scenes and scene != layout:
        bpy.data.scenes.remove(scene)

note = bpy.data.texts.new("READ_ME_当前工程范围")
note.write(f"前期工程：{len(references)}组已打包美术/姿势/服装参考与三个摄影布局机位。\n"
           "00_LAYOUT 是空间草模，人物为无表情代理，不能用于成片。\n"
           "01—03_ART 是单张美术参考；04_POSES 是六姿势设计稿。\n"
           "05_COSTUME（手绘版）是按场景区分的服装设计参考。\n"
           "尚未完成生产角色分层、绑定、过渡动画、正式配音及成片合成。\n"
           "诊断中的骨骼/形态键验证不是周砚的角色绑定。\n")
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == "VIEW_3D":
            area.spaces.active.region_3d.view_perspective = "CAMERA"
            area.spaces.active.shading.color_type = "MATERIAL"
layout.frame_set(1)
bpy.context.preferences.filepaths.save_version = 0
project_path = OUT / f"EP01-电影样片-前期工程{SUFFIX}.blend"
bpy.ops.wm.save_as_mainfile(filepath=str(project_path))
report = {
    "blender_version": bpy.app.version_string,
    "art_variant": "simplified-line hand-drawn v2" if HANDDRAWN else "base art study",
    "project": str(project_path),
    "project_role": "preproduction references and provisional camera blocking",
    "reference_scenes": [scene.name for scene in reference_scenes],
    "reference_images_packed": all(image.packed_file is not None for image in bpy.data.images if image.source == "FILE"),
    "layout_cameras": [cam.name for cam in cameras],
    "diagnostic": {"armature_and_shape_keys": True, "base_motion": base_motion,
                   "tip_motion": tip_motion, "cpu_background_render": str(render_path)},
    "production_character_rig_completed": False,
    "final_voice_completed": False,
    "final_animation_completed": False,
}
(CHECK / "Blender-工程验证.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
print("PREPRODUCTION_PROJECT_READY", str(project_path))
