"""Two real 3D camera guides; preserve source geometry and source blend."""
import bpy
import json
import math
import sys
import numpy as np
from mathutils import Vector
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
P = ROOT.parent
REGISTERED = '--registered' in sys.argv
OUT = ROOT / ('验证输出/静帧03_对应关系' if REGISTERED else '验证输出/静帧02_保真与姿态')
OUT.mkdir(parents=True, exist_ok=True)
source = P / '02_资产/角色/周砚/在制/周砚_头部重建工作稿_v020.blend'
bpy.ops.wm.open_mainfile(filepath=str(source))
assert bpy.app.version >= (5, 0, 0)
scene = bpy.context.scene
scene.render.resolution_x = 640
scene.render.resolution_y = 768
scene.render.resolution_percentage = 100
cameras = []
for angle in [30, 42]:
    data = bpy.data.cameras['V019_CAM_四分之三'].copy() if 'V019_CAM_四分之三' in bpy.data.cameras else bpy.data.objects['V019_CAM_四分之三'].data.copy()
    data.type = 'ORTHO'
    data.ortho_scale = 0.415 if REGISTERED else 0.375
    cam = bpy.data.objects.new(f'PILOT02_CAM_{angle}deg', data)
    cam['agent_task'] = 'hybrid_reference_alignment'
    scene.collection.objects.link(cam)
    center_z = 1.5005 if REGISTERED else 1.497
    cam.location = (3.12 * math.sin(math.radians(angle)), -3.12 * math.cos(math.radians(angle)), center_z)
    cam.rotation_euler = (Vector((0, 0, center_z)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    cameras.append(cam)
scene.camera = cameras[0]
bpy.context.view_layer.update()
workbench = ROOT / ('配置/周砚_姿态引导_v002.blend' if REGISTERED else '配置/周砚_姿态引导_v001.blend')
bpy.ops.wm.save_as_mainfile(filepath=str(workbench), copy=True)

mat = bpy.data.materials.new('PILOT02_ONLY_DEPTH')
tree = mat.node_tree
tree.nodes.clear()
camera_data = tree.nodes.new('ShaderNodeCameraData')
remap = tree.nodes.new('ShaderNodeMapRange')
remap.inputs['To Min'].default_value = 1
remap.inputs['To Max'].default_value = 0
remap.clamp = True
emit = tree.nodes.new('ShaderNodeEmission')
out = tree.nodes.new('ShaderNodeOutputMaterial')
tree.links.new(camera_data.outputs['View Z Depth'], remap.inputs['Value'])
tree.links.new(remap.outputs['Result'], emit.inputs['Color'])
tree.links.new(emit.outputs['Emission'], out.inputs['Surface'])
for layer in scene.view_layers:
    layer.material_override = mat
scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.samples = 1
scene.cycles.use_denoising = False
scene.render.threads_mode = 'FIXED'
scene.render.threads = 2
scene.render.use_compositing = False
scene.render.use_sequencer = False
scene.render.film_transparent = False
scene.view_settings.view_transform = 'Standard'
scene.view_settings.look = 'None'
scene.view_settings.exposure = 0
scene.view_settings.gamma = 1
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'BW'
scene.render.image_settings.color_depth = '16'
world = bpy.data.worlds.new('PILOT02_BLACK_BACKGROUND')
world.color = (0, 0, 0)
if world.node_tree:
    for node in world.node_tree.nodes:
        if node.type == 'BACKGROUND':
            node.inputs['Color'].default_value = (0,0,0,1)
            node.inputs['Strength'].default_value = 0
scene.world = world
report = {'source': str(source), 'source_saved': False, 'workbench': str(workbench), 'scope': 'camera angle change only; not character skeletal motion', 'blender': bpy.app.version_string, 'guides': []}
for cam in cameras:
    scene.camera = cam
    bpy.context.view_layer.update()
    inv = cam.matrix_world.inverted()
    frame = cam.data.view_frame(scene=scene)
    xmin, xmax = min(v.x for v in frame), max(v.x for v in frame)
    ymin, ymax = min(v.y for v in frame), max(v.y for v in frame)
    depths = []
    dg = bpy.context.evaluated_depsgraph_get()
    for obj in scene.objects:
        if obj.type != 'MESH' or obj.hide_render or not obj.visible_get():
            continue
        evaluated = obj.evaluated_get(dg)
        mesh = evaluated.to_mesh()
        xyz = np.empty(len(mesh.vertices) * 3, dtype=np.float32)
        mesh.vertices.foreach_get('co', xyz)
        matrix = np.array(inv @ evaluated.matrix_world)
        xyz = xyz.reshape(-1, 3) @ matrix[:3,:3].T + matrix[:3,3]
        inside = (xyz[:,0] >= xmin) & (xyz[:,0] <= xmax) & (xyz[:,1] >= ymin) & (xyz[:,1] <= ymax)
        values = -xyz[inside,2]
        depths.extend(values[(values > .01) & (values < 20)].tolist())
        evaluated.to_mesh_clear()
    assert depths
    near, far = min(depths) - .02, max(depths) + .02
    remap.inputs['From Min'].default_value = near
    remap.inputs['From Max'].default_value = far
    target = OUT / (cam.name + '_真实深度.png')
    scene.render.filepath = str(target)
    bpy.ops.render.render(write_still=True)
    report['guides'].append({'camera': cam.name, 'matrix_world': [list(row) for row in cam.matrix_world], 'ortho_scale': cam.data.ortho_scale, 'size': [640,768], 'near': near, 'far': far, 'output': str(target)})
(OUT / '三维引导来源.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
print('RESULT ' + json.dumps({'status': 'ALIGNED_DEPTH_PAIR_RENDERED', 'workbench': str(workbench), 'guides': len(cameras), 'source_saved': False}, ensure_ascii=False))
