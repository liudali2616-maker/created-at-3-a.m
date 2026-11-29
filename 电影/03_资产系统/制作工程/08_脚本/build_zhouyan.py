"""Reusable volumetric actor/look-development stage. No video/diffusion model.
Run headless with factory startup. Input files remain untouched.
"""
import bpy,bmesh,addon_utils,pathlib,sys,json,math,random,numpy as np
from mathutils import Vector
from mathutils.kdtree import KDTree
P=pathlib.Path(__file__).resolve().parents[1]
OLD=P.parent/'EP01-电影样片-20261018'
SOURCE=OLD/'三维角色验证-v1'/'周砚-三维动作底模-v3.blend'
ASSETS=pathlib.Path(r'E:\AI_Train\MPFB\assets')
TARGETS=pathlib.Path(r'C:\Users\29207\AppData\Roaming\Blender Foundation\Blender\5.4\extensions\user_default\mpfb\data\targets')
VERSION='v008'
DEST=P/'02_资产'/'角色'/'周砚'/('周砚_角色主资产_'+VERSION+'.blend')
RENDER=P/'06_渲染'/'角色造型'/VERSION
RENDER.mkdir(parents=True,exist_ok=True)
sys.path.append(r'C:\Users\29207\.codex\skills\blender-lighting-rendering\scripts')
import bx_light as BL
OWNER='凌晨三点_制作工程_周砚'

def asset(n):
    paths=list(ASSETS.rglob(n));assert len(paths)==1,(n,paths)
    return str(paths[0])

def collection(name,parent=None):
    c=bpy.data.collections.get(name) or bpy.data.collections.new(name)
    par=parent or bpy.context.scene.collection
    if c.name not in par.children:par.children.link(c)
    return c

def move_to(ob,c):
    for old in list(ob.users_collection):old.objects.unlink(ob)
    c.objects.link(ob);ob['project_owner']=OWNER

def emission(name,col):
    m=bpy.data.materials.new(name);m.use_fake_user=True;m.use_nodes=True;n=m.node_tree.nodes;n.clear()
    out=n.new('ShaderNodeOutputMaterial');em=n.new('ShaderNodeEmission');em.inputs['Color'].default_value=(*col,1)
    m.node_tree.links.new(em.outputs[0],out.inputs['Surface']);m.diffuse_color=(*col,1)
    return m

def pigment(name,light,shadow,mid=None):
    """Object-anchored, restrained pigment variation under a three-value ramp."""
    m=bpy.data.materials.new(name);m.use_fake_user=True;m.use_nodes=True;nt=m.node_tree;n=nt.nodes;n.clear();l=nt.links
    out=n.new('ShaderNodeOutputMaterial');em=n.new('ShaderNodeEmission')
    # Art-directed normal lighting gives stable value groups in this light NPR
    # rig. Cast-shadow/photoreal lighting remains a separate downstream stage.
    geo=n.new('ShaderNodeNewGeometry');dot=n.new('ShaderNodeVectorMath');dot.operation='DOT_PRODUCT'
    dot.inputs[1].default_value=tuple(Vector((-.60,-.72,.34)).normalized());l.new(geo.outputs['Normal'],dot.inputs[0])
    gain=n.new('ShaderNodeMath');gain.operation='MULTIPLY_ADD';gain.inputs[1].default_value=.55;gain.inputs[2].default_value=.35;l.new(dot.outputs['Value'],gain.inputs[0])
    tc=n.new('ShaderNodeTexCoord');noise=n.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=140;noise.inputs['Detail'].default_value=2
    l.new(tc.outputs['Generated'],noise.inputs['Vector'])
    mul=n.new('ShaderNodeMath');mul.operation='MULTIPLY';mul.inputs[1].default_value=.015;l.new(noise.outputs['Fac'],mul.inputs[0])
    add=n.new('ShaderNodeMath');add.operation='ADD';l.new(gain.outputs[0],add.inputs[0]);l.new(mul.outputs[0],add.inputs[1])
    ramp=n.new('ShaderNodeValToRGB');r=ramp.color_ramp;r.interpolation='LINEAR'
    r.elements[0].position=0;r.elements[0].color=(*shadow,1)
    r.elements[1].position=1;r.elements[1].color=(*light,1)
    middle=mid or tuple(a*.84+b*.16 for a,b in zip(light,shadow))
    for pos,col in [(.32,shadow),(.42,middle),(.62,middle),(.73,light)]:
        e=r.elements.new(pos);e.color=(*col,1)
    l.new(add.outputs[0],ramp.inputs[0])
    grain=n.new('ShaderNodeMixRGB');grain.blend_type='MULTIPLY';grain.inputs[0].default_value=.055
    l.new(ramp.outputs['Color'],grain.inputs[1]);l.new(noise.outputs['Color'],grain.inputs[2]);l.new(grain.outputs[0],em.inputs['Color']);l.new(em.outputs[0],out.inputs['Surface'])
    m.diffuse_color=(*light,1);m['style']='stable model-space pigment; three-value soft cel'
    return m

