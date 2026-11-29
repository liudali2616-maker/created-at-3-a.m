"""Render actual geometry correspondences to the canonical camera, CPU only."""
import bpy
import json
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
REGISTERED='--registered' in sys.argv
OUT=ROOT/('验证输出/静帧03_对应关系' if REGISTERED else '验证输出/静帧02_保真与姿态')
bpy.ops.wm.open_mainfile(filepath=str(ROOT/('配置/周砚_姿态引导_v002.blend' if REGISTERED else '配置/周砚_姿态引导_v001.blend')))
scene=bpy.context.scene
source=bpy.data.objects['PILOT02_CAM_30deg']
target=bpy.data.objects['PILOT02_CAM_42deg']
scene.render.resolution_x=640
scene.render.resolution_y=768
scene.render.resolution_percentage=100
frame=source.data.view_frame(scene=scene)
xmin,xmax=min(v.x for v in frame),max(v.x for v in frame)
ymin,ymax=min(v.y for v in frame),max(v.y for v in frame)
mat=bpy.data.materials.new('PILOT02_FIXED_CAMERA_UV_LOOKUP')
tree=mat.node_tree
tree.nodes.clear()
tex=tree.nodes.new('ShaderNodeTexCoord')
tex.object=source
sep=tree.nodes.new('ShaderNodeSeparateXYZ')
tree.links.new(tex.outputs['Object'],sep.inputs['Vector'])
combine=tree.nodes.new('ShaderNodeCombineXYZ')
for axis,low,high in [('X',xmin,xmax),('Y',ymin,ymax),('Z',-3.8,-2.6)]:
    remap=tree.nodes.new('ShaderNodeMapRange')
    remap.inputs['From Min'].default_value=low
    remap.inputs['From Max'].default_value=high
    remap.inputs['To Min'].default_value=0
    remap.inputs['To Max'].default_value=1
    remap.clamp=False
    tree.links.new(sep.outputs[axis],remap.inputs['Value'])
    tree.links.new(remap.outputs['Result'],combine.inputs[axis])
emit=tree.nodes.new('ShaderNodeEmission')
out=tree.nodes.new('ShaderNodeOutputMaterial')
tree.links.new(combine.outputs['Vector'],emit.inputs['Color'])
tree.links.new(emit.outputs['Emission'],out.inputs['Surface'])
for layer in scene.view_layers:layer.material_override=mat
scene.render.engine='CYCLES'
scene.cycles.device='CPU'
scene.cycles.samples=1
scene.cycles.use_denoising=False
scene.render.threads_mode='FIXED'
scene.render.threads=2
scene.render.use_compositing=False
scene.render.use_sequencer=False
scene.render.film_transparent=True
scene.view_settings.view_transform='Standard'
scene.view_settings.look='None'
scene.view_settings.exposure=0
scene.view_settings.gamma=1
scene.render.image_settings.file_format='PNG'
scene.render.image_settings.color_mode='RGBA'
scene.render.image_settings.color_depth='16'
for camera in [source,target]:
    scene.camera=camera
    bpy.context.view_layer.update()
    scene.render.filepath=str(OUT/(camera.name+'_原画对应坐标.png'))
    bpy.ops.render.render(write_still=True)
report={'status':'GEOMETRY_CORRESPONDENCE_MAPS_RENDERED','source_camera':source.name,'target_camera':target.name,'mapping':'RGB encodes canonical-camera local X/Y normalized to UV and Z normalized from -3.8 to -2.6; Standard sRGB PNG16; alpha is geometry coverage. Decode sRGB before using UV.','canonical_frame_bounds':[xmin,xmax,ymin,ymax],'size':[640,768],'source_blend_modified':False,'scope':'Camera reprojection over existing imperfect geometry; unseen surfaces and registration mismatch remain limitations.'}
(OUT/'三维对应坐标_来源.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print('RESULT '+json.dumps(report,ensure_ascii=False))
