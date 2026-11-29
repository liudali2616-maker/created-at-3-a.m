"""Bounded native-3D head study fitted to the new front/profile guide.
Uses the guide as a projected paint texture, never as a camera-facing actor.
No animation/production approval is implied by a look-development render.
"""
import bpy,bmesh,pathlib,sys,math,json,random,numpy as np
from mathutils import Vector
S=pathlib.Path(__file__).resolve().parent;sys.path.insert(0,str(S))
from v011_core import *
P=S.parent
SRC=P/'02_资产/角色/周砚/造型重建_v015/周砚_按参考重建工作台_v015.blend'
DST=P/'02_资产/角色/周砚/头部定型研究_v016';DST.mkdir(exist_ok=True)
OUT=P/'06_渲染/角色造型/头部定型研究_v016';OUT.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(SRC))
sc=bpy.context.scene;sc.name='周砚_头部轮廓与绘制贴图研究'
body=bpy.data.objects['SKIN_周砚_焊接连续人体'];face=bpy.data.objects['FACE_动漫拓扑五官'];rig=body.parent
rig.data.pose_position='REST'

def fit(a):
    a=np.array(a,copy=True);x,y,z=a[:,0].copy(),a[:,1].copy(),a[:,2].copy()
    head=np.clip((z-1.411)/.025,0,1)
    a[:,0]=x*(1+.10*head)
    a[:,1]=y*(1-.17*head)
    # Longer adult nose plane, shorter low face and firmer jaw.
    a[:,2]=np.interp(z,[0,1.39,1.41,1.43,1.45,1.47,1.485,1.52,1.55,1.635,2],
                         [0,1.39,1.425,1.438,1.461,1.478,1.488,1.520,1.548,1.634,2])
    eye=np.exp(-((abs(x)-.037)/.033)**6-((z-1.519)/.024)**6)*np.clip((-.055-y)/.035,0,1)
    a[:,2]=a[:,2]-(a[:,2]-1.520)*.28*eye
    return a

for ob in [body,face]:
    if ob.data.shape_keys:
        for k in ob.data.shape_keys.key_blocks:
            a=np.array([v.co[:] for v in k.data],np.float32);k.data.foreach_set('co',fit(a).ravel())
        ob.data.vertices.foreach_set('co',np.array([v.co[:] for v in ob.data.shape_keys.key_blocks[0].data],np.float32).ravel())
    else:
        a=np.array([v.co[:] for v in ob.data.vertices],np.float32);ob.data.vertices.foreach_set('co',fit(a).ravel())
    ob.data.update();rest_attribute(ob)

# Keep the donor's surface behind the custom groom. Remove the rejected
# monolithic fringe and all corrective strands instead of adding to them.
hc=bpy.data.collections['03_HAIR_头发']
for ob in list(hc.objects):bpy.data.objects.remove(ob,do_unlink=True)
for ob in list(bpy.data.objects):
    if ob.name=='FACE_鼻梁简线':bpy.data.objects.remove(ob,do_unlink=True)

ref=bpy.data.images.load(str(P/'01_参考/周砚_建模三视图_v015.png'),check_existing=True);ref.pack()
def paint_material(name):
    mat=bpy.data.materials.new(name);mat.use_nodes=True;n=mat.node_tree.nodes;l=mat.node_tree.links;n.clear()
    out=n.new('ShaderNodeOutputMaterial');em=n.new('ShaderNodeEmission');l.new(em.outputs[0],out.inputs[0])
    front=n.new('ShaderNodeTexImage');front.image=ref;front.extension='EXTEND'
    u=n.new('ShaderNodeUVMap');u.uv_map='ZY_FRONT_GUIDE';l.new(u.outputs['UV'],front.inputs[0])
    profile=n.new('ShaderNodeTexImage');profile.image=ref;profile.extension='EXTEND'
    s=n.new('ShaderNodeUVMap');s.uv_map='ZY_PROFILE_GUIDE';l.new(s.outputs['UV'],profile.inputs[0])
    geo=n.new('ShaderNodeNewGeometry');sep=n.new('ShaderNodeSeparateXYZ');l.new(geo.outputs['Normal'],sep.inputs[0])
    ab=n.new('ShaderNodeMath');ab.operation='ABSOLUTE';l.new(sep.outputs['X'],ab.inputs[0])
    r=n.new('ShaderNodeMapRange');r.inputs['From Min'].default_value=.58;r.inputs['From Max'].default_value=.96;r.clamp=True;l.new(ab.outputs[0],r.inputs['Value'])
    mix=n.new('ShaderNodeMixRGB');l.new(r.outputs[0],mix.inputs[0]);l.new(front.outputs['Color'],mix.inputs[1]);l.new(profile.outputs['Color'],mix.inputs[2]);l.new(mix.outputs[0],em.inputs[0])
    mat['purpose']='Front/profile reference paint projected onto native 3D mesh; experimental UV lookdev.'
    return mat

