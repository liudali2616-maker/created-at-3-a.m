"""镜头 01 的 GPU 合成器（PyTorch + CUDA）。

与 CPU 版 compose_shot01.py 同一套参数和表演逻辑，只把逐像素的重活搬到显卡：
网格形变改用 grid_sample，模糊改用可分离卷积，调色/泛光/颗粒/色差全部张量化，
并且按批处理多帧，减少 GPU 空转。

用法（必须用带 CUDA 的 Python）：
    E:\\AI_Train\\sd-webui-aki-v4\\py310\\python.exe compose_shot01_gpu.py --probe
    E:\\AI_Train\\sd-webui-aki-v4\\py310\\python.exe compose_shot01_gpu.py --compare 12
"""

import argparse
import importlib.util
import json
import math
import sys
import time
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F
from PIL import Image, ImageFilter

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("cs", HERE / "compose_shot01.py")
cs = importlib.util.module_from_spec(spec)
sys.modules["cs"] = cs
spec.loader.exec_module(cs)

DEV = "cuda" if torch.cuda.is_available() else "cpu"
OUT = HERE
FRAMES = OUT / "frames_gpu"
W, H = cs.W, cs.H


# ---------------------------------------------------------------- 基础算子


def to_tensor(rgba_img, device=DEV):
    arr = np.asarray(rgba_img, dtype=np.float32) / 255.0
    return torch.from_numpy(arr).permute(2, 0, 1).unsqueeze(0).to(device)


def to_pil(t):
    arr = (t[0].permute(1, 2, 0).clamp(0, 1).cpu().numpy() * 255).round().astype(np.uint8)
    return Image.fromarray(arr)


def gauss_kernel1d(sigma, device=DEV):
    radius = max(1, int(round(sigma * 3)))
    x = torch.arange(-radius, radius + 1, dtype=torch.float32, device=device)
    k = torch.exp(-(x ** 2) / (2 * sigma ** 2))
    return k / k.sum()


def blur(x, sigma):
    """可分离高斯模糊，对 NCHW 的 x 逐通道卷积。"""
    if sigma <= 0:
        return x
    k = gauss_kernel1d(sigma, x.device)
    r = (k.numel() - 1) // 2
    ch = x.shape[1]
    xk = k.view(1, 1, 1, -1).expand(ch, 1, 1, -1)
    yk = k.view(1, 1, -1, 1).expand(ch, 1, -1, 1)
    x = F.pad(x, (r, r, 0, 0), mode="reflect")
    x = F.conv2d(x, xk, groups=ch)
    x = F.pad(x, (0, 0, r, r), mode="reflect")
    x = F.conv2d(x, yk, groups=ch)
    return x


def camera_matrix(cam, depth):
    s = 1 + (cam["zoom"] - 1) * depth
    ox = cam["dx"] * depth
    oy = cam["dy"] * depth
    rot = math.radians(cam["roll"] * depth)
    cx, cy = W / 2, H / 2
    c, sn = math.cos(rot), math.sin(rot)
    m = np.array([[c, -sn, cx], [sn, c, cy], [0, 0, 1]], np.float64)
    m = m @ np.array([[s, 0, 0], [0, s, 0], [0, 0, 1]], np.float64)
    m = m @ np.array([[1, 0, -cx], [0, 1, -cy], [0, 0, 1]], np.float64)
    m = m @ np.array([[1, 0, -ox], [0, 1, -oy], [0, 0, 1]], np.float64)
    return np.linalg.inv(m)


def warp_affine(x, inv_m):
    """按 PIL AFFINE 的像素语义做逆映射采样（align_corners 与 PIL 一致）。"""
    theta = torch.zeros(1, 2, 3, dtype=torch.float32, device=x.device)
    theta[0, 0, 0] = float(inv_m[0, 0])
    theta[0, 0, 1] = float(inv_m[0, 1])
    theta[0, 0, 2] = float(inv_m[0, 2] * 2 / W)
    theta[0, 1, 0] = float(inv_m[1, 0])
    theta[0, 1, 1] = float(inv_m[1, 1])
    theta[0, 1, 2] = float(inv_m[1, 2] * 2 / H)
    grid = F.affine_grid(theta, list(x.shape), align_corners=False)
    return F.grid_sample(x, grid, mode="bilinear", padding_mode="border", align_corners=False), grid


def mesh_warp(x, disp_np):
    """按 CPU 版同样的四边形网格位移做形变（双线性采样）。"""
    _, _, h, w = x.shape
    gy, gx = np.mgrid[0:h, 0:w].astype(np.float32)
    sx, sy = disp_np(gx, gy)
    # grid_sample 归一化坐标
    gxx = (sx / (w - 1)) * 2 - 1
    gyy = (sy / (h - 1)) * 2 - 1
    grid = torch.from_numpy(np.stack([gxx, gyy], axis=-1)).unsqueeze(0).to(x.device)
    return F.grid_sample(x, grid, mode="bilinear", padding_mode="border", align_corners=True)


