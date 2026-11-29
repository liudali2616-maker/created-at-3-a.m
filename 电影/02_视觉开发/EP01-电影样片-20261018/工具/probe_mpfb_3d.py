import bpy, addon_utils, json, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / '三维角色验证-v1'
OUT.mkdir(exist_ok=True)

def main():
    # Populate preferences in this factory-only helper; never save user preferences.
    addon_utils.enable('rigify', default_set=True, persistent=False)
    addon_utils.enable('bl_ext.user_default.mpfb', default_set=True, persistent=False)
    from bl_ext.user_default.mpfb.services.humanservice import HumanService
    from bl_ext.user_default.mpfb.services.targetservice import TargetService
    from bl_ext.user_default.mpfb.services.rigservice import RigService
    from bl_ext.user_default.mpfb.services.locationservice import LocationService
    import bl_ext.user_default.mpfb as mpfb
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    macros=TargetService.get_default_macro_info_dict()
    macros.update(gender=1.0, age=0.5, muscle=0.43, weight=0.37, height=0.5)
    macros['race']={'asian':1.0, 'caucasian':0.0, 'african':0.0}
    body=HumanService.create_human(macro_detail_dict=macros)
    body.name='ZhouYan_3D_Body_Baseline'
    meta=HumanService.add_builtin_rig(body, 'rigify.human')
    rig=RigService.generate_rigify_rig(meta, name='ZhouYan_3D_Rig', meta_rig_action='hide')
    assert rig is not None, 'Rigify generation rejected metarig'
    for ob in [body,meta,rig]:ob['project_owner']='凌晨三点_3D验证_v1'
    bpy.context.view_layer.update()
    report={
        'blender':bpy.app.version_string, 'mpfb':list(mpfb.VERSION),
        'mesh_vertices':len(body.data.vertices), 'mesh_faces':len(body.data.polygons),
        'rig_bones':len(rig.data.bones),
        'deform_bones':len([b for b in rig.data.bones if b.use_deform]),
        'body_dimensions':list(body.dimensions),
        'rig':rig.name, 'body':body.name, 'meta':meta.name,
        'vertex_groups':[g.name for g in body.vertex_groups],
        'controls':[b.name for b in rig.pose.bones if not b.name.startswith(('DEF-','MCH-','ORG-'))],
        'asset_user_data':str(LocationService.get_user_data()),
        'status':'unclothed internal anatomy baseline; not final ZhouYan design',
    }
    (OUT/'MPFB-Rigify-兼容性.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'人体基础网格与Rigify-内部结构.blend'))
    print('RESULT '+json.dumps({k:v for k,v in report.items() if k not in ['controls','vertex_groups']},ensure_ascii=False),flush=True)

main()