paint=paint_material('SKIN_三视图绘制贴图研究');eyepaint=paint_material('FACE_绘制眼睛研究')
def project_uv(ob):
    f=ob.data.uv_layers.get('ZY_FRONT_GUIDE') or ob.data.uv_layers.new(name='ZY_FRONT_GUIDE')
    s=ob.data.uv_layers.get('ZY_PROFILE_GUIDE') or ob.data.uv_layers.new(name='ZY_PROFILE_GUIDE')
    for poly in ob.data.polygons:
        for li in poly.loop_indices:
            x,y,z=ob.data.vertices[ob.data.loops[li].vertex_index].co
            f.data[li].uv=((341+x/.0005)/1942,1-(315-(z-1.520)/.0005)/809)
            s.data[li].uv=((1655+y/.0005)/1942,1-(310-(z-1.520)/.0005)/809)
project_uv(body);project_uv(face)
body.data.materials.append(paint);pi=len(body.data.materials)-1
for poly in body.data.polygons:
    if poly.material_index==0 and poly.center.z>1.420:poly.material_index=pi

# Skin uses the drawing's ink. Eyes remain the original 3D ocular surfaces,
# now sharing the same calibrated pigment coordinates. Brows/eye line planes
# from the donor are hidden; they do not describe the target character.
transparent=bpy.data.materials.new('FACE_停用旧眉眼平面');transparent.use_nodes=True
n=transparent.node_tree.nodes;l=transparent.node_tree.links;n.clear();t=n.new('ShaderNodeBsdfTransparent');o=n.new('ShaderNodeOutputMaterial');l.new(t.outputs[0],o.inputs[0]);transparent.surface_render_method='DITHERED'
for i in [0,6,7,8]:face.data.materials[i]=transparent
for i in [2,3,4]:face.data.materials[i]=eyepaint
face.data.materials[1]=emission('FACE_真实口腔暗色','6D4C39')
# Optical normal design on the face must not smear the projection blend.
for m in list(body.modifiers):
    if m.type=='NORMAL_EDIT':body.modifiers.remove(m)

dark=toon('HAIR_新发型_主黑','3B3630','292A2B','20242B')
warm=toon('HAIR_新发型_暖灰','4D4439','383430','262A30')
ink=emission('HAIR_新发型_墨线','242426')
for i,m in enumerate(body.data.materials):
    if m and m.name.startswith('HAIR_'):body.data.materials[i]=dark
rng=random.Random(1601);locks=[]
def lock(name,points,w,d=.0028,shade=False):
    ob=guide(name,points,w,d,warm if shade else dark,hc,rig,segments=19);locks.append(ob)
    return ob

# Volume and direction are established from back to front. Each lock is a
# genuine closed 3D mesh with a sharp tapered tip and its own editable object.
for j in range(23):
    a=math.pi*j/22
    x=.087*math.cos(a);y=.070*math.sin(a)+.008;z=1.533+rng.uniform(-.012,.017)
    lock('HAIR_01_枕部_%02d'%j,[(.018,.018,1.646),(x*.8,.075,1.655),(x*1.14,y+.026,1.582),(x,y,z)],.011+rng.random()*.004,shade=j%7==0)
for side in [-1,1]:
    for j in range(10):
        t=j/9;x=side*(.084+.013*math.sin(t*math.pi));y=-.036+.082*t
        z=1.558+.064*t+rng.uniform(-.009,.006)
        lock('HAIR_02_颞部_%s_%02d'%(side,j),[(side*.024,.019,1.646),(side*.082,y*.5,1.674),(side*.105,y,1.616),(x,y,z)],.010+rng.random()*.004,shade=j%6==0)
