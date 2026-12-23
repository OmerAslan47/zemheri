"""Procedural textures: kilims, straw, frost, window dirt, lace, decals, old paper.
Normals are OpenGL (+Y up). Deterministic (fixed seeds)."""
import sys, math
import numpy as np
from scipy import ndimage
from PIL import ImageFilter
from ortak import *

rng = np.random.default_rng(1994)

def out(ad):
    d = f"{PROJE}/dokular/{ad}"; os.makedirs(d, exist_ok=True); return d

def fbm(h, w, cell, octaves=4, seed=0):
    """periodic (tileable) value noise in 0..1; cell = base feature size in px"""
    r = np.random.default_rng(seed); acc = np.zeros((h, w), np.float32); amp = 1; tot = 0
    for o in range(octaves):
        c = max(cell / 2 ** o, 1.0)
        gh, gw = max(2, int(round(h / c))), max(2, int(round(w / c)))
        g = r.random((gh, gw)).astype(np.float32)
        z = ndimage.zoom(g, (h / gh, w / gw), order=3, mode="grid-wrap", grid_mode=True)
        acc += amp * z[:h, :w]; tot += amp; amp *= 0.55
    acc /= tot
    lo, hi = np.percentile(acc, (1, 99))
    return np.clip((acc - lo) / (hi - lo), 0, 1)

def u8(a): return (np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)
def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1); return t * t * (3 - 2 * t)

def normal_map(height_px, wrap=True):
    """height expressed in pixel units"""
    m = "wrap" if wrap else "nearest"
    dx = ndimage.sobel(height_px, 1, mode=m) / 8
    dr = ndimage.sobel(height_px, 0, mode=m) / 8
    n = np.dstack([-dx, dr, np.ones_like(dx)])
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return Image.fromarray(u8(n * 0.5 + 0.5))

def save_arm(d, ao, rough, metal=0.0):
    arm = np.dstack([ao, np.broadcast_to(rough, ao.shape), np.full(ao.shape, metal)])
    Image.fromarray(u8(arm)).save(f"{d}/arm.jpg", quality=90, subsampling=0)

def save_set(ad, color, height, rough, alpha=None, ao=None, wrap=False):
    d = out(ad)
    if alpha is None:
        Image.fromarray(u8(color)).save(f"{d}/renk.jpg", quality=92)
    else:
        rgb = color.copy()
        # bleed colour into transparent texels so mipmaps do not get dark fringes
        solid = alpha > 0.04
        if solid.any() and not solid.all():
            idx = ndimage.distance_transform_edt(~solid, return_distances=False, return_indices=True)
            rgb = rgb[idx[0], idx[1]]
        Image.fromarray(np.dstack([u8(rgb), u8(alpha)]), "RGBA").save(f"{d}/renk.png")
    normal_map(height, wrap).save(f"{d}/normal.jpg", quality=94, subsampling=0)
    save_arm(d, np.ones(height.shape) if ao is None else ao, rough)

# ---------------------------------------------------------------- kilim
MADDER = (0.50, 0.13, 0.10); INDIGO = (0.11, 0.17, 0.30); IVORY = (0.80, 0.73, 0.59)
OCHRE = (0.69, 0.48, 0.19); BROWN = (0.20, 0.12, 0.08); GREEN = (0.30, 0.40, 0.29); RUST = (0.63, 0.27, 0.12)
PAL = np.array([MADDER, INDIGO, IVORY, OCHRE, BROWN, GREEN, RUST], np.float32)
R_, I_, W_, O_, B_, G_, P_ = range(7)

def bitmap(rows):
    return np.array([[c == "#" for c in r] for r in rows])

HORN = bitmap([              # kocboynuzu (ram horn)
 ".####.....####.",
 "##..##...##..##",
 "#....#...#....#",
 "#.##.#...#.##.#",
 "#.##.##.##.##.#",
 "#..#..###..#..#",
 "##.....#.....##",
 ".###..###..###.",
 "...#########..."])
BELINDE = bitmap([           # elibelinde (hands on hips)
 "......#......",
 ".....###.....",
 "....#####....",
 ".....###.....",
 ".##...#...##.",
 "#..#.###.#..#",
 "#...#####...#",
 ".#...###...#.",
 "..#########..",
 "....#####....",
 "...#######...",
 "..#########..",
 ".###########."])
STAR = bitmap([
 "....#....",
 ".#.###.#.",
 "..#####..",
 ".###.###.",
 "###...###",
 ".###.###.",
 "..#####..",
 ".#.###.#.",
 "....#...."])
MUSKA = bitmap(["...#...", "..###..", ".##.##.", "##.#.##", "#######", ".#.#.#.", ".#.#.#."])

def stamp(g, bm, cy, cx, col, scale=1):
    b = np.kron(bm, np.ones((scale, scale), bool))
    h, w = b.shape; y0, x0 = cy - h // 2, cx - w // 2
    ys, xs = np.nonzero(b); ys = ys + y0; xs = xs + x0
    ok = (ys >= 0) & (ys < g.shape[0]) & (xs >= 0) & (xs < g.shape[1])
    g[ys[ok], xs[ok]] = col