def bound_weights(body,points,rig):
    kd=KDTree(len(body.data.vertices))
    bg=body.vertex_groups['body'].index
    for v in body.data.vertices:
        if any(w.group==bg and w.weight>.5 for w in v.groups):kd.insert(v.co,v.index)
    kd.balance();dn={b.name for b in rig.data.bones if b.use_deform};gn={g.index:g.name for g in body.vertex_groups};out=[]
    for p in points:
        vi=kd.find(p)[1];ws={gn[w.group]:w.weight for w in body.data.vertices[vi].groups if gn[w.group] in dn};s=sum(ws.values());out.append({n:w/s for n,w in ws.items()})
    return out

def fitted_overshirt(body,rig,c,mat,ink):
    """One continuous torso/sleeve shell, with weights inherited vertex-for-vertex."""
    ob=body.copy();ob.data=body.data.copy();c.objects.link(ob);ob.name='COSTUME_敞开修身外套';ob['project_owner']=OWNER
    ob.shape_key_clear()
    for mod in list(ob.modifiers):ob.modifiers.remove(mod)
    bm=bmesh.new();bm.from_mesh(ob.data);bm.verts.ensure_lookup_table()
    bgi=ob.vertex_groups['body'].index;deform=bm.verts.layers.deform.active
    drop=[f for f in bm.faces if not all(v[deform].get(bgi,0)>.5 for v in f.verts)]
    bmesh.ops.delete(bm,geom=drop,context='FACES');bm.normal_update()
    # Garment ease is small at waist, larger at chest/shoulders; not a bulky suit.
    for v in bm.verts:
        z=v.co.z;ease=.025 if z<1.0 else .019
        v.co+=v.normal*ease
        if .90<z<1.34 and abs(v.co.x)<.20:
            # Very restrained folds anchored to the rest mesh, no per-frame noise.
            v.co.y+=.0017*math.sin(v.co.z*70+abs(v.co.x)*36)
    def cut(point,normal,faces=None):
        geom=set(faces or list(bm.faces))
        for f in list(geom):geom.update(f.edges);geom.update(f.verts)
        bmesh.ops.bisect_plane(bm,geom=list(geom),dist=1e-6,plane_co=point,plane_no=normal)
    cut((0,0,.86),(0,0,1));cut((0,0,1.402),(0,0,1))
    for side in [-1,1]:
        cut((side*.056,0,1.25),(side,0,.05),[f for f in bm.faces if f.calc_center_median().y<-.006])
    # Sleeve cuts follow each arm axis. A single exact clipping plane per
    # sleeve avoids deleting unsplit faces by their centroid (ragged edges).
    cuffs=[]
    for side,suffix in [(1,'L'),(-1,'R')]:
        bone=rig.data.bones['DEF-forearm.'+suffix]
        axis=(bone.tail_local-bone.head_local).normalized()
        point=bone.head_local.lerp(bone.tail_local,.25)
        cut(point,axis)
        cuffs.append((side,point,axis))
    drop=[]
    for f in bm.faces:
        a=f.calc_center_median();width=.056+(1.25-a.z)*.05
        sleeve_out=any(side*a.x>.17 and (a-point).dot(axis)>1e-6 for side,point,axis in cuffs)
        if a.z<.860001 or a.z>1.401999 or sleeve_out or (a.y<-.006 and abs(a.x)<width-1e-6):drop.append(f)
    bmesh.ops.delete(bm,geom=drop,context='FACES')
    loose=[v for v in bm.verts if not v.link_faces]
    if loose:bmesh.ops.delete(bm,geom=loose,context='VERTS')
    # A narrow rolled cuff uses the same skin weights as its sleeve boundary.
    bm.normal_update()
    for side,point,axis in cuffs:
        edges=[e for e in bm.edges if e.is_boundary and all(side*v.co.x>.17 and abs((v.co-point).dot(axis))<1e-4 for v in e.verts)]
        if edges:
            result=bmesh.ops.extrude_edge_only(bm,edges=edges,use_normal_flip=False)
            for v in result['geom']:
                if isinstance(v,bmesh.types.BMVert):v.co-=axis*.012;v.co+=v.normal*.004
    bm.normal_update();bm.to_mesh(ob.data);bm.free();ob.data.update();assign(ob,mat)
    arm=ob.modifiers.new('ZY_统一服装权重','ARMATURE');arm.object=rig;arm.use_deform_preserve_volume=True
    sub=ob.modifiers.new('ZY_布面平滑','SUBSURF');sub.levels=1;sub.render_levels=1
    sol=ob.modifiers.new('ZY_布料厚度','SOLIDIFY');sol.thickness=.0018;sol.offset=0
    normalize(ob,rig)
    # Separate collar flaps, weighted from the same continuous body.
    for side in [-1,1]:
        pts=[(side*.036,-.054,1.390),(side*.071,-.064,1.373),(side*.065,-.105,1.335),(side*.042,-.094,1.365)]
        collar=mesh('COSTUME_翻领_'+str(side),pts,[(0,3,2,1)] if side==1 else [(0,1,2,3)],mat,c,rig,bound_weights(body,pts,rig))
        sol=collar.modifiers.new('collar_thickness','SOLIDIFY');sol.thickness=.002
        BL.outline_hull(collar,thickness=.00065,color=(.017,.014,.024),name='ZY_领口墨线')
    return ob

