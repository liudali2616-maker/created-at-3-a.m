from pathlib import Path
import base64
import json
import time

import requests
from PIL import Image

ROOT = Path(__file__).resolve().parent / '角色测试'
API = 'http://127.0.0.1:7860'

def encoded(name):
    return base64.b64encode((ROOT / name).read_bytes()).decode('ascii')

requests.post('http://127.0.0.1:8188/free', json={'unload_models': True, 'free_memory': True}, timeout=20).raise_for_status()
payload = {
    'init_images': [encoded('reference.png')],
    'mask': encoded('mask_mouth.png'),
    'prompt': '(open mouth:1.8), (speaking:1.5), visible dark mouth interior, upper teeth visible, ah vowel, same serious young Chinese man, semi realistic anime painting, thin matte natural brown lips, soft warm skin shadows',
    'negative_prompt': 'closed mouth, sealed lips, lipstick, makeup, moustache, beard, different skin color, tongue out, smiling, laughing',
    'inpaint_full_res': True,
    'inpaint_full_res_padding': 48,
    'inpainting_fill': 1,
    'mask_blur': 4,
    'denoising_strength': 0.85,
    'steps': 24,
    'cfg_scale': 7,
    'sampler_name': 'Euler a',
    'width': 512,
    'height': 512,
    'seed': 31017,
    'restore_faces': False,
    'save_images': False,
    'send_images': True,
    'override_settings': {'sd_model_checkpoint': 'majicmixRealistic_betterV2V25.safetensors'},
    'override_settings_restore_afterwards': False,
}
started = time.monotonic()
print('Aki full-resolution mouth inpaint started', flush=True)
result = requests.post(API + '/sdapi/v1/img2img', json=payload, timeout=240)
result.raise_for_status()
data = result.json()
(ROOT / 'aki_open_trial.png').write_bytes(base64.b64decode(data['images'][0]))
(ROOT / 'aki_open_trial.json').write_text(json.dumps({'elapsed_seconds': round(time.monotonic()-started, 2), 'info': json.loads(data['info']), 'input_size': [512,576], 'mask_padding': 48}, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps({'elapsed_seconds': round(time.monotonic()-started,2), 'path': str(ROOT / 'aki_open_trial.png')}), flush=True)
