import bpy,pathlib,json,numpy as np
P=pathlib.Path(__file__).resolve().parent.parent
f=P/'02_资产/角色/周砚/造型重建_v015/周砚_按参考重建工作台_v015.blend'
bpy.ops.wm.open_mainfile(filepath=str(f))
report={}
for name in ['SKIN_周砚_焊接连续人体','FACE_动漫拓扑五官','SHIRT_主体裁片']:
 o=bpy.data.objects[name];co=np.array([v.co[:] for v in o.data.vertices]);mats=[]
 for i,m in enumerate(o.data.materials):
  inds=sorted({vi for f in o.data.polygons if f.material_index==i for vi in f.vertices});a=co[inds] if inds else np.zeros((1,3))
  mats.append({'i':i,'name':m.name,'count':len(inds),'min':a.min(0).tolist(),'max':a.max(0).tolist()})
 info={'materials':mats,'modifiers':[(m.name,m.type) for m in o.modifiers]}
 if 'SKIN_' in name:
  info['slices']=[]
  for z in np.arange(1.41,1.661,.01):
   a=co[(abs(co[:,2]-z)<.005)&(co[:,1]<-.035)]
   if len(a):info['slices'].append({'z':round(z,3),'min':a.min(0).tolist(),'max':a.max(0).tolist()})
 report[name]=info
(P/'07_检查/v015_头部测量.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print('RESULT '+json.dumps(report,ensure_ascii=False),flush=True)