for j in range(22):
    t=j/21;side=-1 if j<12 else 1
    ex=-.093+.186*t;ey=-.042+rng.uniform(-.035,.025)
    ez=1.620+rng.uniform(-.012,.012)
    lock('HAIR_03_顶区破轮廓_%02d'%j,[(.025,.015,1.646),(ex*.35,.007,1.681+rng.uniform(-.004,.009)),(ex*1.1,ey,1.660),(ex,ey,ez)],.008+rng.random()*.006,shade=j%5==0)
for j in range(25):
    t=j/24;ex=-.085+.170*t
    # Broken centre part, thicker wing at left, small asymmetric high gap.
    ez=1.535+.025*math.exp(-((ex-.017)/.026)**2)+rng.uniform(-.006,.008)
    ey=-.112+(.026*(abs(ex)/.085)**2)
    root=(.022+rng.uniform(-.016,.016),-.007+rng.uniform(-.005,.013),1.649+rng.uniform(-.006,.006))
    lock('HAIR_04_额前分束_%02d'%j,[root,(ex*.36-.013,-.057,1.673),(ex-.010,-.118,1.592),(ex,ey,ez)],.009+rng.random()*.005,.0027,shade=j%6==0)
for side in [-1,1]:
    for j in range(4):
        x=side*(.081+.003*j);y=-.043+.008*j
        lock('HAIR_05_短鬓角_%s_%02d'%(side,j),[(side*.060,-.037,1.610),(side*.092,-.041,1.582),(x,-.049,1.541),(x,y,1.507+.006*j)],.0065,.0022)

# Restrained ink tracing follows 3D clumps; no screen-facing hair overlay.
for j,ob in enumerate(locks):
    if j%4:continue
    # One dark narrow ridge is constructed from the lock's actual centreline
    # by sampling its ring centres rather than projecting a 2D strand.
    verts=ob.data.vertices;pts=[]
    for row in range(3,17):
        p=sum((verts[row*8+k].co for k in range(8)),Vector())/8;p.y-=.0024;pts.append(p)
    line('HAIR_笔触_%03d'%j,pts,.00022,ink,hc,rig)

def camera(name,loc,target,scale):
    ob=bpy.data.objects.new(name,bpy.data.cameras.new(name));sc.collection.objects.link(ob);ob.location=loc;ob.rotation_euler=(Vector(target)-ob.location).to_track_quat('-Z','Y').to_euler();ob.data.type='ORTHO';ob.data.ortho_scale=scale;ob.data.clip_start=.01;return ob
cams=[('正面',camera('V016_CAM_正面',(0,-3,1.543),(0,-.02,1.543),.34)),
      ('四分之三',camera('V016_CAM_四分之三',(.95,-2.9,1.543),(0,-.02,1.543),.34)),
      ('侧面',camera('V016_CAM_侧面',(3,-.02,1.543),(0,-.02,1.543),.34))]
sc.camera=cams[1][1];sc.render.resolution_x=1000;sc.render.resolution_y=1100;sc.render.resolution_percentage=100;sc.eevee.taa_render_samples=48
sc.view_settings.view_transform='Standard';sc.view_settings.look='None';sc.view_settings.exposure=0;sc.view_settings.gamma=1
text=bpy.data.texts.new('V016_说明_头部研究');text.write('原生3D头部与独立发束研究。二维参考仅用于UV绘制贴图。\n仍需验收侧面贴图、颈部、服装和表情变形；不是生产定稿。\n本轮只检查头部轮廓，不进入配送站剧情镜头。\n')
file=DST/'周砚_头部轮廓与手绘贴图研究_v016.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(file),relative_remap=False)
for label,cam in cams:
    sc.camera=cam;sc.render.filepath=str(OUT/(label+'.png'));bpy.ops.render.render(write_still=True)
sc.camera=cams[1][1];bpy.ops.wm.save_as_mainfile(filepath=str(file),relative_remap=False)
report={'file':str(file),'native_mesh':True,'paint_method':'Front/profile guide UV projection on actual 3D surfaces','hair_locks':len(locks),'status':'HEAD_LOOKDEV_REVIEW_REQUIRED','production_approved':False,'animation_revalidated':False}
(P/'07_检查/v016_头部研究.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print('RESULT '+json.dumps(report,ensure_ascii=False),flush=True)
