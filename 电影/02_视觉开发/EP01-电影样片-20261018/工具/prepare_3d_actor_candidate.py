"""Prepare a reusable 3D actor candidate; geometry and rig remain editable.
No diffusion, no video model, and no changes to the user's live Blender scene.
"""
import bpy, addon_utils, bmesh, json, math, pathlib, sys
from mathutils import Vector, Quaternion

ROOT=pathlib.Path(__file__).resolve().parent.parent
OUT=ROOT/'三维角色验证-v1'
ASSETS=pathlib.Path(r'E:\AI_Train\MPFB\assets')
sys.path.extend([r'C:\Users\29207\.codex\skills\blender-rigging\scripts',
                 r'C:\Users\29207\.codex\skills\blender-lighting-rendering\scripts',
                 r'C:\Users\29207\.codex\skills\blender-animation\scripts'])
import bx_rig as R
import bx_light as BL
import bx_anim as A

def asset(name):
    found=list(ASSETS.rglob(name));assert len(found)==1,(name,found)
    return str(found[0])

def add_asset(H,body,name,typ):
    ob=H.add_mhclo_asset(asset(name),body,asset_type=typ,material_type='GAMEENGINE',subdiv_levels=1)
    ob['project_owner']='凌晨三点_3D验证_v1'
    return ob

def normalize(ob, rig):
    names={g.index:g.name for g in ob.vertex_groups}
    dn={b.name for b in rig.data.bones if b.use_deform}
    changed=0
    for v in ob.data.vertices:
        weights=[(w.group,w.weight) for w in v.groups if names[w.group] in dn]
        s=sum(w for _,w in weights)
        if s>1e-6 and abs(s-1)>1e-5:
            for index,w in weights:ob.vertex_groups[index].add([v.index],w/s,'REPLACE')
            changed+=1
    return changed

def mat(name,color,shadow):
    return BL.toon_material(name,color,shadow_color=shadow,threshold=.48,aov=None)

def camera(scene,name,loc,target,lens=65):
    ob=bpy.data.objects.new(name,bpy.data.cameras.new(name));scene.collection.objects.link(ob)
    ob.location=loc;ob.rotation_euler=(Vector(target)-ob.location).to_track_quat('-Z','Y').to_euler()
    ob.data.lens=lens;ob.data.clip_start=.03;scene.camera=ob
    return ob

