"""Reproducible EP01 asset processing. SD GPU stage and Comfy scaling run serially.

Commands: python run_asset_pipeline.py sd | comfy
This never starts diffusion, face restoration, TTS or video models.
"""
import base64
import io
import json
from pathlib import Path
import sys
import time
import urllib.request
import urllib.parse
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT.parent / "素材"
OUT = ROOT / "处理输出"
OUT.mkdir(exist_ok=True)
SD = "http://127.0.0.1:7860"
COMFY = "http://127.0.0.1:8188"

def api(base, path, data=None, timeout=600):
    body = None if data is None else json.dumps(data).encode("utf-8")
    req = urllib.request.Request(base + path, data=body, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as response:
        return json.load(response)

def write_json(name, data):
    (ROOT / name).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

def sd_stage():
    queue = api(COMFY, "/queue")
    if queue["queue_running"] or queue["queue_pending"]:
        raise RuntimeError("Comfy queue busy; wait before SD GPU stage")
    source = SOURCE / "配送站-周砚抬眼追问.png"
    image = Image.open(source).convert("RGB")
    crop_box = [690, 100, 1202, 612]
    crop = image.crop(crop_box)
    crop.save(OUT / "周砚近景-原始512.png")
    buf = io.BytesIO()
    crop.save(buf, format="PNG")
    request = {
        "resize_mode": 0, "show_extras_results": True,
        "upscaling_resize": 2, "upscaler_1": "ESRGAN_4x",
        "upscaler_2": "None", "gfpgan_visibility": 0,
        "codeformer_visibility": 0,
        "image": base64.b64encode(buf.getvalue()).decode("ascii"),
    }
    write_json("SD-精细放大参数.json", {k: v for k, v in request.items() if k != "image"})
    original_options = api(SD, "/sdapi/v1/options")
    saved = {k: original_options[k] for k in ("ESRGAN_tile", "ESRGAN_tile_overlap")}
    start = time.time()
    try:
        api(SD, "/sdapi/v1/options", {"ESRGAN_tile": 128, "ESRGAN_tile_overlap": 16})
        result = api(SD, "/sdapi/v1/extra-single-image", request)
    finally:
        api(SD, "/sdapi/v1/options", saved)
    result_bytes = base64.b64decode(result["image"].split(",")[-1])
    (OUT / "周砚近景-SD-ESRGAN2x.png").write_bytes(result_bytes)
    enhanced = Image.open(io.BytesIO(result_bytes)).convert("RGB")
    baseline = crop.resize(enhanced.size, Image.Resampling.LANCZOS)
    baseline.save(OUT / "周砚近景-Lanczos2x.png")
    comparison = Image.new("RGB", (enhanced.width * 2, enhanced.height + 44), "#171b23")
    comparison.paste(baseline, (0, 44))
    comparison.paste(enhanced, (enhanced.width, 44))
    draw = ImageDraw.Draw(comparison)
    draw.text((24, 13), "LEFT: Lanczos 2x   |   RIGHT: SD ESRGAN 2x (no face restoration)", fill="white")
    comparison.save(OUT / "SD-清晰度对比.jpg", quality=94)
    write_json("SD-运行记录.json", {
        "source": str(source), "source_size": list(image.size),
        "crop_xyxy": crop_box, "scale": 2, "output_size": list(enhanced.size),
        "upscaler": "ESRGAN_4x", "tile": 128, "overlap": 16,
        "saved_options_restored": saved, "elapsed_seconds": round(time.time() - start, 3),
        "face_restoration": False, "diffusion": False,
        "quality_status": "awaiting_visual_review",
        "output": str(OUT / "周砚近景-SD-ESRGAN2x.png"),
        "html_info": result.get("html_info", ""),
    })
    print("SD_DONE", enhanced.size, round(time.time() - start, 2), flush=True)

def upload_image(path):
    boundary = "ep01_asset_pipeline_20261018"
    safe_name = "ep01_" + path.stem.encode("utf-8").hex()[:100] + path.suffix
    body = (
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"image\"; filename=\"{safe_name}\"\r\nContent-Type: image/png\r\n\r\n".encode()
        + path.read_bytes()
        + f"\r\n--{boundary}\r\nContent-Disposition: form-data; name=\"overwrite\"\r\n\r\ntrue\r\n--{boundary}--\r\n".encode()
    )
    req = urllib.request.Request(COMFY + "/upload/image", data=body, headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})
    with urllib.request.urlopen(req, timeout=60) as response:
        value = json.load(response)
    return value["name"] if not value.get("subfolder") else value["subfolder"] + "/" + value["name"]

