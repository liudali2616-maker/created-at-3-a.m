"""把写实背景板重绘成手绘风格，使整场与二维人物同属一张画。

四个步骤：
1. Kuwahara 滤波：保边压细节，把照片质感变成笔触块面（积分图实现，O(N)）。
2. 调色板归一：把背景的亮度/色彩统计向角色靠拢，去掉"照片调"。
3. 墨线：从平滑后的明度梯度提取轮廓，淡淡压一层，模拟勾线。
4. 纸纹：多倍频噪声 + 纤维条纹，作为整场合成的统一基底。

运行：
    python paint_style.py --input <plate.png> --output <painted.png> --radius 6
"""

import argparse
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage

ROOT = Path(__file__).resolve().parents[4]
CHARS = ROOT / "电影" / "06_生成与后期" / "EP01-全片重制" / "素材" / "周砚-蒙皮.png"


def integral(chan):
    """二维前缀和：只在空间两个轴上补零，通道轴不动。"""
    pad = [(1, 0), (1, 0)] + [(0, 0)] * (chan.ndim - 2)
    return np.pad(chan.cumsum(0).cumsum(1), pad)


def kuwahara(img, radius=6):
    """广义 Kuwahara：四象限取方差最小者，输出该象限均值。"""
    h, w = img.shape[:2]
    y, x = np.mgrid[0:h, 0:w]
    ii = integral(img.astype(np.float64))
    ii2 = integral((img.astype(np.float64) ** 2))

    lum = img[..., 0] * 0.2126 + img[..., 1] * 0.7152 + img[..., 2] * 0.0722
    ii_l = integral(lum.astype(np.float64))
    ii_l2 = integral((lum.astype(np.float64) ** 2))

    quads = [
        (np.clip(y - radius, 0, h), y + 1, np.clip(x - radius, 0, w), x + 1),
        (np.clip(y - radius, 0, h), y + 1, x, np.clip(x + radius + 1, 0, w)),
        (y, np.clip(y + radius + 1, 0, h), np.clip(x - radius, 0, w), x + 1),
        (y, np.clip(y + radius + 1, 0, h), x, np.clip(x + radius + 1, 0, w)),
    ]

    best_var = None
    best_mean = None
    for y0, y1, x0, x1 in quads:
        area = np.maximum((y1 - y0) * (x1 - x0), 1).astype(np.float64)[..., None]
        s = ii_l[y1, x1] - ii_l[y0, x1] - ii_l[y1, x0] + ii_l[y0, x0]
        s2 = ii_l2[y1, x1] - ii_l2[y0, x1] - ii_l2[y1, x0] + ii_l2[y0, x0]
        mean = s / area[..., 0]
        var = np.maximum(s2 / area[..., 0] - mean ** 2, 0)
        if best_var is None:
            best_var, best_mean = var, mean
            best_y0, best_y1, best_x0, best_x1 = y0, y1, x0, x1
        else:
            take = var < best_var
            best_var = np.where(take, var, best_var)
            best_mean = np.where(take, mean, best_mean)
            best_y0 = np.where(take, y0, best_y0)
            best_y1 = np.where(take, y1, best_y1)
            best_x0 = np.where(take, x0, best_x0)
            best_x1 = np.where(take, x1, best_x1)

    area = np.maximum((best_y1 - best_y0) * (best_x1 - best_x0), 1).astype(np.float64)[..., None]
    out = np.empty_like(img, dtype=np.float64)
    for c in range(3):
        s = ii[..., c][best_y1, best_x1] - ii[..., c][best_y0, best_x1] - ii[..., c][best_y1, best_x0] + ii[..., c][best_y0, best_x0]
        out[..., c] = s / area[..., 0]
    return np.clip(out, 0, 1)


def color_stats(rgb, mask=None):
    if mask is None:
        flat = rgb.reshape(-1, 3)
    else:
        flat = rgb[mask]
    return flat.mean(axis=0), flat.std(axis=0)


def harmonize(rgb, sample_rgb, strength=0.35):
    """只借角色的色彩倾向，不动曝光。

    做法：在 YCbCr 空间里把色度均值往角色方向平移，亮度原样保留，
    避免把明亮的室内背景压成和人物一样暗。
    """
    def to_ycbcr(a):
        y = a[..., 0] * 0.299 + a[..., 1] * 0.587 + a[..., 2] * 0.114
        cb = (a[..., 2] - y) * 0.564
        cr = (a[..., 0] - y) * 0.713
        return y, cb, cr

    def from_ycbcr(y, cb, cr):
        r = y + 1.403 * cr
        g = y - 0.344 * cb - 0.714 * cr
        b = y + 1.773 * cb
        return np.stack([r, g, b], axis=-1)

    y, cb, cr = to_ycbcr(rgb)
    sy, scb, scr = to_ycbcr(sample_rgb)
    cb = cb + (scb.mean() - cb.mean()) * strength
    cr = cr + (scr.mean() - cr.mean()) * strength
    return np.clip(from_ycbcr(y, cb, cr), 0, 1)


