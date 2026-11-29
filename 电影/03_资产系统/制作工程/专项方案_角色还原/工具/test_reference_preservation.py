"""Reference-initialized keyframes with actual 3D depth; monitor real GPU usage."""
import base64
import ctypes
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import threading
import time
import numpy as np
import requests
from PIL import Image, ImageOps, PngImagePlugin

ROOT = Path(__file__).resolve().parents[1]
P = ROOT.parent
REPROJECTED = '--reprojected' in sys.argv
OUT = ROOT / ('验证输出/静帧03_对应关系' if REPROJECTED else '验证输出/静帧02_保真与姿态')
OUT.mkdir(parents=True, exist_ok=True)
API = 'http://127.0.0.1:7860'
ANGLE_TEST = '--angle-test' in sys.argv or REPROJECTED
USE_IP = '--ip' in sys.argv
NAME = 'D_三维新机位关键帧' if ANGLE_TEST else 'C_原画保真基线'
if REPROJECTED:
    NAME = 'E_三维对应关系_局部修复'
if USE_IP:
    NAME += '_IPAdapter'
angle = 42 if ANGLE_TEST else 30

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def encode(im):
    buf = io.BytesIO()
    im.save(buf, format='PNG')
    return base64.b64encode(buf.getvalue()).decode('ascii')

reference = P / '01_参考/周砚_建模三视图_v015.png'
assert sha(reference) == 'deac303610aace8cb02cd6a6fcb5a573bf43cd872f082bd5740767fb3a11ca5a'
crop = Image.open(reference).convert('RGB').crop((679, 0, 1358, 726))
image = ImageOps.pad(crop, (640,768), Image.Resampling.LANCZOS, color=tuple(crop.getpixel((0,0))))
if REPROJECTED:
    image = Image.open(OUT / '输入_三维预变形原画.png').convert('RGB')
image.save(OUT / '输入_原画保真底图.png')
depth = np.asarray(Image.open(OUT / f'PILOT02_CAM_{angle}deg_真实深度.png'))
if depth.max() > 255:
    depth = np.rint(depth.astype(np.float32) / 257).astype(np.uint8)
depth_im = Image.fromarray(depth).convert('RGB')
depth_im.save(OUT / f'输入_深度_{angle}deg.png')
depth_unit = {'enabled': True, 'module': 'none', 'model': 'control_depth-fp16 [400750f6]', 'image': encode(depth_im), 'weight': 0.65 if ANGLE_TEST else 0.25, 'resize_mode': 'Just Resize', 'low_vram': True, 'guidance_start': 0, 'guidance_end': 0.75 if ANGLE_TEST else 0.4, 'control_mode': 'Balanced', 'save_detected_map': False}
payload = {
    'init_images': [encode(image)],
    'prompt': 'one adult man, three-quarter portrait facing left, alert narrow brown eyes, straight dark eyebrows, lean angular jaw, short messy layered black hair, fitted open navy collared shirt over an ivory crew-neck t-shirt, hand drawn illustration, fine restrained ink lines, simple warm cel shading, plain empty cream background, closed mouth',
    'negative_prompt': 'child, round face, sleepy eyes, female, extra eyes, distorted face, long hair, plastic, 3d render, glossy skin, thick contour, blue, cyan, flames, water, swirls, ornate background, pattern, glowing, stand collar, mandarin collar, text, watermark, signature',
    'seed': 213003, 'sampler_name': 'DPM++ 2M', 'scheduler': 'Karras',
    'steps': 30, 'cfg_scale': 4.5, 'width': 640, 'height': 768,
    'denoising_strength': 0.48 if ANGLE_TEST else 0.30,
    'batch_size': 1, 'n_iter': 1, 'resize_mode': 0, 'restore_faces': False,
    'include_init_images': False, 'save_images': False,
    'alwayson_scripts': {'ControlNet': {'args': [depth_unit]}}
}
if REPROJECTED:
    payload['denoising_strength'] = 0.50
    payload['cfg_scale'] = 4.0
    payload['negative_prompt'] += ', beard, stubble, mustache, smile, grin'
    payload['mask'] = encode(Image.open(OUT/'输入_局部修复遮罩.png').convert('L'))
    payload['mask_blur'] = 6
    payload['inpainting_fill'] = 1
    payload['inpaint_full_res'] = False
    depth_unit['weight'] = 0.3
    depth_unit['guidance_end'] = 0.6
