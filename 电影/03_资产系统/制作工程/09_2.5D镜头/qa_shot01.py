"""镜头 01 自动校验：构图、口型、眨眼、时间稳定性、色调分离。

不判断"好不好看"，只回答能被量化的问题：
角色是否完整入画、口型和眨眼是否真的在动、有没有跳帧、主体和背景是否分得开。
"""

import importlib.util
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage

OUT = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("cs", OUT / "compose_shot01.py")
cs = importlib.util.module_from_spec(spec)
sys.modules["cs"] = cs
spec.loader.exec_module(cs)


def main():
    meta = json.loads((OUT / "shot01_meta.json").read_text(encoding="utf-8"))
    mouths = meta["mouth_sequence"]
    assets = cs.build_assets()
    bbox = cs.figure_bbox(assets["atlas"])
    scale, tx, ty = cs.placement(bbox)
    face = cs.face_transform() @ np.array([177, 341, 1.0])
    fx, fy = face[0] * scale + tx, face[1] * scale + ty

    frames = OUT / "frames_shot01"

    def load(i, gray=True):
        im = Image.open(frames / f"f{i:04d}.png")
        return np.asarray(im.convert("L" if gray else "RGB"), dtype=np.float32)

    def patch(arr, cx, cy, r=70):
        return arr[int(cy - r):int(cy + r), int(cx - r):int(cx + r)]

    # 1. 构图：角色遮罩包围盒
    img, mask = cs.render_frame(72, assets, 2, False, cs.camera_state(72), debug=True)
    m = mask > 0.35
    ys, xs = np.where(m)
    margins = {"left": int(xs.min()), "right": int(1919 - xs.max()), "top": int(ys.min()), "bottom": int(1079 - ys.max())}

    # 2. 口型：说话帧 vs 静默帧在嘴部区域的差异
    silent = [i for i, v in enumerate(mouths) if v == 0]
    speaking = [i for i, v in enumerate(mouths) if v >= 2]
    mouth_diffs = []
    for i in speaking[:10]:
        a = patch(load(i), fx, fy)
        b = patch(load(silent[0]), fx, fy)
        mouth_diffs.append(round(float(np.abs(a - b).mean()), 2))

    # 3. 眨眼
    blink = meta["blink_frames"]
    blink_diff = round(float(np.abs(patch(load(blink[0]), fx, fy) - patch(load(blink[0] - 3), fx, fy)).mean()), 2)

    # 4. 时间稳定性
    prev, deltas = None, []
    for i in range(0, meta["frames"], 2):
        a = np.asarray(Image.open(frames / f"f{i:04d}.png").convert("L").filter(ImageFilter.GaussianBlur(1.2)), dtype=np.float32)
        if prev is not None:
            deltas.append(float(np.abs(a - prev).mean()))
        prev = a
    d = np.array(deltas)

    # 5. 主体与背景的明度分离
    rgb = img.astype(np.float32) / 255
    lum = rgb @ np.array([0.2126, 0.7152, 0.0722])
    bgm = ~ndimage.binary_dilation(m, iterations=14)
    ring = ndimage.binary_dilation(m, iterations=6) & ~ndimage.binary_dilation(m, iterations=1)

    report = {
        "frame_count": meta["frames"],
        "resolution": meta["size"],
        "fps": meta["fps"],
        "character_coverage": round(float(m.mean()), 3),
        "margins_px": margins,
        "character_luminance": round(float(lum[m].mean()), 3),
        "background_luminance": round(float(lum[bgm].mean()), 3),
        "rim_delta_vs_background": round(float(lum[ring].mean() - lum[bgm].mean()), 3),
        "mouth_area_diff": mouth_diffs,
        "blink_area_diff": blink_diff,
        "frame_delta_mean": round(float(d.mean()), 3),
        "frame_delta_max": round(float(d.max()), 3),
        "frame_delta_spike_frame": int(np.argmax(d) * 2),
        "speaking_ratio": round(sum(1 for v in mouths if v > 0) / len(mouths), 3),
        "black_frames": int(sum(1 for i in range(0, meta["frames"], 16) if load(i).mean() < 5)),
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    (OUT / "checks" / "qa_shot01_v3.json").parent.mkdir(parents=True, exist_ok=True)
    (OUT / "checks" / "qa_shot01_v3.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
