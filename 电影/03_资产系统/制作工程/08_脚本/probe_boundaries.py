import bpy,pathlib,json,collections
P=pathlib.Path(__file__).resolve().parents[1]
bpy.ops.wm.open_mainfile(filepath=str(P/'02_资产/角色/周砚/周砚_角色主资产_v002.blend'))
ob=bpy.data.objects['GEO_ZhouYan_连续人体'];idx=ob.vertex_groups['body'].index
keep={v.index for v in ob.data.vertices if any(w.group==idx and w.weight>.5 for w in v.groups)}
edges=collections.Counter()
for f in ob.data.polygons:
    if all(i in keep for i in f.vertices):
        for e in f.edge_keys:edges[tuple(sorted(e))]+=1
eye=[];mouth=[]
for (a,b),n in edges.items():
    if n!=1:continue
    c=(ob.data.vertices[a].co+ob.data.vertices[b].co)*.5
    if .006<abs(c.x)<.065 and 1.49<c.z<1.56 and c.y<-.07:eye.append((a,b,list(c)))
    if abs(c.x)<.04 and 1.425<c.z<1.47 and c.y<-.105:mouth.append((a,b,list(c)))
groups=[]
for g in ob.vertex_groups:
    if 'lid' not in g.name.lower() or not g.name.startswith('DEF-'):continue
    vs=[v.co for v in ob.data.vertices if any(w.group==g.index and w.weight>.6 for w in v.groups)]
    groups.append({'name':g.name,'count':len(vs),'mean':[sum(p[k] for p in vs)/len(vs) for k in range(3)] if vs else None})
report={'eye_edges':eye,'mouth_edges':mouth,'groups':groups}
(P/'07_检查'/'boundary_probe.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print('RESULT '+json.dumps({'eye_edges':len(eye),'mouth_edges':len(mouth),'groups':groups}),flush=True)