def fitted_inner(body,rig,c,mat):
    """Visible cotton inset derived from the same fitted body as the outer layer."""
    ob=body.copy();ob.data=body.data.copy();c.objects.link(ob);ob.name='COSTUME_米白内搭';ob['project_owner']=OWNER;ob.shape_key_clear()
    for mod in list(ob.modifiers):ob.modifiers.remove(mod)
    bm=bmesh.new();bm.from_mesh(ob.data);idx=ob.vertex_groups['body'].index;d=bm.verts.layers.deform.active
    kill=[f for f in bm.faces if not all(v[d].get(idx,0)>.5 for v in f.verts)]
    bmesh.ops.delete(bm,geom=kill,context='FACES');bm.normal_update()
    for v in bm.verts:v.co+=v.normal*.006
    # An intentionally hidden inset boundary stays well behind the jacket front.
    for point,normal in [((0,0,.855),(0,0,1)),((0,0,1.385),(0,0,1)),((.12,0,0),(1,0,0)),((-.12,0,0),(1,0,0))]:
        bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),dist=1e-6,plane_co=point,plane_no=normal)
    kill=[]
    for f in bm.faces:
        a=f.calc_center_median()
        if a.z<.855001 or a.z>1.384999 or a.y>-.007 or abs(a.x)>.119999:kill.append(f)
    bmesh.ops.delete(bm,geom=kill,context='FACES')
    loose=[v for v in bm.verts if not v.link_faces]
    if loose:bmesh.ops.delete(bm,geom=loose,context='VERTS')
    for v in bm.verts:
        w=max(0,min(1,(v.co.z-1.33)/.055))
        neckline=1.350+.035*min(abs(v.co.x)/.075,1)**2
        v.co.z-=(1.385-neckline)*w
    bm.to_mesh(ob.data);bm.free();ob.data.update();assign(ob,mat)
    arm=ob.modifiers.new('ZY_统一服装权重','ARMATURE');arm.object=rig;arm.use_deform_preserve_volume=True
    sub=ob.modifiers.new('ZY_布面平滑','SUBSURF');sub.levels=1;sub.render_levels=1
    normalize(ob,rig);return ob

def assign(ob,mat):
    ob.data.materials.clear();ob.data.materials.append(mat)
    for p in ob.data.polygons:p.use_smooth=True;p.material_index=0

def normalize(ob,rig):
    dn={b.name for b in rig.data.bones if b.use_deform};names={g.index:g.name for g in ob.vertex_groups}
    for v in ob.data.vertices:
        ws=[(w.group,w.weight) for w in v.groups if names[w.group] in dn];s=sum(w for _,w in ws)
        if s>1e-8:
            for i,w in ws:ob.vertex_groups[i].add([v.index],w/s,'REPLACE')

def sculpt_face(body,parts):
    """Bake static macro values, then apply one coherent warp to every face key.
    The same map on open/closed lids preserves their contact during blinks.
    """
    keys=body.data.shape_keys.key_blocks;size=len(body.data.vertices)
    basis=np.empty(size*3,dtype=np.float32);keys[0].data.foreach_get('co',basis);basis=basis.reshape((-1,3))
    neutral=basis.copy();deltas={}
    for k in keys[1:]:
        co=np.empty(size*3,dtype=np.float32);k.data.foreach_get('co',co);delta=co.reshape((-1,3))-basis;deltas[k.name]=delta
        if not k.name.startswith('ACT_'):neutral+=delta*k.value
    li=body.vertex_groups['lips'].index
    idx=[v.index for v in body.data.vertices if any(g.group==li and g.weight>.25 for g in v.groups)]
    mouth=neutral[idx].mean(axis=0)
    def warp(co):
        a=co.copy();x=co[:,0];y=co[:,1];z=co[:,2]
        cx=np.where(x>=0,.02946,-.02946)
        front=np.clip((-.083-y)/.025,0,1)
        side=np.clip((np.abs(x)-.009)/.008,0,1)
        w=np.exp(-((x-cx)/.031)**4-((z-1.521)/.032)**4)*front*side
        a[:,0]+=(x-cx)*.40*w;a[:,2]+=(z-1.521)*.72*w
        # Simplify the long realistic nasal ridge for the approved drawn face.
        wn=np.exp(-(x/.023)**4-((z-1.484)/.032)**4)*front
        a[:,1]+=.007*wn
        wm=np.exp(-(x/.036)**4-((z-mouth[2])/.020)**4)*front
        a[:,1]+=.005*wm;a[:,2]+=(z-mouth[2])*(-.25)*wm
        return a
    newbasis=warp(neutral)
    for k in keys:
        co=neutral if k==keys[0] else neutral+deltas[k.name]
        k.data.foreach_set('co',warp(co).astype(np.float32).ravel())
        if k!=keys[0]:k.value=0
    body.data.vertices.foreach_set('co',newbasis.astype(np.float32).ravel());body.data.update()
    for ob in parts:
        if ob==body:continue
        for v in ob.data.vertices:
            if ob.name.endswith('.low-poly'):
                cx=.02946 if v.co.x>=0 else -.02946
                v.co.x=cx+(v.co.x-cx)*1.35;v.co.z=1.521+(v.co.z-1.521)*1.60
            elif ob.name.endswith('.teeth_base') or ob.name.endswith('.tongue01'):
                p=warp(np.array([list(v.co)],dtype=np.float32))[0];v.co=p
        ob.data.update()
    return {'method':'one coordinate warp applied to every shape key; macro shape frozen into neutral basis','mouth_center':mouth.tolist(),'eye_aperture_scale_vertical':1.72,'eye_mesh_scale_vertical':1.60}