def workflow_api(name, width, height, prefix):
    return {
        "1": {"class_type": "LoadImage", "inputs": {"image": name}, "_meta": {"title": "Reusable scene master"}},
        "2": {"class_type": "ImageScale", "inputs": {"image": ["1", 0], "upscale_method": "lanczos", "width": width, "height": height, "crop": "disabled"}, "_meta": {"title": "Cache exact render dimensions"}},
        "3": {"class_type": "SaveImage", "inputs": {"images": ["2", 0], "filename_prefix": prefix}, "_meta": {"title": "EP01 cached asset"}},
    }

def workflow_ui(name, width=1920, height=1080):
    return {
        "last_node_id": 3, "last_link_id": 2,
        "nodes": [
            {"id": 1, "type": "LoadImage", "pos": [70, 120], "size": [310, 310], "flags": {}, "order": 0, "mode": 0, "inputs": [], "outputs": [{"name": "IMAGE", "type": "IMAGE", "links": [1], "slot_index": 0}, {"name": "MASK", "type": "MASK", "links": None}], "properties": {"Node name for S&R": "LoadImage"}, "widgets_values": [name, "image"]},
            {"id": 2, "type": "ImageScale", "pos": [460, 140], "size": [310, 210], "flags": {}, "order": 1, "mode": 0, "inputs": [{"name": "image", "type": "IMAGE", "link": 1}], "outputs": [{"name": "IMAGE", "type": "IMAGE", "links": [2], "slot_index": 0}], "properties": {"Node name for S&R": "ImageScale"}, "widgets_values": ["lanczos", width, height, "disabled"]},
            {"id": 3, "type": "SaveImage", "pos": [850, 140], "size": [330, 310], "flags": {}, "order": 2, "mode": 0, "inputs": [{"name": "images", "type": "IMAGE", "link": 2}], "outputs": [], "properties": {"Node name for S&R": "SaveImage"}, "widgets_values": ["EP01_cache/standard"]},
        ],
        "links": [[1, 1, 0, 2, 0, "IMAGE"], [2, 2, 0, 3, 0, "IMAGE"]],
        "groups": [], "config": {}, "extra": {"ds": {"scale": 1, "offset": [0, 0]}}, "version": 0.4,
    }

def run_comfy_image(path, label, width, height, crop=None):
    queue = api(COMFY, "/queue")
    if queue["queue_running"] or queue["queue_pending"]:
        raise RuntimeError("Comfy queue busy; batch runner does not interleave other tasks")
    name = upload_image(path)
    graph = workflow_api(name, width, height, "EP01_cache/" + label)
    if crop:
        graph["4"] = {"class_type": "ImageCrop", "inputs": {"image": ["1", 0], "width": crop[2] - crop[0], "height": crop[3] - crop[1], "x": crop[0], "y": crop[1]}, "_meta": {"title": "16:9 close-up without stretching"}}
        graph["2"]["inputs"]["image"] = ["4", 0]
    write_json("Comfy-" + label + "-API.json", graph)
    queued = api(COMFY, "/prompt", {"prompt": graph, "client_id": "ep01_asset_pipeline"})
    prompt_id = queued["prompt_id"]
    deadline = time.time() + 300
    while time.time() < deadline:
        history = api(COMFY, "/history/" + prompt_id)
        if prompt_id in history:
            entry = history[prompt_id]
            write_json("Comfy-" + label + "-history.json", entry)
            if entry.get("status", {}).get("status_str") != "success":
                raise RuntimeError(str(entry))
            output_meta = entry["outputs"]["3"]["images"][0]
            query = urllib.parse.urlencode(output_meta)
            with urllib.request.urlopen(COMFY + "/view?" + query, timeout=30) as response:
                contents = response.read()
            destination = OUT / (label + ".png")
            destination.write_bytes(contents)
            return {"source": str(path), "source_size": list(Image.open(path).size), "crop_xyxy": crop, "output": str(destination), "output_size": list(Image.open(destination).size), "prompt_id": prompt_id, "comfy_file": output_meta, "status": "success", "gpu_model_used": False}, name
        time.sleep(0.5)
    raise TimeoutError(prompt_id)

