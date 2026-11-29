"""Rebuild coherent 2D anatomy from one registered full drawing, never scaled atlas parts."""
import hashlib
import json
import math
import shutil
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "工具"))
import build_zhouyan_blender54 as B
import build_selected_b_acting_v3 as V

ART = ROOT / "生产素材" / "人体结构重建-v4"
OLD_ART = ROOT / "生产素材" / "面部原画-v2"
CHECK = ROOT / "检查" / "人体结构重建-v4"
CHECK.mkdir(parents=True, exist_ok=True)
FILE = ROOT / "动画工程" / "周砚-整体原画连续绑定-v4-Blender54.blend"
SCALE = .0039
SIZE = (1536, 1024)
CORE = [(380,-10),(1285,-10),(1285,1018),(380,1018)]
ARM_R = [(645,355),(590,420),(582,580),(577,680),(551,750),(557,820),(515,922),(552,1023),
         (258,1023),(260,923),(322,867),(321,801),(366,658),(397,529),(433,453),(475,411)]
ARM_L = [(1067,385),(1177,438),(1240,560),(1271,716),(1332,875),(1333,945),(1280,999),
         (1120,999),(1064,951),(1040,917),(973,897),(895,863),(847,835),(814,801),(839,765),
         (873,754),(931,776),(991,791),(1031,763),(1050,718),(1081,692),(1110,703),(1135,746),
         (1140,797),(1137,816),(1110,776),(1095,680),(1098,532)]
CLOTH_L = [(1067,385),(1177,438),(1240,560),(1271,716),(1332,875),(1333,945),(1280,999),
           (1120,999),(1065,965),(1080,920),(1100,870),(1125,815),(1125,770),(1100,730),
           (1095,680),(1098,532)]
SKIN_L = json.loads((ART/"左手前臂轮廓分析.json").read_text(encoding="utf-8"))["points"]


def P(x, y, depth=0):
    return Vector((1.05 + (x - 800) * SCALE, depth, -1.55 - (y - 950) * SCALE))


def ramp(a, b, value):
    t = max(0., min(1., (value-a)/(b-a)))
    return t*t*(3-2*t)


def polygon_mask(x, y, polygon, feather=5):
    inside, distance = False, 1e9
    for a, b in zip(polygon, polygon[1:]+polygon[:1]):
        ax, ay = a; bx, by = b
        if (ay > y) != (by > y) and x < (bx-ax)*(y-ay)/(by-ay)+ax:
            inside = not inside
        dx, dy = bx-ax, by-ay
        t = max(0., min(1., ((x-ax)*dx+(y-ay)*dy)/max(dx*dx+dy*dy,1e-9)))
        distance = min(distance, math.hypot(x-ax-t*dx,y-ay-t*dy))
    return ramp(0,feather,distance) if inside else 0.


def mathnode(nt, operation, a, b=0):
    n = nt.nodes.new("ShaderNodeMath"); n.operation = operation
    for i,v in enumerate((a,b)):
        if isinstance(v,(int,float)): n.inputs[i].default_value=v
        else: nt.links.new(v,n.inputs[i])
    return n.outputs[0]


def rect_mask(nt, box, feather=5):
    uv=nt.nodes.new("ShaderNodeTexCoord")
    split=nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(uv.outputs["UV"],split.inputs[0])
    x=mathnode(nt,"MULTIPLY",split.outputs["X"],1536)
    y=mathnode(nt,"MULTIPLY",mathnode(nt,"SUBTRACT",1,split.outputs["Y"]),1024)
    fields=[mathnode(nt,"SUBTRACT",x,box[0]),mathnode(nt,"SUBTRACT",box[2],x),
            mathnode(nt,"SUBTRACT",y,box[1]),mathnode(nt,"SUBTRACT",box[3],y)]
    value=fields[0]
    for field in fields[1:]: value=mathnode(nt,"MINIMUM",value,field)
    value=mathnode(nt,"DIVIDE",value,feather)
    return mathnode(nt,"MINIMUM",mathnode(nt,"MAXIMUM",value,0),1)


