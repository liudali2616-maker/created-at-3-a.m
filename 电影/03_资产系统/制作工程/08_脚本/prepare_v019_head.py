"""Material cleanup and restrained silhouette revision; writes a full script."""
from pathlib import Path
S=Path(__file__).resolve().parent
namespace={'__file__':str(S/'build_v018_head_fit.py')}
prefix=(S/'build_v018_head_fit.py').read_text(encoding='utf-8').rsplit('exec(compile(source',1)[0]
exec(compile(prefix,str(S/'build_v018_head_fit.py'),'exec'),namespace)
source=namespace['source'].replace('v018','v019').replace('V018','V019')
start=source.index('# Read the actual midline before modifying it.')
end=source.index("for ob in list(bpy.data.collections['03_HAIR_头发'].objects)",start)
source=source[:start]+'''# Keep the native nose/lip contour and soften only the low chin projection.
for ob in [body,face]:
    for k in ob.data.shape_keys.key_blocks:
        for v in k.data:
            x,y,z=v.co
            if y<-.055 and z>1.423:
                w=math.exp(-(x/.026)**4)*max(0,min(1,(-.055-y)/.025))
                v.co.y+=(.003*math.exp(-((z-1.432)/.007)**2)-.005*math.exp(-((z-1.445)/.008)**2))*w
    ob.data.vertices.foreach_set('co',np.array([v.co[:] for v in ob.data.shape_keys.key_blocks[0].data],np.float32).ravel());ob.data.update();rest_attribute(ob)

'''+source[end:]
source=source.replace("vc=n.new('ShaderNodeAttribute');vc.attribute_name='ZY_FACIAL_PAINT_MASK'",'''rest=n.new('ShaderNodeAttribute');rest.attribute_name='ZY_rest';xyz=n.new('ShaderNodeSeparateXYZ');l.new(rest.outputs['Vector'],xyz.inputs[0])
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
''')
source=source.replace("l.new(vc.outputs['Fac'],mix.inputs[0])","l.new(factor,mix.inputs[0])")
source=source.replace("dark=toon('HAIR_v019_暖黑','423A32','2C2B2A','20252C');warm=toon('HAIR_v019_暖灰','51453A','38332E','262B31')", "dark=toon('HAIR_v019_暖黑','393630','292A2B','1E242B');warm=toon('HAIR_v019_暖灰','433B33','302E2C','232930')")
source=source.replace("theta=.28+row*.38+rng.uniform(-.07,.07)","theta=.22+row*.35+rng.uniform(-.14,.10)")
source=source.replace("sphere(theta+.40,phi+.15,.006),sphere(theta+.57,phi+.22,.005+rng.random()*.004)","sphere(theta+.31,phi+.23,.009),sphere(theta+.46,phi+.35,.010+rng.random()*.007)")
source=source.replace("pts[-1]+=(pts[-1]-pts[-2]).normalized()*.005","pts[-1]+=(pts[-1]-pts[-2]).normalized()*.009")
# Make the ink/color on hair follow the reference, excluding skin-coloured
# pixels. This is a native UV material layer on existing 3D groom meshes.
insert='''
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
'''
source=source.replace("def cam(name,loc,target,scale):",insert+"\ndef cam(name,loc,target,scale):")
source=source.replace("'status':'HEAD_SCULPT_STUDY_NOT_APPROVED'","'status':'HEAD_SCULPT_STUDY_NOT_APPROVED'")
(S/'rebuild_v019_native_head.py').write_text(source,encoding='utf-8')
print(S/'rebuild_v019_native_head.py')
