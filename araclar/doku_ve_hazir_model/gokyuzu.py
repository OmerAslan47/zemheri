"""Grade two CC0 Poly Haven overcast skies into a blizzard night and a snowy dawn. Needs opencv-python-headless."""
import numpy as np, cv2
from ortak import *
def load(i):
    u = S.get(f"https://api.polyhaven.com/files/{i}", timeout=60).json()["hdri"]["2k"]["hdr"]["url"]
    return cv2.imread(fetch(u, f"{RAW}/hdri/{u.split('/')[-1]}"), cv2.IMREAD_UNCHANGED)[..., ::-1].astype(np.float32)
def lum(a): return (a * np.array([0.2126, 0.7152, 0.0722], np.float32)).sum(-1)
def noise(h, w):
    from uretilen import fbm
    return fbm(h, w, 260, 5, 3)
def save(name, a):
    os.makedirs(f"{PROJE}/dokular/gokyuzu", exist_ok=True)
    cv2.imwrite(f"{PROJE}/dokular/gokyuzu/{name}.hdr", np.maximum(a, 0)[..., ::-1].astype(np.float32))
    prev = np.clip((a * (8 if name == "gece" else 1.2)) ** (1 / 2.2), 0, 1)
    Image.fromarray((prev * 255).astype(np.uint8)).resize((960, 480)).save(f"{ONIZLEME}/gok_{name}.png")
    print(name, "mean lum", float(lum(a).mean()), "max", float(a.max()))
H, W = 1024, 2048
elev = (0.5 - (np.arange(H) + 0.5) / H)[:, None, None].astype(np.float32) * 180   # degrees

# night: flatten the hidden sun, keep cloud structure, deep cold blue
a = load("overcast_soil_puresky"); L = lum(a); med = float(np.median(L[:H // 2]))
x = L / med
x = np.minimum(x, 1.0 + 0.35 * np.tanh((x - 1.0) / 0.35))     # soft-clip the sun
x = x ** 1.6
n = noise(H, W)
x = x * (0.6 + 0.8 * n)
night = x[..., None] * np.array([0.016, 0.024, 0.042], np.float32)
night = night * (1 + 0.5 * np.exp(-(elev / 14.0) ** 2))        # snow haze glows a little at the horizon
night = np.where(elev < 0, night * (1 - 0.45 * np.clip(-elev / 40, 0, 1)), night)
save("gece", night.astype(np.float32))

# dawn: cool overcast with a faint peach band low in one direction
a = load("snow_field_puresky"); L = lum(a)
grey = np.repeat(L[..., None], 3, 2)
dawn = (grey * 0.55 + a * 0.45)
dawn *= 0.38 / float(lum(dawn[:H // 2]).mean())
dawn = np.minimum(dawn, 2.5)
dawn *= np.array([0.86, 0.94, 1.10], np.float32)
bright = int(np.argmax(cv2.GaussianBlur(L[:H // 2], (0, 0), 40).max(0)))
dx = np.abs(np.arange(W) - bright); dx = np.minimum(dx, W - dx)[None, :, None] / W * 360
w = (np.exp(-((elev - 5) / 13.0) ** 2) * np.exp(-(dx / 70.0) ** 2)).astype(np.float32)
dawn = dawn * (1 + w * (np.array([1.9, 1.15, 0.72], np.float32) - 1))
save("safak", dawn.astype(np.float32))
print("dawn bright column / width", bright / W)