def eyelid_mask(nt):
    uv=nt.nodes.new("ShaderNodeTexCoord")
    split=nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(uv.outputs["UV"],split.inputs[0])
    x=mathnode(nt,"MULTIPLY",split.outputs["X"],1536)
    y=mathnode(nt,"MULTIPLY",mathnode(nt,"SUBTRACT",1,split.outputs["Y"]),1024)
    masks=[]
    for cx,cy,rx,ry in [(683,265,42,25),(788,288,49,27)]:
        dx=mathnode(nt,"DIVIDE",mathnode(nt,"SUBTRACT",x,cx),rx)
        dy=mathnode(nt,"DIVIDE",mathnode(nt,"SUBTRACT",y,cy),ry)
        radius=mathnode(nt,"SQRT",mathnode(nt,"ADD",mathnode(nt,"MULTIPLY",dx,dx),mathnode(nt,"MULTIPLY",dy,dy)))
        fade=nt.nodes.new("ShaderNodeMapRange"); fade.clamp=True
        fade.inputs["From Min"].default_value=.58; fade.inputs["From Max"].default_value=1
        fade.inputs["To Min"].default_value=1; fade.inputs["To Max"].default_value=0
        nt.links.new(radius,fade.inputs["Value"]); masks.append(fade.outputs[0])
    return mathnode(nt,"MAXIMUM",masks[0],masks[1])


def offset_texture(nt, texture, shift):
    uv=nt.nodes.new("ShaderNodeTexCoord")
    add=nt.nodes.new("ShaderNodeVectorMath"); add.operation="ADD"
    add.inputs[1].default_value=(shift[0]/1536,-shift[1]/1024,0)
    nt.links.new(uv.outputs["UV"],add.inputs[0]); nt.links.new(add.outputs[0],texture.inputs["Vector"])


def create_part(name, image_path, polygon, depth, collection, step=6, shift=(0,0)):
    x0,y0=min(x for x,y in polygon)-step,min(y for x,y in polygon)-step
    x1,y1=max(x for x,y in polygon)+step,max(y for x,y in polygon)+step
    nx,ny=math.ceil((x1-x0)/step),math.ceil((y1-y0)/step)
    xy=[(x0+i*(x1-x0)/nx,y0+j*(y1-y0)/ny) for j in range(ny+1) for i in range(nx+1)]
    if name=="ART_V4_continuous_arm.L":
        masks=[max(polygon_mask(x,y,CLOTH_L),polygon_mask(x,y,SKIN_L,.8)) for x,y in xy]
    else:
        masks=[polygon_mask(x,y,polygon) for x,y in xy]
    faces=[]
    for j in range(ny):
        for i in range(nx):
            a=j*(nx+1)+i; quad=(a,a+1,a+nx+2,a+nx+1)
            if max(masks[k] for k in quad)>.001:
                faces.extend([(quad[0],quad[1],quad[2]),(quad[0],quad[2],quad[3])])
    me=bpy.data.meshes.new(name+"_mesh"); me.from_pydata([P(x,y,depth) for x,y in xy],[],faces); me.update()
    uv=me.uv_layers.new(name="Single_master_coordinates")
    for loop in me.loops:
        x,y=xy[loop.vertex_index]; uv.data[loop.index].uv=(x/1536,1-y/1024)
    mask=me.attributes.new("PartMask","FLOAT","POINT")
    mask.data.foreach_set("value",np.array(masks,dtype=np.float32))
    ob=bpy.data.objects.new(name,me); collection.objects.link(ob)
    image=bpy.data.images.load(str(image_path),check_existing=True); image.pack()
    material=B.tex_material(name+"_paint",image); me.materials.append(material)
    nt=material.node_tree
    tex=next(n for n in nt.nodes if n.type=="TEX_IMAGE")
    if shift!=(0,0): offset_texture(nt,tex,shift)
    mix=next(n for n in nt.nodes if n.type=="MIX_SHADER")
    original_alpha=mix.inputs[0].links[0].from_socket
    clean=nt.nodes.new("ShaderNodeMapRange"); clean.clamp=True
    clean.inputs["From Min"].default_value=.016; clean.inputs["From Max"].default_value=.995
    nt.links.new(original_alpha,clean.inputs["Value"])
    attribute=nt.nodes.new("ShaderNodeAttribute"); attribute.attribute_name="PartMask"
    nt.links.new(mathnode(nt,"MULTIPLY",clean.outputs[0],attribute.outputs["Fac"]),mix.inputs[0])
    ob["coordinate_contract"]="One original 1536x1024 drawing; common scale 0.0039; no independent part resizing"
    return ob,xy


