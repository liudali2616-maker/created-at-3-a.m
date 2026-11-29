"""标定：把 2D 角色图层注册到配送站空场里。

输出 shot01_calibration.json：角色在画布中的位置与缩放、各表情头图相对
全身图的变换、画布安全区。全部由相关性匹配与 alpha 轮廓测量得出，不靠目测。
"""

import json
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.signal import fftconvolve

ROOT = Path(__file__).resolve().parents[4]
FILM_ASSETS = ROOT / "电影" / "03_资产系统" / "制作工程"
REMAKE = ROOT / "电影" / "06_生成与后期" / "EP01-全片重制"
SRC = REMAKE / "素材"
LAY = REMAKE / "动画工程" / "角色图层"
PLATE = FILM_ASSETS / "03_场景" / "配送站" / "配送站_空场.png"
OUT = FILM_ASSETS / "09_2.5D镜头"
OUT.mkdir(parents=True, exist_ok=True)

W, H = 1920, 1080


def load_rgba(path):
    return np.asarray(Image.open(path).convert("RGBA"), dtype=np.float32) / 255.0


def ncc_match(haystack_gray, needle_gray):
    """归一化互相关，返回 (峰值, (x, y))。"""
    h, w = needle_gray.shape
    patch = needle_gray - needle_gray.mean()
    norm = np.sqrt((patch ** 2).sum())
    if norm < 1e-6:
        return 0.0, (0, 0)
    corr = fftconvolve(haystack_gray, patch[::-1, ::-1], mode="valid")
    ones = np.ones((h, w), dtype=np.float32)
    local_sum = fftconvolve(haystack_gray, ones, mode="valid")
    local_sq = fftconvolve(haystack_gray ** 2, ones, mode="valid")
    n = h * w
    mean = local_sum / n
    var = np.maximum(local_sq - n * mean ** 2, 1e-6)
    score = corr / (np.sqrt(var) * np.sqrt((patch ** 2).sum()))
    idx = int(np.argmax(score))
    y, x = np.unravel_index(idx, score.shape)
    return float(score[y, x]), (int(x), int(y))


def alpha_bbox(rgba, thr=0.03):
    a = rgba[:, :, 3]
    ys, xs = np.where(a > thr)
    return [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())]


def row_profile(rgba, rows=32):
    """每一行的 alpha 宽度占比，用于判断头/肩/腿的位置比例。"""
    a = rgba[:, :, 3]
    h = a.shape[0]
    out = []
    for i in range(rows):
        y0 = int(h * i / rows)
        y1 = max(y0 + 1, int(h * (i + 1) / rows))
        band = a[y0:y1]
        widths = (band > 0.05).sum(axis=1).astype(float) / a.shape[1]
        out.append(round(float(widths.mean()), 3))
    return out


def main():
    sprite = load_rgba(SRC / "周砚-站立透明.png")
    head = load_rgba(LAY / "head_neutral.png")
    mouth = load_rgba(LAY / "mouth_1.png")
    plate = load_rgba(PLATE)

    sprite_bbox = alpha_bbox(sprite)
    sprite_profile = row_profile(sprite)
    head_profile = row_profile(head)

    # 头部图在全身图中的位置：在全身图 alpha 的头部区域做多尺度 NCC。
    sprite_gray = sprite[:, :, :3].mean(axis=2).astype(np.float32)
    head_gray = head[:, :, :3].mean(axis=2).astype(np.float32)

    sprite_h = sprite_bbox[3] - sprite_bbox[1]
    best = {"score": -1.0}
    for scale in np.arange(0.30, 1.05, 0.02):
        hh = int(head.shape[0] * scale)
        hw = int(head.shape[1] * scale)
        if hh >= sprite.shape[0] or hw >= sprite.shape[1]:
            continue
        needle = np.asarray(
            Image.fromarray((head_gray * 255).astype(np.uint8)).resize((hw, hh), Image.LANCZOS),
            dtype=np.float32,
        ) / 255.0
        score, (x, y) = ncc_match(sprite_gray, needle)
        if score > best["score"]:
            best = {
                "score": round(score, 4),
                "scale": round(float(scale), 3),
                "x": x,
                "y": y,
                "w": hw,
                "h": hh,
            }

    # 建议入画：按"头部上沿留 6% 余量、人物高度占画面 78%"做中景。
    fig_h = sprite_bbox[3] - sprite_bbox[1]
    fig_w = sprite_bbox[2] - sprite_bbox[0]
    target_h = int(H * 0.78)
    char_scale = target_h / fig_h
    char_left = int(W * 0.50 - fig_w * char_scale * 0.5)
    char_top = int(H * 0.06)

    calib = {
        "canvas": [W, H],
        "plate": {"path": str(PLATE), "size": [plate.shape[1], plate.shape[0]]},
        "sprite": {
            "path": str(SRC / "周砚-站立透明.png"),
            "size": [sprite.shape[1], sprite.shape[0]],
            "alpha_bbox": sprite_bbox,
            "row_profile": sprite_profile,
            "place": {
                "left": char_left,
                "top": char_top,
                "height": target_h,
                "width": int(fig_w * char_scale),
                "scale": round(char_scale, 5),
            },
        },
        "head_patch": {
            "path": str(LAY / "head_neutral.png"),
            "size": [head.shape[1], head.shape[0]],
            "row_profile": head_profile,
            "match_in_sprite": best,
        },
        "mouth_patch": {"path": str(LAY / "mouth_1.png"), "size": [mouth.shape[1], mouth.shape[0]]},
        "notes": [
            "alpha_bbox 以全身图像素为单位",
            "place 为 1920x1080 画布坐标",
            "match_in_sprite.score < 0.55 表示头图与全身图不是同一张渲染，禁止贴脸",
        ],
    }
    (OUT / "shot01_calibration.json").write_text(
        json.dumps(calib, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps({k: calib[k] for k in ("sprite", "head_patch")}, ensure_ascii=False, indent=2)[:2000])


if __name__ == "__main__":
    main()
