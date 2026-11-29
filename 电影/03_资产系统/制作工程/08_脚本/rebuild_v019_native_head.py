"""Reference-led native head sculpt study; no full-face projection.
The approved working guide supplies bounded facial pigment patches only.
The head silhouette, hair volume and every lock remain actual 3D geometry.
"""
import bpy,bmesh,pathlib,sys,math,json,random,numpy as np
from mathutils import Vector
S=pathlib.Path(__file__).resolve().parent;sys.path.insert(0,str(S));from v011_core import *
P=S.parent;SRC=P/'02_资产/角色/周砚/造型重建_v015/周砚_按参考重建工作台_v015.blend'
DST=P/'02_资产/角色/周砚/头部定型研究_v019';DST.mkdir(exist_ok=True)
OUT=P/'06_渲染/角色造型/头部定型研究_v019';OUT.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(SRC));sc=bpy.context.scene;sc.name='周砚_按已确认三视图校形'
body=bpy.data.objects['SKIN_周砚_焊接连续人体'];face=bpy.data.objects['FACE_动漫拓扑五官'];rig=body.parent;rig.data.pose_position='REST'

def fit(a):
    a=np.array(a,copy=True);x,y,z=a[:,0].copy(),a[:,1].copy(),a[:,2].copy();h=np.clip((z-1.407)/.025,0,1)
    a[:,1]=y*(1-.17*h)
    a[:,2]=np.interp(z,[0,1.39,1.41,1.43,1.45,1.47,1.485,1.52,1.55,1.635,2],
                         [0,1.39,1.425,1.438,1.461,1.478,1.488,1.520,1.548,1.634,2])
    # Avoid the previous over-widened chin; preserve the reference's long jaw planes.
    jaw=np.exp(-((z-1.432)/.018)**4)*np.clip((-.03-y)/.04,0,1)
    a[:,0]=x*(1-.12*jaw)
    eye=np.exp(-((abs(x)-.037)/.034)**6-((z-1.519)/.025)**6)*np.clip((-.055-y)/.035,0,1)
    a[:,2]=a[:,2]-(a[:,2]-1.520)*.25*eye
    low=np.exp(-((z-1.422)/.018)**4)*np.clip((-.065-y)/.03,0,1)
    a[:,1]+=.006*low
    return a
for ob in [body,face]:
    for k in ob.data.shape_keys.key_blocks:
        a=np.array([v.co[:] for v in k.data],np.float32);k.data.foreach_set('co',fit(a).ravel())
    ob.data.vertices.foreach_set('co',np.array([v.co[:] for v in ob.data.shape_keys.key_blocks[0].data],np.float32).ravel());ob.data.update();rest_attribute(ob)


# Keep the native nose/lip contour and soften only the low chin projection.
for ob in [body,face]:
    for k in ob.data.shape_keys.key_blocks:
        for v in k.data:
            x,y,z=v.co
            if y<-.055 and z>1.423:
                w=math.exp(-(x/.026)**4)*max(0,min(1,(-.055-y)/.025))
                v.co.y+=(.003*math.exp(-((z-1.432)/.007)**2)-.005*math.exp(-((z-1.445)/.008)**2))*w
    ob.data.vertices.foreach_set('co',np.array([v.co[:] for v in ob.data.shape_keys.key_blocks[0].data],np.float32).ravel());ob.data.update();rest_attribute(ob)

for ob in list(bpy.data.collections['03_HAIR_头发'].objects):bpy.data.objects.remove(ob,do_unlink=True)
for ob in list(bpy.data.objects):
    if ob.name=='FACE_鼻梁简线':bpy.data.objects.remove(ob,do_unlink=True)

# A restricted pigment layer provides ink and eye paint; the drawing is never
# placed on the jaw outline, hair, ears, back of the head or neck.
ref=bpy.data.images.load(str(P/'01_参考/周砚_建模三视图_v015.png'),check_existing=True);ref.pack()
skin=toon('SKIN_v019_清晰肤色','E7B48B','DCAA83','B68161')
n=skin.node_tree.nodes;l=skin.node_tree.links
em=next(n for n in n if n.type=='EMISSION');base=em.inputs[0].links[0].from_socket
tex=n.new('ShaderNodeTexImage');tex.image=ref;tex.extension='EXTEND'
uv=n.new('ShaderNodeUVMap');uv.uv_map='ZY_FACIAL_PAINT';l.new(uv.outputs[0],tex.inputs[0])
rest=n.new('ShaderNodeAttribute');rest.attribute_name='ZY_rest';xyz=n.new('ShaderNodeSeparateXYZ');l.new(rest.outputs['Vector'],xyz.inputs[0])
def mathnode(op,a,b=None):
    k=n.new('ShaderNodeMath');k.operation=op
    if hasattr(a,'is_output'):l.new(a,k.inputs[0])
    else:k.inputs[0].default_value=a
    if b is not None:
        if hasattr(b,'is_output'):l.new(b,k.inputs[1])
        else:k.inputs[1].default_value=b
    return k.outputs[0]
