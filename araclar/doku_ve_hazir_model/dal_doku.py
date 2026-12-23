"""Compose a spruce branch atlas (left: needles, right: matching snow pads) from the CC0 fir_tree_01 twig scan."""
import numpy as np
from scipy import ndimage
from ortak import *
from uretilen import fbm, smooth, u8, normal_map

T = f"{RAW}/tree/fir_tree_01_twig"
rgb = Image.open(T + "_diff_2k.png").convert("RGB")
al = Image.open(T + "_alpha_2k.png").convert("L")
full = rgb.convert("RGBA"); full.putalpha(al)
# cut the individual sprigs out of the atlas (stem at the bottom of each)
lab, n = ndimage.label(ndimage.binary_dilation(np.asarray(al) > 100, iterations=5))
sprigs = []
for k, sl in enumerate(ndimage.find_objects(lab), 1):
    h, w = sl[0].stop - sl[0].start, sl[1].stop - sl[1].start
    if h > 150 and w > 90 and h < 1000 and sl[1].start > 320 and sl[0].start < 1350:
        box = (sl[1].start, sl[0].start, sl[1].stop, sl[0].stop)
        piece = full.crop(box)
        piece.putalpha(Image.fromarray((np.asarray(piece.getchannel("A")) * (lab[sl] == k)).astype(np.uint8)))
        sprigs.append(piece)
print("sprigs", len(sprigs))

N = 1024
rng = np.random.default_rng(12)
branch = Image.new("RGBA", (N, N), (0, 0, 0, 0))
axes = []
def put(x, y, ang, length, shade):
    """paste a sprig with its stem at (x,y), pointing at ang degrees from straight up (+ = right)"""
    s = sprigs[rng.integers(len(sprigs))]
    k = length / s.height
    s = s.resize((max(2, int(s.width * k)), max(2, int(length))), Image.LANCZOS)
    a = np.asarray(s, np.float32).copy(); a[..., :3] *= shade
    s = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    canvas = Image.new("RGBA", (s.width * 2 + 4, s.height * 2 + 4), (0, 0, 0, 0))
    cx, cy = canvas.width // 2, canvas.height // 2
    canvas.alpha_composite(s, (cx - s.width // 2, cy - s.height))
    canvas = canvas.rotate(-ang, resample=Image.BICUBIC)
    layer = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    layer.paste(canvas, (int(x - cx), int(y - cy)))
    branch.alpha_composite(layer)
    r = np.radians(ang)
    axes.append((x, y, x + np.sin(r) * length, y - np.cos(r) * length, length))

# side shoots along a central stem, longest near the base; drawn back to front
ys = np.linspace(960, 250, 9)
for i, y in enumerate(ys):
    L = 470 * (1 - i / 11.5)
    for side in (-1, 1):
        put(N / 2 + side * 6, y + rng.uniform(-25, 25), side * rng.uniform(48, 68), L * rng.uniform(0.85, 1.05), rng.uniform(0.55, 0.8))
for i, y in enumerate(ys[:-1]):
    for side in (-1, 1):
        put(N / 2 + side * 4, y - 40, side * rng.uniform(20, 42), 330 * (1 - i / 13), rng.uniform(0.75, 1.0))
for y, L in ((1020, 380), (820, 360), (620, 340), (460, 360)):
    put(N / 2, y, rng.uniform(-4, 4), L, 0.95)
d = ImageDraw.Draw(branch)
d.line([(N / 2, N - 1), (N / 2 + 4, 560), (N / 2, 150)], fill=(48, 36, 24, 255), width=8)

a = np.asarray(branch, np.float32) / 255
needles, na = a[..., :3], a[..., 3]
lum = needles.mean(-1, keepdims=True)
needles = (lum + (needles - lum) * 0.7) * np.array([0.82, 0.9, 0.92])     # cold winter green

# snow pads: soft clumps along the shoot axes
yy, xx = np.mgrid[0:N, 0:N].astype(np.float32)
wx = (fbm(N, N, 46, 4, 201) - 0.5) * 46; wy = (fbm(N, N, 46, 4, 202) - 0.5) * 46
field = np.zeros((N, N), np.float32)
def blob(px, py, r):
    x0, x1 = max(0, int(px - r * 2)), min(N, int(px + r * 2)); y0, y1 = max(0, int(py - r * 2)), min(N, int(py + r * 2))
    if x1 <= x0 or y1 <= y0: return
    d2 = (xx[y0:y1, x0:x1] + wx[y0:y1, x0:x1] - px) ** 2 + (yy[y0:y1, x0:x1] + wy[y0:y1, x0:x1] - py) ** 2
    field[y0:y1, x0:x1] = np.maximum(field[y0:y1, x0:x1], np.clip(1 - d2 / (r * r), 0, 1))
for x0, y0, x1, y1, L in axes:
    for t in np.arange(0.05, 0.86, 0.09):
        if rng.random() < 0.8:
            blob(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, L * rng.uniform(0.062, 0.112) * (1 - 0.45 * t))
for t in np.linspace(0, 1, 16):
    blob(N / 2, 1000 - 720 * t, 48 * (1 - 0.5 * t))
support = smooth(0.02, 0.25, ndimage.gaussian_filter(na, 9))
fine = fbm(N, N, 9, 3, 203)
sa = smooth(0.07, 0.30, field + (fine - 0.5) * 0.35) * support
height = np.sqrt(np.clip(ndimage.gaussian_filter(field, 5), 0, 1)) * sa
snow = np.array([0.80, 0.84, 0.90]) * (0.80 + 0.22 * height + 0.10 * (fine - 0.5))[..., None]

def bleed(col, alpha):
    solid = alpha > 0.3
    idx = ndimage.distance_transform_edt(~solid, return_distances=False, return_indices=True)
    return col[idx[0], idx[1]]
atlas = np.zeros((N, N * 2, 4), np.float32)
atlas[:, :N, :3] = bleed(needles, na); atlas[:, :N, 3] = na
atlas[:, N:, :3] = bleed(snow, sa); atlas[:, N:, 3] = sa
d_ = f"{RAW}/tree"
Image.fromarray(u8(atlas), "RGBA").save(d_ + "/dal_atlas.png", optimize=True)
h = np.zeros((N, N * 2), np.float32)
h[:, :N] = ndimage.gaussian_filter(na, 1.5) * 2
h[:, N:] = height * 30 + fine * sa * 2.5
normal_map(h, False).save(d_ + "/dal_normal.jpg", quality=92, subsampling=0)
# bark at 1K for the trunks
for nm in ("renk", "normal", "arm"):
    Image.open(f"{PROJE}/dokular/agac_kabuk/{nm}.jpg").resize((1024, 1024), Image.LANCZOS).save(f"{d_}/kabuk_{nm}.jpg", quality=90)
prev = Image.new("RGBA", (N * 2, N), (90, 100, 115, 255))
L_ = Image.fromarray(u8(atlas[:, :N]), "RGBA"); R_ = Image.fromarray(u8(atlas[:, N:]), "RGBA")
prev.alpha_composite(L_, (0, 0)); prev.alpha_composite(L_, (N, 0)); prev.alpha_composite(R_, (N, 0))
prev.convert("RGB").resize((1200, 600)).save(ONIZLEME + "/dal.png")