def comfy_stage():
    records = []
    sources = [
        (SOURCE / "出租屋-周砚-半写实母版.png", "出租屋-1080p", 1920, 1080),
        (SOURCE / "桂花巷-无箱背景.png", "桂花巷-1080p", 1920, 1080),
        (SOURCE / "配送站-主管反打.png", "配送站-主管反打-1080p", 1920, 1080),
        (SOURCE / "配送站-周砚抬眼追问.png", "配送站-主角-1080p", 1920, 1080),
    ]
    last_name = None
    for path, label, width, height in sources:
        record, last_name = run_comfy_image(path, label, width, height)
        records.append(record)
        write_json("Comfy-批处理运行记录.json", records)
        print("COMFY_DONE", label, record["prompt_id"], flush=True)
    write_json("ComfyUI-1080p场景缓存-可导入.json", workflow_ui(last_name))
    return records

def close_stage():
    record, name = run_comfy_image(OUT / "周砚近景-SD-ESRGAN2x.png", "周砚脸部近景-SD-Comfy-1080p", 1920, 1080, [0, 64, 1024, 640])
    record["original_source_crop_xyxy"] = [690, 132, 1202, 420]
    record["original_source_to_final_scale"] = 3.75
    record["quality_note"] = "Super-resolution close-up. Use only for matching near shots; full scene composition differs."
    write_json("Comfy-SD近景运行记录.json", record)
    ui = workflow_ui(name)
    ui["last_node_id"] = 4
    ui["last_link_id"] = 3
    ui["nodes"][0]["outputs"][0]["links"] = [3]
    ui["nodes"][0]["pos"] = [20, 120]
    ui["nodes"][1]["pos"] = [790, 120]
    ui["nodes"][2]["pos"] = [1180, 120]
    ui["nodes"].append({"id": 4, "type": "ImageCrop", "pos": [410, 120], "size": [300, 180], "flags": {}, "order": 1, "mode": 0, "inputs": [{"name": "image", "type": "IMAGE", "link": 3}], "outputs": [{"name": "IMAGE", "type": "IMAGE", "links": [1], "slot_index": 0}], "properties": {"Node name for S&R": "ImageCrop"}, "widgets_values": [1024, 576, 0, 64]})
    ui["nodes"][1]["order"] = 2
    ui["nodes"][2]["order"] = 3
    ui["nodes"][2]["widgets_values"] = ["EP01_cache/closeup"]
    ui["links"] = [[3, 1, 0, 4, 0, "IMAGE"], [1, 4, 0, 2, 0, "IMAGE"], [2, 2, 0, 3, 0, "IMAGE"]]
    write_json("ComfyUI-SD近景1080p-可导入.json", ui)
    print("COMFY_CLOSE_DONE", record["prompt_id"], flush=True)

if __name__ == "__main__":
    if sys.argv[1] == "sd":
        sd_stage()
    elif sys.argv[1] == "comfy":
        comfy_stage()
    elif sys.argv[1] == "close":
        close_stage()
    else:
        raise SystemExit("Choose sd or comfy")