def transfer_luminance(rgb, reference, max_scale=1.28, min_scale=0.78):
    """约束式亮度还原：只把均值/方差拉回参考图，限制缩放倍数防止爆亮。"""
    lum = rgb[..., 0] * 0.2126 + rgb[..., 1] * 0.7152 + rgb[..., 2] * 0.0722
    ref_lum = reference[..., 0] * 0.2126 + reference[..., 1] * 0.7152 + reference[..., 2] * 0.0722
    m1, s1 = float(lum.mean()), float(lum.std())
    m2, s2 = float(ref_lum.mean()), float(ref_lum.std())
    target = m2 + (lum - m1) * (s2 / max(s1, 1e-4))
    scale = np.clip(target / np.maximum(lum, 1e-4), min_scale, max_scale)
    return np.clip(rgb * scale[..., None], 0, 1)


def ink_lines(rgb, strength=0.30, radius=5):
    lum = rgb[..., 0] * 0.2126 + rgb[..., 1] * 0.7152 + rgb[..., 2] * 0.0722
    smooth = ndimage.gaussian_filter(lum, radius)
    gx = ndimage.sobel(smooth, axis=1)
    gy = ndimage.sobel(smooth, axis=0)
    mag = np.hypot(gx, gy)
    mag = mag / (np.percentile(mag, 99) + 1e-6)
    line = np.clip(mag, 0, 1) ** 1.35
    return np.clip(rgb * (1 - line[..., None] * strength), 0, 1)


def value_compression(rgb, contrast=0.90, lift=0.045, sat=0.86, cool=(0.97, 1.0, 1.045)):
    """压对比、提暗部、降饱和、加冷调：让背景退到人物之后。"""
    lum = rgb[..., 0] * 0.2126 + rgb[..., 1] * 0.7152 + rgb[..., 2] * 0.0722
    out = lum[..., None] + (rgb - lum[..., None]) * sat
    out = (out - 0.5) * contrast + 0.5
    out = out * (1 - lift) + lift
    out = out * np.array(cool)
    return np.clip(out, 0, 1)


def paper_texture(shape, seed=7):
    """多倍频噪声 + 横竖纤维，作为纸纹基底（返回值约在 0.9~1.1）。"""
    rng = np.random.default_rng(seed)
    h, w = shape
    tex = np.zeros((h, w), np.float64)
    amp = 1.0
    for sigma in (1.2, 3.0, 8.0, 22.0, 60.0):
        n = rng.normal(0, 1, (h, w))
        tex += amp * ndimage.gaussian_filter(n, sigma)
        amp *= 0.55
    tex -= tex.mean()
    tex /= (tex.std() + 1e-6)

    fib = np.zeros((h, w), np.float64)
    for _ in range(90):
        y0 = rng.integers(0, h)
        fib[y0:y0 + rng.integers(1, 3), :] += rng.normal(0, 1)
    for _ in range(70):
        x0 = rng.integers(0, w)
        fib[:, x0:x0 + rng.integers(1, 3)] += rng.normal(0, 1)
    fib = ndimage.gaussian_filter(fib, 0.8)
    fib /= (fib.std() + 1e-6)

    return 1.0 + tex * 0.035 + fib * 0.018


def flatten_tones(rgb, levels=9, strength=0.8, chroma_blur=6.0):
    """色阶压缩：把连续渐变压成有限层，得到动漫背景的平涂块面。

    亮度按 levels 分层并在层间做平滑过渡，色度大面积模糊，
    这样既保留结构，又去掉照片式的连续过渡。
    """
    y = rgb[..., 0] * 0.299 + rgb[..., 1] * 0.587 + rgb[..., 2] * 0.114
    cb = (rgb[..., 2] - y) * 0.564
    cr = (rgb[..., 0] - y) * 0.713
    cb = ndimage.gaussian_filter(cb, chroma_blur)
    cr = ndimage.gaussian_filter(cr, chroma_blur)

    scaled = y * levels
    base = np.floor(scaled)
    frac = scaled - base
    soft = frac * frac * (3 - 2 * frac)
    soft = np.clip((soft - 0.15) / 0.7, 0, 1)
    soft = soft * soft * (3 - 2 * soft)
    y_q = (base + soft) / levels
    y_q = y + (y_q - y) * strength

    r = y_q + 1.403 * cr
    g = y_q - 0.344 * cb - 0.714 * cr
    b = y_q + 1.773 * cb
    return np.clip(np.stack([r, g, b], axis=-1), 0, 1)


