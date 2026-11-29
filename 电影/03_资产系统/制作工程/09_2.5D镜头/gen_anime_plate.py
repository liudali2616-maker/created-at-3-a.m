"""用本地 ComfyUI（SD1.5 二次元底模）把写实背景板重绘成动画背景。

img2img 保留原构图与空间关系，只替换表面质感：
硬边平涂、色阶分层、冷色补光 —— 与二维人物同属一套画面语言。

运行：
    python gen_anime_plate.py --input <plate.png> --output <out.png> --denoise 0.58
"""

import argparse
import json
import shutil
import time
import uuid
from pathlib import Path

import requests

SERVER = "http://127.0.0.1:8188"
COMFY_INPUT = Path(r"E:\AI_Train\ComfyUI\input")
CKPT = "pastelMixStylizedAnime_pastelMixPrunedFP16.safetensors"

POSITIVE = (
    "masterpiece, best quality, anime background art, empty delivery station interior at night, "
    "cold fluorescent ceiling light, concrete floor, metal shelving racks, cardboard parcels, "
    "deep shadows in corners, cinematic lighting, cel shaded, hand painted illustration, "
    "clean lineart, muted cool color palette, no people"
)
NEGATIVE = (
    "photo, photorealistic, realistic, 3d render, people, person, human, face, text, watermark, "
    "signature, lowres, blurry, jpeg artifacts, oversaturated"
)


def build_workflow(image_name: str, denoise: float, seed: int, width: int, height: int):
    return {
        "1": {
            "class_type": "CheckpointLoaderSimple",
            "inputs": {"ckpt_name": CKPT},
        },
        "2": {
            "class_type": "LoadImage",
            "inputs": {"image": image_name},
        },
        "3": {
            "class_type": "VAEEncode",
            "inputs": {"pixels": ["2", 0], "vae": ["1", 2]},
        },
        "4": {
            "class_type": "KSampler",
            "inputs": {
                "model": ["1", 0],
                "positive": ["6", 0],
                "negative": ["7", 0],
                "latent_image": ["3", 0],
                "seed": seed,
                "steps": 26,
                "cfg": 7.0,
                "sampler_name": "dpmpp_2m",
                "scheduler": "karras",
                "denoise": denoise,
            },
        },
        "5": {
            "class_type": "VAEDecode",
            "inputs": {"samples": ["4", 0], "vae": ["1", 2]},
        },
        "6": {
            "class_type": "CLIPTextEncode",
            "inputs": {"text": POSITIVE, "clip": ["1", 1]},
        },
        "7": {
            "class_type": "CLIPTextEncode",
            "inputs": {"text": NEGATIVE, "clip": ["1", 1]},
        },
        "8": {
            "class_type": "SaveImage",
            "inputs": {"images": ["5", 0], "filename_prefix": "anime_plate"},
        },
        "9": {
            "class_type": "ImageScale",
            "inputs": {
                "image": ["5", 0],
                "upscale_method": "lanczos",
                "width": width,
                "height": height,
                "crop": "disabled",
            },
        },
    }


def submit(workflow):
    client_id = uuid.uuid4().hex
    r = requests.post(f"{SERVER}/prompt", json={"prompt": workflow, "client_id": client_id}, timeout=30)
    r.raise_for_status()
    return r.json()["prompt_id"]


def wait(prompt_id, timeout=900):
    start = time.time()
    while time.time() - start < timeout:
        r = requests.get(f"{SERVER}/history/{prompt_id}", timeout=20)
        data = r.json()
        if prompt_id in data:
            entry = data[prompt_id]
            if entry.get("status", {}).get("status_str") == "error":
                raise RuntimeError(json.dumps(entry.get("status"), ensure_ascii=False)[:800])
            return entry
        time.sleep(2)
    raise TimeoutError("ComfyUI 任务超时")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--output", required=True)
    ap.add_argument("--denoise", type=float, default=0.58)
    ap.add_argument("--seed", type=int, default=20261103)
    ap.add_argument("--width", type=int, default=1672)
    ap.add_argument("--height", type=int, default=941)
    args = ap.parse_args()

    src = Path(args.input)
    COMFY_INPUT.mkdir(parents=True, exist_ok=True)
    name = f"plate_{uuid.uuid4().hex[:8]}{src.suffix}"
    shutil.copy2(src, COMFY_INPUT / name)
    print("uploaded", name, flush=True)

    wf = build_workflow(name, args.denoise, args.seed, args.width, args.height)
    pid = submit(wf)
    print("prompt_id", pid, flush=True)

    entry = wait(pid)
    images = []
    for node_out in entry.get("outputs", {}).values():
        images.extend(node_out.get("images", []))
    if not images:
        raise RuntimeError("没有产出图像")
    produced = images[-1]
    path = Path(produced.get("abs_path") or Path(produced["type"]) / produced["filename"])
    if not path.exists():
        alt = Path(r"G:\创作\凌晨三点\漫剧\EP01\EP01-重制开头\素材\AI生成\ComfyUI") / produced["filename"]
        path = alt if alt.exists() else path
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(path, out)
    print("ANIME_PLATE_DONE", out, flush=True)


if __name__ == "__main__":
    main()