def kilim_grid(W, H, runner):
    g = np.full((H, W), R_, np.int8)
    yy, xx = np.mgrid[0:H, 0:W]
    edge = np.minimum(np.minimum(xx, W - 1 - xx), np.minimum(yy, H - 1 - yy))
    s = 0.75 if runner else 1.0
    b0, b1, b2, b3, b4 = [int(v * s) for v in (4, 10, 30, 36, 40)]
    along = np.where(np.minimum(xx, W - 1 - xx) < np.minimum(yy, H - 1 - yy), yy, xx)
    g[edge < b0] = B_
    z = (edge >= b0) & (edge < b1)
    g[z] = W_; g[z & (((along % 10) < 5 + (edge - b0) - 3) & ((along % 10) >= 3 - (edge - b0)))] = R_ if not runner else I_
    z = (edge >= b1) & (edge < b2)
    g[z] = I_
    mid = (b1 + b2) // 2
    step = 20
    k = 0
    for y in range(mid, H - mid + 1, step):
        for x in (mid, W - 1 - mid):
            stamp(g, HORN.T if x == mid else HORN.T[:, ::-1], y, x, (O_, W_, P_)[k % 3]); k += 1
    nx = max(1, (W - 2 * b2) // step)
    for j in range(nx):
        x = int(b2 + (j + 0.5) * (W - 2 * b2) / nx)
        for y in (mid, H - 1 - mid):
            stamp(g, HORN if y == mid else HORN[::-1], y, x, (W_, O_, P_)[j % 3])
    z = (edge >= b2) & (edge < b3)
    g[z] = O_; g[z & (((along // 3) % 2) == 0)] = B_
    g[(edge >= b3) & (edge < b4)] = W_
    # field
    fx0, fx1, fy0, fy1 = b4, W - b4, b4, H - b4
    field = (xx >= fx0) & (xx < fx1) & (yy >= fy0) & (yy < fy1)
    g[field] = R_
    fw, fh = fx1 - fx0, fy1 - fy0
    n = 6 if runner else 3
    seg = fh / n
    cx = W / 2 - 0.5
    for i in range(n):
        cy = fy0 + seg * (i + 0.5)
        ax, ay = fw * 0.47, seg * 0.53
        # stepped diamond: quantise coordinates into 3-cell steps (slit-weave look)
        qx = (np.abs(xx - cx) // 3) * 3; qy = (np.abs(yy - cy) // 3) * 3
        r = qx / ax + qy / ay
        cols = [B_, W_, INNER[i % 2][0], O_, INNER[i % 2][1], W_, B_, P_]
        lim = [1.0, 0.93, 0.85, 0.62, 0.55, 0.36, 0.30, 0.23]
        for c, l in zip(cols, lim):
            g[field & (r <= l)] = c
        # crenellated outer teeth
        teeth = field & (r > 1.0) & (r <= 1.10) & ((((np.abs(xx - cx) // 3) + (np.abs(yy - cy) // 3)) % 2) == 0) & (((xx.astype(int) // 3) % 2) == 0)
        g[teeth] = B_
        stamp(g, STAR, int(cy), int(round(cx)), W_, 1 if runner else 2)
        for sx in (-1, 1):
            stamp(g, MUSKA, int(cy), int(round(cx + sx * ax * 0.45)), B_, 1)
        for sy in (-1, 1):
            stamp(g, BELINDE, int(cy + sy * ay * 0.45), int(round(cx)), I_ if i % 2 == 0 else B_, 1)
    for i in range(n + 1):   # filler motifs between medallions
        cy = int(fy0 + seg * i)
        cy = min(max(cy, fy0 + 12), fy1 - 13)
        for sx in (-1, 1):
            x = int(cx + sx * fw * 0.33)
            stamp(g, STAR, cy, x, O_, 1 if runner else 2)
            stamp(g, STAR, cy, x, I_, 1)
            if not runner:
                stamp(g, BELINDE if i < n else BELINDE[::-1], cy + (22 if i < n else -22), int(cx + sx * fw * 0.40), W_, 1)
    return g

INNER = [(I_, G_), (G_, I_)]

def kilim(ad, W, H, px_w, px_h, seed, runner):
    fr = int(px_h * (0.028 if runner else 0.04))           # fringe length px
    body_h = px_h - 2 * fr
    g = kilim_grid(W, H, runner)
    yy, xx = np.mgrid[0:body_h, 0:px_w].astype(np.float32)
    # hand-weaving irregularity: the weft lines wander
    wob_y = (fbm(body_h, px_w, 260, 3, seed) - 0.5) * 16
    wob_x = (fbm(body_h, px_w, 340, 3, seed + 1) - 0.5) * 14
    ci = np.clip(((xx + wob_x) / px_w * W).astype(int), 0, W - 1)
    ri = np.clip(((yy + wob_y) / body_h * H).astype(int), 0, H - 1)
    idx = g[ri, ci]
    col = PAL[idx]
    # abrash: dye lots change from weft band to band
    r = np.random.default_rng(seed + 2)
    bands = ndimage.gaussian_filter1d(r.random(H), 1.2)
    ab = (bands - bands.mean()) / bands.std()
    col = col * (1 + 0.075 * ab[ri])[..., None]
    pitch = body_h / H                                     # one weft row
    wy = (yy + wob_y) % pitch / pitch
    warp = px_w / W / 2
    wx = ((xx + wob_x) / warp + np.floor((yy + wob_y) / pitch)) % 2
    weft = np.sin(np.pi * wy) ** 0.6
    phase = ((xx + wob_x) % warp) / warp
    bump = weft * (0.72 + 0.28 * np.sin(np.pi * phase)) * (0.82 + 0.18 * (wx < 1))
    fibre = fbm(body_h, px_w, 5, 2, seed + 3)
    col = col * (0.68 + 0.36 * bump + 0.16 * (fibre - 0.5))[..., None]
    # slit-weave gaps where colour changes horizontally
    slit = (idx != np.roll(idx, 2, 1)); slit[:, :3] = False
    col[slit] *= 0.62
    height = bump * 3.0 + fibre * 1.0 - slit * 2.0 + fbm(body_h, px_w, 500, 3, seed + 4) * 10
    # wear and fading: foot traffic in the middle, dust, stains
    centre = np.exp(-((xx / px_w - 0.5) / 0.26) ** 2)
    wear = smooth(0.52, 0.85, fbm(body_h, px_w, 420, 5, seed + 5) * 0.7 + centre * 0.3)
    wear *= 0.6 + 0.4 * fibre
    lum = col.mean(-1, keepdims=True)
    col = lum + (col - lum) * 0.8
    thread = np.array([0.55, 0.48, 0.37], np.float32)
    col = col * (1 - 0.55 * wear[..., None]) + thread * (0.55 * wear * (0.75 + 0.5 * weft))[..., None]
    stain = smooth(0.66, 0.9, fbm(body_h, px_w, 300, 5, seed + 6))
    col *= (1 - 0.28 * stain)[..., None]
    col *= (0.88 + 0.2 * fbm(body_h, px_w, 900, 3, seed + 7))[..., None]
    # assemble with fringes
    full = np.zeros((px_h, px_w, 3), np.float32) + thread
    alpha = np.zeros((px_h, px_w), np.float32)
    hgt = np.zeros((px_h, px_w), np.float32)
    frayed = (fbm(body_h, px_w, 30, 3, seed + 8) - 0.5) * 14
    a_body = (smooth(0, 3, xx - 6 - frayed) * smooth(0, 3, px_w - 7 - xx + frayed))
    full[fr:fr + body_h] = col; alpha[fr:fr + body_h] = a_body; hgt[fr:fr + body_h] = height
    im = Image.new("L", (px_w, px_h), 0); dr = ImageDraw.Draw(im)
    x = 10.0
    while x < px_w - 10:
        for end, sign in ((fr, -1), (fr + body_h - 1, 1)):
            ln = fr * r.uniform(0.55, 0.98); bend = r.normal(0, fr * 0.14)
            pts = [(x, end - sign * 2), (x + bend * 0.35, end + sign * ln * 0.55), (x + bend, end + sign * ln)]
            dr.line(pts, fill=int(r.uniform(190, 255)), width=int(r.integers(4, 8)), joint="curve")
        x += r.uniform(7, 11)
    f = np.asarray(im, np.float32) / 255
    fm = (f > 0) & (alpha < 0.5)
    shade = (0.75 + 0.45 * fbm(px_h, px_w, 9, 2, seed + 9))
    full[fm] = (np.array([0.66, 0.59, 0.46]) * shade[..., None])[fm]
    alpha = np.maximum(alpha, smooth(0.3, 0.8, f)); hgt[fm] = f[fm] * 4
    save_set(ad, full, hgt, 0.95, alpha=alpha, ao=np.clip(0.55 + hgt / (hgt.max() + 1e-6) * 0.6, 0, 1))

def do_kilim():
    kilim("kilim_1", 192, 288, 1366, 2048, 11, False)
    INNER[:] = [(G_, I_), (I_, G_)]
    kilim("kilim_2", 112, 448, 512, 2048, 29, True)

# ---------------------------------------------------------------- straw
def do_saman():
    N = 2048
    base = np.asarray(Image.open(f"{PROJE}/dokular/toprak_zemin/renk.jpg").convert("RGB"), np.float32) / 255
    base = base * 0.95
    col = Image.fromarray(u8(base)); hgt = Image.new("L", (N, N), 0); shadow = Image.new("L", (N, N), 0)
    dc, dh = ImageDraw.Draw(col), ImageDraw.Draw(hgt)
    r = np.random.default_rng(7)
    tones = np.array([(176, 146, 82), (196, 168, 102), (150, 118, 64), (122, 98, 60), (205, 184, 128), (132, 112, 76)])
    count = 9000
    density = fbm(N, N, 500, 3, 70)
    for k in range(count):
        t = k / count
        for _ in range(4):
            x, y = r.uniform(0, N), r.uniform(0, N)
            if r.random() < 0.25 + 0.75 * density[int(y), int(x)]: break
        a = r.uniform(0, 2 * math.pi); L = r.uniform(70, 330); w = int(r.integers(3, 9))
        bend = r.normal(0, L * 0.07)
        dx, dy = math.cos(a) * L, math.sin(a) * L
        pts = [(x, y), (x + dx * 0.5 - dy / L * bend, y + dy * 0.5 + dx / L * bend), (x + dx, y + dy)]
        c = tones[r.integers(len(tones))] * (0.5 + 0.55 * t) * r.uniform(0.85, 1.12)
        c = tuple(int(min(255, v)) for v in c)
        lvl = int(40 + 200 * t)
        off = [(ox, oy) for ox in (-N, 0, N) for oy in (-N, 0, N)
               if -360 < x + ox < N + 360 and -360 < y + oy < N + 360]
        for ox, oy in off:
            p = [(px + ox, py + oy) for px, py in pts]
            sh = [(px + 4, py + 5) for px, py in p]
            dc.line(sh, fill=tuple(int(v * 0.28) for v in c), width=w, joint="curve")
            dc.line(p, fill=c, width=w, joint="curve")
            if w >= 5:
                dc.line(p, fill=tuple(int(min(255, v * 1.22)) for v in c), width=max(1, w // 3), joint="curve")
            dh.line(p, fill=lvl, width=w, joint="curve")
            if w >= 4:
                dh.line(p, fill=min(255, lvl + 14), width=max(1, w - 3), joint="curve")
    c = np.asarray(col, np.float32) / 255
    h = np.asarray(hgt, np.float32) / 255
    c *= (0.92 + 0.16 * fbm(N, N, 6, 2, 71))[..., None]
    c *= (0.78 + 0.34 * fbm(N, N, 620, 3, 72))[..., None]      # damp / dirty areas
    blur = ndimage.gaussian_filter(h, 9, mode="wrap")
    ao = np.clip(1 - np.maximum(blur - h, 0) * 2.2, 0.25, 1)
    c *= (0.72 + 0.28 * ao)[..., None]
    hs = ndimage.gaussian_filter(h, 1.0, mode="wrap")
    d = out("saman")
    Image.fromarray(u8(c)).save(f"{d}/renk.jpg", quality=92)
    normal_map(hs * 30).save(f"{d}/normal.jpg", quality=92, subsampling=0)
    save_arm(d, ao, 0.82 + 0.1 * (1 - h))
    Image.fromarray(u8(hs)).save(f"{d}/yukseklik.jpg", quality=90)

# ---------------------------------------------------------------- frosted glass
def do_cam():
    N = 2048
    r = np.random.default_rng(5)
    S2 = 2048
    layer = Image.new("L", (S2, S2), 0); d = ImageDraw.Draw(layer)
    def fern(x, y, ang, length, width, depth, curl):
        steps = int(max(3, length / 14))
        seg = length / steps
        for i in range(steps):
            nx, ny = x + math.cos(ang) * seg, y + math.sin(ang) * seg
            k = 1 - i / steps
            d.line([(x, y), (nx, ny)], fill=int(110 + 130 * k), width=max(1, int(width * k + 0.6)))
            if depth > 0 and i % 2 == 0 and i > 0:
                bl = length * 0.34 * k + 8
                for s in (-1, 1):
                    fern(nx, ny, ang + s * (math.pi / 3) + r.normal(0, 0.06), bl, width * 0.55, depth - 1, curl * 1.5)
            x, y = nx, ny; ang += curl + r.normal(0, 0.025)
    for k in range(170):            # ferns grow from the frame inwards
        side = k % 4
        t = r.uniform(0, S2)
        corner = r.random() < 0.3
        if corner: t = r.uniform(0, 380) if r.random() < 0.5 else S2 - r.uniform(0, 380)
        x, y, a = [(t, -5, math.pi / 2), (S2 + 5, t, math.pi), (t, S2 + 5, -math.pi / 2), (-5, t, 0)][side]
        L = r.uniform(130, 430) * (1.35 if corner else 1) * (1.2 if side == 2 else 1)
        fern(x, y, a + r.normal(0, 0.55), L, r.uniform(4, 8), 2, r.normal(0, 0.02))
    for k in range(140):            # small star crystals in the middle
        x, y = r.uniform(0, S2, 2); L = r.uniform(10, 34); a0 = r.uniform(0, 1)
        for j in range(6):
            fern(x, y, a0 + j * math.pi / 3, L, 2, 1, 0)
    f = np.asarray(layer, np.float32) / 255
    yy, xx = np.mgrid[0:N, 0:N] / N
    edge = np.minimum(np.minimum(xx, 1 - xx), np.minimum(yy, 1 - yy))
    edge = np.minimum(edge, 0.62 * (1 - yy))   # thicker at the bottom
    n1 = fbm(N, N, 300, 5, 51)
    rim = smooth(0.24, 0.0, edge + (n1 - 0.5) * 0.17)
    grain = fbm(N, N, 7, 3, 52)
    soft = ndimage.gaussian_filter(f, 6)
    a = np.clip(0.10 + 0.10 * n1 + rim * (0.62 + 0.3 * grain) + f * (0.45 + 0.35 * rim) + soft * 0.4
                + (grain - 0.5) * 0.14, 0, 0.97)
    col = np.array([0.74, 0.80, 0.86]) + (np.clip(f * 0.9 + rim * 0.4 + (grain - 0.5) * 0.3, 0, 1) * 0.22)[..., None]
    d_ = out("cam_buzlu")
    Image.fromarray(np.dstack([u8(col), u8(a)]), "RGBA").save(f"{d_}/renk.png")
    h = ndimage.gaussian_filter(f, 1.2) * 5 + rim * grain * 3 + grain * 0.8
    normal_map(h, False).save(f"{d_}/normal.jpg", quality=92, subsampling=0)
    rough = np.clip(0.06 + a * 0.6, 0, 1)
    save_arm(d_, np.ones((N, N)), rough)
    Image.fromarray(u8(rough)).save(f"{d_}/puruz.jpg", quality=92)

def do_pencere_kir():
    N = 1024
    yy, xx = np.mgrid[0:N, 0:N] / N
    edge = np.minimum(np.minimum(xx, 1 - xx), np.minimum(yy, 1 - yy))
    n1, n2, n3 = fbm(N, N, 250, 5, 81), fbm(N, N, 40, 4, 82), fbm(N, N, 5, 2, 83)
    a = 0.06 + smooth(0.45, 0.95, n1) * 0.22 + smooth(0.16, 0.0, edge + (n2 - 0.5) * 0.12) * 0.6
    a += smooth(0.5, 1.0, yy) * 0.12 * n2
    r = np.random.default_rng(84)
    drips = Image.new("L", (N, N), 0); d = ImageDraw.Draw(drips)
    for _ in range(90):
        x, y = r.uniform(0, N), r.uniform(0, N * 0.8); L = r.uniform(40, 420); w = r.uniform(1.5, 6)
        pts = [(x + r.normal(0, 1.6), y + L * i / 14) for i in range(15)]
        d.line(pts, fill=int(r.uniform(60, 190)), width=int(w))
        d.ellipse([pts[-1][0] - w, pts[-1][1] - w, pts[-1][0] + w, pts[-1][1] + w * 1.6], fill=170)
    for _ in range(2500):
        x, y = r.uniform(0, N, 2); s = r.uniform(0.6, 2.4)
        d.ellipse([x - s, y - s, x + s, y + s], fill=int(r.uniform(60, 200)))
    dr = ndimage.gaussian_filter(np.asarray(drips, np.float32) / 255, 1.3)
    a = np.clip(a + dr * 0.35 + (n3 - 0.5) * 0.08, 0, 0.85)
    col = np.array([0.30, 0.26, 0.20]) * (0.7 + 0.7 * n2)[..., None] + (dr * 0.25)[..., None]
    save_set("pencere_kir", col, dr * 2 + n3, 0.1 + a * 0.8, alpha=a)

# ---------------------------------------------------------------- lace
def do_dantel():
    S2 = 4096; c = S2 / 2
    im = Image.new("L", (S2, S2), 0); d = ImageDraw.Draw(im)
    def P(r, a): return (c + r * c * math.cos(a), c + r * c * math.sin(a))
    def ring(r, w):
        d.line([P(r, i / 720 * 2 * math.pi) for i in range(722)], fill=255, width=w, joint="curve")
    def petals(n, r0, r1, spread, w, phase=0, inner=False):
        for k in range(n):
            a = 2 * math.pi * k / n + phase
            half = math.pi / n * spread
            pts = []
            for i in range(31):
                t = i / 30
                pts.append(P(r0 + (r1 - r0) * math.sin(t * math.pi / 2) ** 0.9, a - half * math.sin(math.pi * min(t * 0.62, 0.5))  * (1 - smooth(0.62, 1, t))))
            pts += [(x, y) for x, y in [P(math.hypot(px - c, py - c) / c, 2 * a - math.atan2(py - c, px - c)) for px, py in pts[::-1]]]
            d.line(pts, fill=255, width=w, joint="curve")
            if inner:
                for j in (-0.35, 0, 0.35):
                    d.line([P(r0, a), P(r0 + (r1 - r0) * (0.78 - abs(j) * 0.4), a + half * j)], fill=255, width=w // 2 + 2)
    def net(r0, r1, n, w):
        for k in range(n):
            for s in (-1, 1):
                d.line([P(r0 + (r1 - r0) * i / 12, 2 * math.pi * (k + s * 1.5 * i / 12) / n) for i in range(13)], fill=255, width=w)
    def beads(n, r, rad, w, phase=0):
        for k in range(n):
            x, y = P(r, 2 * math.pi * k / n + phase); q = rad * c
            d.ellipse([x - q, y - q, x + q, y + q], outline=255, width=w)
    def chain(r, n, amp, w):
        d.line([P(r + amp * abs(math.sin(n * t / 2)), t) for t in np.linspace(0, 2 * math.pi, 3000)], fill=255, width=w, joint="curve")
    ring(0.045, 26); beads(8, 0.075, 0.022, 18); ring(0.11, 20)
    petals(8, 0.11, 0.33, 1.0, 26, inner=True)
    petals(8, 0.14, 0.27, 0.8, 18, math.pi / 8)
    ring(0.335, 22); beads(48, 0.36, 0.018, 13); ring(0.385, 18)
    net(0.385, 0.50, 72, 11)
    ring(0.50, 22); chain(0.515, 48, 0.035, 18)
    petals(24, 0.545, 0.70, 0.96, 20, inner=True)
    beads(24, 0.66, 0.026, 15, math.pi / 24)
    ring(0.705, 20); beads(96, 0.722, 0.011, 9); ring(0.74, 16)
    net(0.74, 0.83, 120, 9)
    ring(0.83, 20)
    for k in range(24):             # scalloped rim with picots
        a = 2 * math.pi * k / 24
        for rr, wdt in ((0.135, 24), (0.095, 18), (0.055, 14)):
            h = math.pi / 24
            d.line([P(0.83 + rr * math.cos(t), a + h * math.sin(t)) for t in np.linspace(-math.pi / 2, math.pi / 2, 40)], fill=255, width=wdt, joint="curve")
        for t in np.linspace(-1.2, 1.2, 7):
            x, y = P(0.83 + 0.147 * math.cos(t), a + math.pi / 24 * 1.04 * math.sin(t)); q = 0.009 * c
            d.ellipse([x - q, y - q, x + q, y + q], outline=255, width=9)
    a = np.asarray(im.resize((2048, 2048), Image.LANCZOS), np.float32) / 255
    a = np.clip(a * 1.15, 0, 1)
    soft = ndimage.gaussian_filter(a, 2.2)
    tw = fbm(2048, 2048, 7, 2, 91)
    col = np.array([0.86, 0.81, 0.69]) * (0.72 + 0.28 * soft + 0.16 * (tw - 0.5))[..., None]
    col *= (1 - 0.18 * smooth(0.55, 0.9, fbm(2048, 2048, 380, 4, 92)))[..., None]
    save_set("dantel", col, soft * 6 + tw * a, 0.93, alpha=a)

# ---------------------------------------------------------------- footprints, scratches, stains
def capsule(xx, yy, p0, p1, r0, r1):
    ax, ay = p0; bx, by = p1
    dx, dy = bx - ax, by - ay
    t = np.clip(((xx - ax) * dx + (yy - ay) * dy) / (dx * dx + dy * dy + 1e-9), 0, 1)
    return np.hypot(xx - ax - dx * t, yy - ay - dy * t) - (r0 + (r1 - r0) * t)

def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b + (a - b) * h - k * h * (1 - h)

def do_iz_ayak():
    N = 1024
    yy, xx = np.mgrid[0:N, 0:N].astype(np.float32)
    wx = (fbm(N, N, 60, 3, 101) - 0.5) * 14; wy = (fbm(N, N, 60, 3, 102) - 0.5) * 14
    X, Y = xx + wx, yy + wy
    # left foot, toes at top; narrow, with toes far too long
    d = capsule(X, Y, (505, 900), (500, 860), 72, 78)                 # heel
    d = smin(d, capsule(X, Y, (505, 860), (455, 680), 50, 38), 40)     # outer edge
    d = smin(d, capsule(X, Y, (455, 680), (440, 565), 44, 66), 40)
    d = smin(d, capsule(X, Y, (440, 560), (575, 535), 70, 76), 55)     # ball
    toes = [((585, 500), (622, 345), (632, 170), 46), ((535, 480), (532, 300), (520, 105), 30),
            ((485, 485), (458, 325), (425, 150), 27), ((440, 505), (392, 370), (338, 228), 24),
            ((402, 535), (335, 438), (262, 345), 22)]
    for base, knuckle, tip, rad in toes:
        d = np.minimum(d, capsule(X, Y, base, knuckle, rad * 0.78, rad * 0.55))
        d = np.minimum(d, capsule(X, Y, knuckle, tip, rad * 0.55, rad * 0.80))
        d = np.minimum(d, capsule(X, Y, tip, (tip[0] + (tip[0] - knuckle[0]) * 0.13, tip[1] + (tip[1] - knuckle[1]) * 0.13), rad * 0.35, 3))
    mask = smooth(5, -5, d)
    inner = np.clip(-d / 45, 0, 1)
    n1, n2, n3 = fbm(N, N, 90, 4, 103), fbm(N, N, 18, 3, 104), fbm(N, N, 4, 2, 105)
    pressure = smooth(0.15, 0.65, n1 * 0.6 + inner * 0.45)
    alpha = mask * np.clip(0.38 + 0.45 * pressure + 0.3 * smooth(-22, -4, d) + (n2 - 0.5) * 0.35, 0, 0.92)
    drop = smooth(0.80, 0.90, n2) * smooth(75, 10, d) * (d > 0)
    alpha = np.maximum(alpha, drop * 0.75)
    water = np.array([0.055, 0.06, 0.068]) * (0.8 + 0.5 * n3)[..., None]
    film = ndimage.gaussian_filter(np.maximum(mask * (0.6 + 0.4 * pressure), drop), 3)
    height = film * 7
    rough = np.clip(0.62 - alpha * 0.6, 0.05, 1)
    save_set("iz_ayak", water, height, rough, alpha=alpha)
    # snowy slush variant
    crumbs = smooth(0.52, 0.75, n2 * 0.6 + n3 * 0.4) * mask * (0.35 + 0.65 * smooth(-30, -3, d))
    col2 = water * (1 - crumbs[..., None]) + np.array([0.82, 0.86, 0.92]) * crumbs[..., None]
    a2 = np.maximum(alpha * 0.8, crumbs * 0.95)
    dd = out("iz_ayak")
    Image.fromarray(np.dstack([u8(col2), u8(a2)]), "RGBA").save(f"{dd}/renk_kar.png")
    normal_map(height + crumbs * 9 + crumbs * n3 * 5, False).save(f"{dd}/normal_kar.jpg", quality=92, subsampling=0)

def do_iz_tirnak():
    N = 1024
    yy, xx = np.mgrid[0:N, 0:N].astype(np.float32)
    jx = (fbm(N, N, 14, 3, 111) - 0.5) * 9; jy = (fbm(N, N, 70, 3, 112) - 0.5) * 12
    r = np.random.default_rng(113)
    depth = np.zeros((N, N), np.float32); halo = np.zeros((N, N), np.float32)
    groups = [(250, 110, 1.0), (330, 140, 0.55)]
    for gi, (gx, gy, scale) in enumerate(groups[:1]):
        pass
    for k in range(4):                       # four claws, raking down and curving
        x0 = 270 + k * 140 + r.normal(0, 12); y0 = 90 + [70, 0, 25, 130][k]
        L = [720, 850, 810, 600][k]
        pts = [(x0 + 120 * (t ** 1.7) + r.normal(0, 5), y0 + L * t) for t in np.linspace(0, 1, 9)]
        for i in range(8):
            t0, t1 = i / 8, (i + 1) / 8
            w = lambda t: max(1.5, 13 * min(t * 5 + 0.35, 1) * (1 - t) ** 0.55)
            d = capsule(xx + jx, yy + jy, pts[i], pts[i + 1], w(t0), w(t1))
            depth = np.maximum(depth, np.clip(-d / 9, 0, 1) * (1 - 0.45 * t0))
            halo = np.maximum(halo, smooth(16, 0, d) * (1 - 0.3 * t0))
    for _ in range(26):                      # stray shallow nicks
        x, y = r.uniform(180, 850), r.uniform(100, 920); L = r.uniform(30, 130); w = r.uniform(2, 4)
        d = capsule(xx + jx, yy + jy, (x, y), (x + L * 0.18, y + L), w, 0.5)
        depth = np.maximum(depth, np.clip(-d / 4, 0, 1) * 0.45); halo = np.maximum(halo, smooth(6, 0, d) * 0.5)
    grain = fbm(N, N, 6, 3, 114)
    splinter = smooth(0.62, 0.8, fbm(N, N, 11, 3, 115)) * smooth(0.0, 0.7, halo) * (depth < 0.15)
    fresh = np.array([0.66, 0.52, 0.36]) * (0.65 + 0.7 * grain)[..., None]
    deep = np.array([0.13, 0.085, 0.05])
    t = smooth(0.35, 0.95, depth)[..., None]
    col = fresh * (1 - t) + deep * t
    alpha = np.clip(np.maximum(depth * 1.6, splinter * 0.85) + halo * 0.12, 0, 1)
    h = -ndimage.gaussian_filter(depth, 1.5) * 16 + splinter * 4 * grain + halo * 2
    save_set("iz_tirnak", col, h, 0.8, alpha=alpha, ao=1 - 0.6 * depth)

def do_leke():
    N = 1024
    yy, xx = np.mgrid[0:N, 0:N] / N
    def blob(cx, cy, rx, ry, seed, k=0.42):
        r = np.hypot((xx - cx) / rx, (yy - cy) / ry)
        return r + (fbm(N, N, 210, 6, seed) - 0.5) * k * 2
    def vign(): return smooth(0.0, 0.07, np.minimum(np.minimum(xx, 1 - xx), np.minimum(yy, 1 - yy)))
    # 1: damp patch with tide lines
    d = blob(0.5, 0.5, 0.36, 0.33, 121)
    g = fbm(N, N, 9, 3, 122)
    a = smooth(1.02, 0.96, d) * (0.3 + 0.2 * fbm(N, N, 130, 4, 123))
    for r0, s in ((0.99, 0.55), (0.78, 0.3), (0.55, 0.18)):
        a += s * np.exp(-((d - r0) / 0.018) ** 2)
    a = np.clip((a + (g - 0.5) * 0.12 * (a > 0.02)) * vign(), 0, 0.82)
    col = np.array([0.30, 0.22, 0.11]) * (0.7 + 0.6 * fbm(N, N, 90, 4, 124))[..., None]
    save_set("kir_leke_1", col, a * 1.2 + g * 0.3, 0.85, alpha=a)
    # 2: soot / black mould
    d = blob(0.5, 0.46, 0.33, 0.36, 131, 0.55)
    speck = smooth(0.62, 0.82, fbm(N, N, 14, 3, 132)) * smooth(1.35, 0.5, d)
    a = np.clip((smooth(1.1, 0.15, d) * (0.5 + 0.6 * fbm(N, N, 60, 4, 133)) + speck * 0.7) * vign(), 0, 0.93)
    col = np.array([0.045, 0.045, 0.035]) * (0.6 + 1.0 * fbm(N, N, 30, 3, 134))[..., None]
    save_set("kir_leke_2", col, speck * 2 + a, 0.95, alpha=a)
    # 3: run-off streaks
    r = np.random.default_rng(141)
    im = Image.new("L", (N, N), 0); dr = ImageDraw.Draw(im)
    for _ in range(46):
        x = r.normal(N / 2, N * 0.15); y = r.uniform(70, 200); L = r.uniform(120, 760); w = r.uniform(4, 30)
        for i in range(30):
            t = i / 30; ww = w * (1 - 0.7 * t)
            px = x + math.sin(t * 9 + x) * 3
            dr.ellipse([px - ww / 2, y + L * t - ww, px + ww / 2, y + L * t + ww], fill=int(150 * (1 - t * 0.75)))
    s = ndimage.gaussian_filter(np.asarray(im, np.float32) / 255, (5, 2.2))
    top = smooth(1.15, 0.5, blob(0.5, 0.11, 0.36, 0.08, 142, 0.5))
    a = np.clip((s * 1.1 + top * 0.55) * (0.6 + 0.8 * fbm(N, N, 25, 4, 143)) * vign(), 0, 0.85)
    col = np.array([0.22, 0.14, 0.07]) * (0.6 + 0.8 * fbm(N, N, 70, 4, 144))[..., None]
    save_set("kir_leke_3", col, a, 0.8, alpha=a)

def do_kar_iz():
    N = 1024
    yy, xx = np.mgrid[0:N, 0:N].astype(np.float32)
    X = xx + (fbm(N, N, 45, 3, 151) - 0.5) * 16; Y = yy + (fbm(N, N, 45, 3, 152) - 0.5) * 16
    d = capsule(X, Y, (512, 300), (505, 430), 158, 150)
    d = smin(d, capsule(X, Y, (505, 430), (500, 640), 135, 96), 60)
    d = smin(d, capsule(X, Y, (500, 640), (512, 800), 100, 122), 50)
    mask = smooth(6, -10, d)
    # tread: chevrons on the sole, bars on the heel, a gap at the arch
    u = X - 510
    sole = (Y < 520); heel = (Y > 675)
    ch = ((Y + np.abs(u) * 0.55) % 78) < 40
    bars = (Y % 56) < 30
    lug = ((ch & sole) | (bars & heel)) & (d < -30)
    lug = lug | ((d > -30) & (d < -12))
    lug_h = ndimage.gaussian_filter(lug.astype(np.float32), 3.5)
    n1, n2 = fbm(N, N, 26, 4, 153), fbm(N, N, 5, 2, 154)
    rim = np.exp(-((d - 34) / 30) ** 2)
    depth = ndimage.gaussian_filter(mask, 5)
    h = -depth * 34 - lug_h * 13 + rim * 12 * n1 * 1.6 + n2 * 2.0 + (n1 - 0.5) * 9 * smooth(90, 0, d)
    ao = np.clip(1 - depth * (0.22 + 0.2 * lug_h) - 0.18 * smooth(-45, 0, d) * mask, 0, 1)
    col = np.array([0.86, 0.89, 0.93]) * np.ones((N, N, 1))
    col = col * (1 - mask[..., None]) + np.array([0.74, 0.80, 0.90]) * mask[..., None]
    col *= (ao * (0.95 + 0.1 * n2))[..., None]
    alpha = np.clip(np.maximum(smooth(12, -6, d), rim * smooth(0.35, 0.7, n1) * 0.8) + smooth(95, 0, d) * 0.3, 0, 1)
    save_set("kar_iz", col, ndimage.gaussian_filter(h, 1.0), 0.75, alpha=alpha, ao=ao)

# ---------------------------------------------------------------- paper
def do_kagit():
    W, H = 1448, 2048
    for k, (tone, seed) in enumerate((((0.82, 0.74, 0.56), 161), ((0.85, 0.80, 0.66), 171), ((0.74, 0.62, 0.43), 181)), 1):
        r = np.random.default_rng(seed)
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        n1, n2, n3 = fbm(H, W, 500, 5, seed), fbm(H, W, 70, 4, seed + 1), fbm(H, W, 4, 2, seed + 2)
        col = np.array(tone) * (0.9 + 0.2 * n1 + 0.06 * (n2 - 0.5) + 0.09 * (n3 - 0.5))[..., None]
        edge = np.minimum(np.minimum(xx, W - 1 - xx), np.minimum(yy, H - 1 - yy))
        age = smooth(170, 0, edge + (n2 - 0.5) * 150) * 0.75
        col = col * (1 - age[..., None] * 0.6) + np.array([0.45, 0.28, 0.12]) * (age * 0.6)[..., None]
        fib = Image.new("L", (W, H), 0); d = ImageDraw.Draw(fib)
        for _ in range(5000):
            x, y = r.uniform(0, W), r.uniform(0, H); a = r.uniform(0, 6.3); L = r.uniform(3, 14)
            d.line([(x, y), (x + math.cos(a) * L, y + math.sin(a) * L)], fill=int(r.uniform(40, 130)))
        col *= (1 - np.asarray(fib, np.float32)[..., None] / 255 * 0.45)
        fox = Image.new("L", (W, H), 0); d = ImageDraw.Draw(fox)
        for _ in range(260):
            x, y = r.uniform(0, W), r.uniform(0, H); s = r.gamma(1.4, 3.2)
            d.ellipse([x - s, y - s, x + s, y + s], fill=int(r.uniform(50, 190)))
        fx = ndimage.gaussian_filter(np.asarray(fox, np.float32) / 255, 2.0)[..., None]
        col = col * (1 - fx * 0.6) + np.array([0.42, 0.24, 0.10]) * fx * 0.6
        if k == 2:      # ruled school-notebook page with a margin
            line = np.exp(-(((yy - 300) % 82 - 41) / 1.3) ** 2) * (yy > 260) * (yy < H - 90)
            col = col * (1 - 0.38 * line[..., None]) + np.array([0.25, 0.40, 0.60]) * (0.38 * line)[..., None]
            m = np.exp(-((xx - 190) / 1.6) ** 2)
            col = col * (1 - 0.45 * m[..., None]) + np.array([0.65, 0.18, 0.14]) * (0.45 * m)[..., None]
        if k == 3:      # cup ring and water damage
            rr = np.hypot(xx - 1010, yy - 1580) + (n2 - 0.5) * 30
            ring = np.exp(-((rr - 215) / 7) ** 2) * (0.4 + 0.8 * n1) + 0.25 * (rr < 215)
            wet = smooth(0.62, 0.66, n1)
            tide = np.exp(-((n1 - 0.63) / 0.008) ** 2)
            s = np.clip(ring * 0.55 + wet * 0.18 + tide * 0.35, 0, 0.75)[..., None]
            col = col * (1 - s) + np.array([0.40, 0.25, 0.10]) * s
        h = (n2 - 0.5) * 1.6 + n3 * 0.6 + (n1 - 0.5) * 7
        folds = [("h", H * 0.5)] if k == 2 else ([("h", H / 3), ("h", 2 * H / 3)] if k == 1 else [("h", H * 0.5), ("v", W * 0.5)])
        for o, p in folds:
            dist = (yy - p) if o == "h" else (xx - p)
            dist = dist + (n2 - 0.5) * 10
            h += np.exp(-np.abs(dist) / 22) * 9
            crease = np.exp(-(dist / 3.0) ** 2) * (0.35 + 0.65 * n2)
            col = col * (1 - 0.22 * crease[..., None]) + 0.10 * np.exp(-((dist - 7) / 4) ** 2)[..., None]
        ragged = (fbm(H, W, 90, 4, seed + 3) - 0.5) * 16
        alpha = smooth(0, 2, edge - 14 - ragged)
        for _ in range(3):      # small tears on the rim
            side = r.integers(2); y = r.uniform(150, H - 150); x = 0 if side == 0 else W
            tri = capsule(xx + ragged, yy + ragged, (x, y), (x + (1 if side == 0 else -1) * r.uniform(40, 110), y + r.uniform(-40, 40)), 9, 0.5)
            alpha *= smooth(-1, 1, tri)
        save_set(f"kagit_{k}", col, h, 0.9, alpha=alpha)

ALL = dict(kilim=do_kilim, saman=do_saman, cam=do_cam, pencere=do_pencere_kir, dantel=do_dantel, ayak=do_iz_ayak,
           tirnak=do_iz_tirnak, leke=do_leke, kariz=do_kar_iz, kagit=do_kagit)
if __name__ == "__main__":
    for n in (sys.argv[1:] or ALL):
        ALL[n](); print(n, "ok", flush=True)
