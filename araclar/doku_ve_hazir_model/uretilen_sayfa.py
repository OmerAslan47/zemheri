"""Contact sheet of generated textures: composited over a backdrop and lit with their normal."""
import numpy as np
from ortak import *
def lit(ad, f="renk", nf="normal", bg=None, size=480):
    d = f"{PROJE}/dokular/{ad}"
    p = f"{d}/{f}.png" if os.path.exists(f"{d}/{f}.png") else f"{d}/{f}.jpg"
    c = Image.open(p).convert("RGBA"); c.thumbnail((size, size), Image.LANCZOS)
    n = np.asarray(Image.open(f"{d}/{nf}.jpg").convert("RGB").resize(c.size, Image.LANCZOS), np.float32) / 127.5 - 1
    a = np.asarray(c, np.float32) / 255
    L = np.array([-0.55, 0.6, 0.58]); L /= np.linalg.norm(L)
    sh = np.clip((n * L).sum(-1), 0, 1)[..., None]
    col = a[..., :3] * (0.3 + 1.2 * sh)
    if bg:
        b = np.asarray(Image.open(f"{PROJE}/dokular/{bg}/renk.jpg").convert("RGB").resize(c.size), np.float32) / 255
    else:
        b = np.full(col.shape, 0.16)
    o = np.clip(col * a[..., 3:] + b * (1 - a[..., 3:]), 0, 1)
    q = f"{RAW}/g_{ad}_{f}.png"; Image.fromarray((o * 255).astype(np.uint8)).save(q); return q
items = [("kilim_1", lit("kilim_1")), ("kilim_2", lit("kilim_2")), ("saman", lit("saman")), ("cam_buzlu", lit("cam_buzlu")),
         ("pencere_kir", lit("pencere_kir", bg="duvar_siva")), ("dantel", lit("dantel")),
         ("iz_ayak wet", lit("iz_ayak", bg="zemin_tahta")), ("iz_ayak kar", lit("iz_ayak", "renk_kar", "normal_kar", "zemin_tahta")),
         ("iz_tirnak", lit("iz_tirnak", bg="kapi_ahsap")), ("kir_leke_1", lit("kir_leke_1", bg="duvar_siva")),
         ("kir_leke_2", lit("kir_leke_2", bg="duvar_siva")), ("kir_leke_3", lit("kir_leke_3", bg="duvar_siva")),
         ("kar_iz", lit("kar_iz", bg="kar")), ("kagit_1", lit("kagit_1")), ("kagit_2", lit("kagit_2")), ("kagit_3", lit("kagit_3"))]
sheet(items, f"{ONIZLEME}/uretilen.png", 480, 4)