def mesh(name,vs,fs,mat,c,rig=None,weights=None):
    me=bpy.data.meshes.new(name+'_mesh');me.from_pydata(vs,[],fs);me.update();ob=bpy.data.objects.new(name,me);c.objects.link(ob);ob['project_owner']=OWNER
    assign(ob,mat)
    if rig:
        ob.parent=rig
        if weights:
            for i,ws in enumerate(weights):
                for n,w in ws.items():
                    g=ob.vertex_groups.get(n) or ob.vertex_groups.new(name=n);g.add([i],w,'REPLACE')
        else:
            g=ob.vertex_groups.new(name='DEF-spine.006');g.add(list(range(len(vs))),1,'REPLACE')
        mod=ob.modifiers.new('ZY_deform','ARMATURE');mod.object=rig;mod.use_deform_preserve_volume=True
    return ob

def stroke(name,pts,radius,mat,c,rig,bone='DEF-spine.006'):
    cu=bpy.data.curves.new(name+'_curve','CURVE');cu.dimensions='3D';cu.resolution_u=12;cu.bevel_depth=radius;cu.bevel_resolution=2
    sp=cu.splines.new('BEZIER');sp.bezier_points.add(len(pts)-1)
    for i,(p,co) in enumerate(zip(sp.bezier_points,pts)):
        p.co=co;p.handle_left_type=p.handle_right_type='AUTO';p.radius=.25 if i in [0,len(pts)-1] else 1
    ob=bpy.data.objects.new(name,cu);c.objects.link(ob);cu.materials.append(mat);ob['project_owner']=OWNER
    # Bone parent preserving rest-space geometry.
    ob.parent=rig;ob.parent_type='BONE';ob.parent_bone=bone
    rest=rig.data.bones[bone].matrix_local.copy();rest.translation=rig.data.bones[bone].tail_local
    ob.matrix_parent_inverse=rest.inverted()
    return ob

