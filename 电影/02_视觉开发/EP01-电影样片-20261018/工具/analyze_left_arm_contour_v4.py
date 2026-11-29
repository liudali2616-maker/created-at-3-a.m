"""Read-only pixel analysis to obtain a native Blender contour; source bitmaps are not edited."""
import hashlib
import json
from pathlib import Path
import cv2
import numpy as np
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
ART=ROOT/"生产素材"/"人体结构重建-v4"
source=ART/"周砚-整体原画-v4.png"
rgba=np.asarray(Image.open(source).convert("RGBA"))
crop=rgba[680:965,805:1208]
hsv=cv2.cvtColor(crop[:,:,:3],cv2.COLOR_RGB2HSV)
mask=((hsv[:,:,0]>=4)&(hsv[:,:,0]<=30)&(hsv[:,:,1]>70)&(hsv[:,:,2]>70)&(crop[:,:,3]>220)).astype(np.uint8)*255
mask=cv2.morphologyEx(mask,cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(3,3)))
mask=cv2.dilate(mask,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(3,3)),iterations=1)
contours,_=cv2.findContours(mask,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
largest=max(contours,key=cv2.contourArea)
points=cv2.approxPolyDP(largest,.8,True).reshape(-1,2)+np.array([805,680])
report={"source_sha256":hashlib.sha256(source.read_bytes()).hexdigest(),"points":points.tolist(),
        "area_pixels":cv2.contourArea(largest),"bbox":[points.min(axis=0).tolist(),points.max(axis=0).tolist()],
        "use":"Native UV-space contour for the hand/forearm region. No source raster modified."}
(ART/"左手前臂轮廓分析.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
print(json.dumps({k:v for k,v in report.items() if k!="points"},ensure_ascii=True),"points",len(points))
