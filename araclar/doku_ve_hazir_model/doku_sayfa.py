"""Contact sheet: each texture tiled 2x2 (to reveal seams), lit with its own normal + AO."""
import sys, numpy as np
from ortak import *
def lit(ad, size=300):
    d = f"{PROJE}/dokular/{ad}"
    def load(n):
        return np.asarray(Image.open(f"{d}/{n}").convert("RGB").resize((size, size), Image.LANCZOS), np.float32) / 255
    c = load("renk.jpg"); n = load("normal.jpg") * 2 - 1; arm = load("arm.jpg")
    L = np.array([-0.5, 0.6, 0.62]); L /= np.linalg.norm(L)
    sh = np.clip((n * L).sum(-1), 0, 1)[..., None]
    out = np.clip(c * (0.3 + 1.15 * sh) * (0.5 + 0.5 * arm[..., :1]), 0, 1)
    t = np.tile(out, (2, 2, 1))
    p = f"{RAW}/lit_{ad}.png"; Image.fromarray((t * 255).astype(np.uint8)).save(p); return p
if __name__ == "__main__":
    names = sys.argv[2:] or sorted(a for a in os.listdir(PROJE + "/dokular") if os.path.exists(f"{PROJE}/dokular/{a}/renk.jpg"))
    sheet([(a, lit(a)) for a in names], f"{ONIZLEME}/{sys.argv[1]}.png", 400, 4)
