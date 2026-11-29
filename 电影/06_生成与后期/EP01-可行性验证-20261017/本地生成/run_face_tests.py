from pathlib import Path
import argparse
import json
import shutil
import time

import numpy as np
import requests
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT.parent.parent / 'EP01-全片重制/素材/配送站-半写实风格测试-01.png'
INPUT = Path(r'E:\AI_Train\ComfyUI\input')
OUTPUT = ROOT / '角色测试'
OUTPUT.mkdir(parents=True, exist_ok=True)
FACE_BOX = (810, 150, 1082, 456)
API = 'http://127.0.0.1:8188'
COMFY_OUTPUT = ROOT.parent.parent / 'EP01-重制开头/素材/AI生成/ComfyUI'
STATES = {
    'small': ('slightly parted lips, speaking a narrow eh vowel, small natural mouth opening, calm serious expression', 'mouth', 0.52),
    'open': ('speaking, mouth moderately open, natural ah vowel, upper teeth just visible, serious expression', 'mouth', 0.62),
    'round': ('speaking a small round o vowel, gently pursed rounded lips, natural small mouth', 'mouth', 0.62),
    'blink': ('both eyes fully closed, relaxed eyelids, a natural blink, same eyebrows', 'eyes', 0.60),
    'thinking': ('same man, subtle concerned expression, brows slightly knitted, eyes looking slightly up toward someone offscreen, restrained emotion', 'eyes', 0.42),
}


def prepare():
    face = Image.open(SOURCE).convert('RGB').crop(FACE_BOX).resize((512, 576), Image.Resampling.LANCZOS)
    face.save(OUTPUT / 'reference.png')
    face.save(OUTPUT / 'state_closed.png')
    face.save(INPUT / 'comic_face_reference.png')
    for kind in ('mouth', 'eyes'):
        mask = Image.new('L', face.size, 0)
        draw = ImageDraw.Draw(mask)
        if kind == 'mouth':
            draw.ellipse((198, 433, 300, 483), fill=255)
        else:
            draw.polygon([(113, 329), (149, 319), (199, 337), (211, 367), (181, 386), (138, 380)], fill=255)
            draw.polygon([(217, 319), (261, 295), (318, 291), (345, 320), (321, 365), (263, 369), (224, 350)], fill=255)
        mask = mask.filter(ImageFilter.GaussianBlur(3))
        mask.save(OUTPUT / f'mask_{kind}.png')
        mask.convert('RGB').save(INPUT / f'comic_mask_{kind}.png')
    return face


