"""Bounded revision of v017: scalp clearance and profile contour."""
from pathlib import Path
source=Path(__file__).with_name('rebuild_v017_reference_head.py').read_text(encoding='utf-8')
source=source.replace('v017','v018').replace('V017','V018')
source=source.replace("center=Vector((0,-.012,1.572));radii=Vector((.091,.095,.090))", "center=Vector((0,-.012,1.572));radii=Vector((.093,.115,.093))")
source=source.replace("endz=1.541+.046*front-.026*back+.002*math.sin(j*2.3)","endz=1.529+.052*front-.047*back+.002*math.sin(j*2.3)")
source=source.replace("ey=-.112+.035*(abs(ex)/.084)**2","ey=-.137+.042*(abs(ex)/.084)**2")
source=source.replace("[(rootx,-.042,1.638+rng.uniform(-.004,.006)),(ex*.76-.006,-.079,1.637),(ex-.007,-.109,1.587),(ex,ey,ez)]", "[(rootx,-.060,1.638+rng.uniform(-.004,.006)),(ex*.76-.006,-.110,1.637),(ex-.007,-.148,1.587),(ex,ey,ez)]")
source=source.replace("patches=[(-.037,1.534,.033,.016),(.037,1.534,.033,.016)","patches=[(-.037,1.534,.029,.015),(.037,1.534,.029,.015)")
source=source.replace("w*=max(0,min(1,(-.065-y)/.022))","w*=max(0,min(1,(-.065-y)/.022))*max(0,min(1,(.067-abs(x))/.008))")
insert='''
# Read the actual midline before modifying it. Side-profile coordinates are
# adjusted to the agreed guide; this avoids a protruding low chin.
co=np.array([v.co[:] for v in body.data.vertices],np.float32)
zs=np.arange(1.426,1.621,.004);curr=[]
for zc in zs:
    chosen=co[(abs(co[:,0])<.013)&(abs(co[:,2]-zc)<.007)&(co[:,1]<-.055)]
    curr.append(float(chosen[:,1].min()) if len(chosen) else float('nan'))
valid=np.isfinite(curr);current=np.interp(zs,zs[valid],np.array(curr)[valid])
target=np.interp(zs,[1.426,1.430,1.439,1.448,1.454,1.459,1.464,1.474,1.480,1.488,1.500,1.520,1.540,1.570,1.621],
                      [-.083,-.094,-.101,-.104,-.109,-.105,-.110,-.109,-.112,-.123,-.115,-.108,-.109,-.113,-.095])
delta=target-current
for ob in [body,face]:
    for k in ob.data.shape_keys.key_blocks:
        for v in k.data:
            x,y,z=v.co
            if 1.423<z<1.622 and y<-.055:
                w=math.exp(-(x/.025)**4)*max(0,min(1,(-.055-y)/.025))
                v.co.y+=float(np.interp(z,zs,delta))*w
    ob.data.vertices.foreach_set('co',np.array([v.co[:] for v in ob.data.shape_keys.key_blocks[0].data],np.float32).ravel());ob.data.update();rest_attribute(ob)
'''
source=source.replace("for ob in list(bpy.data.collections['03_HAIR_头发'].objects)",insert+"\nfor ob in list(bpy.data.collections['03_HAIR_头发'].objects)")
nape='''
for j in range(21):
    phi=.12+(math.pi-.24)*j/20;theta=1.35+rng.uniform(-.05,.05)
    pts=[sphere(theta,phi,.002),sphere(theta+.26,phi+.06,.005),sphere(theta+.64,phi+.07,.005),sphere(theta+1.10,phi+.07,.006)]
    pts[-1].z-=rng.uniform(0,.008)
    lock('HAIR_v018_后颈短发_%02d'%j,pts,.007+rng.random()*.005,.0025,j%7==0)
'''
source=source.replace("# Ink ridges are attached",nape+"\n# Ink ridges are attached")
exec(compile(source,str(Path(__file__)), 'exec'))
