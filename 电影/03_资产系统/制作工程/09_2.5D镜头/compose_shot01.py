"""配送站对白镜头 01：2.5D 电影化合成。

技术要点
- 角色：已验证的 周砚-蒙皮 图集 + 脸部补丁（眨眼 / 六口型）注册沿用旧工程，
  整体做网格形变（呼吸、重心、头部微动），不做重新建模。
- 背景：配送站空场，独立深度层，随镜头缩放较小、带景深模糊，形成视差。
- 镜头：缓推 + 手持微抖 + 极轻滚转，有起势和收势，不是匀速平移。
- 后期：分层景深、边缘光包裹、暗角、颗粒、径向色差、冷调分离。
- 口型：从 B 声线 WAV 的能量包络与频谱重心逐帧推导，不依赖外部对齐工具。

运行：
    python compose_shot01.py            # 全片 144 帧
    python compose_shot01.py --probe    # 只出 4 张检查帧
"""

import argparse
import json
import math
import multiprocessing as mp
import os
import time
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[4]
FILM_ASSETS = ROOT / "电影" / "03_资产系统" / "制作工程"
REMAKE = ROOT / "电影" / "06_生成与后期" / "EP01-全片重制"
SRC = REMAKE / "素材"
LAY = REMAKE / "动画工程" / "角色图层"
PLATE_PAINTED = FILM_ASSETS / "03_场景" / "配送站" / "配送站_空场_手绘.png"
PLATE_REAL = FILM_ASSETS / "03_场景" / "配送站" / "配送站_空场.png"
# 风格开关：realistic 用写实背景板（当前定稿），painted 用重绘背景
STYLE = "realistic"
PLATE = PLATE_REAL if STYLE == "realistic" else (PLATE_PAINTED if PLATE_PAINTED.exists() else PLATE_REAL)
VOICE = FILM_ASSETS / "05_配音" / "周砚_B" / "配送站_对白_6秒.wav"
OUT = FILM_ASSETS / "09_2.5D镜头"
FRAMES = OUT / "frames_shot01"

W, H = 1920, 1080
FPS = 24
DURATION = 6.0
NFRAMES = int(round(FPS * DURATION))

# 图集原始尺寸（脸部注册与形变场都以它为准）
ATLAS_SIZE = (1672, 941)
LEGACY_W, LEGACY_H = ATLAS_SIZE
FRAMING = {
    "top_frac": 0.065,      # 头顶留白
    "height_frac": 0.845,   # 人物在画面中的高度占比
    "center_x_frac": 0.615, # 人物水平中心（偏右，给左侧留环境与视线空间）
}


def figure_bbox(img):
    a = np.asarray(img)[:, :, 3]
    ys, xs = np.where(a > 20)
    return int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())


def placement(bbox):
    x0, y0, x1, y1 = bbox
    fig_h = y1 - y0
    fig_w = x1 - x0
    scale = (H * FRAMING["height_frac"]) / fig_h
    target_top = H * FRAMING["top_frac"]
    target_cx = W * FRAMING["center_x_frac"]
    tx = target_cx - (x0 + fig_w / 2) * scale
    ty = target_top - y0 * scale
    return scale, tx, ty
FACE_SRC = np.array([[109, 259, 1], [207, 245, 1], [177, 341, 1]], float)
FACE_DST = np.array([[763, 345], [873, 327], [845, 442]], float)
MOUTH_OFFSET = (177 - 42, 341 - 30)


def load_rgba(path):
    return Image.open(path).convert("RGBA")


