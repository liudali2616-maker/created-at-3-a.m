import bpy,pathlib,json,numpy as np
P=pathlib.Path(__file__).resolve().parents[1]
bpy.ops.wm.open_mainfile(filepath=str(P/'02_资产/角色/周砚/周砚_角色主资产_v010.blend'))
b=bpy.data.objects['GEO_ZhouYan_连续人体'];r=b.parent;r.data.pose_position='REST'
key=b.data.shape_keys
key.animation_data.action=None
for k in key.key_blocks:
 if k.name.startswith('ACT_'):k.value=0
out={'groups':[],'front_profile':[]}
for g in b.vertex_groups:
 if not any(s in g.name.lower() for s in ['nose','lid.','lips','ear','chin','eye','jaw']):continue
 vs=np.array([list(v.co) for v in b.data.vertices if any(w.group==g.index and w.weight>.45 for w in v.groups)])
 if len(vs):out['groups'].append({'name':g.name,'n':len(vs),'mean':vs.mean(0).tolist(),'min':vs.min(0).tolist(),'max':vs.max(0).tolist()})
for z in np.arange(1.40,1.621,.005):
 vs=[v.co for v in b.data.vertices if abs(v.co.x)<.006 and abs(v.co.z-z)<.003 and v.co.y<-.06]
 if vs:out['front_profile'].append([round(float(z),4),min(v.y for v in vs)])
out['armbones']=[{'name':bone.name,'head':list(bone.head_local),'tail':list(bone.tail_local)} for bone in r.data.bones if bone.name in ['DEF-forearm.L','DEF-upper_arm.L','DEF-spine.004','DEF-spine.005','DEF-spine.006']]
(P/'07_检查'/'v011_造型测量.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(out,ensure_ascii=False),flush=True)
