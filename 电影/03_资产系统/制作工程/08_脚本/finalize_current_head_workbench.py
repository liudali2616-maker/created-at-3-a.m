"""Package the editable WIP without treating its art as approved."""
import bpy,pathlib,json
P=pathlib.Path(__file__).resolve().parent.parent
src=P/'02_资产/角色/周砚/头部定型研究_v019/周砚_按确认三视图校形_v019.blend'
bpy.ops.wm.open_mainfile(filepath=str(src));sc=bpy.context.scene
dst=P/'02_资产/角色/周砚/在制';dst.mkdir(exist_ok=True)
out=P/'06_渲染/角色造型/当前头部工作稿';out.mkdir(parents=True,exist_ok=True)
body=bpy.data.objects['SKIN_周砚_焊接连续人体']
for ob in bpy.data.objects:
 if ob.type!='MESH':continue
 for m in ob.modifiers:
  if m.type=='SUBSURF':m.uv_smooth='SMOOTH_ALL'
# The scalp projection made repeated ink patterns on the side. Restore the
# existing native restrained hair shader and retain the failed test separately.
for name in ['HAIR_v019_暖黑','HAIR_v019_暖灰']:
 mat=bpy.data.materials[name];nt=mat.node_tree;em=next(n for n in nt.nodes if n.type=='EMISSION')
 paint=em.inputs[0].links[0].from_node
 if paint.type=='MIX_RGB' and paint.inputs[1].links:nt.links.new(paint.inputs[1].links[0].from_socket,em.inputs[0])
tx=bpy.data.texts.new('README_当前工作稿与美术状态');tx.write('造型工作稿，未通过美术验收。\n用户确认：三视图接近，三维模型还差很多。\n01_SKIN：连续皮肤网格；02_FACE：眼口与表情；03_HAIR：发型体积和独立发束；04_COSTUME：服装分件。\n当前默认REST造型检查，旧动作保留为数据；未复核新造型下口型和完整动作。\n参考图仅为建模基准，不是三维完成图。\n造型相机V019_CAM_正面、V019_CAM_四分之三、V019_CAM_侧面。\n交付状态、待修项、历史失败测试见制作工程/project.json和00_制作说明。\n')
for t in bpy.data.texts:t.use_module=False
sc.name='周砚_头部重建_在制未验收';sc.camera=bpy.data.objects['V019_CAM_四分之三']
bpy.ops.file.pack_all();file=dst/'周砚_头部重建工作稿_v020.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(file),relative_remap=False)
for label,cam in [('正面','V019_CAM_正面'),('四分之三','V019_CAM_四分之三'),('侧面','V019_CAM_侧面')]:
 sc.camera=bpy.data.objects[cam];sc.render.filepath=str(out/(label+'.png'));bpy.ops.render.render(write_still=True)
sc.camera=bpy.data.objects['V019_CAM_四分之三'];bpy.ops.wm.save_as_mainfile(filepath=str(file),relative_remap=False)
print('RESULT '+json.dumps({'file':str(file),'art_status':'REWORK_NOT_APPROVED','renders':str(out)},ensure_ascii=False),flush=True)
