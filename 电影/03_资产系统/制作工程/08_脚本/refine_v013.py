"""Weld the replacement head into the existing anatomical skin surface.
All nine acting shapes and the same skeleton remain editable native data.
"""
import bpy,bmesh,pathlib,sys,math,json,numpy as np
from mathutils import Vector
S=pathlib.Path(__file__).resolve().parent;sys.path.insert(0,str(S));from v011_core import *
P=S.parent;SRC=P/'02_资产/角色/周砚/分件精修_v012/周砚_皮肤头发服装分件_v012.blend'
DST=P/'02_资产/角色/周砚/分件精修_v013';DST.mkdir(exist_ok=True)
OUT=P/'06_渲染/角色造型/分件精修_v013';OUT.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(SRC));sc=bpy.context.scene
old=bpy.data.objects['GEO_ZhouYan_连续人体'];rig=old.parent;rig.data.pose_position='REST';sc.frame_set(1)
oldkeys=old.data.shape_keys;action=oldkeys.animation_data.action;slot=oldkeys.animation_data.action_slot;oldkeys.animation_data.action=None;action.use_fake_user=True
for k in oldkeys.key_blocks:
 if k.name.startswith('ACT_'):k.value=0
face=bpy.data.objects['FACE_动漫拓扑五官'];cap=bpy.data.objects['SKIN_后脑与颈部'];hair=bpy.data.objects['HAIR_分区黑色发束']
facial_keys=face.data.shape_keys
if facial_keys.animation_data:
 for f in list(facial_keys.animation_data.drivers):facial_keys.driver_remove(f.data_path,f.array_index) if f.array_index>=0 else facial_keys.driver_remove(f.data_path)
for k in facial_keys.key_blocks:k.value=0
def reshape_head(co):
 a=np.array(co,copy=True);x=a[:,0].copy();y=a[:,1].copy();z=a[:,2].copy()
 a[:,0]*=1.10;a[:,1]=-.03+(y+.03)*1.03;a[:,2]=1.520+(z-1.520)*1.03
 # Flatten the very pointed original avatar chin into a young adult jaw.
 w=np.exp(-(x/.043)**4-((z-1.430)/.025)**4)*np.clip((-.06-y)/.04,0,1)
 a[:,0]+=x*.12*w;a[:,2]+=.0015*w
 return a
def apply_array(ob,fn):
 co=np.array([list(v.co) for v in ob.data.vertices],np.float32)
 shapes=[np.array([list(v.co) for v in k.data],np.float32) for k in ob.data.shape_keys.key_blocks] if ob.data.shape_keys else []
 ob.data.vertices.foreach_set('co',fn(co).astype(np.float32).ravel())
 for k,a in zip(ob.data.shape_keys.key_blocks if ob.data.shape_keys else [],shapes):k.data.foreach_set('co',fn(a).astype(np.float32).ravel())
 ob.data.update()
for ob in [face,cap]:apply_array(ob,reshape_head)
# Use the same vertical mapping for the hair roots as for the skin. The cap
# may not protrude through the groom after height/proportion customization.
def hairfit(co):
 a=co.copy();a[:,0]*=1.18;a[:,1]=-.03+(a[:,1]+.03)*1.08
 a[:,2]=1.520+(a[:,2]-1.520)*(1.03*.91/.75)
 return a
apply_array(hair,hairfit)
# The original sample's scalp coloring is carried by its body texture.
# Assign an actual dark scalp material to the covered crown instead of skin.
hairmat=hair.data.materials[0]
face.data.materials.append(hairmat);cap.data.materials.append(hairmat)
for ob,skin_index in [(face,5),(cap,0)]:
 for poly in ob.data.polygons:
  c=poly.center
  if poly.material_index!=skin_index:continue
  if c.z>1.628 or (c.z>1.565 and c.y>-.080):poly.material_index=len(ob.data.materials)-1
# Face makeup is removed in favor of a clean warm skin palette. The original
# model's 3D eyes, lids and mouth structures still carry their own textures.
skinmat=toon('SKIN_周砚简练肤色','E4B98F','D5A47F','AE7D61')
face.data.materials[5]=skinmat;cap.data.materials[0]=skinmat;old.data.materials[0]=skinmat
for m in face.data.materials:
 if 'line_' in m.name or 'brow_' in m.name:
  for node in m.node_tree.nodes:
   if node.type=='RGB':node.outputs[0].default_value=(*rgb('38261E'),1)
