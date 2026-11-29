"""Native Blender component tools for Zhou Yan look development."""
import bpy,bmesh,math,numpy as np
from mathutils import Vector
from mathutils.kdtree import KDTree
from mathutils.bvhtree import BVHTree
OWNER='ZHOUYAN_COMPONENT_REBUILD_011'
def rgb(code):
    h=code.lstrip('#');v=[int(h[i:i+2],16)/255 for i in (0,2,4)]
    return tuple(x/12.92 if x<.04045 else ((x+.055)/1.055)**2.4 for x in v)
def collection(name,parent=None):
    c=bpy.data.collections.get(name) or bpy.data.collections.new(name)
    par=parent or bpy.context.scene.collection
    if c.name not in par.children:par.children.link(c)
    return c
def move(ob,c):
    for old in list(ob.users_collection):old.objects.unlink(ob)
    c.objects.link(ob);ob['project_owner']=OWNER
def emission(name,color):
    m=bpy.data.materials.new(name);m.use_nodes=True;nt=m.node_tree;nt.nodes.clear()
    o=nt.nodes.new('ShaderNodeOutputMaterial');e=nt.nodes.new('ShaderNodeEmission');e.inputs[0].default_value=(*rgb(color),1)
    nt.links.new(e.outputs[0],o.inputs['Surface']);m.diffuse_color=(*rgb(color),1);return m
def rest_attribute(ob):
    if ob.type!='MESH':return
    att=ob.data.attributes.get('ZY_rest') or ob.data.attributes.new('ZY_rest','FLOAT_VECTOR','POINT')
    co=np.empty(len(ob.data.vertices)*3,np.float32);ob.data.vertices.foreach_get('co',co);att.data.foreach_set('vector',co)
def toon(name,light,mid,shadow,paint=None):
    """A restrained painted palette; pigment is attached to rest coordinates."""
    m=bpy.data.materials.new(name);m.use_nodes=True;nt=m.node_tree;n=nt.nodes;l=nt.links;n.clear()
    out=n.new('ShaderNodeOutputMaterial');out.location=(800,60)
    em=n.new('ShaderNodeEmission');em.location=(590,60);l.new(em.outputs[0],out.inputs['Surface'])
    geo=n.new('ShaderNodeNewGeometry');geo.location=(-900,240)
    dot=n.new('ShaderNodeVectorMath');dot.operation='DOT_PRODUCT';dot.location=(-690,240)
    dot.inputs[1].default_value=tuple(Vector((-.56,-.72,.40)).normalized());l.new(geo.outputs['Normal'],dot.inputs[0])
    ramp=n.new('ShaderNodeValToRGB');ramp.location=(-440,240);r=ramp.color_ramp;r.interpolation='LINEAR'
    colors=[(.0,shadow),(.14,shadow),(.25,mid),(.55,mid),(.68,light),(1.,light)]
    r.elements[0].position=0;r.elements[0].color=(*rgb(shadow),1);r.elements[1].position=1;r.elements[1].color=(*rgb(light),1)
    for pos,c in colors[1:-1]:e=r.elements.new(pos);e.color=(*rgb(c),1)
    l.new(dot.outputs['Value'],ramp.inputs[0]);color=ramp.outputs['Color']
    if paint:
        a=n.new('ShaderNodeVertexColor');a.layer_name=paint;a.location=(-190,-30)
        mix=n.new('ShaderNodeMixRGB');mix.blend_type='MULTIPLY';mix.inputs[0].default_value=1;mix.location=(30,160)
        l.new(color,mix.inputs[1]);l.new(a.outputs['Color'],mix.inputs[2]);color=mix.outputs[0]
    att=n.new('ShaderNodeAttribute');att.attribute_name='ZY_rest';att.location=(-450,-300)
    tex=n.new('ShaderNodeTexNoise');tex.inputs['Scale'].default_value=420;tex.inputs['Detail'].default_value=2;tex.location=(-220,-300)
    l.new(att.outputs['Vector'],tex.inputs['Vector'])
    grain=n.new('ShaderNodeMixRGB');grain.blend_type='MULTIPLY';grain.inputs[0].default_value=.026;grain.location=(310,60)
    l.new(color,grain.inputs[1]);l.new(tex.outputs['Color'],grain.inputs[2]);l.new(grain.outputs[0],em.inputs[0])
    m.diffuse_color=(*rgb(light),1);m['style']='restrained cel value groups, rest-space pigment';return m
