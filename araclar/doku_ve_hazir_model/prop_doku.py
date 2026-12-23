"""1K textures for the self-built props (end grain, rope lay, split wood, sacking, iron)."""
import math, numpy as np
from ortak import *
from uretilen import fbm, smooth, u8, normal_map
d = f"{RAW}/prop"; os.makedirs(d, exist_ok=True)
N = 512
yy, xx = np.mgrid[0:N, 0:N].astype(np.float32)
# end grain: annual rings, radial checks
w = (fbm(N, N, 130, 4, 301) - 0.5) * 34
r = np.hypot(xx - N * 0.47, yy - N * 0.52) + w
ring = smooth(0.55, 1.0, np.sin(r / 7.5 * math.pi * (1 + 0.1 * np.sin(r / 37))) * 0.5 + 0.5)
ang = np.arctan2(yy - N * 0.52, xx - N * 0.47)
crack = np.zeros((N, N), np.float32)
for a, L in ((0.4, 230), (2.3, 170), (-1.7, 200), (-0.6, 120)):
    da = np.abs(np.angle(np.exp(1j * (ang - a))))
    crack = np.maximum(crack, smooth(3.0, 0.5, da * r + (fbm(N, N, 14, 3, 302) - 0.5) * 6) * (r < L) * (r > 12))
g = fbm(N, N, 4, 2, 303)
col = np.array([0.55, 0.40, 0.25]) * (1.0 - 0.34 * ring + 0.3 * (g - 0.5))[..., None]
col *= (0.72 + 0.5 * fbm(N, N, 180, 4, 304))[..., None]
col *= (1 - 0.8 * crack)[..., None]
Image.fromarray(u8(col)).save(f"{d}/kesit_renk.jpg", quality=92)
normal_map(-ring * 1.2 - crack * 5 + g * 0.8, False).save(f"{d}/kesit_normal.jpg", quality=92)
# rope: three-strand lay, tiles in both directions
u, v = xx / N, yy / N
ph = (u * 3 + v * 4) % 1.0
strand = np.sin(math.pi * ph) ** 0.5
fib = fbm(N, N, 6, 3, 305)
fine = np.sin((u * 3 - v * 9) * 2 * math.pi * 6 + fib * 7) * 0.5 + 0.5
col = np.array([0.55, 0.45, 0.28]) * (0.45 + 0.55 * strand + 0.18 * (fine - 0.5) + 0.3 * (fib - 0.5))[..., None]
Image.fromarray(u8(col)).save(f"{d}/ip_renk.jpg", quality=92)
normal_map(strand * 14 + fine * 1.5).save(f"{d}/ip_normal.jpg", quality=92)
def small(src, out, gain=(1, 1, 1), size=1024):
    im = np.asarray(Image.open(f"{PROJE}/dokular/{src}/renk.jpg").resize((size, size), Image.LANCZOS), np.float32) * np.array(gain)
    Image.fromarray(np.clip(im, 0, 255).astype(np.uint8)).save(f"{d}/{out}_renk.jpg", quality=90)
    Image.open(f"{PROJE}/dokular/{src}/normal.jpg").resize((size, size), Image.LANCZOS).save(f"{d}/{out}_normal.jpg", quality=92)
small("agac_kabuk", "kabuk")
small("ahsap_kiris", "odun", (2.6, 2.5, 2.3))
small("ahsap_kiris", "sap", (2.0, 1.85, 1.7), 512)
small("kumas_kaba", "cuval", (0.95, 0.9, 0.82))
small("dokme_demir", "demir", (1, 1, 1), 512)
