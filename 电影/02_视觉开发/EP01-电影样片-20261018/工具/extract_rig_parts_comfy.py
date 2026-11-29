"""Extract the approved regions using ComfyUI core image/mask nodes, preserving alpha."""
import json
import time
import urllib.parse
import urllib.request
import uuid
from pathlib import Path

from prepare_local_art_guides import request

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "生产素材" / "Blender54-角色绑定"
PARTS = {
    "torso": (0, 0, 625, 565),
    "head": (625, 0, 470, 565),
    "upper_arm_R": (1095, 0, 441, 565),
    "forearm_hand_R": (0, 565, 625, 459),
    "upper_arm_L": (625, 565, 415, 459),
    "forearm_hand_L": (1040, 565, 496, 459),
}


def main():
    source = OUT / "周砚-绑定分件图集-v1.png"
    boundary = "Codex" + uuid.uuid4().hex
    body = (f"--{boundary}\r\nContent-Disposition: form-data; name=\"image\"; filename=\"zhouyan-rig-atlas-v1.png\"\r\n"
            "Content-Type: image/png\r\n\r\n").encode() + source.read_bytes() + f"\r\n--{boundary}--\r\n".encode()
    req = urllib.request.Request("http://127.0.0.1:8188/upload/image", data=body,
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})
    with urllib.request.urlopen(req) as res:
        upload = json.load(res)
    graph = {"1": {"class_type": "LoadImage", "inputs": {"image": upload["name"]}}}
    save_nodes = {}
    for index, (name, (x, y, width, height)) in enumerate(PARTS.items()):
        i, m, a, s = [str(10 + index * 4 + n) for n in range(4)]
        crop = {"x": x, "y": y, "width": width, "height": height}
        graph[i] = {"class_type": "ImageCrop", "inputs": {**crop, "image": ["1", 0]}}
        graph[m] = {"class_type": "CropMask", "inputs": {**crop, "mask": ["1", 1]}}
        graph[a] = {"class_type": "JoinImageWithAlpha", "inputs": {"image": [i, 0], "alpha": [m, 0]}}
        graph[s] = {"class_type": "SaveImage", "inputs": {"images": [a, 0],
            "filename_prefix": "EP01_blender54/parts/" + name}}
        save_nodes[s] = name
    (OUT / "ComfyUI-分件提取.api.json").write_text(json.dumps(graph, indent=2), encoding="utf-8")
    job = request("http://127.0.0.1:8188/prompt", {"prompt": graph, "client_id": "codex-rig-extraction"})
    for _ in range(90):
        state = request("http://127.0.0.1:8188/history/" + job["prompt_id"]).get(job["prompt_id"])
        if state:
            assert state["status"]["status_str"] == "success", state["status"]
            for node, name in save_nodes.items():
                im = state["outputs"][node]["images"][0]
                url = "http://127.0.0.1:8188/view?" + urllib.parse.urlencode(im)
                with urllib.request.urlopen(url) as res:
                    (OUT / (name + ".png")).write_bytes(res.read())
            (OUT / "部件区域.json").write_text(json.dumps({"source": source.name,
                "parts": PARTS, "prompt_id": job["prompt_id"], "status": state["status"]},
                ensure_ascii=False, indent=2), encoding="utf-8")
            print("RESULT " + json.dumps({"parts": list(PARTS), "prompt_id": job["prompt_id"]}))
            return
        time.sleep(1)
    raise TimeoutError("ComfyUI extraction timeout")


if __name__ == "__main__":
    main()
