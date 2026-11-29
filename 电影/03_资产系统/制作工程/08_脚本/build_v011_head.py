import bpy,pathlib,sys,json
from mathutils import Vector
S=pathlib.Path(__file__).resolve().parent;sys.path.insert(0,str(S))
sys.path.append(r'C:\Users\29207\.codex\skills\blender-lighting-rendering\scripts')
import bx_light as BL
import v011_skin,v011_hair
from v011_core import *
P=S.parent;OUT=P/'06_渲染'/'角色造型'/'分件精修_v011';OUT.mkdir(parents=True,exist_ok=True)
DEST=P/'02_资产'/'角色'/'周砚'/'分件精修_v011';DEST.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(P/'02_资产'/'角色'/'周砚'/'周砚_角色主资产_v010.blend'))
sc=bpy.context.scene;body=bpy.data.objects['GEO_ZhouYan_连续人体'];rig=body.parent
keys=body.data.shape_keys;face_action=keys.animation_data.action;face_slot=keys.animation_data.action_slot
keys.animation_data.action=None
for k in keys.key_blocks:
    if k.name.startswith('ACT_'):k.value=0
rig.data.pose_position='REST';sc.frame_set(1)
root=collection('ZHOUYAN_分件角色精修');skin=collection('01_SKIN_皮肤与连续人体',root);detail=collection('02_FACE_五官与表情',root);hair=collection('03_HAIR_分区发束',root)
move(rig,root)
for ob in list(bpy.data.collections['03_黑色碎发'].all_objects):bpy.data.objects.remove(ob,do_unlink=True)
def outline(ob,width):
    return BL.outline_hull(ob,thickness=width,color=rgb('30282A'),name='ZY_分件轮廓')
info={'skin':v011_skin.build(body,rig,skin,detail),'hair':v011_hair.build(rig,hair,outline)}
for m in list(body.modifiers):
    if m.name=='ZY_轮廓墨线':body.modifiers.remove(m)
outline(body,.0005)
keys.animation_data.action=face_action;keys.animation_data.action_slot=face_slot
rig.data.pose_position='POSE';sc.frame_set(1);bpy.context.view_layer.update()
sc.eevee.taa_render_samples=48;sc.render.resolution_x=sc.render.resolution_y=1000;sc.render.resolution_percentage=100
def camera(name,loc,target,scale):
    ob=bpy.data.objects.new(name,bpy.data.cameras.new(name));sc.collection.objects.link(ob);ob.location=loc
    ob.rotation_euler=(Vector(target)-ob.location).to_track_quat('-Z','Y').to_euler();ob.data.type='ORTHO';ob.data.ortho_scale=scale;ob.data.clip_start=.01;return ob
cams=[('头部三分之四',camera('V011_CAM_头部三分之四',(.9,-3.6,1.58),(0,-.03,1.50),.46)),
      ('头部正面',camera('V011_CAM_头部正面',(0,-4,1.54),(0,-.03,1.50),.46)),
      ('头部侧面',camera('V011_CAM_头部侧面',(3.5,-.2,1.54),(0,-.02,1.50),.46))]
sc.name='周砚_分件造型工作台';bpy.ops.wm.save_as_mainfile(filepath=str(DEST/'周砚_头部工作_v011.blend'),relative_remap=False)
for label,cam in cams:
    sc.camera=cam;sc.render.filepath=str(OUT/(label+'.png'));bpy.ops.render.render(write_still=True)
sc.camera=cams[0][1];bpy.ops.wm.save_as_mainfile(filepath=str(DEST/'周砚_头部工作_v011.blend'),relative_remap=False)
(P/'07_检查'/'v011_头部分件构建.json').write_text(json.dumps(info,ensure_ascii=False,indent=2),encoding='utf-8')
print('RESULT '+json.dumps(info,ensure_ascii=False),flush=True)
