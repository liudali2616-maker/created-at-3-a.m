"""Use real 3D surface correspondence to prepare an SD input, not a final frame."""
import json
from pathlib import Path
import cv2
import numpy as np
from scipy.ndimage import distance_transform_edt

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'验证输出/静帧03_对应关系'
cv2.setNumThreads(2)
def read_map(name):
    raw=cv2.imdecode(np.fromfile(OUT/name,dtype=np.uint8),cv2.IMREAD_UNCHANGED)
    assert raw is not None and raw.dtype==np.uint16 and raw.shape==(768,640,4)
    rgba=raw[:,:,[2,1,0,3]].astype(np.float32)/65535
    rgb=rgba[:,:,:3]
    linear=np.where(rgb<=.04045,rgb/12.92,((rgb+.055)/1.055)**2.4)
    return linear,rgba[:,:,3]
canonical,alpha0=read_map('PILOT02_CAM_30deg_原画对应坐标.png')
target,alpha1=read_map('PILOT02_CAM_42deg_原画对应坐标.png')
h,w=alpha0.shape
yy,xx=np.mgrid[:h,:w].astype(np.float32)
canonical_x=canonical[:,:,0]*w-.5
canonical_y=(1-canonical[:,:,1])*h-.5
interior=cv2.erode((alpha0>.999).astype(np.uint8),np.ones((3,3),np.uint8))>0
roundtrip=np.sqrt((canonical_x-xx)**2+(canonical_y-yy)**2)[interior]
assert float(np.quantile(roundtrip,.95))<.25, f'3D coordinate decode calibration failed: {np.quantile(roundtrip,.95)}'
mapx=target[:,:,0]*w-.5
mapy=(1-target[:,:,1])*h-.5
source_z=cv2.remap(canonical[:,:,2],mapx,mapy,cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT)
source_alpha=cv2.remap(alpha0,mapx,mapy,cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT)
coverage=alpha1>.999
visible=coverage & (source_alpha>.98) & (np.abs(source_z-target[:,:,2])<.025)
assert visible.mean()>.15
nearest=distance_transform_edt(~visible,return_distances=False,return_indices=True)
dx=mapx-xx
dy=mapy-yy
# Extend the deformation into the neutral image margins; do not clip the
# illustrated silhouette to the imperfect 3D hair/shoulder silhouette.
dx=dx[nearest[0],nearest[1]]
dy=dy[nearest[0],nearest[1]]
reference=ROOT/'验证输出/静帧02_保真与姿态/输入_原画保真底图.png'
art=cv2.imdecode(np.fromfile(reference,dtype=np.uint8),cv2.IMREAD_COLOR)
assert art is not None and art.shape==(768,640,3)
result=cv2.remap(art,xx+dx,yy+dy,cv2.INTER_CUBIC,borderMode=cv2.BORDER_CONSTANT,borderValue=tuple(int(v) for v in art[0,0]))
target_path=OUT/'输入_三维预变形原画.png'
target_path.write_bytes(cv2.imencode('.png',result)[1].tobytes())
(OUT/'诊断_新显露区域.png').write_bytes(cv2.imencode('.png',((coverage & ~visible)*255).astype(np.uint8))[1].tobytes())
gradient=np.maximum.reduce([np.abs(np.diff(dx,axis=0,prepend=dx[:1])),np.abs(np.diff(dx,axis=1,prepend=dx[:,:1])),np.abs(np.diff(dy,axis=0,prepend=dy[:1])),np.abs(np.diff(dy,axis=1,prepend=dy[:,:1]))])
repair=((gradient>3) | (coverage & ~visible)).astype(np.uint8)*255
repair=cv2.dilate(repair,np.ones((11,11),np.uint8))
# Rebuild the collar/shoulder area, where the old garment geometry and drawing
# are not registered; protect the established facial features from resampling.
repair[520:727,:]=255
guard=np.zeros_like(repair)
cv2.ellipse(guard,(231,400),(145,116),-8,0,360,255,-1)
repair[guard>0]=0
repair[727:,:]=0
(OUT/'输入_局部修复遮罩.png').write_bytes(cv2.imencode('.png',repair)[1].tobytes())
report={'status':'REPROJECTED_SD_INPUT_READY','source_art':str(reference),'source_camera_deg':30,'target_camera_deg':42,'coordinate_roundtrip_p95_px':float(np.quantile(roundtrip,.95)),'valid_geometry_fraction':float(visible.mean()),'newly_exposed_geometry_fraction':float((coverage & ~visible).mean()),'init_image':str(target_path),'repair_mask':str(OUT/'输入_局部修复遮罩.png'),'repair_mask_fraction':float((repair>0).mean()),'method':'Actual Blender surface-to-canonical-camera UV, visibility check, nearest-field extension, cv2.remap. No new image model.','limitations':['Canonical illustration is only approximately registered to the imperfect geometry.','Newly exposed areas and perspective-dependent drawing still require review and SD/art correction.','This is an input preprocessing test, not an accepted animation frame.']}
(OUT/'三维预变形_诊断.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(report,ensure_ascii=False))
