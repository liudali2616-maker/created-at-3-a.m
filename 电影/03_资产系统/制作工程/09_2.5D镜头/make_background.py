"""生成与二维人物同风格的背景板。

流程：先缩到 SD1.5 舒适尺寸做 img2img 重绘（避免高分辨率重绘糊成一片），
再升采样回项目分辨率，最后把饱和度/对比补回原始水平。

    python make_background.py --input <plate.png> --output <out.png> --denoise 0.55
"""

import argparse
import importlib.util
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("gap", HERE / "gen_anime_plate.py")
gap = importlib.util.module_from_spec(spec)
sys.modules["gap"] = gap
spec.loader.exec_module(gap)

SD_W, SD_H = 896, 504  # SD1.5 舒适区，16:9


def saturation(rgb):
    mx, mn = rgb.max(-1), rgb.min(-1)
    return float(np.mean((mx - mn) / np.maximum(mx, 1e-6)))


def match_saturation(rgb, target, lo=0.6, hi=3.0):
    cur = max(saturation(rgb), 1e-6)
    k = float(np.clip(target / cur, lo, hi))
    lum = rgb @ np.array([0.2126, 0.7152, 0.0722])
    return np.clip(lum[..., None] + (rgb - lum[..., None]) * k, 0, 1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--output", required=True)
    ap.add_argument("--denoise", type=float, default=0.55)
    ap.add_argument("--seed", type=int, default=20261103)
    ap.add_argument("--sat", type=float, default=0.0, help="目标饱和度，0 表示跟随原图")
    args = ap.parse_args()

    src_img = Image.open(args.input).convert("RGB")
    target_size = src_img.size
    src = np.asarray(src_img, dtype=np.float64) / 255.0

    with tempfile.TemporaryDirectory() as td:
        small = src_img.resize((SD_W, SD_H), Image.LANCZOS)
        tmp_in = Path(td) / "in.png"
        tmp_out = Path(td) / "out.png"
        small.save(tmp_in)
        argv = [
            "gen_anime_plate.py",
            "--input", str(tmp_in),
            "--output", str(tmp_out),
            "--denoise", str(args.denoise),
            "--seed", str(args.seed),
            "--width", str(SD_W),
            "--height", str(SD_H),
        ]
        old = sys.argv
        sys.argv = argv
        try:
            gap.main()
        finally:
            sys.argv = old
        out_img = Image.open(tmp_out).convert("RGB")

    up = out_img.resize(target_size, Image.LANCZOS).filter(ImageFilter.UnsharpMask(radius=2.0, percent=55, threshold=3))
    arr = np.asarray(up, dtype=np.float64) / 255.0

    target_sat = args.sat if args.sat > 0 else saturation(src) * 0.95
    arr = match_saturation(arr, target_sat)

    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray((np.clip(arr, 0, 1) * 255).astype(np.uint8)).save(out)

    def detail(x):
        g = x @ np.array([0.2126, 0.7152, 0.0722])
        from scipy import ndimage
        return float(np.abs(g - ndimage.uniform_filter(g, 3)).mean())

    print("BACKGROUND_DONE", out)
    print("size %s  sat %.3f -> %.3f  detail %.4f -> %.4f" % (
        target_size, saturation(src), saturation(arr), detail(src), detail(arr)))
    ta = np.asarray(Image.open(out).convert("RGB").resize((64, 64), Image.LANCZOS), dtype=np.float64).mean(2)
    tb = np.asarray(src_img.resize((64, 64), Image.LANCZOS), dtype=np.float64).mean(2)
    print("composition correlation: %.4f" % float(np.corrcoef(ta.ravel(), tb.ravel())[0, 1]))


if __name__ == "__main__":
    main()
