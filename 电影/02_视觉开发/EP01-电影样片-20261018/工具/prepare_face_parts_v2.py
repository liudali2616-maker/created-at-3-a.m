"""Use ComfyUI core compositing to register new facial art against the original head."""
import json
import time
import urllib.parse
import urllib.request
import uuid
from pathlib import Path

from prepare_local_art_guides import request

ROOT = Path(__file__).resolve().parents[1]
OLD = ROOT / "生产素材" / "Blender54-角色绑定"
OUT = ROOT / "生产素材" / "面部原画-v2"


def upload(path, filename):
    boundary = "Codex" + uuid.uuid4().hex
    body = (f"--{boundary}\r\nContent-Disposition: form-data; name=\"image\"; filename=\"{filename}\"\r\n"
            "Content-Type: image/png\r\n\r\n").encode() + path.read_bytes() + f"\r\n--{boundary}--\r\n".encode()
    req = urllib.request.Request("http://127.0.0.1:8188/upload/image", data=body,
                                 headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})
    with urllib.request.urlopen(req) as res:
        return json.load(res)["name"]


def main():
    files = [(OLD / "head.png", "zhouyan_head_original.png"),
             (OUT / "周砚-口部底色原画.png", "zhouyan_underpaint_v2.png"),
             (OUT / "周砚-完整闭眼原画.png", "zhouyan_blink_v2.png"),
             (OUT / "周砚-六口型原画图集.png", "zhouyan_mouth_atlas_v2.png")]
    graph = {}
    for index, (path, name) in enumerate(files, 1):
        graph[str(index)] = {"class_type": "LoadImage", "inputs": {"image": upload(path, name)}}
    graph["5"] = {"class_type": "ImageScale", "inputs": {"image": ["2", 0], "upscale_method": "lanczos", "width": 470, "height": 565, "crop": "disabled"}}
    graph["6"] = {"class_type": "ImageScale", "inputs": {"image": ["3", 0], "upscale_method": "lanczos", "width": 470, "height": 565, "crop": "disabled"}}
    saves = {}

    def region_mask(prefix, x, y, width, height, feather):
        graph[prefix + "a"] = {"class_type": "SolidMask", "inputs": {"value": 1.0, "width": width, "height": height}}
        graph[prefix + "b"] = {"class_type": "FeatherMask", "inputs": {"mask": [prefix + "a", 0], "left": feather, "right": feather, "top": feather, "bottom": feather}}
        graph[prefix + "c"] = {"class_type": "SolidMask", "inputs": {"value": 0.0, "width": 470, "height": 565}}
        graph[prefix + "d"] = {"class_type": "MaskComposite", "inputs": {"destination": [prefix + "c", 0], "source": [prefix + "b", 0], "x": x, "y": y, "operation": "add"}}
        return [prefix + "d", 0]

    # Replace only the mouth underpaint: preserve the original head and all other pixels.
    mouth_mask = region_mask("10", 111, 441, 66, 45, 6)
    for prefix, source in (("12", "2"), ("22", "3")):
        graph[prefix + "a"] = {"class_type": "MaskToImage", "inputs": {"mask": [source, 1]}}
        graph[prefix + "b"] = {"class_type": "ImageScale", "inputs": {"image": [prefix + "a", 0], "upscale_method": "lanczos", "width": 470, "height": 565, "crop": "disabled"}}
        graph[prefix + "c"] = {"class_type": "ImageToMask", "inputs": {"image": [prefix + "b", 0], "channel": "red"}}
        graph[prefix + "d"] = {"class_type": "InvertMask", "inputs": {"mask": [prefix + "c", 0]}}
    graph["13"] = {"class_type": "MaskComposite", "inputs": {"destination": mouth_mask, "source": ["12d", 0], "x": 0, "y": 0, "operation": "multiply"}}
    mouth_mask = ["13", 0]
    graph["11"] = {"class_type": "ImageCompositeMasked", "inputs": {"destination": ["1", 0], "source": ["5", 0], "x": 0, "y": 0, "resize_source": False, "mask": mouth_mask}}
    eye_mask = region_mask("20", 84, 340, 173, 57, 6)
    graph["23"] = {"class_type": "MaskComposite", "inputs": {"destination": eye_mask, "source": ["22d", 0], "x": 0, "y": 0, "operation": "multiply"}}
    eye_mask = ["23", 0]
    graph["21"] = {"class_type": "ImageCompositeMasked", "inputs": {"destination": ["11", 0], "source": ["6", 0], "x": 0, "y": 0, "resize_source": False, "mask": eye_mask}}
    for i, source, name in [(30, "11", "head_underpaint_registered"), (34, "21", "head_blink_registered")]:
        graph[str(i)] = {"class_type": "JoinImageWithAlpha", "inputs": {"image": [source, 0], "alpha": ["1", 1]}}
        graph[str(i + 1)] = {"class_type": "SaveImage", "inputs": {"images": [str(i), 0], "filename_prefix": "EP01_blender54/face_v2/" + name}}
        saves[str(i + 1)] = name
    mouth_names = ("REST", "A", "EI", "O", "U", "MBP")
    for index, name in enumerate(mouth_names):
        x, y = index % 3 * 512, index // 3 * 512
        ids = [str(50 + index * 4 + n) for n in range(4)]
        crop = {"x": x, "y": y, "width": 512, "height": 512}
        graph[ids[0]] = {"class_type": "ImageCrop", "inputs": {**crop, "image": ["4", 0]}}
        graph[ids[1]] = {"class_type": "CropMask", "inputs": {**crop, "mask": ["4", 1]}}
        graph[ids[2]] = {"class_type": "JoinImageWithAlpha", "inputs": {"image": [ids[0], 0], "alpha": [ids[1], 0]}}
        graph[ids[3]] = {"class_type": "SaveImage", "inputs": {"images": [ids[2], 0], "filename_prefix": "EP01_blender54/face_v2/mouth_" + name}}
        saves[ids[3]] = "mouth_" + name
    (OUT / "ComfyUI-面部注册与口型提取.api.json").write_text(json.dumps(graph, indent=2), encoding="utf-8")
    job = request("http://127.0.0.1:8188/prompt", {"prompt": graph, "client_id": "codex-face-v2"})
    for _ in range(120):
        state = request("http://127.0.0.1:8188/history/" + job["prompt_id"]).get(job["prompt_id"])
        if state:
            assert state["status"]["status_str"] == "success", state["status"]
            for node, name in saves.items():
                im = state["outputs"][node]["images"][0]
                url = "http://127.0.0.1:8188/view?" + urllib.parse.urlencode(im)
                with urllib.request.urlopen(url) as response:
                    (OUT / (name + ".png")).write_bytes(response.read())
            result = {"prompt_id": job["prompt_id"], "status": state["status"], "files": list(saves.values()),
                      "registration": "original head, mouth underpaint only; closed eyelids replace eye regions only; original alpha reused"}
            (OUT / "制作校验.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
            print("RESULT " + json.dumps(result, ensure_ascii=True))
            return
        time.sleep(1)
    raise TimeoutError("ComfyUI face registration timed out")


if __name__ == "__main__":
    main()