# Assemble all actual skin faces, retaining per-corner UVs and original weights.
names={g.index:g.name for g in old.vertex_groups};dn={b.name for b in rig.data.bones if b.use_deform}
bodygroup=old.vertex_groups['body'].index
skinfaces=[p for p in old.data.polygons if all(any(g.group==bodygroup and g.weight>.5 for g in old.data.vertices[i].groups) for i in p.vertices) and p.center.z<1.392]
headfaces=[p for p in face.data.polygons if p.material_index in [5,len(face.data.materials)-1]]
capfaces=list(cap.data.polygons)
acts=[k.name for k in oldkeys.key_blocks if k.name.startswith('ACT_')]
vs=[];fs=[];uvs=[];weights=[];matids=[];deltas={a:[] for a in acts};sources=[]
def add_source(ob,polys,kind):
 used=sorted({i for p in polys for i in p.vertices});remap={i:len(vs)+j for j,i in enumerate(used)}
 base=ob.data.shape_keys.key_blocks[0] if ob.data.shape_keys else None
 for i in used:
  co=ob.data.vertices[i].co.copy();vs.append(co)
  if kind=='body':
   ws={names[g.group]:g.weight for g in old.data.vertices[i].groups if names[g.group] in dn};weights.append(ws)
  else:weights.append({'DEF-spine.006':1})
  for a in acts:
   if kind=='body':delta=oldkeys.key_blocks[a].data[i].co-base.data[i].co
   elif kind=='face':
    mapping={'ACT_A':[(28,1)],'ACT_EI':[(29,.7),(31,.3)],'ACT_U':[(30,1)],'ACT_O':[(32,1)],'ACT_blink.L':[(13,1)],'ACT_blink.R':[(12,1)]}
    delta=sum(((facial_keys.key_blocks.get('target_'+str(n),facial_keys.key_blocks.get('ZY_'+a+'_'+str(n))).data[i].co-base.data[i].co)*gain for n,gain in mapping.get(a,[])),Vector())
   else:delta=Vector()
   deltas[a].append(delta)
 uv=ob.data.uv_layers.active
 for p in polys:
  fs.append(tuple(remap[i] for i in p.vertices))
  uvs.append([uv.data[li].uv.copy() if uv else Vector((0,0)) for li in p.loop_indices])
  matids.append(1 if kind!='body' and p.material_index==len(ob.data.materials)-1 else 0)
 sources.append((kind,len(used),len(polys)))
add_source(old,skinfaces,'body');add_source(face,headfaces,'face');add_source(cap,capfaces,'cap')
skincol=bpy.data.collections['01_SKIN_皮肤'];new=mesh('SKIN_周砚_焊接连续人体',vs,fs,skinmat,skincol,rig,weights);new.data.materials.append(hairmat)
uv=new.data.uv_layers.new(name='UVMap')
for poly,coords,mi in zip(new.data.polygons,uvs,matids):
 poly.material_index=mi
 for li,co in zip(poly.loop_indices,coords):uv.data[li].uv=co
new.shape_key_add(name='Basis')
for a in acts:
 k=new.shape_key_add(name=a);k.value=0
 for i,d in enumerate(deltas[a]):k.data[i].co+=d
bm=bmesh.new();bm.from_mesh(new.data);bm.verts.ensure_lookup_table();before=len(bm.verts)
bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.000055)
# Connect the two neck boundaries explicitly; no overlapping head cutout.
edges=[e for e in bm.edges if e.is_boundary];adj={}
for e in edges:
 for v in e.verts:adj.setdefault(v,[]).append(e)
seen=set();loops=[]
for start in adj:
 if start in seen:continue
 todo=[start];seen.add(start);verts=[];componentedges=set()
 while todo:
  v=todo.pop();verts.append(v)
  for e in adj[v]:
   componentedges.add(e);other=e.other_vert(v)
   if other not in seen:seen.add(other);todo.append(other)
 if all(len(adj[v])==2 for v in verts):
  center=sum((v.co for v in verts),Vector())/len(verts)
  loops.append((center,len(verts),verts,list(componentedges)))