xx=mathnode('ABSOLUTE',xyz.outputs['X'])
def oval(cx,cz,rx,rz):
    x=mathnode('DIVIDE',mathnode('SUBTRACT',xx,cx),rx)
    z=mathnode('DIVIDE',mathnode('SUBTRACT',xyz.outputs['Z'],cz),rz)
    d=mathnode('ADD',mathnode('MULTIPLY',x,x),mathnode('MULTIPLY',z,z))
    w=mathnode('DIVIDE',mathnode('SUBTRACT',1.15,d),.30)
    return mathnode('MINIMUM',1,mathnode('MAXIMUM',0,w))
factor=oval(.037,1.534,.029,.009)
for patch in [(0,1.482,.013,.025),(0,1.461,.027,.012)]:factor=mathnode('MAXIMUM',factor,oval(*patch))
front=mathnode('DIVIDE',mathnode('SUBTRACT',-.065,xyz.outputs['Y']),.022);front=mathnode('MINIMUM',1,mathnode('MAXIMUM',0,front))
factor=mathnode('MULTIPLY',factor,front)
vc=n.new('ShaderNodeValue')

mix=n.new('ShaderNodeMixRGB');l.new(factor,mix.inputs[0]);l.new(base,mix.inputs[1]);l.new(tex.outputs['Color'],mix.inputs[2]);l.new(mix.outputs[0],em.inputs[0])
skin['paint_method']='Bounded UV pigment patches for eyebrows, lids, nose and lips. No reference silhouette texture.'
eye_mat=bpy.data.materials.new('FACE_v019_眼部绘制贴图');eye_mat.use_nodes=True;n=eye_mat.node_tree.nodes;l=eye_mat.node_tree.links;n.clear();o=n.new('ShaderNodeOutputMaterial');em=n.new('ShaderNodeEmission');t=n.new('ShaderNodeTexImage');t.image=ref;u=n.new('ShaderNodeUVMap');u.uv_map='ZY_FACIAL_PAINT';l.new(u.outputs[0],t.inputs[0]);l.new(t.outputs[0],em.inputs[0]);l.new(em.outputs[0],o.inputs[0])
transparent=bpy.data.materials.new('FACE_v019_停用旧眉线');transparent.use_nodes=True;n=transparent.node_tree.nodes;l=transparent.node_tree.links;n.clear();t=n.new('ShaderNodeBsdfTransparent');o=n.new('ShaderNodeOutputMaterial');l.new(t.outputs[0],o.inputs[0]);transparent.surface_render_method='DITHERED'

def uv_paint(ob):
    u=ob.data.uv_layers.get('ZY_FACIAL_PAINT') or ob.data.uv_layers.new(name='ZY_FACIAL_PAINT')
    for poly in ob.data.polygons:
        for li in poly.loop_indices:
            x,y,z=ob.data.vertices[ob.data.loops[li].vertex_index].co
            u.data[li].uv=((341+x/.0005)/1942,1-(315-(z-1.520)/.0005)/809)
uv_paint(body);uv_paint(face)
mask=body.data.attributes.new('ZY_FACIAL_PAINT_MASK','FLOAT','POINT');values=[]
patches=[(-.037,1.534,.029,.015),(.037,1.534,.029,.015),(0,1.482,.013,.025),(0,1.461,.027,.013)]
for v in body.data.vertices:
    x,y,z=v.co;w=0
    if y<-.065 and 1.442<z<1.553:
        for cx,cz,rx,rz in patches:
            d=((x-cx)/rx)**2+((z-cz)/rz)**2;w=max(w,max(0,min(1,(1.35-d)/.45)))
        w*=max(0,min(1,(-.065-y)/.022))*max(0,min(1,(.067-abs(x))/.008))
    values.append(w)
mask.data.foreach_set('value',np.array(values,np.float32));body.data.materials[0]=skin
for i in [0,6,7,8]:face.data.materials[i]=transparent
for i in [2,3,4]:face.data.materials[i]=eye_mat
face.data.materials[1]=emission('FACE_v019_口腔','614631')

