import bpy,math,random
from mathutils import Vector
from v011_core import *
def build(rig,col,outline):
    rng=random.Random(31018)
    mats=[toon('HAIR_墨黑根部','332F2E','25252A','141820'),
          toon('HAIR_暖黑主发束','493D34','302C2B','191D24'),
          toon('HAIR_局部笔触','54453A','3A322D','1C2026')]
    ink=emission('HAIR_发丝暗线','17191E');streak=emission('HAIR_发丝暖光','514338')
    center=Vector((0,-.018,1.562));rx,ry,rz=.080,.119,.092
    def cap_point(theta,phi,offset=0):
        v=Vector((rx*math.sin(phi)*math.sin(theta),-ry*math.sin(phi)*math.cos(theta),rz*math.cos(phi)))
        return center+v+v.normalized()*offset
    vs=[];fs=[];cols=72;rows=15
    for j in range(rows):
        for i in range(cols):
            th=math.tau*i/cols;end=1.13+1.08*(1-math.cos(th))*.5
            vs.append(cap_point(th,.018+(end-.018)*j/(rows-1)))
    for j in range(rows-1):
        for i in range(cols):a=j*cols+i;b=j*cols+(i+1)%cols;fs.append((a,b,b+cols,a+cols))
    vs.append(center+Vector((0,0,rz)));pole=len(vs)-1
    for i in range(cols):fs.append((pole,(i+1)%cols,i))
    cap=mesh('HAIR_内层头皮体积',vs,fs,mats[0],col,rig)
    sub=cap.modifiers.new('根部曲面','SUBSURF');sub.levels=sub.render_levels=1
    outline(cap,.0005)
    guides=[]
    # Each frontal lock has a separately art-directed guide, not a radial fan.
    # Root volume, sweep, overlapping fringe and tapered flick are independent.
    for i in range(12):
        endx=-.086+i*.0093;endz=1.547+.012*math.sin(i*1.73)+(.008 if i in [0,11] else 0)
        root=(.027+i*.0012,-.017+(i%3)*.004,1.649+(i%4)*.002)
        points=[root,(.004+i*.001,-.085,1.688+(i%3)*.002),
                (endx-.017,-.157-(i%3)*.002,1.611+(i%2)*.006),(endx,-.150-(i%3)*.004,endz)]
        guides.append((points,.0085+(i%3)*.0012,.0031,'额前左扫'))
    for i in range(8):
        endx=.023+i*.009;endz=1.548+.006*(i%3)+.009*i/7
        points=[(.024,-.010,1.653),(.070,-.053,1.678),(.091,-.124,1.609),(endx,-.139+.007*i/7,endz)]
        guides.append((points,.0078+(i%2)*.0015,.0028,'额前右扫'))
    # Thin crossing bangs preserve the uneven forehead silhouette in the art.
    for i,x in enumerate([-.018,-.003,.012,.033]):
        guides.append(([(.026,-.035,1.643),(.005,-.108,1.665),(x-.011,-.164,1.586),(x,-.158,1.532+(i%2)*.008)],.0036,.0014,'交错碎刘海'))
    for k in range(38):
        th=math.tau*k/38
        if math.cos(th)>.48:continue
        start=.24+rng.random()*.22;end=1.88+rng.random()*.33
        p=[cap_point(th+.48,start,.003),cap_point(th+.34,.70,.010),cap_point(th+.09,1.45,.011),cap_point(th,end,.012)]
        p[-1]+=Vector((math.sin(th),-math.cos(th),.15))*(.007+rng.random()*.007)
        guides.append((p,.0075+rng.random()*.003,.0026,'后脑侧区'))
    # Crown/temple wisps break the outline with curved, closed 3D volumes.
    for k in range(14):
        th=-1.8+k*3.6/13;phi=.34+.40*(k%4)/3
        a=cap_point(th+.32,phi,.004);b=cap_point(th+.15,phi+.05,.013)
        c=cap_point(th-.07,phi+.26,.024);d=cap_point(th-.22,phi+.45,.029)
        d.z+=.009 if k%2 else .016
        guides.append(([a,b,c,d],.0048,.0019,'轮廓碎发'))
    for side in [-1,1]:
        guides.append(([(side*.071,-.058,1.575),(side*.081,-.071,1.550),(side*.077,-.073,1.512),(side*.072,-.066,1.487)],.0047,.0020,'鬓角'))
    for k,(points,width,depth,region) in enumerate(guides):
        mat=mats[2] if k%11==0 else mats[1] if k<24 else mats[0]
        ob=guide('HAIR_%s_%02d'%(region,k),points,width,depth,mat,col,rig)
        ob['groom_region']=region
        if k<24 and k%3==0:outline(ob,.00025)
        if k%3==1:
            pts=[]
            for j in range(11):
                p=cubic(points,.15+.68*j/10);radial=(p-center).normalized();pts.append(p+radial*(depth*.75+.0009))
            line('HAIR_束内流向_%02d'%k,pts,.00018,streak if k%4==1 else ink,col,rig)
    col['design_note']='Closed volumetric guide-built clumps; individually directed fringe, crown, nape, sideburn and thin crossing bangs.'
    return {'volumetric_clumps':len(guides),'hair_component':col.name,'material_count':len(mats)}
