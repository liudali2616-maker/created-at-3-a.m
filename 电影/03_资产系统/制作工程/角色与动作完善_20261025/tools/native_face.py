"""Small native anime eye rig. No photo projection and no external runtime."""
import bpy, math, sys
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import v011_core as C
import numpy as np


def make(body, rig, prefix='V021', eye_scale=1.0, brow_width=1.0):
    col=C.collection(prefix+'_FACE_原生眉眼')
    tree=BVHTree.FromPolygons([v.co.copy() for v in body.data.vertices],
                            [list(p.vertices) for p in body.data.polygons])
    co=np.array([v.co[:] for v in body.data.vertices])
    co=co[(abs(co[:,0])>.020)&(abs(co[:,0])<.074)&(co[:,2]>1.500)&(co[:,2]<1.542)&(co[:,1]<-.055)]
    x=co[:,0];z=co[:,2]-1.522
    design=np.column_stack([np.ones(len(x)),x,x*x,z,z*z,x*z])
    coeff=np.linalg.lstsq(design,co[:,1],rcond=None)[0]
    residual=co[:,1]-design@coeff
    bias=float(np.percentile(residual,12))-.0012
    def surface(x,z,depth=.0018):
        zz=z-1.522
        y=float(np.array([1,x,x*x,zz,zz*zz,x*zz])@coeff)+bias
        return Vector((x,y-depth,z))
    def driver(target,path,key,expression='v',index=None):
        fc=target.driver_add(path) if index is None else target.driver_add(path,index)
        d=fc.driver;d.expression=expression
        v=d.variables.new();v.name='v';v.type='SINGLE_PROP';v.targets[0].id_type='KEY'
        v.targets[0].id=body.data.shape_keys;v.targets[0].data_path='key_blocks["'+key+'"].value'
    def mat(name,color,blink=None):
        m=C.emission(prefix+'_'+name,color)
        if blink:
            nt=m.node_tree;n=nt.nodes;l=nt.links
            em=next(x for x in n if x.type=='EMISSION');out=next(x for x in n if x.type=='OUTPUT_MATERIAL')
            mix=n.new('ShaderNodeMixShader');trans=n.new('ShaderNodeBsdfTransparent')
            l.new(trans.outputs[0],mix.inputs[1]);l.new(em.outputs[0],mix.inputs[2]);l.new(mix.outputs[0],out.inputs[0])
            mix.inputs[0].default_value=1;driver(mix.inputs[0],'default_value',blink,'1-v')
            m.surface_render_method='DITHERED'
        return m
    def blink_shape(ob,key,center):
        ob.shape_key_add(name='Basis');k=ob.shape_key_add(name='Blink');k.value=0
        for v in k.data:v.co.z=center+(v.co.z-center)*.015
        driver(k,'value',key)
    for sign,side in [(1,'L'),(-1,'R')]:
        key='ACT_blink.'+side;cx=sign*.037;cz=1.5215
        white=mat('眼白_'+side,'E8DECD',key);iris=mat('虹膜_'+side,'77664B',key)
        pupil=mat('瞳孔_'+side,'252727',key);light=mat('眼高光_'+side,'F4E8D2',key)
        ink=mat('眉睫_'+side,'302C29')
        # An almond with a restrained upper lid; every ring follows the face.
        vs=[surface(cx,cz)];fs=[];N=40
        for ring in [0.45,1.0]:
            for j in range(N):
                t=math.tau*j/N;dx=.025*eye_scale*math.cos(t)*ring
                dz=(.0073 if math.sin(t)>0 else .0048)*eye_scale*math.sin(t)*ring
                vs.append(surface(cx+dx,cz+dz-sign*dx*.055))
        for j in range(N):fs.append((0,1+j,1+(j+1)%N))
        for j in range(N):fs.append((1+j,1+N+j,1+N+(j+1)%N,1+(j+1)%N))
        ob=C.mesh(prefix+'_眼白_'+side,vs,fs,white,col,rig);blink_shape(ob,key,cz)
        for label,rx,rz,mt,offset,shift in [
            ('虹膜',.0065,.0060,iris,.0027,(0,0)),
            ('瞳孔',.0027,.0042,pupil,.0033,(0,0)),
            ('高光',.0016,.0014,light,.0040,(-.0017,.0023)),
        ]:
            pts=[surface(cx+shift[0],cz+shift[1],offset)]
            for j in range(32):
                a=math.tau*j/32;pts.append(surface(cx+shift[0]+rx*math.cos(a),cz+shift[1]+rz*math.sin(a),offset))
            faces=[(0,j+1,(j+1)%32+1) for j in range(32)]
            ob=C.mesh(prefix+'_'+label+'_'+side,pts,faces,mt,col,rig);blink_shape(ob,key,cz)
        pts=[]
        for j in range(31):
            t=math.pi*j/30;dx=.025*eye_scale*math.cos(t)
            dz=.0073*eye_scale*math.sin(t)-sign*dx*.055
            pts.append(surface(cx+dx,cz+dz,.0037))
        ob=C.line(prefix+'_上眼线_'+side,pts,.00055,ink,col,rig);blink_shape(ob,key,cz+.0006)
        pts=[]
        for j in range(25):
            t=math.pi+math.pi*j/24;dx=.0245*eye_scale*math.cos(t)
            dz=.0048*eye_scale*math.sin(t)-sign*dx*.055
            pts.append(surface(cx+dx,cz+dz,.0032))
        ob=C.line(prefix+'_下眼线_'+side,pts,.00020,ink,col,rig);blink_shape(ob,key,cz+.0006)
        # Slightly asymmetrical brows are modeled ribbons, not skin decals.
        v=[];f=[]
        for j in range(15):
            u=j/14;x=sign*(.013+.046*u);z=1.544+.003*u-.001*math.sin(u*math.pi)
            w=(.00065+.00065*math.sin(math.pi*u))*brow_width
            v.extend([surface(x,z-w,.003),surface(x,z+w,.003)])
            if j:f.append((2*j-2,2*j-1,2*j+1,2*j))
        ob=C.mesh(prefix+'_眉毛_'+side,v,f,ink,col,rig)
        ob.shape_key_add(name='Basis');k=ob.shape_key_add(name='Brow');k.value=0
        for p in k.data:p.co.z+=.003
        driver(k,'value','ACT_brow.'+side)
    return col