def assign(ob,mat):
    ob.data.materials.clear();ob.data.materials.append(mat)
    for f in ob.data.polygons:f.material_index=0;f.use_smooth=True
    rest_attribute(ob)
def mesh(name,vs,fs,mat,col,rig=None,weights=None):
    me=bpy.data.meshes.new(name+'_MESH');me.from_pydata(vs,[],fs);me.update()
    bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(me);bm.free()
    ob=bpy.data.objects.new(name,me);col.objects.link(ob);ob['project_owner']=OWNER;assign(ob,mat)
    if rig:
        ob.parent=rig
        if weights is None:weights=[{'DEF-spine.006':1} for _ in vs]
        for i,ws in enumerate(weights):
            total=sum(ws.values())
            for name,w in ws.items():
                g=ob.vertex_groups.get(name) or ob.vertex_groups.new(name=name);g.add([i],w/total,'REPLACE')
        a=ob.modifiers.new('统一角色骨架','ARMATURE');a.object=rig;a.use_deform_preserve_volume=True
    return ob
def binder(body,rig):
    group=body.vertex_groups['body'].index;kd=KDTree(len(body.data.vertices));names={g.index:g.name for g in body.vertex_groups};dn={b.name for b in rig.data.bones if b.use_deform}
    for v in body.data.vertices:
        if any(g.group==group and g.weight>.5 for g in v.groups):kd.insert(v.co,v.index)
    kd.balance()
    def bind(points):
        result=[]
        for p in points:
            _,vi,_=kd.find(p);ws={names[g.group]:g.weight for g in body.data.vertices[vi].groups if names[g.group] in dn}
            result.append(ws)
        return result
    return bind
def skin_tree(body):
    return BVHTree.FromObject(body,bpy.context.evaluated_depsgraph_get())
def surface(tree,x,z,offset=.001):
    hit,normal,idx,d=tree.ray_cast(Vector((x,-.70,z)),Vector((0,1,0)))
    if hit is None:raise ValueError(('no surface',x,z))
    return Vector((x,hit.y-offset,z))
def line(name,points,width,mat,col,rig=None,weights=None):
    # A smooth tapered ribbon with actual volume; optional inherited skin weights.
    vs=[];fs=[];ww=[]
    for i,p in enumerate(points):
        p=Vector(p);r=width*(.25+.75*math.sin(math.pi*(i+.5)/len(points))**.45)
        for q in range(6):
            a=q*math.tau/6;vs.append(p+Vector((0,math.cos(a)*r,math.sin(a)*r)))
            if weights:ww.append(weights[i])
    for i in range(len(points)-1):
        for q in range(6):a=i*6+q;b=i*6+(q+1)%6;fs.append((a,b,b+6,a+6))
    ob=mesh(name,vs,fs,mat,col,rig,ww if weights else None)
    return ob
def cubic(points,t):
    a,b,c,d=[Vector(p) for p in points]
    return a*(1-t)**3+b*(3*(1-t)**2*t)+c*(3*(1-t)*t*t)+d*t**3
def guide(name,points,width,depth,mat,col,rig,segments=18):
    vs=[];fs=[];rings=8
    for j in range(segments):
        t=j/(segments-1);p=cubic(points,t)
        tangent=(cubic(points,min(1,t+.005))-cubic(points,max(0,t-.005))).normalized()
        radial=(p-Vector((0,-.018,1.56))).normalized();normal=radial-tangent*radial.dot(tangent)
        if normal.length<.01:normal=Vector((0,-1,0))
        normal.normalize();side=tangent.cross(normal).normalized()
        w=width*(.50+.75*math.sin(math.pi*t)**.7)*(1-t)**.5+.00012
        for q in range(rings):
            a=math.tau*q/rings;vs.append(p+side*(math.cos(a)*w)+normal*(math.sin(a)*depth*w/width))
    for j in range(segments-1):
        for q in range(rings):a=j*rings+q;b=j*rings+(q+1)%rings;fs.append((a,b,b+rings,a+rings))
    fs.append(tuple(reversed(range(rings))));fs.append(tuple((segments-1)*rings+q for q in range(rings)))
    ob=mesh(name,vs,fs,mat,col,rig)
    sub=ob.modifiers.new('发束曲面细分','SUBSURF');sub.levels=sub.render_levels=1
    return ob
