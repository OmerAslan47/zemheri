"""Small texture fixes: bare footprints, seat cloth in the car atlas, the real Elif's eyes. python ek_doku.py ic_ana.png goz.png PROJE/dokular"""
import sys, os, numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter
S = 1024; r = np.random.default_rng(5)
def fbm(s, o=5): return sum(gaussian_filter(r.random((s, s)), 48 / 2 ** k, mode="wrap") * (48 / 2 ** k) * .5 ** (k * .3) for k in range(o))
def norm(a): return (a - a.min()) / (a.max() - a.min())
def step(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

def foot():
    """right foot, toes up; toes a little too long: human, but not quite"""
    im = Image.new("L", (S, S), 0); d = ImageDraw.Draw(im)
    def el(cx, cy, rx, ry, a=0):
        t = Image.new("L", (S, S), 0); ImageDraw.Draw(t).ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=255); im.paste(255, mask=t.rotate(a, center=(cx, cy)))
    el(520, 835, 98, 118); el(558, 660, 74, 190, -4); el(525, 455, 158, 108, 14)
    d.polygon([(395, 440), (665, 500), (628, 700), (500, 700), (455, 590)], fill=255)
    m = gaussian_filter(np.asarray(im, float) / 255, 16); m = step(.42, .58, m)
    im = Image.new("L", (S, S), 0)
    for cx, cy, rx, ry, a in ((412, 262, 47, 92, 6), (505, 232, 31, 88, 2), (577, 258, 29, 80, -4), (640, 304, 27, 68, -9), (693, 366, 25, 54, -14)): el(cx, cy, rx, ry, a)
    t = step(.42, .58, gaussian_filter(np.asarray(im, float) / 255, 6)); return np.maximum(m, t)

def save(d, rgb, a, h, k):
    os.makedirs(d, exist_ok=True); Image.fromarray((np.dstack([rgb, a]).clip(0, 1) * 255).astype(np.uint8), "RGBA").save(d + "/renk.png")
    gy, gx = np.gradient(gaussian_filter(h, 2.0)); n = np.dstack([-gx * k, gy * k, np.ones_like(h)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
    Image.fromarray(((n * .5 + .5) * 255).astype(np.uint8)).save(d + "/normal.jpg", quality=95)

def prints(out):
    f = foot(); n = norm(fbm(S)); fine = r.random((S, S)); edge = step(.40, .60, gaussian_filter(f, 5) + (n - .5) * .22)
    for ad, m in (("", 0), ("_sol", 1)):
        e = edge[:, ::-1] if m else edge
        a = e * (.55 + .4 * n) ; rgb = np.dstack([a * 0 + c for c in (.045, .040, .036)]); save(f"{out}/iz_ayak{ad}", rgb, a * .9, -e * 6, .5)       # wet, on wood
        wide = gaussian_filter(e, 20); rim = np.clip(wide * 1.5 - e * 1.6, 0, 1) * (.5 + .8 * n); deep = gaussian_filter(e, 9)                              # pressed into snow, pushed up rim
        v = .62 - .34 * deep + .34 * rim + (fine - .5) * .05 + (n - .5) * .10; save(f"{out}/iz_ayak_kar{ad}", np.dstack([v * .86, v * .93, v * 1.04]), np.clip(e * .95 + rim * .8, 0, .95), -gaussian_filter(e, 10) * 60 + rim * 14, 1.1)

def seats(src, out):
    a = np.asarray(Image.open(src).convert("RGB"), float) / 255; mx, mn = a.max(2), a.min(2); sat = (mx - mn) / (mx + 1e-4); hue = (a[..., 1] - mn) / (mx - mn + 1e-4)
    w = step(.16, .30, sat) * step(.18, .34, hue) * step(.06, .12, mx) * (a[..., 0] >= mx - 1e-6) * (a[..., 2] <= mn + 1e-6); w = gaussian_filter(w, .8)[..., None]
    lum = a.mean(2); soft = gaussian_filter(lum, 9); h, v = np.mgrid[0:a.shape[0], 0:a.shape[1]]
    weave = 1 + .05 * np.sign(np.sin(h * np.pi / 1.5) * np.sin(v * np.pi / 1.5)) + gaussian_filter(r.random(lum.shape) - .5, 1.2) * .35; l = (soft * .72 + lum * .28) * weave
    Image.fromarray(((a * (1 - w) + np.dstack([l * 1.02, l * .90, l * .78]) * w).clip(0, 1) * 255).astype(np.uint8)).save(out + "/araba_cam/ic_ana.png")

def eye(src, out):
    a = np.asarray(Image.open(src).convert("RGB"), float) / 255; s = a.shape[0]; y, x = np.mgrid[0:s, 0:s] - s / 2 + .5; d = np.hypot(x, y) / s
    k = np.where(d < .25, .80, 1); q = np.clip(np.stack([y / .80, x / .80]) + s / 2, 0, s - 1).astype(int); small = a[q[0], q[1]]      # smaller iris
    c = step(.204, .190, d)[..., None]; iris = np.clip(small * np.array([1.6, 1.55, 1.5]) + .03, 0, 1); pup = step(.060, .075, d)[..., None]
    white = np.where(d[..., None] < .27, np.array([.80, .775, .755]), np.clip(a * 1.1, 0, 1)); im = white * (1 - c) + iris * pup * c; Image.fromarray((im * 255).astype(np.uint8)).save(out + "/araba_cam/goz_gercek.png")

if __name__ == "__main__": prints(sys.argv[3]); seats(sys.argv[1], sys.argv[3]); eye(sys.argv[2], sys.argv[3])
