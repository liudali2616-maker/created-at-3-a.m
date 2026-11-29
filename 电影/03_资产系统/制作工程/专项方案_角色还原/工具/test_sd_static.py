"""Bounded SD keyframe pilot. Source references and the blend stay read-only."""
import base64
import hashlib
import io
import json
import sys
import time
from datetime import datetime
from pathlib import Path

import requests
import numpy as np
from PIL import Image, ImageOps, PngImagePlugin

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT.parent
OUT = ROOT / '验证输出' / '静帧01_三维改绘'
OUT.mkdir(parents=True, exist_ok=True)
LOG = ROOT / '日志'
LOG.mkdir(exist_ok=True)
API = 'http://127.0.0.1:7860'
USE_DEPTH = '--depth' in sys.argv
SUFFIX = '_候选B' if USE_DEPTH else ''

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def encode(im):
    buf = io.BytesIO()
    im.save(buf, format='PNG')
    return base64.b64encode(buf.getvalue()).decode('ascii')

reference = PROJECT / '01_参考' / '周砚_建模三视图_v015.png'
guide = PROJECT / '06_渲染' / '角色造型' / '当前头部工作稿' / '四分之三.png'
assert sha(reference) == 'deac303610aace8cb02cd6a6fcb5a573bf43cd872f082bd5740767fb3a11ca5a'
ref_crop = Image.open(reference).convert('RGB').crop((679, 0, 1358, 726))
ref_input = ImageOps.fit(ref_crop, (512, 640), Image.Resampling.LANCZOS)
guide_input = ImageOps.fit(Image.open(guide).convert('RGB'), (512, 640), Image.Resampling.LANCZOS)
ref_input.save(OUT / '输入_原画四分之三裁切.png')
guide_input.save(OUT / '输入_实际三维渲染.png')

samplers = requests.get(API + '/sdapi/v1/samplers', timeout=15).json()
names = [v['name'] for v in samplers]
sampler = next((v for v in ['DPM++ 2M Karras', 'DPM++ 2M', 'Euler a'] if v in names), names[0])
payload = {
    'init_images': [encode(guide_input)],
    'prompt': '(best quality:1.1), one adult Chinese man, solo, head and shoulders portrait, three quarter view looking slightly to the left, (mature angular lean face:1.15), defined straight eyebrows, alert narrow brown eyes, small natural irises, slim jaw, (short tousled layered black hair:1.2), irregular wispy hair tufts, fitted open dark navy shirt, ivory crew neck t-shirt, clean expressive thin ink contours, hand drawn anime film keyframe, restrained flat cel shading, subtle warm skin colors, simple cream background, serious composed expression, closed mouth',
    'negative_prompt': 'child, little boy, baby face, chubby, round face, oversized eyes, doll, female, long hair, smooth helmet hair, shiny plastic, glossy, photorealistic, 3d render, CGI, blurry face, duplicate eyes, double eyebrows, distorted face, deformed neck, text, watermark, signature, multiple views, multiple people',
    'seed': 213003,
    'sampler_name': sampler,
    'steps': 24,
    'cfg_scale': 6.0,
    'width': 512,
    'height': 640,
    'denoising_strength': 0.64,
    'batch_size': 1,
    'n_iter': 1,
    'resize_mode': 0,
    'restore_faces': False,
    'include_init_images': False,
    'save_images': False,
    'alwayson_scripts': {'ControlNet': {'args': [{
        'enabled': True,
        'module': 'reference_only',
        'model': 'None',
        'image': encode(ref_input),
        'weight': 1.0,
        'resize_mode': 'Crop and Resize',
        'low_vram': True,
        'processor_res': 512,
        'threshold_a': 0.5,
        'threshold_b': 0.5,
        'guidance_start': 0.0,
        'guidance_end': 1.0,
        'control_mode': 'Balanced',
        'save_detected_map': False,
    }]}}
}
if USE_DEPTH:
    depth_path = OUT / '实际三维深度_原尺寸.png'
    depth_values = np.asarray(Image.open(depth_path))
    if depth_values.max() > 255:
        depth_values = np.rint(depth_values.astype(np.float32) / 257).astype(np.uint8)
    depth_input = ImageOps.fit(Image.fromarray(depth_values).convert('RGB'), (512, 640), Image.Resampling.LANCZOS)
    depth_input.save(OUT / '输入_实际三维深度.png')
    payload['alwayson_scripts']['ControlNet']['args'].insert(0, {
        'enabled': True, 'module': 'none', 'model': 'control_depth-fp16 [400750f6]',
        'image': encode(depth_input), 'weight': 0.7, 'resize_mode': 'Crop and Resize',
        'low_vram': True, 'processor_res': 512, 'pixel_perfect': False,
        'guidance_start': 0.0, 'guidance_end': 0.75, 'control_mode': 'Balanced',
        'save_detected_map': False,
    })
metadata = dict(payload)
metadata['init_images'] = ['输入_实际三维渲染.png']
metadata['alwayson_scripts'] = {'ControlNet': {'args': [
    {k: (('输入_实际三维深度.png' if unit['module'] == 'none' else '输入_原画四分之三裁切.png') if k == 'image' else v) for k, v in unit.items()}
    for unit in payload['alwayson_scripts']['ControlNet']['args']
]}}
metadata.update({
    'started_at': datetime.now().astimezone().isoformat(),
    'source_reference': str(reference),
    'source_reference_sha256': sha(reference),
    'source_3d_beauty': str(guide),
    'source_3d_beauty_sha256': sha(guide),
    'reference_crop_xyxy': [679, 0, 1358, 726],
    'scope': 'single still img2img + reference_only' + (' + actual Blender camera depth' if USE_DEPTH else '; no depth test') + '; no temporal consistency test',
    'art_review': 'PENDING',
})
meta_file = OUT / ('参数与来源' + SUFFIX + '.json')
meta_file.write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps({'status': 'SUBMITTED', 'sampler': sampler, 'out': str(OUT)}, ensure_ascii=False), flush=True)
start = time.perf_counter()
try:
    response = requests.post(API + '/sdapi/v1/img2img', json=payload, timeout=900)
    response.raise_for_status()
    result = response.json()
    images = result.get('images', [])
    if not images:
        raise RuntimeError('SD returned no images: ' + str(result)[:600])
    info = result.get('info', '')
    (OUT / ('SD生成信息' + SUFFIX + '.json')).write_text(info if isinstance(info, str) else json.dumps(info, ensure_ascii=False, indent=2), encoding='utf-8')
    raw = base64.b64decode(images[0].split(',', 1)[-1])
    output = Image.open(io.BytesIO(raw))
    pnginfo = PngImagePlugin.PngInfo()
    pnginfo.add_text('sd_api_info', info if isinstance(info, str) else json.dumps(info, ensure_ascii=False))
    target = OUT / ('SD_三维改绘_候选B.png' if USE_DEPTH else 'SD_三维改绘_候选A.png')
    output.save(target, pnginfo=pnginfo)
    metadata.update({'status': 'GENERATED_NOT_APPROVED', 'elapsed_seconds': round(time.perf_counter() - start, 2), 'output': str(target), 'output_sha256': sha(target)})
except Exception as exc:
    metadata.update({'status': 'FAILED', 'elapsed_seconds': round(time.perf_counter() - start, 2), 'error': str(exc)})
    meta_file.write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(metadata, ensure_ascii=False), flush=True)
    raise
meta_file.write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps({k: metadata[k] for k in ['status', 'elapsed_seconds', 'output', 'output_sha256']}, ensure_ascii=False), flush=True)
