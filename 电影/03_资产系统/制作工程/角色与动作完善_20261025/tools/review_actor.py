import bpy,json,sys
from pathlib import Path
from mathutils import Vector
P=Path(r"G:\创作\凌晨三点\电影\03_资产系统\制作工程\角色与动作完善_20261025")
sys.path.insert(0,str(P/'tools'))
import cast_build as B
body=bpy.data.objects['SKIN_周砚_焊接连续人体'];rig=body.parent;actor=rig['asset_id'];info=B.CAST[actor]
sc=bpy.context.scene
def cam(name,loc,target,scale):
 o=bpy.data.objects.get(name)
 if o is None:o=bpy.data.objects.new(name,bpy.data.cameras.new(name));sc.collection.objects.link(o)
 o.location=loc;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler();o.data.type='ORTHO';o.data.ortho_scale=scale;o.data.clip_start=.01
 return o
camera=cam('CAST_CAM_半身动作',(.90,-3.7,1.55),(0,-.04,1.20),1.24)
cam('CAST_CAM_全身',(.55,-4,1.30),(0,-.02,.84),1.94)
sc.camera=camera;sc.render.engine='BLENDER_EEVEE';sc.eevee.taa_render_samples=12
sc.render.resolution_x=560;sc.render.resolution_y=640;sc.render.resolution_percentage=100
sc.render.image_settings.file_format='PNG';sc.render.film_transparent=False
sc.view_settings.view_transform='Standard';sc.view_settings.look='None'
directory=P/'renders'/actor;directory.mkdir(exist_ok=True)
files=[]
for index,frame in enumerate([25,97,169,241]):
 sc.frame_set(frame);bpy.context.view_layer.update();sc.render.filepath=str(directory/('pose_%02d.png'%(index+1)))
 bpy.ops.render.render(write_still=True);files.append(sc.render.filepath)
sc.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=str(P/'assets'/info['file']))
print(json.dumps({'actor':actor,'review_images':files},ensure_ascii=False))
