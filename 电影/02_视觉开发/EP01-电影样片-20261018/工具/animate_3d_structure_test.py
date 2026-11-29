"""Six-second, volumetric joint/acting test. Appearance remains unapproved.
Build blocking first; render a few critical frames before any full sequence.
"""
import bpy, addon_utils, pathlib, sys, json, math, hashlib
from mathutils import Vector, Quaternion
ROOT=pathlib.Path(__file__).resolve().parent.parent
OUT=ROOT/'三维角色验证-v1'
CHECK=OUT/'动作检查';CHECK.mkdir(exist_ok=True)
ASSETS=pathlib.Path(r'E:\AI_Train\MPFB\assets')
sys.path.extend([r'C:\Users\29207\.codex\skills\blender-rigging\scripts',
                 r'C:\Users\29207\.codex\skills\blender-animation\scripts'])
import bx_rig as R
import bx_anim as A

def main():
    if '--sequence' in sys.argv:
        bpy.ops.wm.open_mainfile(filepath=str(OUT/'周砚-三维动作底模-v3.blend'))
        sc=bpy.context.scene;seq=CHECK/'sequence';seq.mkdir(exist_ok=True)
        for f in range(1,145,2):
            path=seq/('frame_%04d.png'%f)
            if path.exists():continue
            sc.frame_set(f);sc.render.filepath=str(path);bpy.ops.render.render(write_still=True)
        print('RESULT sequence_complete',flush=True)
        return
    addon_utils.enable('rigify',default_set=True,persistent=False)
    addon_utils.enable('bl_ext.user_default.mpfb',default_set=True,persistent=False)
    from bl_ext.user_default.mpfb.services.targetservice import TargetService
    bpy.ops.wm.open_mainfile(filepath=str(OUT/'三维人体-服装与可动画骨架-v1.blend'))
    sc=bpy.context.scene;body=bpy.data.objects['ZhouYan_3D_Body_Baseline'];rig=body.parent
    parts=[o for o in bpy.data.objects if o.type=='MESH' and (o==body or o.parent==rig)]
    names={g.index:g.name for g in body.vertex_groups}
    dn={b.name for b in rig.data.bones if b.use_deform}
    weights={}
    for ob in parts:
        groups={g.index:g.name for g in ob.vertex_groups}
        for v in ob.data.vertices:
            ws=[(w.group,w.weight) for w in v.groups if groups[w.group] in dn]
            total=sum(w for _,w in ws)
            if total>1e-6 and abs(total-1)>1e-5:
                for index,w in ws:ob.vertex_groups[index].add([v.index],w/total,'REPLACE')
        visible=ob.vertex_groups.get('body') if ob==body else None
        verts=[v for v in ob.data.vertices if visible is None or any(w.group==visible.index and w.weight>.5 for w in v.groups)]
        totals=[sum(w.weight for w in v.groups if groups[w.group] in dn) for v in verts]
        weights[ob.name]={'renderable_vertices':len(verts),'unweighted':sum(t<1e-4 for t in totals),'unnormalized_over_1pct':sum(abs(t-1)>.01 for t in totals)}
        for m in ob.modifiers:
            if m.type=='ARMATURE':m.use_deform_preserve_volume=(m.use_multi_modifier or ob!=body)
        ob.color=(.57,.60,.63,1)
    assert all(r['unweighted']==0 and r['unnormalized_over_1pct']==0 for r in weights.values()),weights
    if not any(m.type=='SUBSURF' for m in body.modifiers):
        m=body.modifiers.new('review_subdivision','SUBSURF');m.levels=1;m.render_levels=1
    # Five real, three-dimensional mouth blendshapes, plus eyelids and brows.
    target_map={'A':'aa_02.target','EI':'ey_eh_uh_04.target','O':'ao_03.target','U':'w_uw_07.target','MBP':'p_b_m_21.target'}
    for n,fn in {**target_map,'blink.L':'eyeBlinkLeft.target','blink.R':'eyeBlinkRight.target','brow.L':'browDownLeft.target','brow.R':'browDownRight.target'}.items():
        paths=list(ASSETS.rglob(fn));assert len(paths)==1,(n,paths)
        TargetService.load_target(body,str(paths[0]),weight=0,name='ACT_'+n)
    main_bones=['torso','hips','chest','spine_fk.002','spine_fk.003','neck','head','eye_common',
                'shoulder.L','shoulder.R','upper_arm_fk.L','forearm_fk.L','hand_fk.L',
                'upper_arm_fk.R','forearm_fk.R','hand_fk.R','foot_ik.L','foot_ik.R',
                'upper_arm_parent.L','upper_arm_parent.R','thigh_parent.L','thigh_parent.R','jaw_master']
    fingers=[b.name for b in rig.pose.bones if any(b.name.startswith(p) for p in ('f_index.','f_middle.','f_ring.','f_pinky.','thumb.')) and '.L' in b.name and 'master' not in b.name and not b.name.endswith('.001')]
    # Use only the actual three phalanges, not auxiliary follow controls.
    fingers=[n for n in fingers if n.split('.')[1] in ('01','02','03')]
    controls=[n for n in main_bones+fingers if n in rig.pose.bones]
    # Pose parameters: torso lean, head yaw, nod, gesture openness.
    beats=[(1,2,-4,0,.12),(9,2,-4,0,.12),(19,4,-12,2,.22),
           (31,5,-10,0,.72),(43,5,-10,0,.72),(53,3,-6,2,.36),
           (61,3,-6,2,.36),(77,4,-9,3,.44),(87,4,-9,3,.44),
           (99,8,-14,-2,1.0),(109,8,-14,-2,1.0),(123,6,-11,0,.72),(144,6,-11,0,.72)]
    poses={}
    for f,lean,yaw,nod,g in beats:
        ops=[('fk','arms'),('ik','legs'),('move','torso',(0,0,-.009)),
             ('rot','chest',(1,0,0),lean),('rot','head',(0,0,1),yaw),('rot','head',(1,0,0),nod),
             ('aim','upper_arm_fk.R',(-.13,-.09,-1.0)),('hinge','forearm_fk.R',12,(0,-1,0)),
             ('aim','upper_arm_fk.L',(.18+.32*g,-.08-.21*g,-1.0+.38*g)),
             ('hinge','forearm_fk.L',16+64*g,(0,-1,0)),
             ('twist','hand_fk.L',-18-48*g),('hinge','shoulder.L',2*g,(0,0,1))]
        R.apply_pose(rig,{'name':str(f),'ops':ops})
        for n in fingers:
            deg=(14 if '.01.' in n else 18)*(1-.60*g)
            if n.startswith('thumb'):deg=6
            R.hinge(rig,n,deg,(0,-1,0))
        poses[f]=A.capture_pose(rig,controls)
    for f,pose in poses.items():A.key_pose(rig,pose,f,keytype='EXTREME',interpolation='CONSTANT')
    # Save an independently editable blocking version before interpolation.
    sc.render.fps=24;sc.render.fps_base=1.0;sc.frame_start=1;sc.frame_end=144
    sc.render.engine='BLENDER_WORKBENCH';sc.render.resolution_x=1280;sc.render.resolution_y=720;sc.render.resolution_percentage=100
    sc.render.image_settings.media_type='IMAGE';sc.render.image_settings.file_format='PNG'
    sc.render.image_settings.color_mode='RGB';sc.render.film_transparent=False
    sc.view_settings.view_transform='Standard';sc.view_settings.look='None'
    sh=sc.display.shading;sh.light='STUDIO';sh.studio_light='paint.sl';sh.color_type='OBJECT'
    sh.show_shadows=True;sh.show_cavity=True;sh.cavity_type='WORLD';sh.curvature_ridge_factor=1.1;sh.curvature_valley_factor=.8
    sh.show_object_outline=True;sh.object_outline_color=(.10,.12,.15)
    sh.background_type='WORLD';sc.world.color=(.15,.17,.19)
    cam=bpy.data.objects.new('ZY_ActionReviewCamera',bpy.data.cameras.new('ZY_ActionReviewCamera'));sc.collection.objects.link(cam)
    cam.location=(.60,-3.10,1.48);target=Vector((0,-.04,1.17))
    cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.lens=66;cam.data.clip_start=.02;sc.camera=cam
    bpy.context.view_layer.update()
    sc.frame_set(31)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'周砚-三维表演Blocking-v3.blend'))
    # The authored paired keys keep the holds; spline body channels only.
    A.spline(rig,bones=controls,handle='AUTO_CLAMPED')
    timeline=json.loads((ROOT/'检查'/'周砚-B声线表演-v3'/'对白与逐字时间轴.json').read_text(encoding='utf-8-sig'))
    keys=body.data.shape_keys.key_blocks
    for f in range(1,145):
        t=(f-1)/24
        for n in target_map:keys['ACT_'+n].value=0
        for c in timeline['characters']:
            start,end=c['start'],c['end']
            if start-.025<=t<=end+.015 and c['viseme'] in target_map:
                phase=(t-start)/max(end-start,.04)
                amt=max(.15,math.sin(max(0,min(1,phase))*math.pi))*.65
                keys['ACT_'+c['viseme']].value=max(keys['ACT_'+c['viseme']].value,amt)
        # Exactly one authored blink; brows gather on the final question.
        blink={63:.5,64:1.0,65:1.0,66:.35}.get(f,0)
        for side in ['L','R']:
            keys['ACT_blink.'+side].value=blink*.92
            keys['ACT_brow.'+side].value=.05+(.16 if 91<=f<=122 else 0)
        for k in keys:
            if k.name.startswith('ACT_'):k.keyframe_insert('value',frame=f)
    for fc in A.fcurves(body.data.shape_keys):
        for k in fc.keyframe_points:k.interpolation='LINEAR'
    wav=pathlib.Path(timeline['track']);seq=sc.sequence_editor_create()
    seq.strips.new_sound('B_voice_locked',str(wav),channel=1,frame_start=1)
    sc.sync_mode='AUDIO_SYNC';sc.use_audio_scrub=True
    for label,f in [('notice',1),('explain',31),('return_received',61),('question',99),('settle',123)]:sc.timeline_markers.new(label,frame=f)
    checks={'weights':weights,'fps':24,'frames':144,'seconds':6,'render_strategy':'72 drawn frames on twos; review at 24 fps',
            'stage':'structure and motion proof, not final art or approved likeness',
            'B_voice_sha256':hashlib.sha256(wav.read_bytes()).hexdigest(),
            'bone_count':len(rig.data.bones),'deform_bone_count':len(dn),'animation_controls':controls,
            'rotation_flips':A.rotation_flips(rig,bones=controls),
            'left_arm_extension':A.limb_extension(rig,['ORG-upper_arm.L','ORG-forearm.L'],range(1,145)),
            'head_motion_degrees':'yaw -4 to -14; nod -2 to +3; torso lean 2 to 8',
            'unverified':['approved ZhouYan face and hair','production wardrobe','final hand-drawn shading','full phoneme and emotional performance approval']}
    sc.frame_set(31);bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'周砚-三维动作底模-v3.blend'))
    for f in [1,31,65,103,139]:
        sc.frame_set(f);sc.render.filepath=str(CHECK/('pose_%04d.png'%f));bpy.ops.render.render(write_still=True)
    (CHECK/'动作与权重检查.json').write_text(json.dumps(checks,ensure_ascii=False,indent=2,default=str),encoding='utf-8')
    print('RESULT '+json.dumps({'file':str(OUT/'周砚-三维动作底模-v3.blend'),'checks':str(CHECK/'动作与权重检查.json')},ensure_ascii=False),flush=True)

main()
