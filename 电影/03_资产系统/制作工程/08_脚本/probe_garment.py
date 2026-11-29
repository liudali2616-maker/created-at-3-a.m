import bpy,json,pathlib
P=pathlib.Path(__file__).resolve().parents[1]
bpy.ops.wm.open_mainfile(filepath=str(P.parent/'EP01-电影样片-20261018'/'三维角色验证-v1'/'周砚-三维动作底模-v3.blend'))
o=bpy.data.objects['ZhouYan_3D_Body_Baseline.male_casualsuit04'];adj={v.index:[] for v in o.data.vertices}
for e in o.data.edges:
 a,b=e.vertices;adj[a].append(b);adj[b].append(a)
seen=set();out=[]
for i in adj:
 if i in seen:continue
 todo=[i];seen.add(i);inds=[]
 while todo:
  j=todo.pop();inds.append(j)
  for k in adj[j]:
   if k not in seen:seen.add(k);todo.append(k)
 out.append({'vertices':len(inds),'z':[min(o.data.vertices[k].co.z for k in inds),max(o.data.vertices[k].co.z for k in inds)],'example':inds[0]})
print('GARMENT_COMPONENTS '+json.dumps(out),flush=True)