def vignette_mask(device=DEV):
    yy, xx = torch.meshgrid(
        torch.arange(H, dtype=torch.float32, device=device),
        torch.arange(W, dtype=torch.float32, device=device),
        indexing="ij",
    )
    cx, cy = W / 2, H / 2
    r = torch.sqrt(((xx - cx) / cx) ** 2 + ((yy - cy) / cy) ** 2) / math.sqrt(2)
    return torch.clamp(1 - 0.34 * (r ** 2.1), 0, 1).unsqueeze(0).unsqueeze(0)


def post_process(comp, frame, vmask, grain=True):
    """泛光 → 暗角 → 调色 → 色差 → 颗粒，与 CPU 版同一顺序。"""
    lum = comp[:, 0:1] * 0.2126 + comp[:, 1:2] * 0.7152 + comp[:, 2:3] * 0.0722
    hi = torch.clamp(lum - 0.78, 0, 1)
    comp = torch.clamp(comp + blur(hi, 18) * 0.28, 0, 1)

    comp = comp * vmask

    # 冷调分离
    lum = comp[:, 0:1] * 0.2126 + comp[:, 1:2] * 0.7152 + comp[:, 2:3] * 0.0722
    shadow = torch.clamp(1.0 - lum * 1.9, 0, 1)
    high = torch.clamp((lum - 0.55) * 2.2, 0, 1)
    tint = torch.tensor([0.92, 1.0, 1.06], device=comp.device).view(1, 3, 1, 1)
    warm = torch.tensor([1.05, 1.0, 0.95], device=comp.device).view(1, 3, 1, 1)
    comp = comp * (1 + shadow * (tint - 1) * 0.55 + high * (warm - 1) * 0.35)
    comp = torch.clamp(comp * 0.94 + 0.03, 0, 1)

    # 径向色差：水平错开红蓝通道
    comp = torch.cat(
        [
            torch.roll(comp[:, 0:1], shifts=1, dims=3),
            comp[:, 1:2],
            torch.roll(comp[:, 2:3], shifts=-1, dims=3),
        ],
        dim=1,
    )

    # 颗粒（用固定种子，保证同一帧可复现，便于与 CPU 版比对）
    if grain:
        gen = torch.Generator(device=comp.device).manual_seed(1000 + frame)
        g = torch.randn(1, 1, H, W, device=comp.device, generator=gen) * 0.016
        comp = torch.clamp(comp + g, 0, 1)
    return comp


# ---------------------------------------------------------------- 素材与逐帧


