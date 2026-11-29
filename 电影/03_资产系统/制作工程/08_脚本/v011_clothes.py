import bpy,bmesh,math
from mathutils import Vector
from v011_core import *
def build(body,rig,col,outline):
    bind=binder(body,rig)
    navy=toon('SHIRT_藏蓝棉布','35405A','273349','192435')
    edge=toon('SHIRT_门襟与折边','3D4860','2C384F','1C293A')
    ink=emission('SHIRT_缝线暗部','1F293A');button=toon('SHIRT_旧扣子','75604B','4D4035','282B2D')
    ivory=toon('TEE_米白棉质','E5DCC7','CFC4AF','AEA595')
    pantsmat=toon('TROUSERS_炭灰布料','3D464F','303943','202A35')
    outer=bpy.data.objects['COSTUME_敞开修身外套'];outer.name='SHIRT_主体裁片';move(outer,col)
    for ob in list(bpy.data.objects):
        if ob.name.startswith('COSTUME_翻领_'):bpy.data.objects.remove(ob,do_unlink=True)
    bm=bmesh.new();bm.from_mesh(outer.data)
    bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),dist=1e-6,plane_co=(0,0,1.375),plane_no=(0,0,1))
    bmesh.ops.delete(bm,geom=[f for f in bm.faces if f.calc_center_median().z>1.374999],context='FACES')
    loose=[v for v in bm.verts if not v.link_faces]
    if loose:bmesh.ops.delete(bm,geom=loose,context='VERTS')
    # Relax anatomical muscle detail before adding cloth tension folds.
    for _ in range(3):
        target={v:sum((e.other_vert(v).co for e in v.link_edges),Vector())/len(v.link_edges) for v in bm.verts if not v.is_boundary and v.link_edges}
        for v,c in target.items():v.co=v.co.lerp(c,.16)
    folds=[(.10,1.30,.16,1.25,.0023),(.10,1.23,.19,1.19,.0030),(.075,1.16,.17,1.13,.0025),(.08,1.02,.15,.99,.0020)]
    for v in bm.verts:
        x,y,z=v.co
        if y<-.02 and abs(x)<.20:
            for x0,z0,x1,z1,amp in folds:
                t=(abs(x)-x0)/(x1-x0)
                if 0<t<1:
                    linez=z0+(z1-z0)*t;v.co.y+=amp*math.sin(math.pi*t)*math.exp(-((z-linez)/.004)**2)
    bm.normal_update();bm.to_mesh(outer.data);bm.free();outer.data.update();assign(outer,navy)
    for mod in list(outer.modifiers):
        if '轮廓' in mod.name:outer.modifiers.remove(mod)
    outline(outer,.0005)
    # Root collar stand: a flared band from the nape to both front leaves.
    vs=[];fs=[];rings=30
    for j in range(rings):
        th=.65+(math.tau-1.30)*j/(rings-1)
        for q in range(4):
            t=q/3;rx=.073*(1-t)+.045*t;ry=.081*(1-t)+.054*t
            z=1.371*(1-t)+1.399*t+.008*(1-math.cos(th))*.5
            vs.append((rx*math.sin(th),-.004-ry*math.cos(th),z))
    for j in range(rings-1):
        for q in range(3):a=j*4+q;fs.append((a,a+4,a+5,a+1))
    stand=mesh('SHIRT_后领与领座',vs,fs,edge,col,rig,bind(vs));sol=stand.modifiers.new('领座布厚','SOLIDIFY');sol.thickness=.0018
    outline(stand,.00035)
    for side in [-1,1]:
        a=[(side*.034,-.061,1.397),(side*.041,-.091,1.375),(side*.054,-.122,1.340),(side*.070,-.127,1.312)]
        b=[(side*.067,-.030,1.380),(side*.083,-.065,1.374),(side*.098,-.096,1.349),(side*.070,-.127,1.312)]
        vs=[];fs=[];rows=13;cols=5
        for j in range(rows):
            t=j/(rows-1);inner=cubic(a,t);out=cubic(b,t)
            for q in range(cols):
                u=q/(cols-1);p=inner.lerp(out,u);p.y-=.002*math.sin(math.pi*u)*math.sin(math.pi*t);vs.append(p)
        for j in range(rows-1):
            for q in range(cols-1):k=j*cols+q;fs.append((k,k+1,k+cols+1,k+cols))
        ob=mesh('SHIRT_立体翻领_'+str(side),vs,fs,navy,col,rig,bind(vs));sol=ob.modifiers.new('翻领布厚','SOLIDIFY');sol.thickness=.0018;outline(ob,.0005)
        seam=[cubic(b,.08+.80*j/18)+Vector((0,-.001,0)) for j in range(19)]
        line('SHIRT_领边缝线_'+str(side),seam,.00024,ink,col,rig,bind(seam))
    # Fit accessories to the actual cloth surface in rest space.
    hidden=[]
    for m in outer.modifiers:
        if m.name=='ZY_分件轮廓':hidden.append(m);m.show_viewport=False
    bpy.context.view_layer.update();tree=skin_tree(outer)
    for side in [-1,1]:
        vs=[];fs=[];edgepoints=[]
        for j in range(25):
            z=.895+j*(1.320-.895)/24;w=.056+(1.25-z)*.05
            for q in range(3):
                x=side*(w+.006+q*.0055);vs.append(surface(tree,x,z,.0012))
            edgepoints.append(surface(tree,side*(w+.008),z,.002))
        for j in range(24):
            for q in range(2):k=j*3+q;fs.append((k,k+1,k+4,k+3))
        placket=mesh('SHIRT_门襟_'+str(side),vs,fs,edge,col,rig,bind(vs));sol=placket.modifiers.new('门襟厚度','SOLIDIFY');sol.thickness=.001
        line('SHIRT_门襟缝线_'+str(side),edgepoints,.00025,ink,col,rig,bind(edgepoints))
    for j,z in enumerate([1.286,1.196,1.106,1.016,.926]):
        w=.056+(1.25-z)*.05;center=surface(tree,-w-.014,z,.0032);vs=[];fs=[]
        for row in range(2):
            for q in range(20):
                a=q*math.tau/20;vs.append(center+Vector((math.cos(a)*.0027,(-.0008 if row else .0008),math.sin(a)*.0027)))
        fs += [tuple(reversed(range(20))),tuple(20+q for q in range(20))]
        for q in range(20):fs.append((q,(q+1)%20,(q+1)%20+20,q+20))
        mesh('SHIRT_前扣_%02d'%j,vs,fs,button,col,rig,bind(vs))
    # A proper breast pocket has a floating front, turned top hem and seam.
    vs=[];fs=[];rows=8;cols=8
    for j in range(rows):
        for q in range(cols):
            x=.091+q*.071/(cols-1);z=1.132+j*.100/(rows-1)
            if j==0:z+=.005*abs(q/(cols-1)*2-1)
            vs.append(surface(tree,x,z,.0028+math.sin(math.pi*q/(cols-1))*.0007))
    for j in range(rows-1):
        for q in range(cols-1):k=j*cols+q;fs.append((k,k+1,k+cols+1,k+cols))
    pocket=mesh('SHIRT_左胸贴袋',vs,fs,navy,col,rig,bind(vs));sol=pocket.modifiers.new('贴袋布厚','SOLIDIFY');sol.thickness=.0013
    pts=[surface(tree,.091+.071*q/24,1.232,.004) for q in range(25)]
    line('SHIRT_袋口折边',pts,.0007,edge,col,rig,bind(pts))
    path=[vs[j*cols] for j in reversed(range(rows))]+vs[:cols]+[vs[j*cols+cols-1] for j in range(rows)]
    line('SHIRT_贴袋缝线',[p+Vector((0,-.0005,0)) for p in path],.00025,ink,col,rig,bind(path))
    for m in hidden:m.show_viewport=True
    # Double rolled cuffs, with a visible cloth lip and separate seam line.
    for side,suffix in [(1,'L'),(-1,'R')]:
        bone=rig.data.bones['DEF-forearm.'+suffix];axis=(bone.tail_local-bone.head_local).normalized();center=bone.head_local.lerp(bone.tail_local,.25)
        a=axis.cross(Vector((0,0,1))).normalized();b=axis.cross(a).normalized();vs=[];fs=[];rings=9;count=40
        nearby=[v.co for v in outer.data.vertices if side*v.co.x>.25 and abs((v.co-center).dot(axis))<.014]
        ra=max(abs((v-center).dot(a)) for v in nearby);rb=max(abs((v-center).dot(b)) for v in nearby)
        for j in range(rings):
            t=j/(rings-1);lift=.0028*math.sin(math.pi*t)**2+.0012*math.sin(math.pi*t*2)**2
            for q in range(count):
                th=q*math.tau/count;vs.append(center-axis*(t*.043)+a*(math.cos(th)*(ra+lift))+b*(math.sin(th)*(rb+lift)))
        for j in range(rings-1):
            for q in range(count):k=j*count+q;n=j*count+(q+1)%count;fs.append((k,n,n+count,k+count))
        ob=mesh('SHIRT_双折卷袖_'+suffix,vs,fs,edge,col,rig,bind(vs));sol=ob.modifiers.new('卷袖布厚','SOLIDIFY');sol.thickness=.002
        outline(ob,.00035)
        pts=[center-axis*.009+a*(math.cos(q*math.tau/40)*(ra+.003))+b*(math.sin(q*math.tau/40)*(rb+.003)) for q in range(41)]
        line('SHIRT_卷袖缝线_'+suffix,pts,.00025,ink,col,rig,bind(pts))
    inner=bpy.data.objects['COSTUME_米白内搭'];inner.name='TEE_独立圆领内搭';move(inner,col);assign(inner,ivory)
    # Ribbed neckline along the actual upper boundary of the fitted inset.
    bm=bmesh.new();bm.from_mesh(inner.data)
    border=[v.co.copy() for e in bm.edges if e.is_boundary for v in e.verts if v.co.z>1.34 and abs(v.co.x)<.07]
    bm.free();border.sort(key=lambda p:p.x)
    if border:
        unique=[]
        for p in border:
            if not unique or (p-unique[-1]).length>.0001:unique.append(p)
        line('TEE_圆领包边',[p+Vector((0,-.0014,-.0015)) for p in unique],.0015,ivory,col,rig,bind(unique))
    pants=bpy.data.objects['COSTUME_炭灰长裤'];move(pants,col);pants.name='TROUSERS_炭灰长裤';assign(pants,pantsmat)
    return {'outer':outer.name,'collar':'flared stand plus two curved leaves','buttons':5,'pocket':True,'double_rolled_cuffs':2,'inner':inner.name,'costume_component':col.name}
