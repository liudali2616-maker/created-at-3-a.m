"""Prepare art-preserving registration guides through the running local tools."""
import base64
import json
import time
import urllib.parse
import urllib.request
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "生产素材" / "Blender54-角色绑定"
SOURCE = ROOT / "美术基准" / "02-周砚-前倾追问-v2-手绘.png"


def request(url, data=None, timeout=60):
    req = urllib.request.Request(url, data=None if data is None else json.dumps(data).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as res:
        return json.load(res)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    # ControlNet's Canny preprocessor is deterministic and does not replace the art.
    payload = {"controlnet_module": "canny", "controlnet_input_images": [
        base64.b64encode(SOURCE.read_bytes()).decode()], "controlnet_processor_res": 768,
        "controlnet_threshold_a": 80, "controlnet_threshold_b": 160}
    result = request("http://127.0.0.1:7860/controlnet/detect", payload, timeout=90)
    assert result.get("images"), result
    for i, encoded in enumerate(result["images"]):
        (OUT / f"SD-ControlNet-构图线稿-{i:02d}.png").write_bytes(base64.b64decode(encoded.split(",")[-1]))
    boundary = "Codex" + uuid.uuid4().hex
    filename = "EP01_handdrawn_medium_20261018.png"
    body = (f"--{boundary}\r\nContent-Disposition: form-data; name=\"image\"; filename=\"{filename}\"\r\n"
            "Content-Type: image/png\r\n\r\n").encode() + SOURCE.read_bytes() + f"\r\n--{boundary}--\r\n".encode()
    req = urllib.request.Request("http://127.0.0.1:8188/upload/image", data=body,
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})
    with urllib.request.urlopen(req, timeout=30) as res:
        upload = json.load(res)
    graph = {
        "1": {"class_type": "LoadImage", "inputs": {"image": upload["name"]}},
        "2": {"class_type": "ImageScale", "inputs": {"image": ["1", 0],
            "upscale_method": "lanczos", "width": 1280, "height": 720, "crop": "disabled"}},
        "3": {"class_type": "SaveImage", "inputs": {"images": ["2", 0],
            "filename_prefix": "EP01_blender54/handdrawn-registration-1280"}},
        "4": {"class_type": "ImageCrop", "inputs": {"image": ["1", 0],
            "width": 390, "height": 410, "x": 790, "y": 5}},
        "5": {"class_type": "SaveImage", "inputs": {"images": ["4", 0],
            "filename_prefix": "EP01_blender54/zhouyan-face-source-crop"}},
    }
    (OUT / "ComfyUI-美术注册参考.api.json").write_text(json.dumps(graph, indent=2), encoding="utf-8")
    job = request("http://127.0.0.1:8188/prompt", {"prompt": graph, "client_id": "codex-art-preparation"})
    deadline = time.time() + 120
    while time.time() < deadline:
        history = request("http://127.0.0.1:8188/history/" + job["prompt_id"])
        state = history.get(job["prompt_id"])
        if state:
            assert state["status"]["status_str"] == "success", state["status"]
            files = []
            for node in state["outputs"].values():
                for im in node.get("images", []):
                    url = "http://127.0.0.1:8188/view?" + urllib.parse.urlencode(im)
                    with urllib.request.urlopen(url) as res:
                        (OUT / im["filename"]).write_bytes(res.read())
                    files.append(im["filename"])
            manifest = {"source": str(SOURCE), "sd_controlnet": result.get("info", "canny"),
                        "comfy_prompt_id": job["prompt_id"], "comfy_status": state["status"],
                        "files": files, "purpose": "Registration and pose-control guides only; no new art detail invented."}
            (OUT / "本地工具制作记录.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
            print(json.dumps(manifest, ensure_ascii=True))
            return
        time.sleep(1)
    raise TimeoutError("ComfyUI art guide job did not finish within 120 seconds")


if __name__ == "__main__":
    main()