if USE_IP:
    embedding = OUT / '原画_CLIP特征.pt'
    assert embedding.exists()
    models = requests.get(API + '/controlnet/model_list?update=true', timeout=20).json()['model_list']
    adapter = next(name for name in models if name.startswith('ip-adapter-plus_sd15 '))
    payload['alwayson_scripts']['ControlNet']['args'].append({'enabled': True, 'module': 'ip-adapter_clip_h', 'model': adapter, 'image': encode(image), 'ipadapter_input': [base64.b64encode(embedding.read_bytes()).decode('ascii')], 'weight': 0.85, 'low_vram': True, 'resize_mode': 'Just Resize', 'guidance_start': 0, 'guidance_end': 1, 'control_mode': 'Balanced', 'save_detected_map': False})

metadata = {k:v for k,v in payload.items() if k not in ['init_images','alwayson_scripts','mask']}
metadata.update({'init_image': '输入_原画保真底图.png', 'source_reference': str(reference), 'source_reference_sha256': sha(reference), 'scope': 'reference-preservation baseline, not pose transfer' if not ANGLE_TEST else '3D camera-angle-conditioned keyframe, not skeletal animation', 'camera_angle': angle, 'art_status': 'PENDING_REVIEW'})
if REPROJECTED:
    metadata.update({'init_image':'输入_三维预变形原画.png','mask':'输入_局部修复遮罩.png','scope':'Actual 3D-coordinate reprojection of selected art followed by masked SD repair of seams, hair edges, collar and shoulders; core facial features protected. Camera change only, no skeletal animation.'})
metadata['controlnet'] = [{k: (f'输入_深度_{angle}deg.png' if unit['module']=='none' else '输入_原画保真底图.png') if k=='image' else ('原画_CLIP特征.pt' if k=='ipadapter_input' else v) for k,v in unit.items()} for unit in payload['alwayson_scripts']['ControlNet']['args']]
meta_path = OUT / (NAME + '_参数.json')
meta_path.write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding='utf-8')
stop = threading.Event()
samples = []
def monitor():
    while not stop.is_set():
        try:
            result = subprocess.run(['nvidia-smi','--query-gpu=memory.used,memory.total,utilization.gpu','--format=csv,noheader,nounits'], capture_output=True, text=True, timeout=5, creationflags=0x08000000 if os.name=='nt' else 0)
            used,total,util = [int(v.strip()) for v in result.stdout.strip().split(',')]
            samples.append({'t':round(time.perf_counter()-start,2),'gpu_used_MiB':used,'gpu_total_MiB':total,'gpu_util_percent':util})
        except Exception:
            pass
        stop.wait(2)
start = time.perf_counter()
thread = threading.Thread(target=monitor, daemon=True)
thread.start()
print(json.dumps({'status':'SUBMITTED','candidate':NAME,'size':[640,768]}, ensure_ascii=False), flush=True)
try:
    response = requests.post(API + '/sdapi/v1/img2img', json=payload, timeout=1200)
    response.raise_for_status()
    result = response.json()
    assert result.get('images')
    target = OUT / (NAME + '.png')
    info = result.get('info','')
    png = PngImagePlugin.PngInfo()
    png.add_text('sd_api_info',info)
    Image.open(io.BytesIO(base64.b64decode(result['images'][0].split(',')[-1]))).save(target,pnginfo=png)
    (OUT / (NAME + '_SD信息.json')).write_text(info,encoding='utf-8')
    metadata.update({'status':'GENERATED_NOT_APPROVED','output':str(target),'output_sha256':sha(target)})
except Exception as exc:
    metadata.update({'status':'FAILED','error':str(exc)})
    raise
finally:
    stop.set()
    thread.join(timeout=7)
    metadata.update({'elapsed_seconds':round(time.perf_counter()-start,2),'gpu_monitor_scope':'whole GPU usage including other applications; sampled every 2 seconds','gpu_peak_MiB':max((s['gpu_used_MiB'] for s in samples),default=None),'gpu_samples':samples})
    meta_path.write_text(json.dumps(metadata,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({k:metadata.get(k) for k in ['status','output','elapsed_seconds','gpu_peak_MiB']},ensure_ascii=False),flush=True)