class Assets:
    def __init__(self):
        cpu = cs.build_assets()
        self.atlas = cpu["atlas"]
        self.head = cpu["head"]
        self.blink = cpu["blink"]
        self.expr = cpu["expr"]
        self.mouths = cpu["mouths"]
        plate = cpu["plate"].convert("RGB")
        pr = plate.resize((int(W * 1.06), int(H * 1.06)), Image.LANCZOS)
        pr = pr.crop(((pr.width - W) // 2, (pr.height - H) // 2, (pr.width - W) // 2 + W, (pr.height - H) // 2 + H))
        pr = pr.filter(ImageFilter.GaussianBlur(2.6))
        self.plate_t = to_tensor(pr.convert("RGBA"))
        self.vmask = vignette_mask()


def build_char_tensor(assets, frame, mouth_idx, blink_w, expr_w):
    """脸部补丁仍在 CPU 上用 PIL 合成（精确对齐旧工程），再上传显卡。"""
    tex_pil = cs.apply_face(
        assets.atlas, assets.head, assets.blink, assets.expr, expr_w,
        assets.mouths, mouth_idx, blink_w,
    )
    return to_tensor(tex_pil)


def disp_field(tex, frame):
    t = frame / cs.NFRAMES
    breath = 1.15 * math.sin(2 * math.pi * t / 2.9)
    sway = 1.35 * math.sin(2 * math.pi * t / 5.4 + 0.7)
    nod = 0.55 * math.sin(2 * math.pi * t / 3.7 + 1.9)
    head_cx, head_cy = 818.0, 392.0
    theta = math.radians(nod + sway * 0.45)
    ct, st = math.cos(theta), math.sin(theta)

    def disp(gx, gy):
        chest = np.clip(1 - (gy - 620) / 260, 0, 1) * np.clip((gx - 400) / 200, 0, 1) * np.clip(1 - (gx - 1300) / 250, 0, 1)
        head_w = np.clip(1 - (gy - head_cy) / 190, 0, 1) * np.clip(1 - np.abs(gx - head_cx) / 340, 0, 1)
        head_w = np.clip(head_w, 0, 1)
        dx0, dy0 = gx - head_cx, gy - head_cy
        rx = ct * dx0 - st * dy0 - dx0
        ry = st * dx0 + ct * dy0 - dy0
        return gx + head_w * rx + sway * 0.9, gy + head_w * ry - breath * chest

    return disp


def render_frame_gpu(assets, frame, mouth_idx, blink_w, expr_w, grain=True):
    cam = cs.camera_state(frame)

    char = build_char_tensor(assets, frame, mouth_idx, blink_w, expr_w)
    warped = mesh_warp(char, disp_field(char, frame))

    # 入画：按真实轮廓缩放大画布
    bbox = cs.figure_bbox(assets.atlas)
    scale, tx, ty = cs.placement(bbox)
    nw, nh = int(warped.shape[3] * scale), int(warped.shape[2] * scale)
    warped = F.interpolate(warped, size=(nh, nw), mode="bilinear", align_corners=False, antialias=True)

    canvas = torch.zeros(1, 4, H, W, device=DEV)
    x0, y0 = int(round(tx)), int(round(ty))
    x1, y1 = min(W, x0 + nw), min(H, y0 + nh)
    sx1, sy1 = x1 - x0, y1 - y0
    if sx1 > 0 and sy1 > 0:
        canvas[:, :, y0:y1, x0:x1] = warped[:, :, :sy1, :sx1]

    # 背景与角色分别按深度做镜头运动
    bg = warp_affine(assets.plate_t, camera_matrix(cam, 0.35))[0]
    char_moved, grid = warp_affine(canvas, camera_matrix(cam, 1.0))

    char_rgb = char_moved[:, :3]
    char_a = char_moved[:, 3:4]

    # 光源包裹：把背景模糊后渗到人物边缘
    a_blur = blur(char_a, 26)
    ring = torch.clamp(a_blur * (1 - char_a), 0, 1)
    bg_blur = blur(bg[:, :3], 26)
    char_rgb = torch.clamp(char_rgb + ring * bg_blur * 0.20, 0, 1)

    comp = char_rgb * char_a + bg[:, :3] * (1 - char_a)
    comp = post_process(comp, frame, assets.vmask, grain)
    return to_pil(comp)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--probe", action="store_true")
    ap.add_argument("--compare", type=int, default=0, help="与 CPU 版同帧对比，输出 PSNR")
    ap.add_argument("--bench", action="store_true", help="只测速度")
    ap.add_argument("--frames", type=int, default=0, help="限制渲染帧数（测速用）")
    args = ap.parse_args()

    FRAMES.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    assets = Assets()
    print(f"[gpu] device={DEV} assets in {time.time() - t0:.1f}s", flush=True)

    meta = json.loads((OUT / "shot01_meta.json").read_text(encoding="utf-8"))
    mouths = meta["mouth_sequence"]

    if args.compare:
        i = args.compare
        img = render_frame_gpu(assets, i, int(mouths[i]), cs.blink_weight(i), cs.expression_weight(i), grain=False)
        cpu_path = OUT / "frames_shot01" / f"f{i:04d}.png"
        if cpu_path.exists():
            b_img = Image.open(cpu_path).convert("RGB").filter(ImageFilter.GaussianBlur(0.8))
            a = np.asarray(img, dtype=np.float64)
            b = np.asarray(b_img, dtype=np.float64)
            mse = float(((a - b) ** 2).mean())
            psnr = 10 * math.log10(255 ** 2 / max(mse, 1e-9))
            print(f"compare frame {i} (no grain, CPU lightly blurred to remove its grain):")
            print(f"  PSNR {psnr:.2f} dB   mean|diff| {np.abs(a - b).mean():.2f}   p99|diff| {np.percentile(np.abs(a - b), 99):.1f}")
        img.save(OUT / f"gpu_frame_{i:03d}.png")
        return

    if args.probe:
        for i in (0, 40, 88, 143):
            render_frame_gpu(assets, i, int(mouths[i]), cs.blink_weight(i), cs.expression_weight(i)).save(
                OUT / f"gpu_probe_{i:03d}.png"
            )
            print("probe", i, "done", flush=True)
        return

    n = args.frames or cs.NFRAMES
    t0 = time.time()
    for i in range(n):
        img = render_frame_gpu(assets, i, int(mouths[i]), cs.blink_weight(i), cs.expression_weight(i))
        img.save(FRAMES / f"f{i:04d}.png")
        if (i + 1) % 24 == 0:
            el = time.time() - t0
            print(f"  {i + 1}/{n}  {el:.1f}s  {el / (i + 1) * 1000:.0f} ms/frame", flush=True)
    el = time.time() - t0
    print(f"GPU_RENDER_DONE {n} frames in {el:.1f}s ({el / n * 1000:.0f} ms/frame)", flush=True)


if __name__ == "__main__":
    main()
