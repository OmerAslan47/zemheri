"""Car window rime frost (replaces the spider-web look of gen_tex.frost). python kiragi.py OUTDIR -> araba_buz_on.png, araba_buz_yan.png"""
import sys, numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, gaussian_filter1d, map_coordinates, rotate

def noise(h, w, cell, r):
    g = r.random((int(h / cell) + 4, int(w / cell) + 4)); y, x = np.mgrid[0:h, 0:w] / cell + 1
    return map_coordinates(g, [y, x], order=1, mode="reflect")
def fbm(h, w, cell, r, o=5):
    s = sum(noise(h, w, max(cell / 2 ** k, 1.2), r) * .5 ** k for k in range(o)); s -= s.min(); return s / s.max()
def step(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def needles(h, w, r):
    """short straight ice crystals in many directions"""
    m = int(np.hypot(h, w)) + 40; out = np.zeros((h, w))
    for a in np.arange(0, 180, 22.5) + r.uniform(0, 20):
        n = gaussian_filter1d(gaussian_filter1d(r.random((m, m)).astype(np.float32), 7, 1), .7, 0); n = rotate(n, a, reshape=False, order=1, mode="reflect")
        n = n[(m - h) // 2:(m - h) // 2 + h, (m - w) // 2:(m - w) // 2 + w]; n = (n - n.mean()) / n.std(); out = np.maximum(out, step(1.5, 3.4, n))
    return out

def frost(w, h, seed, amount):
    r = np.random.default_rng(seed); y, x = np.mgrid[0:h, 0:w].astype(np.float64)
    d = np.minimum.reduce([x, w - x, y * 1.1, (h - y) * .70]) / min(w, h)     # ice piles up at the bottom
    reach = .07 + .27 * fbm(h, w, 260, r, 4) ** 1.3 * amount                  # how far it creeps in, uneven
    f = 1 - d / reach; ice = needles(h, w, r); big = fbm(h, w, 60, r); fine = gaussian_filter(r.random((h, w)), .7); fine = np.clip(.5 + (fine - .5) * 2.4, 0, 1)
    body = step(-.25, .95, f + (big - .5) * .9 + (fine - .5) * .35 + ice * .35)     # solid rime, ragged front
    veil = step(-2.2, .5, f) * (.05 + .12 * fbm(h, w, 140, r))                 # breath haze ahead of it
    front = step(-.9, .1, f) * (1 - step(.3, 1, f))                            # single crystals just past the front
    a = np.clip(body * (.70 + .22 * (big - .5) + .22 * (fine - .5) + .22 * ice) + veil + ice * front * .42, .015, .94)
    lum = np.clip(.66 + .16 * ice + .16 * (fine - .5) + .14 * (big - .5) + .08 * body, 0, 1)
    im = np.dstack([lum * .94, lum * .975, np.minimum(lum * 1.03, 1), a])
    return Image.fromarray((im * 255).astype(np.uint8), "RGBA")

if __name__ == "__main__":
    n = sys.argv[2] if len(sys.argv) > 2 else ""
    if n != "yan": frost(2048, 896, 7, 1.0).save(sys.argv[1] + "/araba_buz_on.png")
    if n != "on": frost(1536, 1024, 11, 1.15).save(sys.argv[1] + "/araba_buz_yan.png")