# Cover the scalp with a shaped, closed hair mass. Locks conform to this
# surface and break its silhouette instead of hanging above an empty skull.
hc=bpy.data.collections['03_HAIR_头发'];rng=random.Random(1718)
dark=toon('HAIR_v019_暖黑','393630','292A2B','1E242B');warm=toon('HAIR_v019_暖灰','433B33','302E2C','232930');ink=emission('HAIR_v019_墨','262527')
for i,m in enumerate(body.data.materials):
    if m and m.name.startswith('HAIR_'):body.data.materials[i]=dark
center=Vector((0,-.012,1.572));radii=Vector((.093,.115,.093))
def sphere(theta,phi,offset=0):
    wave=.0018*math.sin(phi*7+theta*2)+.0012*math.sin(phi*13-theta*4)
    return center+Vector(((radii.x+offset+wave)*math.sin(theta)*math.cos(phi),(radii.y+offset+wave)*math.sin(theta)*math.sin(phi),(radii.z+offset)*math.cos(theta)))
vs=[];fs=[];N=96;R=18
for row in range(R):
    for j in range(N):
        phi=math.tau*j/N;front=max(0,-math.sin(phi));back=max(0,math.sin(phi))
        endz=1.529+.052*front-.047*back+.002*math.sin(j*2.3)
        last=math.acos(max(-.98,min(.98,(endz-center.z)/radii.z)))
        theta=.014+(last-.014)*row/(R-1);vs.append(sphere(theta,phi))
for row in range(R-1):
    for j in range(N):a=row*N+j;b=row*N+(j+1)%N;fs.append((a,b,b+N,a+N))
fs.append(tuple(reversed(range(N))))
cap=mesh('HAIR_v019_发型体积大形',vs,fs,dark,hc,rig);sub=cap.modifiers.new('发型大形细分','SUBSURF');sub.levels=sub.render_levels=1
sys.path.append(r'C:\Users\29207\.codex\skills\blender-lighting-rendering\scripts');import bx_light as BL
BL.outline_hull(cap,thickness=.0003,color=rgb('252426'),name='发型外轮廓')
locks=[]
def lock(name,pts,w=.010,d=.0027,shade=False):
    ob=guide(name,pts,w,d,warm if shade else dark,hc,rig,segments=20);locks.append(ob)
    if len(locks)%3==0:BL.outline_hull(ob,thickness=.00023,color=rgb('272527'),name='短发墨线')
    return ob

for row in range(2):
    for j in range(19):
        phi=math.tau*j/19+row*.21;theta=.22+row*.35+rng.uniform(-.14,.10)
        pts=[sphere(theta,phi,.002),sphere(theta+.17,phi+.08,.005),sphere(theta+.31,phi+.23,.009),sphere(theta+.46,phi+.35,.010+rng.random()*.007)]
        # A small tangent extension gives irregular short tips at the crown.
        pts[-1]+=(pts[-1]-pts[-2]).normalized()*.009
        lock('HAIR_v019_顶区层次_%s_%02d'%(row,j),pts,.008+rng.random()*.006,.0025,j%6==0)
for j in range(20):
    t=j/19;ex=-.084+.168*t
    if -.001<ex<.016:continue
    ey=-.137+.042*(abs(ex)/.084)**2
    ez=1.536+.026*math.exp(-((ex-.015)/.032)**2)+rng.uniform(-.006,.008)
    rootx=.016+ex*.55
    pts=[(rootx,-.060,1.638+rng.uniform(-.004,.006)),(ex*.76-.006,-.110,1.637),(ex-.007,-.148,1.587),(ex,ey,ez)]
    lock('HAIR_v019_额前_%02d'%j,pts,.010+rng.random()*.004,.0029,j%6==0)
for side in [-1,1]:
    for j in range(9):
        phi=(-.42+j*.19) if side>0 else (math.pi+.42-j*.19)
        theta=.99+rng.uniform(-.06,.06)
        pts=[sphere(theta,phi,.003),sphere(theta+.18,phi+.03,.006),sphere(theta+.41,phi+.08,.005),sphere(theta+.60,phi+.13,.004)]
        if j<3:pts[-1].z-=.004
        lock('HAIR_v019_侧后短发_%s_%02d'%(side,j),pts,.009+rng.random()*.004,.0025,j%7==0)
    for j in range(3):
        x=side*(.076+.003*j)
        lock('HAIR_v019_短鬓角_%s_%02d'%(side,j),[(x,-.047,1.59),(x+side*.004,-.055,1.572),(x+side*.001,-.058,1.541),(x,-.053,1.515+j*.005)],.0055,.002)


