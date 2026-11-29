"""Check visible planar joint deformation before rendering the fixed-camera repair review."""
import json
import sys
from pathlib import Path

import bpy
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"工具"))
import rebuild_anatomy_v4 as V

scene=bpy.context.scene
parts=[("neck","ART_V4_head_neck_torso",(750,415,935,542)),
       ("elbow_R","ART_V4_continuous_arm.R",(355,695,535,844)),
       ("elbow_L","ART_V4_continuous_arm.L",(1130,810,1320,998))]
cache={}
master=next(i for i in bpy.data.images if i.name.startswith("周砚-整体原画-v4"))
rgba=np.empty(master.size[0]*master.size[1]*4,dtype=np.float32)
master.pixels.foreach_get(rgba); rgba=rgba.reshape(master.size[1],master.size[0],4)
for label,name,box in parts:
    ob=bpy.data.objects[name]
    tri=np.array([tuple(p.vertices) for p in ob.data.polygons],dtype=np.int32)
    vertices=np.array([tuple(v.co) for v in ob.data.vertices])
    center=vertices[tri].mean(axis=1)
    px=800+(center[:,0]-1.05)/V.SCALE; py=950-(center[:,2]+1.55)/V.SCALE
    mask=np.array([v.value for v in ob.data.attributes["PartMask"].data])
    alpha=rgba[np.clip((1023-py).astype(int),0,1023),np.clip(px.astype(int),0,1535),3]
    selected=(px>box[0])&(px<box[2])&(py>box[1])&(py<box[3])&(mask[tri].min(axis=1)>.8)&(alpha>.9)
    tri=tri[selected]
    assert len(tri)
    cache[label]={"name":name,"tri":tri,"minimum":1.,"maximum":1.,"flips":[],"samples":len(tri)}

def areas(v,tri):
    a,b,c=(v[tri[:,i]] for i in range(3))
    return (b[:,0]-a[:,0])*(c[:,2]-a[:,2])-(b[:,2]-a[:,2])*(c[:,0]-a[:,0])

for frame in range(1,145):
    scene.frame_set(frame); deps=bpy.context.evaluated_depsgraph_get()
    for entry in cache.values():
        ob=bpy.data.objects[entry["name"]].evaluated_get(deps)
        v=np.empty(len(ob.data.vertices)*3,dtype=np.float32); ob.data.vertices.foreach_get("co",v); v=v.reshape(-1,3)
        now=areas(v,entry["tri"])
        if frame==1: entry["baseline"]=now.copy()
        ratios=now/entry["baseline"]
        entry["minimum"]=min(entry["minimum"],float(ratios.min()))
        entry["maximum"]=max(entry["maximum"],float(ratios.max()))
        if (ratios<=0).any(): entry["flips"].append(frame)
report={k:{p:v for p,v in e.items() if p not in ("baseline","tri")} for k,e in cache.items()}
report["meaning"]="Opaque source pixels plus part mask; planar triangle area ratios relative to first frame, not anatomical muscle volume."
assert all(not e["flips"] for e in cache.values())
(V.CHECK/"运动几何校验.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
print("GEOMETRY "+json.dumps(report,ensure_ascii=True),flush=True)
if "--audit-only" not in sys.argv: V.sequence()
