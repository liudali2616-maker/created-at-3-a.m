"""Read-only reopen check for the current WIP. No art/animation pass implied."""
import bpy,bmesh,pathlib,json,hashlib
P=pathlib.Path(__file__).resolve().parent.parent
file=P/'02_资产/角色/周砚/在制/周砚_头部重建工作稿_v020.blend'
bpy.ops.wm.open_mainfile(filepath=str(file));sc=bpy.context.scene
body=bpy.data.objects['SKIN_周砚_焊接连续人体'];face=bpy.data.objects['FACE_动漫拓扑五官'];rig=body.parent
bm=bmesh.new();bm.from_mesh(body.data);seen=set();components=[]
for start in bm.verts:
 if start in seen:continue
 todo=[start];seen.add(start);count=0
 while todo:
  v=todo.pop();count+=1
  for e in v.link_edges:
   other=e.other_vert(v)
   if other not in seen:seen.add(other);todo.append(other)
 components.append(count)
top={'vertices':len(bm.verts),'faces':len(bm.faces),'components':sorted(components,reverse=True),'nonmanifold_edges':sum(not e.is_manifold for e in bm.edges),'zero_area_faces':sum(f.calc_area()<1e-12 for f in bm.faces)};bm.free()
deform={g.index for g in body.vertex_groups if g.name in rig.data.bones and rig.data.bones[g.name].use_deform};sums=[sum(g.weight for g in v.groups if g.group in deform) for v in body.data.vertices]
driver_errors=[]
for key in [body.data.shape_keys,face.data.shape_keys]:
 if key.animation_data:
  for f in key.animation_data.drivers:
   if not f.is_valid or any(v.type=='SINGLE_PROP' and not v.targets[0].id for v in f.driver.variables):driver_errors.append(f.data_path)
missing=[i.filepath for i in bpy.data.images if i.source=='FILE' and not i.packed_file and not pathlib.Path(bpy.path.abspath(i.filepath)).exists()]
assert not missing,missing
assert not driver_errors,driver_errors
assert all(o.hide_render for o in bpy.data.collections['00_REFERENCE_三视图与测量'].objects)
report={'file':str(file),'sha256':hashlib.sha256(file.read_bytes()).hexdigest(),'reopened':True,'blender_version':bpy.app.version_string,'skin_topology':top,'vertices_without_deform_weights':sum(w<1e-6 for w in sums),'vertices_with_unnormalized_deform_weights':sum(abs(w-1)>.001 for w in sums),'invalid_driver_count':len(driver_errors),'packed_images':sum(bool(i.packed_file) for i in bpy.data.images if i.source=='FILE'),'missing_images':missing,'packed_sounds':[s.name for s in bpy.data.sounds if s.packed_file],'reference_planes_rendered':False,'default_pose':rig.data.pose_position,'default_camera':sc.camera.name,'collections':{n:sum(o.type=='MESH' for o in bpy.data.collections[n].objects) for n in ['01_SKIN_皮肤','02_FACE_五官表情','03_HAIR_头发','04_COSTUME_服装']},'structural_result':'REOPEN_AND_DATA_CHECK_ONLY','art_result':'REWORK_NOT_APPROVED','complete_pose_or_lipsync_review':False,'remaining':['character likeness','hair design and silhouette','side face and ear detail','neck and collar','cloth fit','nonmanifold boundary classification','facial paint under blink and speech deformation','full pose revalidation']}
(P/'07_检查/当前工作稿_原生工程复核.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8');print('RESULT '+json.dumps(report,ensure_ascii=False),flush=True)
