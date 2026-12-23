"""Shared paths and helpers. Venv needs: pillow numpy scipy requests."""
import os, io, json
from concurrent.futures import ThreadPoolExecutor
import requests
from PIL import Image, ImageDraw
PROJE = os.path.expanduser("~/Desktop/Oyun/proje").replace("\\", "/")
TMP = os.path.expanduser("~/zemheri_gecici/doku_ve_hazir_model").replace("\\", "/")
RAW = TMP + "/raw"
ONIZLEME = TMP + "/onizleme"
S = requests.Session(); S.headers["User-Agent"] = "game-asset-fetch/1.0"

def fetch(url, path):
    if not (os.path.exists(path) and os.path.getsize(path) > 0):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        r = S.get(url, timeout=180); r.raise_for_status()
        with open(path + ".part", "wb") as f: f.write(r.content)
        os.replace(path + ".part", path)
    return path

def sheet(items, out, cell=256, cols=6):
    """items: list of (label, image path or None)"""
    rows = (len(items) + cols - 1) // cols
    im = Image.new("RGB", (cols * cell, rows * (cell + 18)), (40, 40, 40))
    d = ImageDraw.Draw(im)
    for i, (lab, p) in enumerate(items):
        x, y = (i % cols) * cell, (i // cols) * (cell + 18)
        if p:
            t = Image.open(p).convert("RGBA"); t.thumbnail((cell, cell))
            bg = Image.new("RGBA", t.size, (90, 90, 90, 255)); bg.alpha_composite(t)
            im.paste(bg.convert("RGB"), (x, y))
        d.text((x + 3, y + cell + 3), lab, fill=(255, 255, 255))
    os.makedirs(os.path.dirname(out), exist_ok=True)
    im.save(out)

def thumbs(ids, out, cell=256, cols=6):
    def one(i):
        try: return (i, fetch(f"https://cdn.polyhaven.com/asset_img/thumbs/{i}.png?width=256&height=256", f"{RAW}/thumbs/{i}.png"))
        except Exception as e: return (i + " ERR", None)
    with ThreadPoolExecutor(8) as ex: res = list(ex.map(one, ids))
    sheet(res, out, cell, cols)

def acg_thumbs(ids, out, cell=200, cols=8):
    def one(i):
        try: return (i, fetch(f"https://acg-media.struffelproductions.com/file/ambientCG-Web/media/thumbnail/256-PNG/{i}.png", f"{RAW}/thumbs/acg_{i}.png"))
        except Exception as e: return (i + " ERR", None)
    with ThreadPoolExecutor(8) as ex: res = list(ex.map(one, ids))
    sheet(res, out, cell, cols)