def ease(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def ease_io_cubic(t):
    t = min(1.0, max(0.0, t))
    return 4 * t ** 3 if t < 0.5 else 1 - (-2 * t + 2) ** 3 / 2


def lerp(a, b, t):
    return a + (b - a) * t


# ---------------------------------------------------------------- 音频


def read_wav_mono(path):
    with wave.open(str(path), "rb") as wf:
        ch, sr, n = wf.getnchannels(), wf.getframerate(), wf.getnframes()
        raw = wf.readframes(n)
    data = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    if ch > 1:
        data = data.reshape(-1, ch).mean(axis=1)
    return data, sr


def audio_features(data, sr):
    """逐帧 RMS、频谱重心与频谱通量，返回长度 NFRAMES 的数组。"""
    hop = int(round(sr / FPS))
    win = 2048
    rms, centroid, flux = [], [], []
    window = np.hanning(win)
    freqs = np.fft.rfftfreq(win, d=1 / sr)
    prev_spec = None
    for i in range(NFRAMES):
        start = max(0, i * hop - win // 2)
        seg = data[start:start + win]
        if seg.size < win:
            seg = np.pad(seg, (0, win - seg.size))
        rms.append(float(np.sqrt((seg ** 2).mean())))
        spec = np.abs(np.fft.rfft(seg * window))
        total = spec.sum()
        centroid.append(float((spec * freqs).sum() / total) if total > 1e-6 else 0.0)
        if prev_spec is None:
            flux.append(0.0)
        else:
            flux.append(float(np.abs(spec - prev_spec).sum() / (total + 1e-6)))
        prev_spec = spec
    return np.array(rms), np.array(centroid), np.array(flux)


def mouth_curve(rms, centroid, flux):
    """口型推导：绝对能量分档 + 频谱通量标记辅音 + 保持型平滑。

    0 闭 1 小 2 张 3 扁 wide 4 圆 round 5 紧
    """
    p = np.percentile(rms, [30, 58, 78, 93])
    quiet, soft, mid, loud = p
    idx = np.zeros(len(rms), dtype=int)
    for i, r in enumerate(rms):
        if r < quiet * 0.55:
            idx[i] = 0
        elif r < quiet:
            idx[i] = 1
        elif r < soft:
            idx[i] = 2
        elif r < mid:
            idx[i] = 4 if centroid[i] < 1150 else 2
        elif r < loud:
            idx[i] = 4 if centroid[i] < 1150 else 3
        else:
            idx[i] = 3
    # 频谱突变处放一个"小口"帧，模拟辅音的闭合与爆破
    fthr = float(np.percentile(flux, 82))
    for i in range(1, len(idx) - 1):
        if flux[i] > fthr and idx[i] >= 2:
            idx[i] = 1
    # 保持：单帧孤立变化并入相邻，避免口型抖动
    for _ in range(2):
        for i in range(1, len(idx) - 1):
            if idx[i - 1] == idx[i + 1] != idx[i]:
                idx[i] = idx[i - 1]
    # 结尾与开头收口
    idx[0] = 0
    idx[-1] = 0
    return idx


# ---------------------------------------------------------------- 角色


def apply_face(atlas, head_neutral, head_blink, expressive, expr_w, mouths, mouth_idx, blink_w):
    tex = atlas.copy()

    def _paint_patch(source, weight):
        if source is None or weight <= 0.005:
            return
        mask = Image.new("L", head_neutral.size, 0)
        md = ImageDraw.Draw(mask)
        md.polygon([(68, 238), (90, 227), (132, 238), (145, 251), (142, 278), (108, 286), (77, 273)], fill=255)
        md.polygon([(150, 229), (180, 209), (234, 199), (250, 215), (242, 252), (221, 269), (177, 270), (151, 254)], fill=255)
        mask = mask.filter(ImageFilter.GaussianBlur(4))
        if weight < 0.999:
            mask = mask.point(lambda v: int(v * weight))
        patch = source.copy()
        patch.putalpha(Image.composite(patch.getchannel("A"), Image.new("L", mask.size, 0), mask))
        tex.alpha_composite(patch.transform(tex.size, Image.AFFINE, affine_for(tex.size, patch.size)))

    _paint_patch(expressive, expr_w)
    _paint_patch(head_blink, blink_w)

    if mouth_idx > 0:
        m = mouths[mouth_idx].resize((84, 60), Image.LANCZOS)
        pos = face_transform() @ np.array([MOUTH_OFFSET[0], MOUTH_OFFSET[1], 1.0])
        tex.alpha_composite(m, (int(round(pos[0])), int(round(pos[1]))))
    return tex


_FACE_M = None


def face_transform():
    global _FACE_M
    if _FACE_M is None:
        m = np.eye(3)
        m[:2, :] = np.linalg.solve(FACE_SRC, FACE_DST).T
        _FACE_M = m
    return _FACE_M


def affine_for(canvas_size, patch_size):
    """把 face_m 换算成 PIL AFFINE 需要的 6 元组（作用于整张补丁）。"""
    m = face_transform()
    # PIL AFFINE 的系数是输出->输入的逆变换
    inv = np.linalg.inv(m)
    return (inv[0, 0], inv[0, 1], inv[0, 2], inv[1, 0], inv[1, 1], inv[1, 2])


def warp_mesh(img, disp_fn, nx=40, ny=28):
    """按四边形网格做平滑形变。"""
    w, h = img.size
    xs = np.linspace(0, w, nx + 1)
    ys = np.linspace(0, h, ny + 1)
    gx, gy = np.meshgrid(xs, ys)
    px, py = disp_fn(gx.copy(), gy.copy())
    mesh = []
    for j in range(ny):
        for i in range(nx):
            src = (int(xs[i]), int(ys[j]), int(xs[i + 1]), int(ys[j + 1]))
            # PIL 的 QUAD 顶点顺序：左上、左下、右下、右上（各 2 个浮点数，共 8 个）
            quad = (
                float(px[j, i]), float(py[j, i]),
                float(px[j + 1, i]), float(py[j + 1, i]),
                float(px[j + 1, i + 1]), float(py[j + 1, i + 1]),
                float(px[j, i + 1]), float(py[j, i + 1]),
            )
            mesh.append((src, quad))
    return img.transform(img.size, Image.MESH, mesh, Image.BICUBIC)


# ---------------------------------------------------------------- 运镜


def camera_state(frame):
    t = frame / NFRAMES
    # 缓推：前 1.2 秒起势慢，中段匀速，最后 0.8 秒收住
    if t < 0.2:
        z = lerp(1.020, 1.004, ease(t / 0.2))
    elif t < 0.85:
        z = lerp(1.004, 0.986, ease_io_cubic((t - 0.2) / 0.65))
    else:
        z = lerp(0.986, 0.994, ease((t - 0.85) / 0.15))
    # 手持：两个不同频率的低幅噪声，避免机械感
    n1 = math.sin(t * 2 * math.pi * 0.7 + 1.3) * 0.6 + math.sin(t * 2 * math.pi * 1.9 + 0.4) * 0.25
    n2 = math.sin(t * 2 * math.pi * 0.5 + 2.1) * 0.5 + math.sin(t * 2 * math.pi * 1.4 + 0.9) * 0.3
    dx = n1 * 3.0
    dy = n2 * 2.2
    roll = n2 * 0.10
    return {"zoom": z, "dx": dx, "dy": dy, "roll": roll}


def apply_camera(img, cam, depth):
    """depth 越小越远：位移和缩放按深度衰减，形成视差。"""
    w, h = img.size
    s = 1 + (cam["zoom"] - 1) * depth
    ox = cam["dx"] * depth
    oy = cam["dy"] * depth
    rot = cam["roll"] * depth
    # 以画面中心为轴缩放 + 平移 + 微旋
    cx, cy = w / 2, h / 2
    m = (
        np.array([[1, 0, cx], [0, 1, cy], [0, 0, 1]], float)
        @ np.array([[math.cos(math.radians(rot)), -math.sin(math.radians(rot)), 0],
                    [math.sin(math.radians(rot)), math.cos(math.radians(rot)), 0], [0, 0, 1]], float)
        @ np.array([[s, 0, 0], [0, s, 0], [0, 0, 1]], float)
        @ np.array([[1, 0, -cx], [0, 1, -cy], [0, 0, 1]], float)
        @ np.array([[1, 0, -ox], [0, 1, -oy], [0, 0, 1]], float)
    )
    inv = np.linalg.inv(m)
    return img.transform((w, h), Image.AFFINE, tuple(inv[:2].ravel()), Image.BICUBIC)


# ---------------------------------------------------------------- 后期


def grade(arr):
    """冷调分离：阴影压向青蓝，高光留一点暖，整体拉 S 曲线。"""
    x = np.clip(arr, 0, 1)
    lum = x[..., 0] * 0.2126 + x[..., 1] * 0.7152 + x[..., 2] * 0.0722
    shadow = np.clip(1.0 - lum * 1.9, 0, 1)[..., None]
    high = np.clip((lum - 0.55) * 2.2, 0, 1)[..., None]
    tint = np.array([0.92, 1.0, 1.06], np.float32)
    warm = np.array([1.05, 1.0, 0.95], np.float32)
    out = x * (1 + shadow * (tint - 1) * 0.55 + high * (warm - 1) * 0.35)
    out = np.clip(out, 0, 1)
    out = out * 0.94 + 0.03
    return np.clip(out, 0, 1)


def add_grain(arr, seed):
    rng = np.random.default_rng(seed)
    n = rng.normal(0, 1, arr.shape[:2]).astype(np.float32)
    n = n * 0.016
    return np.clip(arr + n[..., None], 0, 1)


def vignette(arr, strength=0.34):
    h, w = arr.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    cx, cy = w / 2, h / 2
    r = np.sqrt(((xx - cx) / cx) ** 2 + ((yy - cy) / cy) ** 2) / math.sqrt(2)
    v = np.clip(1 - strength * (r ** 2.1), 0, 1)[..., None]
    return arr * v


def chromatic(arr, amount=0.7):
    out = arr.copy()
    ch_r = Image.fromarray((arr[..., 0] * 255).astype(np.uint8))
    ch_b = Image.fromarray((arr[..., 2] * 255).astype(np.uint8))
    w, h = ch_r.size
    ch_r = ch_r.transform((w, h), Image.AFFINE, (1, 0, -amount / w, 0, 1, 0), Image.BILINEAR)
    ch_b = ch_b.transform((w, h), Image.AFFINE, (1, 0, amount / w, 0, 1, 0), Image.BILINEAR)
    out[..., 0] = np.asarray(ch_r, dtype=np.float32) / 255
    out[..., 2] = np.asarray(ch_b, dtype=np.float32) / 255
    return out


_PAPER = {}


def subject_key(rgb, strength=0.12, lift=1.06, from_right=False):
    """人物主光：左上（或右上）方向的软光渐变，让主体亮度和背景拉平。"""
    h, w = rgb.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    nx = xx / max(w - 1, 1)
    ny = yy / max(h - 1, 1)
    if from_right:
        grad = np.clip(0.55 + 0.45 * (nx - 0.15), 0, 1) * np.clip(1.15 - ny * 0.75, 0, 1)
    else:
        grad = np.clip(0.55 + 0.45 * (1 - nx - 0.15), 0, 1) * np.clip(1.15 - ny * 0.75, 0, 1)
    lit = rgb * lift * (1.0 + grad[..., None] * strength)
    return np.clip(lit, 0, 1)


def backlight(comp, cx, cy, radius, color=(1.0, 0.88, 0.72), strength=0.10):
    """背景径向光晕：给人物剪影一个亮底，夜戏不糊成一团。"""
    h, w = comp.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    r = np.hypot((xx - cx) / radius, (yy - cy) / (radius * 0.85))
    g = np.exp(-(r ** 1.6))
    return np.clip(comp + g[..., None] * np.array(color) * strength, 0, 1)


def rim_light(rgb, alpha, color=(0.80, 0.92, 1.0), strength=0.42, width=6):
    """轮廓光：在人物边缘加一条冷色高光，把主体从背景里抬出来。"""
    a_img = Image.fromarray((np.clip(alpha, 0, 1) * 255).astype(np.uint8))
    grown = np.asarray(a_img.filter(ImageFilter.MaxFilter(width if width % 2 else width + 1)), dtype=np.float32) / 255
    ring = np.clip(grown - alpha, 0, 1) * alpha.clip(0, 1) ** 0.0
    ring = np.clip(ring, 0, 1)
    # 只保留左上方来光，避免整圈发光像贴纸
    h, w = ring.shape
    yy, xx = np.mgrid[0:h, 0:w]
    dir_w = np.clip(1.0 - (xx / w) * 0.55 - (yy / h) * 0.45, 0.15, 1.0)
    ring = ring * dir_w
    soft = np.asarray(
        Image.fromarray((ring * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.6)),
        dtype=np.float32,
    ) / 255
    return np.clip(rgb + soft[..., None] * np.array(color) * strength, 0, 1)


def paper_field(shape, seed=11):
    """纸纹：三层低频噪声，人物与背景共用同一张纸。"""
    key = (shape, seed)
    if key in _PAPER:
        return _PAPER[key]
    h, w = shape
    rng = np.random.default_rng(seed)
    acc = np.zeros((h, w), np.float32)
    amp = 1.0
    for div in (6, 14, 34):
        small = rng.normal(0, 1, (max(2, h // div), max(2, w // div))).astype(np.float32)
        up = np.asarray(
            Image.fromarray(small).resize((w, h), Image.BICUBIC), dtype=np.float32
        )
        up = up / (up.std() + 1e-6)
        acc += up * amp
        amp *= 0.6
    acc = acc / (acc.std() + 1e-6)
    _PAPER[key] = acc
    return acc


def apply_paper(arr, strength=0.035):
    tex = paper_field(arr.shape[:2])
    return np.clip(arr * (1.0 + tex[..., None] * strength), 0, 1)


def bloom(arr, thresh=0.78, radius=18, strength=0.28):
    lum = arr[..., 0] * 0.2126 + arr[..., 1] * 0.7152 + arr[..., 2] * 0.0722
    hi = np.clip(lum - thresh, 0, 1)
    img = Image.fromarray((hi * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(radius))
    hb = np.asarray(img, dtype=np.float32) / 255
    return np.clip(arr + hb[..., None] * strength, 0, 1)


def light_wrap(char_rgb, char_a, bg_rgb, radius=26, strength=0.20):
    """把背景的模糊光渗到角色边缘，减少抠图贴片感。"""
    a_img = Image.fromarray((char_a * 255).astype(np.uint8))
    edge = a_img.filter(ImageFilter.GaussianBlur(radius))
    edge = np.asarray(edge, dtype=np.float32) / 255
    ring = np.clip(edge * (1 - char_a), 0, 1)[..., None]
    bg_blur = np.asarray(
        Image.fromarray((bg_rgb * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(radius)),
        dtype=np.float32,
    ) / 255
    return np.clip(char_rgb + ring * bg_blur * strength, 0, 1)


# ---------------------------------------------------------------- 主流程


def build_assets():
    atlas = load_rgba(SRC / "周砚-蒙皮.png").resize((LEGACY_W, LEGACY_H), Image.LANCZOS)
    head_neutral = load_rgba(LAY / "head_neutral.png")
    head_blink = load_rgba(LAY / "head_blink.png").resize(head_neutral.size, Image.LANCZOS)
    expr = load_rgba(LAY / "head_wary.png").resize(head_neutral.size, Image.LANCZOS)
    mouths = [load_rgba(LAY / f"mouth_{i}.png") for i in range(6)]
    plate = load_rgba(PLATE)
    return dict(atlas=atlas, head=head_neutral, blink=head_blink, expr=expr, mouths=mouths, plate=plate)


def smoothstep(a, b, x):
    if b <= a:
        return 1.0 if x >= b else 0.0
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


BLINK_CENTERS = (45, 104)
EXPR_RANGE = (84, 110)


def expression_weight(frame):
    """表情不是硬切：4 帧淡入、6 帧淡出。"""
    a, b = EXPR_RANGE
    return smoothstep(a, a + 4, frame) * (1 - smoothstep(b - 6, b, frame))


def blink_weight(frame):
    """眨眼用 3 帧过渡：半闭、全闭、半闭，避免单帧闪跳。"""
    w = 0.0
    for c in BLINK_CENTERS:
        d = abs(frame - c)
        if d <= 1:
            w = max(w, 1.0 - 0.45 * d)
    return w


def render_frame(frame, assets, mouth_idx, blink_w, cam, expr_w=0.0, debug=False):
    atlas = assets["atlas"]
    tex = apply_face(
        atlas,
        assets["head"],
        assets["blink"],
        assets["expr"],
        expr_w,
        assets["mouths"],
        mouth_idx,
        blink_w,
    )

    t = frame / NFRAMES
    breath = 1.15 * math.sin(2 * math.pi * t / 2.9)
    sway = 1.35 * math.sin(2 * math.pi * t / 5.4 + 0.7)
    nod = 0.55 * math.sin(2 * math.pi * t / 3.7 + 1.9)
    head_cx, head_cy = 818.0, 392.0

    def disp(gx, gy):
        # 呼吸：胸腹区域纵向挤压
        chest = np.clip(1 - (gy - 620) / 260, 0, 1) * np.clip((gx - 400) / 200, 0, 1) * np.clip((1 - (gx - 1300) / 250), 0, 1)
        # 头部权重：以头部中心为界，向上为 1，向下 180px 内衰减
        head_w = np.clip(1 - (gy - head_cy) / 190, 0, 1) * np.clip(1 - np.abs(gx - head_cx) / 340, 0, 1)
        head_w = np.clip(head_w, 0, 1)
        theta = math.radians(nod + sway * 0.45)
        dx0, dy0 = gx - head_cx, gy - head_cy
        rx = math.cos(theta) * dx0 - math.sin(theta) * dy0 - dx0
        ry = math.sin(theta) * dx0 + math.cos(theta) * dy0 - dy0
        out_x = gx + head_w * rx + sway * 0.9
        out_y = gy + head_w * ry - breath * chest
        return out_x, out_y

    warped = warp_mesh(tex, disp)

    # 角色入画：按真实轮廓缩放入画，保留头顶空间
    bbox = figure_bbox(tex)
    scale, tx, ty = placement(bbox)
    canvas_char = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    small = warped.resize((int(warped.width * scale), int(warped.height * scale)), Image.LANCZOS)
    canvas_char.alpha_composite(small, (int(round(tx)), int(round(ty))))

    # 背景层：填满画幅 + 景深模糊 + 独立视差
    plate = assets["plate"].convert("RGB")
    pr = plate.resize((int(W * 1.06), int(H * 1.06)), Image.LANCZOS)
    pr = pr.crop(((pr.width - W) // 2, (pr.height - H) // 2, (pr.width - W) // 2 + W, (pr.height - H) // 2 + H))
    pr = pr.filter(ImageFilter.GaussianBlur(2.6))
    bg_cam = apply_camera(pr, cam, 0.35)
    bg = np.asarray(bg_cam, dtype=np.float32) / 255

    # 角色层：轻微景深（近处反而略虚，模拟浅景深落在脸部）
    canvas_char = apply_camera(canvas_char, cam, 1.0)
    char_arr = np.asarray(canvas_char, dtype=np.float32) / 255
    char_rgb = char_arr[..., :3]
    char_a = char_arr[..., 3:4]

    char_rgb = light_wrap(char_rgb, char_a[..., 0], bg)
    comp = char_rgb * char_a + bg * (1 - char_a)
    comp = bloom(comp)
    comp = vignette(comp)
    comp = grade(comp)
    comp = chromatic(comp, 0.8)
    comp = add_grain(comp, 1000 + frame)
    out = (np.clip(comp, 0, 1) * 255).astype(np.uint8)
    if debug:
        return out, char_a[..., 0]
    return out


_WORKER = {}


def _init_worker():
    """每个子进程只加载一次素材，之后连续渲染多帧。"""
    _WORKER["assets"] = build_assets()
    data, sr = read_wav_mono(VOICE)
    rms, centroid, flux = audio_features(data, sr)
    _WORKER["mouths"] = mouth_curve(rms, centroid, flux)


def _render_one(frame):
    assets = _WORKER["assets"]
    mouths = _WORKER["mouths"]
    arr = render_frame(
        frame,
        assets,
        int(mouths[frame]),
        blink_weight(frame),
        camera_state(frame),
        expr_w=expression_weight(frame),
    )
    Image.fromarray(arr).save(FRAMES / ("f%04d.png" % frame))
    return frame


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--probe", action="store_true")
    ap.add_argument("--start", type=int, default=0)
    ap.add_argument("--end", type=int, default=NFRAMES)
    ap.add_argument("--workers", type=int, default=0, help="并行进程数，0 表示自动")
    args = ap.parse_args()

    FRAMES.mkdir(parents=True, exist_ok=True)

    data, sr = read_wav_mono(VOICE)
    rms, centroid, flux = audio_features(data, sr)
    mouths = mouth_curve(rms, centroid, flux)

    meta = {
        "fps": FPS,
        "frames": NFRAMES,
        "size": [W, H],
        "style": STYLE,
        "voice": str(VOICE),
        "mouth_sequence": mouths.tolist(),
        "blink_frames": list(BLINK_CENTERS),
        "rms_peak": float(rms.max()),
        "speaking_ratio": float((mouths > 0).mean()),
        "mouth_variety": {int(k): int(v) for k, v in zip(*np.unique(mouths, return_counts=True))},
    }
    (OUT / "shot01_meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")

    if args.probe:
        assets = build_assets()
        for frame in (0, 40, 88, 143):
            arr = render_frame(frame, assets, int(mouths[frame]), blink_weight(frame), camera_state(frame), expression_weight(frame))
            Image.fromarray(arr).save(OUT / ("probe_%03d.png" % frame))
            print("probe", frame, "done", flush=True)
        print("SHOT01_PROBE_DONE", OUT)
        return

    frames = list(range(args.start, args.end))
    workers = args.workers or max(1, min(6, (os.cpu_count() or 8) - 2))
    print(f"rendering {len(frames)} frames with {workers} workers", flush=True)
    t0 = time.time()
    with mp.Pool(processes=workers, initializer=_init_worker) as pool:
        done = 0
        for frame in pool.imap_unordered(_render_one, frames, chunksize=2):
            done += 1
            if done % 12 == 0:
                elapsed = time.time() - t0
                eta = elapsed / done * (len(frames) - done)
                print(f"  {done}/{len(frames)}  {elapsed:.0f}s elapsed, ~{eta:.0f}s left", flush=True)
    print(f"SHOT01_RENDER_DONE {OUT} in {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