for j in range(21):
    phi=.12+(math.pi-.24)*j/20;theta=1.35+rng.uniform(-.05,.05)
    pts=[sphere(theta,phi,.002),sphere(theta+.26,phi+.06,.005),sphere(theta+.64,phi+.07,.005),sphere(theta+1.10,phi+.07,.006)]
    pts[-1].z-=rng.uniform(0,.008)
    lock('HAIR_v019_后颈短发_%02d'%j,pts,.007+rng.random()*.005,.0025,j%7==0)

# Ink ridges are attached to the frontmost points of real lock rings.
for j,ob in enumerate(locks):
    if j%4:continue
    pts=[]
    for row in range(3,17):
        p=min((ob.data.vertices[row*8+k].co for k in range(8)),key=lambda p:p.y).copy();p.y-=.00045;pts.append(p)
    line('HAIR_v019_细笔触_%03d'%j,pts,.00018,ink,hc,rig)


for ob in list(hc.objects):
    if ob.type!='MESH':continue
    u=ob.data.uv_layers.get('ZY_HAIR_PAINT') or ob.data.uv_layers.new(name='ZY_HAIR_PAINT')
    for p in ob.data.polygons:
        for li in p.loop_indices:
            x,y,z=ob.data.vertices[ob.data.loops[li].vertex_index].co
            u.data[li].uv=((341+x/.0005)/1942,1-(315-(z-1.520)/.0005)/809)
for mat in [dark,warm]:
    n=mat.node_tree.nodes;l=mat.node_tree.links;em=next(x for x in n if x.type=='EMISSION');base=em.inputs[0].links[0].from_socket
    t=n.new('ShaderNodeTexImage');t.image=ref;u=n.new('ShaderNodeUVMap');u.uv_map='ZY_HAIR_PAINT';l.new(u.outputs[0],t.inputs[0])
    bw=n.new('ShaderNodeRGBToBW');l.new(t.outputs[0],bw.inputs[0]);r=n.new('ShaderNodeMapRange');r.inputs['From Min'].default_value=.018;r.inputs['From Max'].default_value=.12;r.inputs['To Min'].default_value=.90;r.inputs['To Max'].default_value=0;r.clamp=True;l.new(bw.outputs[0],r.inputs[0])
    mix=n.new('ShaderNodeMixRGB');l.new(r.outputs[0],mix.inputs[0]);l.new(base,mix.inputs[1]);l.new(t.outputs[0],mix.inputs[2]);l.new(mix.outputs[0],em.inputs[0])
    mat['paint_method']='Reference dark pigment masked from skin/white pixels; actual 3D hair and UV.'

def cam(name,loc,target,scale):
    o=bpy.data.objects.new(name,bpy.data.cameras.new(name));sc.collection.objects.link(o);o.location=loc;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler();o.data.type='ORTHO';o.data.ortho_scale=scale;o.data.clip_start=.01;return o
cams=[('正面',cam('V019_CAM_正面',(0,-3,1.54),(0,-.02,1.54),.33)),('四分之三',cam('V019_CAM_四分之三',(1.15,-2.9,1.54),(0,-.02,1.54),.33)),('侧面',cam('V019_CAM_侧面',(3,-.02,1.54),(0,-.02,1.54),.33))]
sc.camera=cams[1][1];sc.render.resolution_x=1000;sc.render.resolution_y=1100;sc.render.resolution_percentage=100;sc.eevee.taa_render_samples=48;sc.view_settings.view_transform='Standard';sc.view_settings.look='None'
tx=bpy.data.texts.new('V019_头部校形说明');tx.write('用户已确认三视图接近目标，三维仍需明显改进。\n本文件是原生三维头部校形研究，不是最终生产资产。\n发型大形与发束为实际网格；局部绘制贴图只用于眉眼鼻唇。\n不使用v016整脸投射，v016测试失败并保留记录。\n服装、颈部、动画联动与造型一致性仍须分别验收。\n')
file=DST/'周砚_按确认三视图校形_v019.blend';bpy.ops.wm.save_as_mainfile(filepath=str(file),relative_remap=False)
for label,camob in cams:
    sc.camera=camob;sc.render.filepath=str(OUT/(label+'.png'));bpy.ops.render.render(write_still=True)
sc.camera=cams[1][1];bpy.ops.wm.save_as_mainfile(filepath=str(file),relative_remap=False)
report={'file':str(file),'status':'HEAD_SCULPT_STUDY_NOT_APPROVED','reference_user_feedback':'三视图接近，三维模型还差很多','hair_locks':len(locks),'reference_paint':'bounded feature patches, not whole-face projection','animation_revalidated':False}
(P/'07_检查/v019_头部校形.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8');print('RESULT '+json.dumps(report,ensure_ascii=False),flush=True)
