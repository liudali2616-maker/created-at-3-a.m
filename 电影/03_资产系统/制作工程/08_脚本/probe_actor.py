import bpy, json, pathlib
P=pathlib.Path(__file__).resolve().parents[1]
SRC=P.parent/'EP01-电影样片-20261018'/'三维角色验证-v1'/'周砚-三维动作底模-v3.blend'
bpy.ops.wm.open_mainfile(filepath=str(SRC))
sc=bpy.context.scene;sc.frame_set(1)
body=bpy.data.objects['ZhouYan_3D_Body_Baseline'];rig=body.parent
report={'version':bpy.app.version_string,'objects':[],'groups':[],'bones':[]}
for o in bpy.data.objects:
    if o.type!='MESH' or not (o==body or o.parent==rig):continue
    report['objects'].append({'name':o.name,'vertices':len(o.data.vertices),'bounds':[[min(v.co[k] for v in o.data.vertices),max(v.co[k] for v in o.data.vertices)] for k in range(3)],'materials':[{'name':m.name,'nodes':[(n.type,getattr(n,'image',None).filepath if getattr(n,'image',None) else '') for n in m.node_tree.nodes]} for m in o.data.materials if m],'modifiers':[(m.name,m.type) for m in o.modifiers]})
for g in body.vertex_groups:
    if not any(s in g.name.lower() for s in ['head','eye','neck','body','face','lip','jaw','teeth','hair','tongue']):continue
    vs=[v.co for v in body.data.vertices if any(w.group==g.index and w.weight>.25 for w in v.groups)]
    if vs:report['groups'].append({'name':g.name,'count':len(vs),'bounds':[[min(v[k] for v in vs),max(v[k] for v in vs)] for k in range(3)]})
for b in rig.data.bones:
    if b.name in ['DEF-spine.006','DEF-spine.005','DEF-eye.L','DEF-eye.R','head','DEF-jaw','DEF-teeth.T','DEF-teeth.B']:
        report['bones'].append({'name':b.name,'head':list(b.head_local),'tail':list(b.tail_local)})
(P/'07_检查').mkdir(parents=True,exist_ok=True)
(P/'07_检查'/'actor_probe.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print('RESULT '+json.dumps({'report':str(P/'07_检查'/'actor_probe.json')},ensure_ascii=False),flush=True)