def core_weights(x,y):
    if y<345: return {"CTRL_head":1.}
    left=640+(y-345)*.47; right=1000-(y-345)*.45
    gate=ramp(left-10,left+20,x)*(1-ramp(right-20,right+10,x))
    head=ramp(505,425,y)*gate
    neck=ramp(555,480,y)*gate*(1-head)
    remainder=1-head-neck
    chest=ramp(940,690,y)*remainder
    cr=.38*math.exp(-((x-520)/110)**4-((y-447)/85)**4)*chest
    cl=.38*math.exp(-((x-1110)/110)**4-((y-458)/85)**4)*chest
    return {"CTRL_head":head,"CTRL_neck":neck,"CTRL_chest":chest-cr-cl,
            "CTRL_clavicle.R":cr,"CTRL_clavicle.L":cl,"CTRL_root":remainder-chest}


def segment_distance(x,y,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1]
    t=max(0,min(1,((x-a[0])*dx+(y-a[1])*dy)/(dx*dx+dy*dy)))
    return math.hypot(x-a[0]-t*dx,y-a[1]-t*dy)


def arm_weights(side,x,y):
    if side=="R":
        upper,lower,tip=((495,465),(447,765)),((447,765),(408,890)),((408,890),(404,956))
    else:
        upper,lower,tip=((1176,497),(1235,916)),((1235,916),(1122,860)),((1122,860),(1005,812))
    if side=="L":
        fore=ramp(1245,1120,x)*ramp(710,795,y)
        palm=fore*ramp(1135,1075,x)
        ws=[1-fore,fore-palm,palm]
    else:
        distances=[segment_distance(x,y,*s) for s in (upper,lower,tip)]
        low=min(distances); ws=[math.exp(-((d-low)/32)**2) for d in distances]; total=sum(ws)
        ws=[w/total for w in ws]
    if side=="R":
        contact=ramp(840,907,y); ws=[w*(1-contact) for w in ws]; ws[2]+=contact
    dx,dy=upper[1][0]-upper[0][0],upper[1][1]-upper[0][1]
    along=((x-upper[0][0])*dx+(y-upper[0][1])*dy)/(dx*dx+dy*dy)
    attached=1-ramp(.04,.27,along)
    names=["CTRL_upper_arm."+side,"CTRL_forearm."+side,"CTRL_contact.R" if side=="R" else "CTRL_hand.L"]
    result={name:w*(1-attached) for name,w in zip(names,ws)}
    for name,w in core_weights(x,y).items(): result[name]=result.get(name,0)+attached*w
    return result


def bind(ob,xy,rig,weights):
    ob.parent=rig
    mod=ob.modifiers.new("Continuous_anatomical_skinning","ARMATURE"); mod.object=rig
    groups={b.name:ob.vertex_groups.new(name=b.name) for b in rig.data.bones if b.use_deform}
    for i,(x,y) in enumerate(xy):
        values=weights(x,y); total=sum(values.values())
        for name,w in values.items():
            if w>1e-7: groups[name].add([i],w/total,"REPLACE")


