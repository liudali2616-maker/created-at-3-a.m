"""MPFB + Rigify: a genuinely volumetric, clothed joint-test asset.

This is an anatomy/rig baseline. It is deliberately not labeled as the approved
ZhouYan face, costume, performance, or final art direction.
"""
import bpy, addon_utils, json, math, pathlib, sys
from mathutils import Vector

ROOT=pathlib.Path(__file__).resolve().parent.parent
OUT=ROOT/'三维角色验证-v1'
ASSETS=pathlib.Path(r'E:\AI_Train\MPFB\assets')
sys.path.extend([r'C:\Users\29207\.codex\skills\blender-rigging\scripts',
                 r'C:\Users\29207\.codex\skills\blender-expert\scripts'])
import bx_rig as R
import bx_review

def get_asset(name):
    paths=list(ASSETS.rglob(name))
    assert len(paths)==1, (name,paths)
    return paths[0]

def material(name, color):
    m=bpy.data.materials.new(name)
    m.diffuse_color=(*color,1)
    bsdf=m.node_tree.nodes.get('Principled BSDF')
    bsdf.inputs['Base Color'].default_value=(*color,1)
    bsdf.inputs['Roughness'].default_value=.85
    bsdf.inputs['Specular IOR Level'].default_value=.1
    return m

def main():
    addon_utils.enable('rigify',default_set=True,persistent=False)
    addon_utils.enable('bl_ext.user_default.mpfb',default_set=True,persistent=False)
    from bl_ext.user_default.mpfb.services.humanservice import HumanService
    bpy.ops.wm.open_mainfile(filepath=str(OUT/'人体基础网格与Rigify-内部结构.blend'))
    body=bpy.data.objects['ZhouYan_3D_Body_Baseline']
    rig=bpy.data.objects['ZhouYan_3D_Rig']
    # Name is set after local thumbnails have been reviewed.
    costume_name=sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else 'male_casualsuit04.mhclo'
    parts=[body]
    for filename,typ in [(costume_name,'Clothes'),('shoes01.mhclo','Clothes'),
                          ('low-poly.mhclo','Eyes'),('short04.mhclo','Hair'),
                          ('eyebrow001.mhclo','Eyebrows'),('teeth_base.mhclo','Teeth'),
                          ('tongue01.mhclo','Tongue')]:
        path=get_asset(filename)
        ob=HumanService.add_mhclo_asset(str(path),body,asset_type=typ,material_type='GAMEENGINE',subdiv_levels=1)
        ob['project_owner']='凌晨三点_3D验证_v1'
        parts.append(ob)
        print('ASSET',filename,ob.name,len(ob.data.vertices),flush=True)
    for ob in parts:
        for mod in ob.modifiers:
            if mod.type=='ARMATURE':mod.use_deform_preserve_volume=True
        for p in ob.data.polygons:p.use_smooth=True
    # Review in clay, so inherited textures do not disguise deformation.
    for ob in parts:ob.color=(.50,.54,.59,1)
    body.color=(.72,.65,.56,1)
    bpy.context.view_layer.update()
    rep={
        'purpose':'clothed anatomical and joint validation; not approved ZhouYan design',
        'parts':[{'name':o.name,'vertices':len(o.data.vertices),
                  'dimensions':list(o.dimensions)} for o in parts],
        'weights':{},'poses':{},'blender':bpy.app.version_string,
        'source_route':'MPFB CC0 base and system assets, supplied weights, Rigify generated controls',
    }
    dn={b.name for b in rig.data.bones if b.use_deform}
    for ob in parts:
        # Only renderable body vertices count: MakeHuman helper cages intentionally
        # retain their own nondeforming groups for fitting and never render.
        group=ob.vertex_groups.get('body') if ob==body else None
        vis=[v for v in ob.data.vertices if group is None or any(g.group==group.index and g.weight>.5 for g in v.groups)]
        groups={g.index:g.name for g in ob.vertex_groups}
        totals=[sum(w.weight for w in v.groups if groups[w.group] in dn) for v in vis]
        rep['weights'][ob.name]={
            'renderable_vertices':len(vis),
            'unweighted':sum(v<1e-4 for v in totals),
            'unnormalized_over_1pct':sum(abs(v-1)>.01 for v in totals),
            'binding_route':'imported MPFB weight mapping, not automatic bone heat',
            'armature_target':[m.object.name for m in ob.modifiers if m.type=='ARMATURE' and m.object],
        }
    # Stage backup before posing.
    for b in rig.pose.bones:
        if b.name.startswith(('upper_arm_parent.','thigh_parent.')) and 'IK_FK' in b:b['IK_FK']=1.0
    R.reset_pose(rig)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'三维人体-服装与可动画骨架-v1.blend'))
    out=OUT/'检查';out.mkdir(exist_ok=True)
    bx_review.review(parts,str(out/'结构'),views=('front','right','threequarter','back'),
                     modes=('matcap','wire'),res=520)
    poses=[R.pose_by_name(n) for n in ['arm_down.L','arm_up.L','elbow_120.L','wrist_twist_80.L','head_turn','head_nod']]
    for pose in poses:
        rep['poses'][pose['name']]={'skipped_controls':R.apply_pose(rig,pose)}
    R.pose_sheet(rig,parts,poses,str(out),views=('front','threequarter'),res=400,name='关节活动')
    R.joint_sheet(rig,parts,poses,str(out),views=('front','threequarter'),res=400,name='关节近景')
    R.reset_pose(rig)
    (OUT/'人体与关节检查.json').write_text(json.dumps(rep,ensure_ascii=False,indent=2),encoding='utf-8')
    print('RESULT '+json.dumps({'weight_checks':rep['weights'],'review_dir':str(out)},ensure_ascii=False),flush=True)

main()