def main():
    addon_utils.enable('rigify',default_set=True,persistent=False)
    addon_utils.enable('bl_ext.user_default.mpfb',default_set=True,persistent=False)
    from bl_ext.user_default.mpfb.services.humanservice import HumanService
    from bl_ext.user_default.mpfb.services.targetservice import TargetService
    bpy.ops.wm.open_mainfile(filepath=str(OUT/'三维人体-服装与可动画骨架-v1.blend'))
    sc=bpy.context.scene;body=bpy.data.objects['ZhouYan_3D_Body_Baseline'];rig=body.parent
    parts=[body]+[o for o in bpy.data.objects if o.type=='MESH' and o.parent==rig]
    parts=list(dict.fromkeys(parts))
    # MPFB deliberately uses a masked multi-modifier to mix linear and dual
    # quaternion deformation. Preserve that structure; do not double DQ both.
    for ob in parts:
        for m in ob.modifiers:
            if m.type=='ARMATURE':m.use_deform_preserve_volume=(m.use_multi_modifier or ob!=body)
    changed={ob.name:normalize(ob,rig) for ob in parts}
    oldhair=next(o for o in parts if o.name.endswith('.short04'))
    parts.remove(oldhair);bpy.data.objects.remove(oldhair,do_unlink=True)
    hair=add_asset(HumanService,body,'short02.mhclo','Hair');parts.append(hair)
    overshirt=add_asset(HumanService,body,'male_casualsuit01.mhclo','Clothes');parts.append(overshirt)
    # The system suit contains pants as well as a shirt. Keep only its shirt,
    # open the front and cut the sleeves at the elbow for this working costume.
    # The original CC0 source mesh remains untouched on disk.
    bm=bmesh.new();bm.from_mesh(overshirt.data)
    kill=[]
    for f in bm.faces:
        c=f.calc_center_median()
        if c.z<.89 or (abs(c.x)>.348 and c.z<1.19) or (c.y<-.015 and abs(c.x)<.031 and .9<c.z<1.32):kill.append(f)
    bmesh.ops.delete(bm,geom=kill,context='FACES')
    loose=[v for v in bm.verts if not v.link_faces]
    if loose:bmesh.ops.delete(bm,geom=loose,context='VERTS')
    for v in bm.verts:
        x,y,z=v.co
        if y<-.015 and .90<z<1.32 and abs(x)<.14:
            f=max(0,1-abs(x)/.14)
            v.co.x+=(1 if x>=0 else -1)*.023*f
            v.co.y-=.006*f
    bm.to_mesh(overshirt.data);bm.free();overshirt.data.update()
    # Keep exposed forearms visible: remove the full-length source's body mask.
    for m in list(body.modifiers):
        if m.type=='MASK' and 'male_casualsuit01' in m.name:body.modifiers.remove(m)
    normalize(overshirt,rig)
    colors={
        'skin':mat('ZY_skin_test',(.70,.47,.29),(.43,.255,.18)),
        'ivory':mat('ZY_ivory_tee',(.74,.70,.61),(.43,.43,.42)),
        'navy':mat('ZY_navy_overshirt',(.055,.073,.11),(.022,.032,.057)),
        'pants':mat('ZY_charcoal_trousers',(.075,.09,.11),(.031,.039,.054)),
        'hair':mat('ZY_black_hair',(.036,.029,.025),(.012,.013,.019)),
        'shoes':mat('ZY_shoes',(.12,.13,.14),(.035,.04,.045)),
        'brow':mat('ZY_brows',(.028,.023,.021),(.015,.013,.015)),
        'lips':mat('ZY_lips',(.40,.22,.16),(.24,.12,.10)),
    }
    body.data.materials.clear();body.data.materials.append(colors['skin']);body.data.materials.append(colors['lips'])
    # Lip color is restrained; use the supplied topology's dedicated lip group.
    lip_groups={g.index for g in body.vertex_groups if 'lip' in g.name.lower() and not g.name.startswith('DEF-')}
    for p in body.data.polygons:
        if lip_groups and all(any(w.group in lip_groups and w.weight>.3 for w in body.data.vertices[i].groups) for i in p.vertices):p.material_index=1
    tee=next(o for o in parts if o.name.endswith('.male_casualsuit04'))
    tee.data.materials.clear();tee.data.materials.append(colors['ivory']);tee.data.materials.append(colors['pants'])
    for p in tee.data.polygons:
        z=sum(tee.data.vertices[i].co.z for i in p.vertices)/len(p.vertices)
        p.material_index=1 if z<.88 else 0
    for ob,col in [(overshirt,'navy'),(hair,'hair'),(next(o for o in parts if o.name.endswith('.shoes01')),'shoes'),
                   (next(o for o in parts if o.name.endswith('.eyebrow001')),'brow')]:
        ob.data.materials.clear();ob.data.materials.append(colors[col])
    for ob in parts:
        for p in ob.data.polygons:p.use_smooth=True
        if ob==body and not any(m.type=='SUBSURF' for m in ob.modifiers):
            m=ob.modifiers.new('face_and_hands_smoothing','SUBSURF');m.levels=1;m.render_levels=1
    for ob in [body,overshirt,tee,hair]:BL.outline_hull(ob,thickness=.0009,color=(.017,.018,.026),name='ZY_Contour')
    # Load actual 3D facial blendshapes once; no mouth sprites.
    face_targets=['eyeBlinkLeft','eyeBlinkRight','browDownLeft','browDownRight','browInnerUp','mouthFunnel',
                  'mouthPucker','mouthSmileLeft','mouthSmileRight','mouthClose']
    for n in face_targets:TargetService.load_target(body,asset(n+'.target'),weight=0,name='PERF_'+n)
    for n in ['viseme_PP','viseme_aa','viseme_E','viseme_O','viseme_U']:
        matches=list(ASSETS.rglob(n+'.target'))
        if matches:TargetService.load_target(body,str(matches[0]),weight=0,name='PERF_'+n)
    # Neutral, believable standing rest; feet use IK, hands are animated in FK.
    idle={'name':'neutral','ops':[('fk','arms'),('ik','legs'),
          ('aim','upper_arm_fk.L',(.12,-.06,-1)),('aim','upper_arm_fk.R',(-.12,-.03,-1)),
          ('hinge','forearm_fk.L',12,(0,-1,0)),('hinge','forearm_fk.R',8,(0,-1,0)),
          ('move','torso',(0,0,-.006))]}
    R.apply_pose(rig,idle)
    for ob in parts:ob['asset_status']='3D working candidate; appearance and final acting not approved'
    rig['asset_status']='true 3D Rigify actor; editable controls and supplied weight mapping'
    sc.render.engine='BLENDER_EEVEE';sc.eevee.taa_render_samples=32
    sc.eevee.use_raytracing=False
    sc.render.resolution_x=1280;sc.render.resolution_y=720;sc.render.resolution_percentage=100
    sc.render.image_settings.media_type='IMAGE';sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGBA'
    sc.render.film_transparent=False;sc.render.fps=24;sc.frame_start=1;sc.frame_end=144
    sc.view_settings.view_transform='Standard';sc.view_settings.look='None';sc.view_settings.exposure=0;sc.view_settings.gamma=1
    world=bpy.data.worlds.new('ZY_studio_world');world.use_nodes=True;world.node_tree.nodes['Background'].inputs[0].default_value=(.66,.70,.73,1);world.node_tree.nodes['Background'].inputs[1].default_value=.24;sc.world=world
    for name,loc,energy,size in [('key',(-3,-4,5),500,1.0),('fill',(3,-2,3),100,2.0),('rim',(2,2,4),300,1.2)]:
        ob=bpy.data.objects.new('ZY_'+name,bpy.data.lights.new('ZY_'+name,'AREA'));sc.collection.objects.link(ob)
        ob.location=loc;ob.rotation_euler=(Vector((0,0,1.2))-ob.location).to_track_quat('-Z','Y').to_euler();ob.data.energy=energy;ob.data.shape='DISK';ob.data.size=size
    cam=camera(sc,'ZY_ReviewCamera',(1.40,-3.65,1.66),(0,-.035,1.20),70)
    cam.data.show_passepartout=True;cam.data.passepartout_alpha=.98
    bpy.context.view_layer.update()
    # Pack external textures, leaving a self-contained .blend for downstream use.
    bpy.ops.file.pack_all()
    out=OUT/'检查';out.mkdir(exist_ok=True)
    sc.render.filepath=str(out/'三维角色-材质与服装候选.png');bpy.ops.render.render(write_still=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'周砚-三维角色工作候选-v2.blend'))
    report={'source':'MPFB 2.0.18 CC0 body/system assets; generated Rigify; custom working costume and cel materials',
            'normalized_vertices':changed,'appearance_status':'candidate; not approved likeness or costume',
            'all_meshes':[o.name for o in parts],'facial_shapes':[k.name for k in body.data.shape_keys.key_blocks if k.name.startswith('PERF_')],
            'modifiers':[(m.name,m.type,getattr(m,'vertex_group',''),getattr(m,'use_multi_modifier',False)) for m in body.modifiers]}
    (OUT/'三维角色候选记录.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print('RESULT '+json.dumps({'file':str(OUT/'周砚-三维角色工作候选-v2.blend'),'render':sc.render.filepath,'normalization_fixes':changed},ensure_ascii=False),flush=True)

main()