neck=[l for l in loops if 1.34<l[0].z<1.45 and max(abs(v.co.x) for v in l[2])<.12]
neck.sort(key=lambda l:len(l[2]),reverse=True)
assert len(neck)>=2,[(list(l[0]),l[1]) for l in loops]
chosen=sorted(neck[:2],key=lambda l:l[0].z)
def order(loop):
 center=loop[0];return sorted(loop[2],key=lambda v:math.atan2(v.co.y-center.y,v.co.x-center.x))
a,b=map(order,chosen);na,nb=len(a),len(b);i=j=0;made=0
while i<na or j<nb:
 ai=i/na;bj=j/nb;an=(i+1)/na;bn=(j+1)/nb
 if abs(an-bn)<1e-7:
  verts=(a[i%na],a[(i+1)%na],b[(j+1)%nb],b[j%nb]);i+=1;j+=1
 elif an<bn and i<na:
  verts=(a[i%na],a[(i+1)%na],b[j%nb]);i+=1
 else:verts=(a[i%na],b[(j+1)%nb],b[j%nb]);j+=1
 try:f=bm.faces.new(verts);f.material_index=0;made+=1
 except ValueError:pass
bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(new.data);bm.free();new.data.update();rest_attribute(new)
# Remove the source skin polygon set from the retained eye/mouth parts, while
# preserving their shape layers and UVs. The new body's keys own expression.
bm=bmesh.new();bm.from_mesh(face.data);bmesh.ops.delete(bm,geom=[f for f in bm.faces if f.material_index in [5,len(face.data.materials)-1]],context='FACES')
loose=[v for v in bm.verts if not v.link_faces]
if loose:bmesh.ops.delete(bm,geom=loose,context='VERTS')
bm.to_mesh(face.data);bm.free();face.data.update()
# Match the face part drivers to the newly welded shape-key data.
mapping={28:('ACT_A',1),29:('ACT_EI',.7),30:('ACT_U',1),31:('ACT_EI',.3),32:('ACT_O',1),13:('ACT_blink.L',1),12:('ACT_blink.R',1)}
for index,(source,gain) in mapping.items():
 k=face.data.shape_keys.key_blocks.get('target_'+str(index)) or face.data.shape_keys.key_blocks['ZY_'+source+'_'+str(index)]
 d=k.driver_add('value').driver;d.expression='min(1,max(0,face*'+str(gain)+'))';var=d.variables.new();var.name='face';var.type='SINGLE_PROP';var.targets[0].id_type='KEY';var.targets[0].id=new.data.shape_keys;var.targets[0].data_path='key_blocks["'+source+'"].value'
new.data.shape_keys.animation_data_create();new.data.shape_keys.animation_data.action=action;new.data.shape_keys.animation_data.action_slot=slot
# Keep the supplied preserve-volume mask architecture for the torso/arms.
for mod in list(new.modifiers):new.modifiers.remove(mod)
for srcmod in old.modifiers:
 if srcmod.type=='ARMATURE':
  mod=new.modifiers.new(srcmod.name,'ARMATURE');mod.object=rig;mod.use_deform_preserve_volume=srcmod.use_deform_preserve_volume;mod.use_multi_modifier=srcmod.use_multi_modifier
  if srcmod.vertex_group:
   g=new.vertex_groups.new(name=srcmod.vertex_group)
   # Smooth weighting in arm and torso joints is retained where skin is visible.
   srcg=old.vertex_groups[srcmod.vertex_group].index
   original_used=sorted({i for p in skinfaces for i in p.vertices})
   for j,vi in enumerate(original_used):
    w=next((g.weight for g in old.data.vertices[vi].groups if g.group==srcg),0)
    if w:g.add([j],w,'REPLACE')
   mod.vertex_group=g.name
