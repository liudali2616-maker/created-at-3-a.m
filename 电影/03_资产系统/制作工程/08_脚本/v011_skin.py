import bpy,math,numpy as np
from mathutils import Vector
from v011_core import *
def warp(co):
    a=np.array(co,dtype=np.float32,copy=True);x=a[:,0].copy();y=a[:,1].copy();z=a[:,2].copy()
    front=np.clip((-.075-y)/.035,0,1)
    cx=np.where(x>=0,.030,-.030)
    eye=np.exp(-((x-cx)/.031)**4-((z-1.520)/.024)**4)*front*np.clip((abs(x)-.007)/.006,0,1)
    a[:,0]+=(x-cx)*.14*eye;a[:,2]+=(z-1.520)*.07*eye
    # Remove bulky nasal wings and soften the realistic philtrum/lip profile.
    nose=np.exp(-(x/.022)**4-((z-1.480)/.033)**4)*front
    a[:,0]-=x*.13*nose;a[:,1]+=.0025*nose
    lip=np.exp(-(x/.033)**4-((z-1.4487)/.014)**4)*front
    a[:,0]+=x*.12*lip;a[:,1]+=.0015*lip
    cheek=np.exp(-((abs(x)-.050)/.021)**4-((z-1.490)/.045)**4)*front
    a[:,0]+=np.sign(x)*.0018*cheek
    chin=np.exp(-(x/.036)**4-((z-1.417)/.020)**4)*front
    a[:,2]+=.003*chin;a[:,0]+=x*.10*chin
    return a
def apply_warp(ob):
    if ob.type!='MESH':return
    original=np.empty(len(ob.data.vertices)*3,np.float32);ob.data.vertices.foreach_get('co',original)
    blocks=ob.data.shape_keys.key_blocks if ob.data.shape_keys else []
    for block in blocks:
        co=np.empty(len(block.data)*3,np.float32);block.data.foreach_get('co',co)
        block.data.foreach_set('co',warp(co.reshape(-1,3)).ravel())
    ob.data.vertices.foreach_set('co',warp(original.reshape(-1,3)).ravel());ob.data.update();rest_attribute(ob)
def iris_material():
    m=bpy.data.materials.new('SKIN_棕色虹膜与眼白');m.use_nodes=True;n=m.node_tree.nodes;l=m.node_tree.links;n.clear()
    uv=n.new('ShaderNodeTexCoord');uv.location=(-850,100)
    def dist(center):
        d=n.new('ShaderNodeVectorMath');d.operation='DISTANCE';d.inputs[1].default_value=(*center,0);l.new(uv.outputs['UV'],d.inputs[0]);return d.outputs['Value']
    def minimum(a,b):
        k=n.new('ShaderNodeMath');k.operation='MINIMUM';l.new(a,k.inputs[0]);l.new(b,k.inputs[1]);return k.outputs[0]
    d=minimum(dist((.296,.292)),dist((.707,.704)))
    ramp=n.new('ShaderNodeValToRGB');r=ramp.color_ramp;r.interpolation='CONSTANT'
    r.elements[0].position=0;r.elements[0].color=(*rgb('171411'),1)
    r.elements[1].position=.087;r.elements[1].color=(*rgb('F4E7D2'),1)
    for p,c in [(.028,'5D3C27'),(.054,'69442A'),(.073,'2B231E')]:e=r.elements.new(p);e.color=(*rgb(c),1)
    l.new(d,ramp.inputs[0])
    g=minimum(dist((.275,.320)),dist((.686,.732)))
    less=n.new('ShaderNodeMath');less.operation='LESS_THAN';less.inputs[1].default_value=.010;l.new(g,less.inputs[0])
    mix=n.new('ShaderNodeMixRGB');l.new(less.outputs[0],mix.inputs[0]);l.new(ramp.outputs[0],mix.inputs[1]);mix.inputs[2].default_value=(*rgb('FFF7E6'),1)
    em=n.new('ShaderNodeEmission');l.new(mix.outputs[0],em.inputs[0]);out=n.new('ShaderNodeOutputMaterial');l.new(em.outputs[0],out.inputs['Surface'])
    for i,node in enumerate(n):
        if node!=uv:node.location=(i*100-700,(i%3)*160-200)
    return m
def build(body,rig,skincol,detailcol):
    for ob in [body]+[o for o in bpy.data.objects if o.type=='MESH' and (o.name.startswith('FACE_'))]:apply_warp(ob)
    move(body,skincol);body.name='SKIN_周砚_连续人体与脸'
    skin=toon('SKIN_肤色与绘制','E5B17F','CF946E','95654F','ZY_肤色绘制')
    assign(body,skin)
    ca=body.data.color_attributes.new(name='ZY_肤色绘制',type='FLOAT_COLOR',domain='POINT')
    for v,entry in zip(body.data.vertices,ca.data):
        x,y,z=v.co;cheek=math.exp(-((abs(x)-.044)/.023)**2-((z-1.487)/.025)**2)*max(0,min(1,(-y-.075)/.03))
        lips=math.exp(-(x/.023)**4-((z-1.4487)/.0045)**4)*max(0,min(1,(-y-.10)/.03))
        entry.color=(1,.99-.055*cheek-.09*lips,.99-.08*cheek-.095*lips,1)
    # Deliberate normal editing simplifies anatomical shadows on the drawn face.
    vg=body.vertex_groups.new(name='ZY_简练脸部明暗')
    for v in body.data.vertices:
        x,y,z=v.co;w=max(0,min(1,(z-1.395)/.03))*max(0,min(1,(-y-.060)/.035))
        if w:vg.add([v.index],w,'REPLACE')
    normal_target=bpy.data.objects.new('SKIN_脸部明暗中心',None);skincol.objects.link(normal_target)
    normal_target.location=(0,.095,1.50);normal_target.parent=rig;normal_target.parent_type='BONE';normal_target.parent_bone='DEF-spine.006'
    rest=rig.data.bones['DEF-spine.006'].matrix_local.copy();rest.translation=rig.data.bones['DEF-spine.006'].tail_local
    normal_target.matrix_parent_inverse=rest.inverted()
    mod=body.modifiers.new('SKIN_控制脸部阴影形状','NORMAL_EDIT');mod.mode='RADIAL';mod.target=normal_target;mod.mix_factor=.72;mod.vertex_group=vg.name
    idx=list(body.modifiers).index(mod);hull=next(i for i,m in enumerate(body.modifiers) if m.name=='ZY_轮廓墨线');body.modifiers.move(idx,hull)
    for ob in list(bpy.data.objects):
        if ob.type!='MESH' or not ob.name.startswith('FACE_'):continue
        move(ob,detailcol)
        if ob.name=='FACE_眼球':assign(ob,iris_material())
        elif '眉_' in ob.name:
            ob.data.materials.clear();ob.data.materials.append(emission('SKIN_浓眉暖墨','30241F'))
            # Flatten the worried arch; give the brow a more alert oblique line.
            blocks=ob.data.shape_keys.key_blocks
            for k in blocks:
                for v in k.data:v.co.z-=.0018
        elif '上眼线_' in ob.name:
            ob.data.materials.clear();ob.data.materials.append(emission('SKIN_眼睑墨线','4D342B'))
    body['lookdev_note']='Original fictional adult character; revised geometry, vertex-painted skin and facial shadow normals.'
    return {'skin_material':skin.name,'skin_component':skincol.name,'eyes':'smaller procedural brown iris and warm sclera','face_shape':'continuous base mesh coordinates revised for all expression shapes'}