def stroke_texture(rgb, strength=0.5):
    """沿结构张量方向做轻微拉丝，模拟笔触走向。"""
    lum = rgb[..., 0] * 0.2126 + rgb[..., 1] * 0.7152 + rgb[..., 2] * 0.0722
    gx = ndimage.sobel(lum, 1)
    gy = ndimage.sobel(lum, 0)
    theta = 0.5 * np.arctan2(2 * gx * gy, gx ** 2 - gy ** 2 + 1e-6)
    # 用两套固定方向的各向异性模糊近似方向场（够用且稳定）
    out = np.zeros_like(rgb)
    for angle, weight in ((0, 0.5), (math.pi / 4, 0.5)):
        out += anisotropic_blur(rgb, angle, weight)
    return np.clip(rgb + (out - rgb) * strength, 0, 1)


def anisotropic_blur(rgb, angle, weight, length=9):
    """沿指定角度堆叠平移求均值，形成方向性柔化。"""
    h, w = rgb.shape[:2]
    acc = np.zeros_like(rgb)
    n = 0
    for k in range(-length, length + 1):
        dy = int(round(k * math.sin(angle)))
        dx = int(round(k * math.cos(angle)))
        acc += np.roll(np.roll(rgb, dy, axis=0), dx, axis=1)
        n += 1
    return acc / n * weight * 2


def style_image(rgb, palette_rgb, radius=9, iterations=1, trace=None):
    """动画背景风格：保守降噪 → 色阶压缩 → 勾线 → 借色 → 还原曝光。"""

    def hf(a):
        g = a[..., 0] * 0.2126 + a[..., 1] * 0.7152 + a[..., 2] * 0.0722
        return float(np.abs(g - ndimage.uniform_filter(g, 3)).mean())

    out = rgb
    for _ in range(max(1, iterations)):
        out = kuwahara(out, radius)
    if trace is not None:
        trace.append(("kuwahara", hf(out)))
    out = flatten_tones(out, levels=9, strength=0.82)
    if trace is not None:
        trace.append(("flatten", hf(out)))
    out = ink_lines(out, 0.32, radius=6)
    if trace is not None:
        trace.append(("ink", hf(out)))
    out = harmonize(out, palette_rgb, 0.35)
    out = value_compression(out, contrast=0.95, lift=0.025, sat=0.92)
    if trace is not None:
        trace.append(("color", hf(out)))
    out = transfer_luminance(out, rgb)
    if trace is not None:
        trace.append(("luminance", hf(out)))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--output", required=True)
    ap.add_argument("--radius", type=int, default=6)
    ap.add_argument("--iterations", type=int, default=2)
    args = ap.parse_args()

    src = np.asarray(Image.open(args.input).convert("RGB"), dtype=np.float64) / 255.0
    atlas = Image.open(CHARS).convert("RGBA")
    arr = np.asarray(atlas, dtype=np.float64) / 255.0
    mask = arr[..., 3] > 0.6
    # 角色调色板：只用不透明像素，并排除接近纯黑/纯白的极端值
    pal = arr[..., :3][mask]
    lum = pal @ np.array([0.2126, 0.7152, 0.0722])
    pal = pal[(lum > 0.04) & (lum < 0.97)]

    styled = style_image(src, pal, args.radius, args.iterations, trace := [])
    for name, value in trace:
        print("  detail@%-10s %.3f" % (name, value))
    out_img = Image.fromarray((np.clip(styled, 0, 1) * 255).astype(np.uint8))
    out_img.filter(ImageFilter.SMOOTH)
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    out_img.save(args.output)

    # 客观度量：细节下降、饱和度、明度分布
    def hf_energy(a):
        g = np.asarray(Image.fromarray((a * 255).astype(np.uint8)).convert("L"), dtype=np.float64)
        return float(np.abs(g - ndimage.uniform_filter(g, 3)).mean())

    def saturation(a):
        mx = a.max(axis=-1)
        mn = a.min(axis=-1)
        return float(np.mean((mx - mn) / np.maximum(mx, 1e-6)))

    print("PAINT_STYLE_DONE", args.output)
    print("high-freq energy: %.3f -> %.3f (%.0f%% 细节)" % (hf_energy(src), hf_energy(styled), 100 * hf_energy(styled) / max(hf_energy(src), 1e-6)))
    print("saturation: %.3f -> %.3f" % (saturation(src), saturation(styled)))
    print("luminance mean: %.3f -> %.3f, p5 %.3f -> %.3f, p95 %.3f -> %.3f" % (
        src.mean(), styled.mean(),
        np.percentile(src, 5), np.percentile(styled, 5),
        np.percentile(src, 95), np.percentile(styled, 95)))


if __name__ == "__main__":
    main()
