"""Read-only CPU guide render; never save or overwrite the actor .blend."""
import bpy
import json
import numpy as np
from pathlib import Path
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT.parent
OUT = ROOT / '验证输出' / '静帧01_三维改绘'

def main():
    source = PROJECT / '02_资产/角色/周砚/在制/周砚_头部重建工作稿_v020.blend'
    bpy.ops.wm.open_mainfile(filepath=str(source))
    scene = bpy.context.scene
    assert bpy.app.version >= (5, 0, 0)
    cam = bpy.data.objects.get('V019_CAM_四分之三')
    assert cam is not None and cam.type == 'CAMERA'
    scene.camera = cam
    scene.render.resolution_x = 1000
    scene.render.resolution_y = 1100
    scene.render.resolution_percentage = 100
    bpy.context.view_layer.update()
    cam_inv = cam.matrix_world.inverted()
    frame = cam.data.view_frame(scene=scene)
    xmin, xmax = min(v.x for v in frame), max(v.x for v in frame)
    ymin, ymax = min(v.y for v in frame), max(v.y for v in frame)
    dg = bpy.context.evaluated_depsgraph_get()
    depths = []
    objects = []
    for ob in scene.objects:
        if ob.type != 'MESH' or ob.hide_render or not ob.visible_get():
            continue
        ev = ob.evaluated_get(dg)
        mesh = ev.to_mesh()
        xyz = np.empty(len(mesh.vertices) * 3, dtype=np.float32)
        mesh.vertices.foreach_get('co', xyz)
        xyz = xyz.reshape(-1, 3)
        matrix = np.array(cam_inv @ ev.matrix_world)
        camera_xyz = xyz @ matrix[:3, :3].T + matrix[:3, 3]
        inside = ((camera_xyz[:, 0] >= xmin) & (camera_xyz[:, 0] <= xmax)
                  & (camera_xyz[:, 1] >= ymin) & (camera_xyz[:, 1] <= ymax))
        values = -camera_xyz[inside, 2]
        positive = values[(values > 0.01) & (values < 20)].tolist()
        ev.to_mesh_clear()
        if positive:
            depths.extend(positive)
            objects.append(ob.name)
    assert depths
    near = min(depths) - 0.02
    far = max(depths) + 0.02

    mat = bpy.data.materials.new('PILOT_ONLY_CAMERA_DEPTH')
    tree = mat.node_tree
    assert tree is not None
    tree.nodes.clear()
    camera_data = tree.nodes.new('ShaderNodeCameraData')
    remap = tree.nodes.new('ShaderNodeMapRange')
    remap.inputs['From Min'].default_value = near
    remap.inputs['From Max'].default_value = far
    remap.inputs['To Min'].default_value = 1.0
    remap.inputs['To Max'].default_value = 0.0
    remap.clamp = True
    emit = tree.nodes.new('ShaderNodeEmission')
    emit.inputs['Strength'].default_value = 1.0
    output = tree.nodes.new('ShaderNodeOutputMaterial')
    tree.links.new(camera_data.outputs['View Z Depth'], remap.inputs['Value'])
    tree.links.new(remap.outputs['Result'], emit.inputs['Color'])
    tree.links.new(emit.outputs['Emission'], output.inputs['Surface'])
    assert all(link.is_valid for link in tree.links)
    for layer in scene.view_layers:
        layer.material_override = mat
        layer.use_pass_z = False
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 1
    scene.cycles.use_denoising = False
    scene.render.threads_mode = 'FIXED'
    scene.render.threads = 2
    scene.render.resolution_x = 1000
    scene.render.resolution_y = 1100
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = False
    scene.render.use_compositing = False
    scene.render.use_sequencer = False
    world = bpy.data.worlds.new('PILOT_ONLY_BLACK_DEPTH_BACKGROUND')
    world.color = (0, 0, 0)
    if world.node_tree:
        for node in world.node_tree.nodes:
            if node.type == 'BACKGROUND':
                node.inputs['Color'].default_value = (0, 0, 0, 1)
                node.inputs['Strength'].default_value = 0
    scene.world = world
    scene.view_settings.view_transform = 'Standard'
    scene.view_settings.look = 'None'
    scene.view_settings.exposure = 0
    scene.view_settings.gamma = 1
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'BW'
    scene.render.image_settings.color_depth = '16'
    target = OUT / '实际三维深度_原尺寸.png'
    scene.render.filepath = str(target)
    bpy.ops.render.render(write_still=True)
    result = {'status': 'DEPTH_RENDERED', 'blender': bpy.app.version_string, 'source_blend': str(source), 'source_saved': False, 'camera': cam.name, 'camera_matrix': [list(row) for row in cam.matrix_world], 'lens': cam.data.lens, 'camera_type': cam.data.type, 'ortho_scale': cam.data.ortho_scale, 'depth_near': near, 'depth_far': far, 'normalization': 'camera-space View Z Depth; near white, far black; Standard view transform', 'resolution': [1000,1100], 'engine': 'CYCLES_CPU_2_THREADS_1_SAMPLE', 'bound_objects': objects, 'output': str(target)}
    (OUT / '实际深度_来源.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    print('RESULT ' + json.dumps(result, ensure_ascii=False))

main()
