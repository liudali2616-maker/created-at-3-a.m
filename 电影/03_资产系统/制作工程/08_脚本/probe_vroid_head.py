import bpy,pathlib,json,bmesh
P=pathlib.Path(__file__).resolve().parents[1];bpy.ops.wm.open_mainfile(filepath=str(P/'02_资产/角色/周砚/分件精修_v011/动漫基础拓扑参考.blend'))
out={}
for name in ['Face','Body','Hair001']:
 ob=bpy.data.objects[name];d=[]
 for i,mat in enumerate(ob.data.materials):
  inds={v for f in ob.data.polygons if f.material_index==i for v in f.vertices};vs=[ob.matrix_world@ob.data.vertices[v].co for v in inds]
  images=[n.image.name for n in mat.node_tree.nodes if n.type=='TEX_IMAGE' and n.image]
  if vs:d.append({'material':mat.name,'i':i,'verts':len(vs),'bounds':[[min(v[k] for v in vs),max(v[k] for v in vs)] for k in range(3)],'images':images})
 out[name]=d
print('RESULT '+json.dumps(out,ensure_ascii=False),flush=True)
