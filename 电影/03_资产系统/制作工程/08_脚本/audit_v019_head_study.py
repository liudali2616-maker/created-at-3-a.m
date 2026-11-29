import bpy,bmesh,pathlib,json,math,hashlib,numpy as np
P=pathlib.Path(__file__).resolve().parent.parent
file=P/'02_资产/角色/周砚/头部定型研究_v019/周砚_按确认三视图校形_v019.blend'
bpy.ops.wm.open_mainfile(filepath=str(file));sc=bpy.context.scene
body=bpy.data.objects['SKIN_周砚_焊接连续人体'];face=bpy.data.objects['FACE_动漫拓扑五官'];rig=body.parent
# Keep the guide planes at the same working scale as the head-study cameras.
front=bpy.data.objects['REF_正面_眼线315px'];side=bpy.data.objects['REF_侧面_眼线310px']
for v,(px,py) in zip(front.data.vertices,[(0,809),(660,809),(660,0),(0,0)]):v.co=((px-341)*.0005,.15,1.520+(315-py)*.0005)
for v,(px,py) in zip(side.data.vertices,[(1370,809),(1942,809),(1942,0),(1370,0)]):v.co=(.22,(px-1655)*.0005,1.520+(310-py)*.0005)
for ob in [front,side]:ob.hide_render=True;ob['user_feedback']='三视图接近，三维模型还差很多';ob['working_pixel_scale']=.0005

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
topology={'vertices':len(bm.verts),'faces':len(bm.faces),'connected_components':sorted(components,reverse=True),'nonmanifold_edges':sum(not e.is_manifold for e in bm.edges),'zero_area_faces':sum(f.calc_area()<1e-12 for f in bm.faces)};bm.free()
deform={g.index:g.name for g in body.vertex_groups if g.name in rig.data.bones and rig.data.bones[g.name].use_deform}
sums=[sum(g.weight for g in v.groups if g.group in deform) for v in body.data.vertices]
weights={'vertices_without_deform_weight':sum(w<1e-6 for w in sums),'vertices_not_normalized':sum(abs(w-1)>.001 for w in sums),'min_sum':min(sums),'max_sum':max(sums),'pose_deformation_approved':False}
drivers=[]
for owner in [body.data.shape_keys,face.data.shape_keys]:
 if owner.animation_data:
  for f in owner.animation_data.drivers:
   missing=[v.name for v in f.driver.variables if v.type=='SINGLE_PROP' and not v.targets[0].id]
   if missing or not f.is_valid:drivers.append({'owner':owner.name,'path':f.data_path,'is_valid':f.is_valid,'missing_targets':missing})
hc=bpy.data.collections['03_HAIR_头发'];costume=bpy.data.collections['04_COSTUME_服装']
bpy.ops.file.pack_all();sc.camera=bpy.data.objects['V019_CAM_四分之三']
for screen in bpy.data.screens:
 for area in screen.areas:
  if area.type=='VIEW_3D':
   sp=area.spaces.active;sp.region_3d.view_perspective='CAMERA';sp.shading.type='MATERIAL';sp.overlay.show_overlays=False
bpy.ops.wm.save_as_mainfile(filepath=str(file),relative_remap=False)
report={'file':str(file),'blender_version':bpy.app.version_string,'reopened':True,'default_pose':rig.data.pose_position,'skin_topology':topology,'weights':weights,'invalid_or_missing_expression_drivers':drivers,'hair_mesh_objects':sum(o.type=='MESH' for o in hc.objects),'costume_mesh_objects':sum(o.type=='MESH' for o in costume.objects),'body_shape_keys':[k.name for k in body.data.shape_keys.key_blocks],'reference_planes_hidden_from_render':all(o.hide_render for o in [front,side]),'packed_images':sum(bool(i.packed_file) for i in bpy.data.images if i.source=='FILE'),'missing_unpacked_images':[i.filepath for i in bpy.data.images if i.source=='FILE' and not i.packed_file and not pathlib.Path(bpy.path.abspath(i.filepath)).exists()],'packed_sounds':[s.name for s in bpy.data.sounds if s.packed_file],'user_reference_status':'ACCEPTED_AS_MODELING_BASIS','art_status':'REWORK_NOT_APPROVED','full_animation_checked':False,'remaining':['hair silhouette and finer strand direction','side face and ear modeling','neck and collar geometry','costume silhouette and cloth folds','closed lids and lip-sync paint under deformation','full rig deformation and weight recheck']}
report['sha256']=hashlib.sha256(file.read_bytes()).hexdigest()
(P/'07_检查/v019_原生工程复核.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8');print('RESULT '+json.dumps(report,ensure_ascii=False),flush=True)