def graph(state):
    description, kind, denoise = STATES[state]
    positive = (description + ', semi realistic Chinese animation illustration, same adult Chinese man, same face and pose, '
                'short black tousled hair, dark charcoal shirt, soft cool window light, warm skin shadows, '
                'delicate painted shading, restrained anime linework, thin matte lips, muted brown neutral lip color matching the original skin')
    negative = 'different person, changed jaw, changed hair, beard, photograph, 3d render, lipstick, pink lipstick, red lips, makeup, glossy lips, huge mouth, tongue out, smile, laughing, distorted lips, extra teeth, blurry'
    return {
        '1': {'class_type': 'CheckpointLoaderSimple', 'inputs': {'ckpt_name': 'majicmixRealistic_betterV2V25.safetensors'}},
        '2': {'class_type': 'LoadImage', 'inputs': {'image': 'comic_face_reference.png'}},
        '3': {'class_type': 'LoadImageMask', 'inputs': {'image': f'comic_mask_{kind}.png', 'channel': 'red'}},
        '4': {'class_type': 'CLIPTextEncode', 'inputs': {'clip': ['1', 1], 'text': positive}},
        '5': {'class_type': 'CLIPTextEncode', 'inputs': {'clip': ['1', 1], 'text': negative}},
        '6': {'class_type': 'VAEEncodeForInpaint', 'inputs': {'pixels': ['2', 0], 'vae': ['1', 2], 'mask': ['3', 0], 'grow_mask_by': 8}},
        '7': {'class_type': 'SetLatentNoiseMask', 'inputs': {'samples': ['6', 0], 'mask': ['3', 0]}},
        '8': {'class_type': 'Canny', 'inputs': {'image': ['2', 0], 'low_threshold': 0.15, 'high_threshold': 0.4}},
        '9': {'class_type': 'EmptyImage', 'inputs': {'width': 512, 'height': 576, 'batch_size': 1, 'color': 0}},
        '10': {'class_type': 'ImageCompositeMasked', 'inputs': {'destination': ['8', 0], 'source': ['9', 0], 'x': 0, 'y': 0, 'resize_source': False, 'mask': ['3', 0]}},
        '11': {'class_type': 'ControlNetLoader', 'inputs': {'control_net_name': 'control_canny-fp16.safetensors'}},
        '12': {'class_type': 'ControlNetApplyAdvanced', 'inputs': {'positive': ['4', 0], 'negative': ['5', 0], 'control_net': ['11', 0], 'image': ['10', 0], 'strength': 0.55, 'start_percent': 0.0, 'end_percent': 0.8}},
        '13': {'class_type': 'KSampler', 'inputs': {'model': ['1', 0], 'positive': ['12', 0], 'negative': ['12', 1], 'latent_image': ['7', 0], 'seed': 31017, 'steps': 24, 'cfg': 7.0, 'sampler_name': 'dpmpp_2m', 'scheduler': 'karras', 'denoise': 1.0}},
        '14': {'class_type': 'VAEDecode', 'inputs': {'samples': ['13', 0], 'vae': ['1', 2]}},
        '15': {'class_type': 'ImageCompositeMasked', 'inputs': {'destination': ['2', 0], 'source': ['14', 0], 'x': 0, 'y': 0, 'resize_source': False, 'mask': ['3', 0]}},
        '16': {'class_type': 'SaveImage', 'inputs': {'images': ['15', 0], 'filename_prefix': f'feasibility_20261017/state_{state}'}},
        '17': {'class_type': 'SaveImage', 'inputs': {'images': ['14', 0], 'filename_prefix': f'feasibility_20261017/raw_{state}'}},
    }


def generate(state, reference):
    prompt = graph(state)
    (OUTPUT / f'state_{state}.api.json').write_text(json.dumps({'prompt': prompt}, ensure_ascii=False, indent=2), encoding='utf-8')
    started = time.monotonic()
    response = requests.post(API + '/prompt', json={'client_id': 'manga-feasibility', 'prompt': prompt}, timeout=30)
    response.raise_for_status()
    result = response.json()
    if 'prompt_id' not in result:
        raise RuntimeError(result)
    prompt_id = result['prompt_id']
    print(f'{state}: queued {prompt_id}', flush=True)
    while time.monotonic() - started < 240:
        history = requests.get(API + '/history/' + prompt_id, timeout=15).json().get(prompt_id)
        if history:
            (OUTPUT / f'state_{state}.history.json').write_text(json.dumps(history, ensure_ascii=False, indent=2), encoding='utf-8')
            if history['status']['status_str'] != 'success':
                raise RuntimeError(history['status'])
            image = history['outputs']['16']['images'][0]
            shutil.copy2(COMFY_OUTPUT / image['subfolder'] / image['filename'], OUTPUT / f'state_{state}.png')
            raw = history['outputs']['17']['images'][0]
            shutil.copy2(COMFY_OUTPUT / raw['subfolder'] / raw['filename'], OUTPUT / f'raw_{state}.png')
            actual = np.asarray(Image.open(OUTPUT / f'state_{state}.png').convert('RGB'), dtype=np.int16)
            original = np.asarray(reference, dtype=np.int16)
            mask = np.asarray(Image.open(OUTPUT / f'mask_{STATES[state][1]}.png'))
            difference = np.abs(actual - original)
            report = {'state': state, 'prompt_id': prompt_id, 'elapsed_seconds': round(time.monotonic() - started, 2),
                      'outside_mask_max_error': int(difference[mask == 0].max()),
                      'outside_mask_pixels_changed_over_1': int(np.any(difference > 1, axis=2)[mask == 0].sum()),
                      'inside_mask_mean_error': round(float(difference[mask > 128].mean()), 3)}
            (OUTPUT / f'state_{state}.metrics.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
            print(json.dumps(report), flush=True)
            return
        time.sleep(2)
    raise TimeoutError(f'{state}: {prompt_id}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--states', nargs='*', default=[])
    args = parser.parse_args()
    reference = prepare()
    for state in args.states:
        generate(state, reference)
    print(str(OUTPUT / 'reference.png'))