def build():
    for ob in list(bpy.data.objects): bpy.data.objects.remove(ob,do_unlink=True)
    scene=bpy.context.scene; scene.name="SH020_人体结构重建_v4_固定中景"
    col=bpy.data.collections.new("ZY_V4_整体原画连续绑定"); scene.collection.children.link(col)
    setcol=bpy.data.collections.new("SET_复用配送站"); scene.collection.children.link(setcol)
    cam=B.G.scene_2d(res=(1280,720),fps=24,frame_range=(1,144),ortho_scale=8,background="#d5d5d0",engine="BLENDER_EEVEE")
    cam.name="CAM_V4_固定中景_人体连接检查"
    scene.render.threads_mode="FIXED"; scene.render.threads=2
    scene.render.image_settings.file_format="PNG"; scene.render.image_settings.color_mode="RGB"
    if hasattr(scene,"eevee") and hasattr(scene.eevee,"taa_render_samples"):
        scene.eevee.taa_render_samples=16
    bgpath=B.ART/"配送站-可复用空场-v1.png"
    bg,_=B.image_mesh("BG_delivery_depot_v4",bgpath,lambda x,y:(x/1672*8-4,1,2.25-y/941*4.5),setcol)
    coords=[(0,678),(530,746),(1672,840),(1672,941),(0,941)]
    me=bpy.data.meshes.new("Counter_v4"); me.from_pydata([(x/1672*8-4,-.32,2.25-y/941*4.5) for x,y in coords],[],[(0,1,2,3,4)])
    uv=me.uv_layers.new(name="Background_UV")
    for loop in me.loops:
        x,y=coords[loop.vertex_index]; uv.data[loop.index].uv=(x/1672,1-y/941)
    counter=bpy.data.objects.new("Counter_foreground_v4",me); setcol.objects.link(counter); me.materials.append(bg.data.materials[0])
    rig=B.R.new_armature("RIG_ZhouYan_V4"); B.R.activate(rig,"EDIT"); eb=rig.data.edit_bones
    def bone(name,a,b,parent=None,connect=False):
        B.R.new_bone(eb,name,P(*a),P(*b),parent,connect=connect,deform=True,roll_z=(0,-1,0))
    bone("CTRL_root",(820,940),(820,750))
    bone("CTRL_chest",(820,750),(820,525),"CTRL_root")
    bone("CTRL_neck",(825,515),(851,423),"CTRL_chest")
    bone("CTRL_head",(851,423),(815,245),"CTRL_neck")
    for side,sh,el,wr in [("R",(495,465),(447,765),(408,890)),("L",(1176,497),(1235,916),(1122,860))]:
        bone("CTRL_clavicle."+side,(820,525),sh,"CTRL_chest")
        bone("CTRL_upper_arm."+side,sh,el,"CTRL_clavicle."+side)
        bone("CTRL_forearm."+side,el,wr,"CTRL_upper_arm."+side,True)
    bone("CTRL_hand.L",(1122,860),(1005,812),"CTRL_forearm.L",True)
    bone("CTRL_contact.R",(408,890),(404,956))
    B.R.activate(rig,"OBJECT")
    for pb in rig.pose.bones: pb.rotation_mode="XYZ"
    ik,_=B.R.ik_chain(rig,"CTRL_forearm.R","CTRL_contact.R",lock_hinge=False,solve=False); ik.use_stretch=False
    for name in ("CTRL_upper_arm.R","CTRL_forearm.R"):
        pb=rig.pose.bones[name]; pb.lock_ik_x=True; pb.lock_ik_y=True; pb.lock_ik_z=False
    core,cp=create_part("ART_V4_head_neck_torso",ART/"周砚-躯干遮挡补绘-v4.png",CORE,0,col,shift=(.942,-.095))
    bind(core,cp,rig,core_weights)
    right,rp=create_part("ART_V4_continuous_arm.R",ART/"周砚-整体原画-v4.png",ARM_R,-.46,col)
    left,lp=create_part("ART_V4_continuous_arm.L",ART/"周砚-整体原画-v4.png",ARM_L,-.12,col,step=3)
    bind(right,rp,rig,lambda x,y:arm_weights("R",x,y)); bind(left,lp,rig,lambda x,y:arm_weights("L",x,y))
    core.shape_key_add(name="Basis")
    face={name:core.shape_key_add(name=name) for name in ("Brow_focus","Jaw_open")}
    for key in face.values(): key.value=0
    for i,(x,y) in enumerate(cp):
        focus=sum(math.exp(-((x-cx)/52)**4-((y-cy)/13)**4) for cx,cy in [(682,232),(789,252)])
        face["Brow_focus"].data[i].co.z-=1.0*SCALE*focus
        jaw=math.exp(-((x-746)/94)**4-((y-422)/20)**4)
        face["Jaw_open"].data[i].co.z-=1.4*SCALE*jaw
    nt=core.data.materials[0].node_tree
    normal=next(n for n in nt.nodes if n.type=="TEX_IMAGE")
    master=nt.nodes.new("ShaderNodeTexImage"); master.image=bpy.data.images.load(str(ART/"周砚-整体原画-v4.png"),check_existing=True); master.image.pack()
    # The hidden cloth may extend behind the arms, but never beyond the coherent
    # master silhouette. The arm drawing then covers the original cloth outlines.
    shader_mix=next(n for n in nt.nodes if n.type=="MIX_SHADER")
    previous_alpha=shader_mix.inputs[0].links[0].from_socket
    master_alpha=nt.nodes.new("ShaderNodeMapRange"); master_alpha.clamp=True
    master_alpha.inputs["From Min"].default_value=.016; master_alpha.inputs["From Max"].default_value=.98
    nt.links.new(master.outputs["Alpha"],master_alpha.inputs["Value"])
    nt.links.new(mathnode(nt,"MULTIPLY",previous_alpha,master_alpha.outputs[0]),shader_mix.inputs[0])
    # Resting lips come directly from the complete original head drawing. Only
    # during speech is the small lip area replaced with the registered underpaint.
    erase=nt.nodes.new("ShaderNodeValue"); erase.name="MOUTH_UNDERPAINT_ACTIVE"
    lip_mix=nt.nodes.new("ShaderNodeMixRGB")
    nt.links.new(master.outputs["Color"],lip_mix.inputs[1]); nt.links.new(normal.outputs["Color"],lip_mix.inputs[2])
    nt.links.new(mathnode(nt,"MULTIPLY",erase.outputs[0],rect_mask(nt,(678,351,770,410),12)),lip_mix.inputs[0])
    preserve=nt.nodes.new("ShaderNodeMixRGB")
    nt.links.new(normal.outputs["Color"],preserve.inputs[1]); nt.links.new(lip_mix.outputs[0],preserve.inputs[2])
    nt.links.new(rect_mask(nt,(590,-15,1020,540),16),preserve.inputs[0])
    closed=nt.nodes.new("ShaderNodeTexImage"); closed.image=bpy.data.images.load(str(ART/"周砚-闭眼注册-v4.png")); closed.image.pack()
    offset_texture(nt,closed,(1.043,.01))
    blink=nt.nodes.new("ShaderNodeValue"); blink.name="DRAWN_BLINK_V4"
    mix=nt.nodes.new("ShaderNodeMixRGB")
    nt.links.new(preserve.outputs[0],mix.inputs[1]); nt.links.new(closed.outputs["Color"],mix.inputs[2])
    nt.links.new(mathnode(nt,"MULTIPLY",blink.outputs[0],eyelid_mask(nt)),mix.inputs[0])
    emission=next(n for n in nt.nodes if n.type=="EMISSION"); nt.links.new(mix.outputs[0],emission.inputs["Color"])
    rest,restpix=create_part("FACE_V4_REST",ART/"周砚-整体原画-v4.png",[(678,351),(770,351),(770,410),(678,410)],-.035,col,step=3)
    B.bone_bind(rest,rig,"CTRL_head"); rest["viseme"]="REST"
    rnt=rest.data.materials[0].node_tree
    rout=next(n for n in rnt.nodes if n.type=="OUTPUT_MATERIAL")
    clear=rnt.nodes.new("ShaderNodeBsdfTransparent"); rnt.links.new(clear.outputs[0],rout.inputs["Surface"])
    mouths=[rest]
    anchors={"A":(248,268),"EI":(231,289),"O":(247,217),"U":(245,230),"MBP":(238,238)}
    for name,anchor in anchors.items():
        center=P(714,376,-.035); theta=math.radians(8)
        def mapping(x,y,anchor=anchor):
            dx,dz=(x-anchor[0])*.00079,-(y-anchor[1])*.00079
            return (center.x+math.cos(theta)*dx+math.sin(theta)*dz,center.y,center.z-math.sin(theta)*dx+math.cos(theta)*dz)
        ob,_=B.image_mesh("FACE_V4_"+name,OLD_ART/("mouth_"+name+".png"),mapping,col,30,30)
        B.bone_bind(ob,rig,"CTRL_head"); ob["viseme"]=name; mouths.append(ob)
    timing=json.loads((ROOT/"检查"/"周砚-B声线表演-v3"/"对白与逐字时间轴.json").read_text(encoding="utf-8"))
    audio=CHECK/"周砚-B声线-对白独立轨.wav"; shutil.copy2(timing["track"],audio)
    shutil.copy2(ROOT/"检查"/"周砚-B声线表演-v3"/"对白字幕.srt",CHECK/"对白字幕.srt")
    for f in list(range(1,145,2))+[144]:
        q=V.curve([(1,0),(13,0),(23,-2),(41,-1),(71,-3),(85,-2),(101,-7),(119,-6),(139,-2)],f)
        body=V.curve([(1,0),(23,.2),(49,.1),(73,.25),(89,.2),(103,.7),(119,.65),(139,.35)],f)
        values={"CTRL_chest":-.3*body,"CTRL_neck":-.15*body,
                "CTRL_head":V.curve([(1,-.2),(7,-.2),(15,.4),(37,.2),(65,-.25),(85,-.1),(101,.9),(119,.65),(139,.1)],f),
                "CTRL_clavicle.L":.3*body,"CTRL_clavicle.R":-.1*body,
                "CTRL_upper_arm.L":.3*body,"CTRL_forearm.L":q,"CTRL_hand.L":-.13*q}
        for name,degrees in values.items():
            pb=rig.pose.bones[name]; pb.rotation_euler=(0,0,math.radians(degrees)); pb.keyframe_insert("rotation_euler",frame=f,group=name)
        chest=rig.pose.bones["CTRL_chest"]; chest.location.x=-.012*body; chest.keyframe_insert("location",frame=f,group="CTRL_chest")
        viseme,jaw=V.articulation(f,timing["characters"])
        erase.outputs[0].default_value=int(viseme!="REST")
        erase.outputs[0].keyframe_insert("default_value",frame=f)
        for ob in mouths:
            ob.hide_render=ob.hide_viewport=ob["viseme"]!=viseme
            ob.keyframe_insert("hide_render",frame=f); ob.keyframe_insert("hide_viewport",frame=f)
        for name,value in {"Jaw_open":jaw,"Brow_focus":V.curve([(1,.15),(23,.25),(49,.12),(73,.3),(89,.25),(101,.7),(119,.55),(139,.3)],f)}.items():
            face[name].value=value; face[name].keyframe_insert("value",frame=f)
        blink.outputs[0].default_value=int(f in (47,131))
        blink.outputs[0].keyframe_insert("default_value",frame=f)
    for db in [rig,core.data.shape_keys,nt]+mouths: B.A.set_interpolation(db,"CONSTANT")
    for f,label in [(1,"整体比例与接触"),(23,"陈述证据"),(47,"完整闭眼"),(73,"解释已完成"),(103,"连续手臂追问"),(139,"收势")]:
        scene.timeline_markers.new(label,frame=f)
    se=scene.sequence_editor_create(); snd=se.strips.new_sound("B声线_原节奏",str(audio),channel=1,frame_start=1); snd.show_waveform=True
    scene.sync_mode="AUDIO_SYNC"; scene.use_audio_scrub=True; bpy.ops.file.pack_all()
    objects=[core,right,left]+mouths
    report={"source_contract":"One coherent full drawing; all body parts share coordinates, scale and anatomy",
            "file":str(FILE),"fps":24,"frames":144,"scale":SCALE,"bones":len(rig.data.bones),
            "body_layers":[o.name for o in (core,right,left)],"neck_lengthening_applied":False,
            "separate_head_neck_cut":False,"independent_upper_forearm_cut":False,
            "source_audio_sha256":hashlib.sha256(audio.read_bytes()).hexdigest(),"voice_changed":False,
            "unweighted":{o.name:sum(not v.groups for v in o.data.vertices) for o in objects},
            "notes":["Continuous head-neck-torso mesh; single-drawing continuous arm meshes; hidden shirt fill",
                     "Right hand and phone follow an independent stationary contact bone; forearm skin blends into it",
                     "Fixed medium camera for anatomy review; head turns are limited 2D adjustments, not a 3D turn",
                     "Character-aligned visemes remain draft; body quality requires visual review"]}
    landmarks={"neck_top":(835,450),"neck_base":(820,520)}
    indices={n:min(range(len(cp)),key=lambda i:(cp[i][0]-p[0])**2+(cp[i][1]-p[1])**2) for n,p in landmarks.items()}
    tracked=[i for i,(x,y) in enumerate(rp) if 300<x<535 and 945<y<1000 and polygon_mask(x,y,ARM_R)>.9]
    neck_lengths=[]; phone_drifts=[]; initial=None
    for f in range(1,145):
        scene.frame_set(f); deps=bpy.context.evaluated_depsgraph_get()
        ev=core.evaluated_get(deps)
        a,b=[ev.data.vertices[indices[n]].co.copy() for n in ("neck_top","neck_base")]
        neck_lengths.append((a-b).length)
        evr=right.evaluated_get(deps); coords_now=np.array([tuple(evr.data.vertices[i].co) for i in tracked])
        if initial is None: initial=coords_now.copy()
        phone_drifts.append(float(np.linalg.norm(coords_now-initial,axis=1).max()))
    report["neck_length_ratio_range"]=[min(neck_lengths)/neck_lengths[0],max(neck_lengths)/neck_lengths[0]]
    report["painted_phone_max_drift_pixels"]=max(phone_drifts)/SCALE
    (CHECK/"结构校验.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    scene.frame_set(1)
    rig.location.z=-.07
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=="VIEW_3D":
                area.spaces.active.region_3d.view_perspective="CAMERA"
                area.spaces.active.shading.type="MATERIAL"
                area.spaces.active.overlay.show_overlays=False
    note=bpy.data.texts.new("READ_ME_V4_人体结构重建")
    note.write("人体结构返修：废弃独立缩放的六部件拼装。单张完整原画统一坐标，连续肩颈躯干、两张连续手臂网格及遮挡下的衣料。\nB声线保持原节奏。固定中景用于检查头颈、肩肘及身体连接，仍为候选。\n")
    bpy.ops.wm.save_as_mainfile(filepath=str(FILE))
    for f in (1,23,47,73,103,139): B.G.render_frame(str(CHECK/f"review-{f:03d}.png"),f)
    wide=scene.camera
    close=wide.copy(); close.data=wide.data.copy(); close.name="QA_V4_neck_shoulders"
    scene.collection.objects.link(close); close.location.x=1.1; close.location.z=.85; close.data.ortho_scale=4.4; scene.camera=close
    for f in (1,103): B.G.render_frame(str(CHECK/f"joint-{f:03d}.png"),f)
    scene.camera=wide
    print("RESULT "+json.dumps(report,ensure_ascii=True))


def sequence():
    seq=CHECK/"sequence"; seq.mkdir(exist_ok=True)
    for f in range(1,145,2): B.G.render_frame(str(seq/f"frame_{f:04d}.png"),f)
    print("RESULT "+json.dumps({"rendered":72,"path":str(seq)},ensure_ascii=True))


if __name__=="__main__":
    sequence() if "--sequence" in sys.argv else build()