sub=new.modifiers.new('SKIN_连续皮肤细分','SUBSURF');sub.levels=sub.render_levels=1
sys.path.append(r'C:\Users\29207\.codex\skills\blender-lighting-rendering\scripts');import bx_light as BL
BL.outline_hull(new,thickness=.0005,color=rgb('3C3029'),name='ZY_皮肤轮廓')
for ob in [cap,old]:bpy.data.objects.remove(ob,do_unlink=True)
# Cuffs built from the sleeve's exact boundary and its own inherited weights.
col=bpy.data.collections['04_COSTUME_服装'];outer=bpy.data.objects['SHIRT_主体裁片']
for ob in list(col.objects):
 if ob.name.startswith('SHIRT_双折卷袖_') or ob.name.startswith('SHIRT_卷袖缝线_'):bpy.data.objects.remove(ob,do_unlink=True)
bm=bmesh.new();bm.from_mesh(outer.data);bm.verts.ensure_lookup_table();gn={g.index:g.name for g in outer.vertex_groups};d=bm.verts.layers.deform.active
edge_mat=outer.data.materials[0]
for side,suffix in [(1,'L'),(-1,'R')]:
 bone=rig.data.bones['DEF-forearm.'+suffix];axis=(bone.tail_local-bone.head_local).normalized();center=bone.head_local.lerp(bone.tail_local,.25)
 ev=[v for v in bm.verts if v.is_boundary and side*v.co.x>.26 and abs((v.co-center).dot(axis))<.015]
 assert len(ev)>=5,(suffix,len(ev))
 av=axis.cross(Vector((0,0,1))).normalized();bv=axis.cross(av).normalized()
 ev.sort(key=lambda v:math.atan2((v.co-center).dot(bv),(v.co-center).dot(av)))
 cvs=[];cfs=[];cws=[]
 for row in range(4):
  t=row/3
  for v in ev:
   radial=(v.co-center)-axis*(v.co-center).dot(axis)
   cvs.append(v.co-axis*(.029*t)+radial.normalized()*(.0015+.0015*math.sin(math.pi*t)))
   cws.append({gn[i]:w for i,w in v[d].items() if gn[i] in dn})
 n=len(ev)
 for row in range(3):
  for j in range(n):k=row*n+j;q=row*n+(j+1)%n;cfs.append((k,q,q+n,k+n))
 cuff=mesh('SHIRT_贴合卷袖_'+suffix,cvs,cfs,edge_mat,col,rig,cws);sol=cuff.modifiers.new('卷袖厚度','SOLIDIFY');sol.thickness=.0013
bm.free()
# Pose-dependent vertex masks are rebuilt from the final mesh only.
grp=new.vertex_groups.new(name='ZY_裤内隐藏')
grp.add([v.index for v in new.data.vertices if not(v.co.z<.925 and abs(v.co.x)<.25)],1,'REPLACE')
mask=new.modifiers.new('ZY_裤内皮肤隐藏','MASK');mask.vertex_group=grp.name;new.modifiers.move(len(new.modifiers)-1,2)
rig.data.pose_position='POSE';sc.frame_set(1);sc.render.resolution_x=sc.render.resolution_y=1080
new['neck_connection']='Explicit skin bridge; source head and source body removed after assembly.'
bpy.ops.file.pack_all();file=DST/'周砚_分件精修与连续皮肤_v013.blend';bpy.ops.wm.save_as_mainfile(filepath=str(file),relative_remap=False)
for label,cam in [('头肩三分之四','V012_CAM_头肩三分之四'),('头部正面','V012_CAM_头部正面'),('头部侧面','V012_CAM_头部侧面'),('半身','CAM_04_半身')]:
 sc.camera=bpy.data.objects[cam];sc.render.filepath=str(OUT/(label+'.png'));bpy.ops.render.render(write_still=True)
sc.camera=bpy.data.objects['V012_CAM_头肩三分之四'];bpy.ops.wm.save_as_mainfile(filepath=str(file),relative_remap=False)
report={'file':str(file),'sources':sources,'verts_before_weld':before,'verts_after_weld':len(new.data.vertices),'neck_bridge_faces':made,'neck_loops':[(list(x[0]),x[1]) for x in chosen],'stage':'LOOKDEV_REVIEW_REQUIRED'}
(P/'07_检查'/'v013_连接与修正.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8');print('RESULT '+json.dumps(report,ensure_ascii=False),flush=True)