def facial_ink(name,pts,radius,mat,c,body,rig):
    """Ink is a skinned mesh with the same facial deltas, not a floating decal."""
    samples=[]
    for j in range(len(pts)-1):
        a,b=Vector(pts[j]),Vector(pts[j+1])
        for i in range(5):samples.append(a.lerp(b,i/5))
    samples.append(Vector(pts[-1]));vs=[];fs=[];weights=[];near=[]
    kd=KDTree(len(body.data.vertices))
    for v in body.data.vertices:kd.insert(v.co,v.index)
    kd.balance();dn={b.name for b in rig.data.bones if b.use_deform};gname={g.index:g.name for g in body.vertex_groups}
    for i,p in enumerate(samples):
        vi=kd.find(p)[1];near.append(vi)
        ws={gname[g.group]:g.weight for g in body.data.vertices[vi].groups if gname[g.group] in dn};total=sum(ws.values());ws={n:w/total for n,w in ws.items()}
        r=radius*(.25+.75*math.sin(math.pi*(i+.5)/len(samples))**.6)
        for q in range(6):
            angle=2*math.pi*q/6;vs.append(p+Vector((0,math.cos(angle)*r,math.sin(angle)*r)));weights.append(ws)
    for i in range(len(samples)-1):
        for q in range(6):a=i*6+q;b=i*6+(q+1)%6;fs.append((a,b,b+6,a+6))
    ob=mesh(name,vs,fs,mat,c,rig,weights);ob.shape_key_add(name='Basis')
    basis=body.data.shape_keys.key_blocks[0]
    for source in body.data.shape_keys.key_blocks:
        if not source.name.startswith('ACT_'):continue
        key=ob.shape_key_add(name=source.name);key.value=0
        for i in range(len(vs)):
            vi=near[i//6];key.data[i].co+=source.data[vi].co-basis.data[vi].co
        d=key.driver_add('value').driver;d.expression='face'
        var=d.variables.new();var.name='face';var.type='SINGLE_PROP';var.targets[0].id_type='KEY';var.targets[0].id=body.data.shape_keys;var.targets[0].data_path='key_blocks["'+source.name+'"].value'
    return ob

def eye_material():
    """Analytic UV iris, pupil, sclera and catchlights: no painted image edits."""
    m=bpy.data.materials.new('ZY_手绘棕色虹膜');m.use_nodes=True;n=m.node_tree.nodes;n.clear();l=m.node_tree.links
    tc=n.new('ShaderNodeTexCoord');out=n.new('ShaderNodeOutputMaterial');em=n.new('ShaderNodeEmission')
    def distance(center):
        node=n.new('ShaderNodeVectorMath');node.operation='DISTANCE';node.inputs[1].default_value=(*center,0);l.new(tc.outputs['UV'],node.inputs[0]);return node.outputs['Value']
    def minimum(a,b):
        no=n.new('ShaderNodeMath');no.operation='MINIMUM';l.new(a,no.inputs[0]);l.new(b,no.inputs[1]);return no.outputs[0]
    dist=minimum(distance((.296,.292)),distance((.707,.704)))
    ramp=n.new('ShaderNodeValToRGB');r=ramp.color_ramp;r.interpolation='CONSTANT'
    r.elements.remove(r.elements[1]);r.elements[0].position=0;r.elements[0].color=(.003,.002,.003,1)
    for pos,col in [(.038,(.09,.045,.020)),(.080,(.055,.025,.010)),(.103,(.012,.008,.008)),(.119,(.80,.77,.69))]:
        e=r.elements.new(pos);e.color=(*col,1)
    l.new(dist,ramp.inputs[0])
    glint=minimum(distance((.264,.334)),distance((.675,.746)))
    gate=n.new('ShaderNodeMath');gate.operation='LESS_THAN';gate.inputs[1].default_value=.014;l.new(glint,gate.inputs[0])
    mix=n.new('ShaderNodeMixRGB');mix.blend_type='MIX';l.new(gate.outputs[0],mix.inputs[0]);l.new(ramp.outputs[0],mix.inputs[1]);mix.inputs[2].default_value=(.94,.92,.86,1)
    l.new(mix.outputs[0],em.inputs['Color']);l.new(em.outputs[0],out.inputs['Surface']);return m

def hair_mesh(rig,c,mats):
    rng=random.Random(1031)
    center=Vector((0,-.022,1.563));rx,ry,rz=.081,.105,.102
    def point(theta,phi,out=0):
        v=Vector((rx*math.sin(phi)*math.sin(theta),-ry*math.sin(phi)*math.cos(theta),rz*math.cos(phi)))
        return center+v+v.normalized()*out
    vs=[];fs=[];cols=64;rows=13
    for j in range(rows):
        t=j/(rows-1)
        for i in range(cols):
            theta=2*math.pi*i/cols
            end=1.28+.88*(1-math.cos(theta))*.5
            phi=.035+(end-.035)*t
            vs.append(point(theta,phi))
    for j in range(rows-1):
        for i in range(cols):
            a=j*cols+i;b=j*cols+(i+1)%cols;fs.append((a,a+cols,b+cols,b))
    pole=len(vs);vs.append(point(0,0))
    for i in range(cols):fs.append((pole,i,(i+1)%cols))
    cap=mesh('ZY_Hair_根部体积',vs,fs,mats['hair'],c,rig)
    # Crown-to-fringe clumps, each a curved, tapered, three-dimensional surface.
    locks=[]
    angles=[-1.62+i*3.24/12 for i in range(13)]+[1.70+i*(2*math.pi-3.40)/13 for i in range(14)]
    for k,endtheta in enumerate(angles):
        front=math.cos(endtheta)>0
        endtheta+=rng.uniform(-.09,.09)
        endphi=(1.40+.50*rng.random()) if front else (1.89+.38*rng.random())
        startphi=.24+.34*rng.random();turn=.42+.23*rng.random()
        width=.20+.10*rng.random()
        lvs=[];lfs=[];centers=[]
        steps=14;across=5
        for j in range(steps):
            t=j/(steps-1);phi=startphi+(endphi-startphi)*t
            # Front locks sweep from a side part rather than radiating in
            # identical vertical strips from one central point.
            root_theta=1.05+.20*math.sin(k*1.73)
            theta=(root_theta*(1-t)**1.15+endtheta*(1-(1-t)**1.15)) if front else endtheta+turn*(1-t)**1.25
            profile=max(.005,math.sin(math.pi*(.07+.93*t))**.55)
            for q in range(across):
                u=(q/(across-1)*2-1)
                v=point(theta+u*width*profile,phi,.004+(1-u*u)*.007+math.sin(math.pi*t)*(.009 if front else .006))
                # Some tips flick away from the skull for the broken silhouette.
                v+=Vector((math.sin(theta),-math.cos(theta),.32))*(t**8)*(.012+rng.random()*.006)
                lvs.append(v)
            centers.append(point(theta,phi,.011+math.sin(math.pi*t)*.006))
        for j in range(steps-1):
            for q in range(across-1):
                a=j*across+q;lfs.append((a,a+across,a+1+across,a+1))
        lock=mesh('ZY_Hair_束_%02d'%k,lvs,lfs,mats['hair'] if k%4 else mats['hair_lit'],c,rig)
        sub=lock.modifiers.new('soft_clump_surface','SUBSURF');sub.levels=1;sub.render_levels=1
        sol=lock.modifiers.new('hair_volume','SOLIDIFY');sol.thickness=.0015
        BL.outline_hull(lock,thickness=.00030,color=(.010,.012,.020),name='ZY_Hair_Ink')
        if k%3==0:stroke('ZY_Hair_流向线_%02d'%k,centers[3:12:2],.00032,mats['ink'],c,rig)
        locks.append(lock)
    # Short secondary locks break the crown and temple silhouette.
    for k in range(12):
        theta=-1.5+k*3.0/11;phi=.65+.28*(k%3)/2
        a=point(theta+.3,phi,.004);b=point(theta,.9+phi*.4,.019);tip=point(theta-.18,phi+.50,.014)
        normal=Vector((math.sin(theta),-math.cos(theta),.7)).normalized();tip+=normal*(.012 if k%2 else .018)
        tangent=Vector((math.cos(theta),math.sin(theta),0))*.013
        ob=mesh('ZY_Hair_碎发_%02d'%k,[a-tangent,a+tangent,b+tangent*.7,tip,b-tangent*.7],[(0,4,3,2,1)],mats['hair_lit'] if k%4==0 else mats['hair'],c,rig)
        sol=ob.modifiers.new('tip_volume','SOLIDIFY');sol.thickness=.0013
        BL.outline_hull(ob,thickness=.00035,color=(.010,.012,.020),name='ZY_Hair_Ink');locks.append(ob)
    return cap,locks

def aim(sc,name,loc,target,ortho):
    ob=bpy.data.objects.new(name,bpy.data.cameras.new(name));sc.collection.objects.link(ob)
    ob.location=loc;ob.rotation_euler=(Vector(target)-ob.location).to_track_quat('-Z','Y').to_euler();ob.data.type='ORTHO';ob.data.ortho_scale=ortho;ob.data.clip_start=.01;ob.data.clip_end=100
    ob.data.show_passepartout=True;ob.data.passepartout_alpha=1;ob['project_owner']=OWNER
    return ob

def render(sc,cam,path):
    sc.camera=cam;sc.render.filepath=str(path);bpy.ops.render.render(write_still=True)

def main():
    addon_utils.enable('rigify',default_set=True,persistent=False)
    addon_utils.enable('bl_ext.user_default.mpfb',default_set=True,persistent=False)
    from bl_ext.user_default.mpfb.services.humanservice import HumanService
    from bl_ext.user_default.mpfb.services.targetservice import TargetService
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE));sc=bpy.context.scene;sc.name='周砚_造型与绑定工作台'
    body=bpy.data.objects['ZhouYan_3D_Body_Baseline'];rig=body.parent
    # Source animation is retained in a named action, neutral lookdev uses REST.
    rig.name='RIG_ZhouYan_3D';rig['asset_id']='ZHOUYAN';rig['source_action']='six-second B-voice motion proof'
    character=collection('CHAR_ZhouYan_三维主资产');geo=collection('01_连续人体',character);dress=collection('02_配送站修身便装',character);haircol=collection('03_黑色碎发',character);detail=collection('04_五官与结构线',character)
    parts=[o for o in bpy.data.objects if o.type=='MESH' and (o==body or o.parent==rig)]
    for o in parts:move_to(o,geo if o==body else detail)
    move_to(rig,character)
    for o in list(bpy.data.objects):
        if o.type in ['CAMERA','LIGHT']:bpy.data.objects.remove(o,do_unlink=True)
    for o in list(parts):
        if o.name.endswith('.short04') or o.name.endswith('.eyebrow001'):
            parts.remove(o);bpy.data.objects.remove(o,do_unlink=True)
    rig.data.pose_position='REST';sc.frame_set(1)
    if body.data.shape_keys:
        for k in body.data.shape_keys.key_blocks:
            if k.name.startswith('ACT_'):k.value=0
    # Identity morphs are editable and leave neck/arm topology connected.
    morphs={'chin/chin-width-decr.target.gz':.40,'chin/chin-height-incr.target.gz':.12,
            'head/head-fat-decr.target.gz':.25,'head/head-invertedtriangular.target.gz':.15,
            'nose/nose-scale-horiz-decr.target.gz':.18,
            'eyes/l-eye-scale-incr.target.gz':.12,'eyes/r-eye-scale-incr.target.gz':.12}
    for rel,w in morphs.items():TargetService.load_target(body,str(TARGETS/rel),weight=w,name='DESIGN_'+pathlib.Path(rel).name.split('.')[0])
    face_sculpt=sculpt_face(body,parts)
    mats={
        'skin':pigment('ZY_肤色_手绘',(.72,.47,.29),(.40,.235,.17),(.64,.385,.24)),
        'ivory':pigment('ZY_米白内搭_棉布',(.77,.72,.62),(.43,.43,.43)),
        'navy':pigment('ZY_海军蓝外套_棉布',(.055,.069,.099),(.019,.025,.046),(.038,.047,.071)),
        'pants':pigment('ZY_炭灰长裤',(.063,.075,.090),(.025,.032,.047)),
        'hair':pigment('ZY_墨黑发束',(.028,.024,.026),(.008,.009,.016),(.017,.017,.022)),
        'hair_lit':pigment('ZY_发束微暖面',(.041,.034,.031),(.010,.011,.017),(.023,.021,.024)),
        'ink':emission('ZY_暖墨结构线',(.014,.012,.016)),
        'teeth':emission('ZY_牙齿',(.68,.65,.57)),
        'tongue':pigment('ZY_口腔',(.20,.07,.065),(.055,.020,.025)),
        'shoe':pigment('ZY_鞋',(.095,.10,.115),(.025,.030,.043)),
    }
    assign(body,mats['skin']);body.name='GEO_ZhouYan_连续人体'
    # The old tee's deletion mask would hide skin under the new curved collar
    # and longer sleeves. Keep the continuous body under the new garments.
    for mod in list(body.modifiers):
        if mod.type=='MASK' and mod.name=='Delete.male_casualsuit04':body.modifiers.remove(mod)
    tee=next(o for o in parts if o.name.endswith('.male_casualsuit04'))
    assign(tee,mats['ivory']);tee.data.materials.append(mats['pants'])
    # Keep only the pants from the system garment. Both visible shirt layers
    # now come from the same fitted source and share vertex weight mapping.
    bm=bmesh.new();bm.from_mesh(tee.data)
    # Separate the garment's connected components, retaining the complete
    # trousers up to their true waist (0.924 m), rather than truncating at 0.88.
    visited=set();pants=set()
    for start in bm.verts:
        if start in visited:continue
        todo=[start];visited.add(start);island=[]
        while todo:
            v=todo.pop();island.append(v)
            for e in v.link_edges:
                other=e.other_vert(v)
                if other not in visited:visited.add(other);todo.append(other)
        if max(v.co.z for v in island)<1.1:pants.update(island)
    bmesh.ops.delete(bm,geom=[v for v in bm.verts if v not in pants],context='VERTS')
    for f in bm.faces:f.material_index=1
    bm.to_mesh(tee.data);bm.free();tee.data.update();tee.name='COSTUME_炭灰长裤';move_to(tee,dress)
    outer=fitted_overshirt(body,rig,dress,mats['navy'],mats['ink']);parts.append(outer)
    inner=fitted_inner(body,rig,dress,mats['ivory']);parts.append(inner)
    for o in parts:
        if o.name.endswith('.low-poly'):
            # Preserve the supplied UV eye texture; an emission component keeps
            # the whites/iris readable inside a stylized eye socket.
            assign(o,eye_material());o.name='FACE_眼球'
        elif o.name.endswith('.teeth_base'):assign(o,mats['teeth']);o.name='FACE_牙齿'
        elif o.name.endswith('.tongue01'):assign(o,mats['tongue']);o.name='FACE_舌头'
        elif o.name.endswith('.shoes01'):assign(o,mats['shoe']);o.name='COSTUME_日常鞋';move_to(o,dress)
        normalize(o,rig)
        for mod in o.modifiers:
            if mod.type=='ARMATURE':mod.use_deform_preserve_volume=(mod.use_multi_modifier or o!=body)
    # Brows are actual tapered strokes, fitted to the rest-space head.
    for side in [-1,1]:
        pts=[(side*.012,-.143,1.532),(side*.027,-.145,1.535),(side*.042,-.138,1.537),(side*.055,-.127,1.533)]
        facial_ink('FACE_眉_'+str(side),pts,.00185,mats['ink'],detail,body,rig)
        pts=[(side*.013,-.138,1.517),(side*.023,-.142,1.526),(side*.034,-.141,1.527),(side*.047,-.132,1.521)]
        facial_ink('FACE_上眼线_'+str(side),pts,.00075,mats['ink'],detail,body,rig)
    cap,locks=hair_mesh(rig,haircol,mats)
    for o in [body,outer,tee]:BL.outline_hull(o,thickness=.00065,color=(.017,.014,.024),name='ZY_轮廓墨线')
    # A clear, stable NPR presentation with a calm paper-colored background.
    sc.render.engine='BLENDER_EEVEE';sc.eevee.taa_render_samples=32;sc.eevee.use_raytracing=False
    sc.render.resolution_x=1080;sc.render.resolution_y=1080;sc.render.resolution_percentage=100
    sc.render.image_settings.media_type='IMAGE';sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGBA';sc.render.film_transparent=False
    sc.render.use_sequencer=False;sc.render.fps=24;sc.frame_start=1;sc.frame_end=144
    sc.view_settings.view_transform='Standard';sc.view_settings.look='None';sc.view_settings.exposure=0;sc.view_settings.gamma=1
    world=bpy.data.worlds.new('ZY_造型纸面背景');world.use_nodes=True;world.node_tree.nodes['Background'].inputs[0].default_value=(.72,.70,.64,1);world.node_tree.nodes['Background'].inputs[1].default_value=.8;sc.world=world
    lc=collection('LIGHT_造型检查')
    for name,loc,energy,size in [('窗侧主光',(-2.4,-3.8,4.0),420,.4),('柔和补光',(2.8,-2.0,2.4),65,1.6),('窗边轮廓',(1.3,1.8,3.5),200,.6)]:
        ob=bpy.data.objects.new(name,bpy.data.lights.new(name,'AREA'));lc.objects.link(ob);ob.location=loc;ob.rotation_euler=(Vector((0,0,1.45))-ob.location).to_track_quat('-Z','Y').to_euler();ob.data.energy=energy;ob.data.size=size;ob['project_owner']=OWNER
    # Neutral body with arms down uses the previously authored idle pose.
    rig.data.pose_position='POSE';sc.frame_set(1)
    for k in body.data.shape_keys.key_blocks:
        if k.name.startswith('ACT_'):k.value=0
    # Put review on a neutral closed mouth, the full test action remains available.
    if body.data.shape_keys.animation_data:
        if body.data.shape_keys.animation_data.action:body.data.shape_keys.animation_data.action.use_fake_user=True
        body.data.shape_keys.animation_data.action=None
    cams={
        'front':aim(sc,'CAM_01_正面',(0,-4,1.53),(0,-.03,1.42),.64),
        'threequarter':aim(sc,'CAM_02_三分之四',(.95,-3.6,1.55),(0,-.025,1.42),.64),
        'side':aim(sc,'CAM_03_侧面',(3.5,-.25,1.52),(0,-.02,1.44),.56),
        'body':aim(sc,'CAM_04_半身',(.9,-3.7,1.50),(0,-.025,1.14),1.20),
    }
    bpy.context.view_layer.update()
    for name in ['threequarter','front','side','body']:
        render(sc,cams[name],RENDER/('周砚_'+name+'.png'))
    sc.camera=cams['threequarter']
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                sp=area.spaces.active;sp.region_3d.view_perspective='CAMERA';sp.shading.type='MATERIAL';sp.shading.use_scene_lights=True;sp.shading.use_scene_world=True;sp.overlay.show_overlays=False
    if sc.sequence_editor:
        for strip in sc.sequence_editor.strips_all:
            if strip.type=='SOUND':strip.sound.filepath=str(P/'05_配音'/'周砚_B'/'配送站_对白_6秒.wav')
    # Asset-browser collection and instructions travel inside the native file.
    character.asset_mark();character.asset_data.description='周砚真实三维连续人体、配套服装、发束、Rigify 控制；造型工作候选'
    tx=bpy.data.texts.new('README_制作入口');tx.write('本文件是当前三维角色开发入口。旧二维分层工程已退役为参考。\n当前外观是工作候选，未宣称人物最终定稿。\n工作次序：造型→动作服装检查→配送站剧情镜头。\n动作底模的 B 声线和六秒骨架动作已保留。\n')
    bpy.ops.file.pack_all();DEST.parent.mkdir(parents=True,exist_ok=True)
    if sc.sequence_editor:
        for strip in sc.sequence_editor.strips_all:
            if strip.type=='SOUND':strip.sound.filepath=bpy.path.relpath(str(P/'05_配音'/'周砚_B'/'配送站_对白_6秒.wav'),start=str(DEST.parent))
    bpy.ops.wm.save_as_mainfile(filepath=str(DEST),relative_remap=False)
    report={'file':str(DEST),'body':body.name,'continuous_body_vertices':len(body.data.vertices),'identity_morphs':morphs,'face_sculpt':face_sculpt,'hair_clumps':len(locks),'rendered_views':list(cams),'old_cutout_objects':sum(o.name.startswith('ART_') for o in sc.objects),'render_engine':sc.render.engine,'stage':'LOOKDEV_CANDIDATE','rig_bones':len(rig.data.bones),'packed_images':sum(i.packed_file is not None for i in bpy.data.images),'pending':['render visual review','posed costume review','final likeness approval','GUI rig panel not verified']}
    (P/'07_检查'/'造型构建记录.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print('RESULT '+json.dumps(report,ensure_ascii=False),flush=True)

if __name__=='__main__':main()
