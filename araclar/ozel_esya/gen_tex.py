"""Helper textures used by the Blender prop scripts (run with the venv python)."""
import math, os, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

SC = os.path.expanduser("~/zemheri_gecici/ozel_esya").replace("\\", "/")
TEX, FONTS = SC + "/tex", SC + "/dl/fonts"
os.makedirs(TEX, exist_ok=True)
random.seed(3)
rng = np.random.default_rng(3)


def font(name, size, wght=None):
    f = ImageFont.truetype(f"{FONTS}/{name}.ttf", size)
    if wght:
        f.set_variation_by_axes([wght])
    return f


def fbm(w, h, base=4, octs=7, gain=0.55):
    out = np.zeros((h, w), np.float32)
    amp, tot = 1.0, 0.0
    for o in range(octs):
        n = base * 2 ** o
        sm = Image.fromarray((rng.random((max(2, n * h // w), n)) * 255).astype(np.uint8))
        out += amp * np.asarray(sm.resize((w, h), Image.BICUBIC), np.float32) / 255
        tot += amp
        amp *= gain
    return out / tot


def grime(img, strength=0.35, color=(60, 45, 30), base=5):
    a = np.asarray(img.convert("RGB"), np.float32)
    h, w = a.shape[:2]
    m = np.clip((fbm(w, h, base) - 0.45) * 3, 0, 1)[..., None] * strength
    out = a * (1 - m) + np.array(color, np.float32) * m
    out += (rng.random((h, w, 1)) - 0.5) * 12
    res = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))
    if img.mode == "RGBA":
        res.putalpha(img.getchannel("A"))
    return res


def kilim():
    S = 1024
    red, ind, och, cre, brn, grn = (128, 30, 24), (26, 38, 68), (176, 122, 40), (205, 188, 150), (58, 32, 20), (54, 72, 44)
    im = Image.new("RGB", (S, S), red)
    d = ImageDraw.Draw(im)
    u = 16  # knot size: all shapes are stepped

    def diamond(cx, cy, r, cols):
        for k, c in enumerate(cols):
            rr = r - k * 2 * u
            for row in range(-rr, rr + 1, u):
                half = (rr - abs(row)) // u * u
                d.rectangle([cx - half - u // 2, cy + row - u // 2, cx + half + u // 2 - 1, cy + row + u // 2 - 1], fill=c)

    def band(y, h, c):
        d.rectangle([0, y, S, y + h - 1], fill=c)

    y = 0
    band(0, 64, brn)
    for x in range(0, S, 64):
        d.polygon([(x, 56), (x + 32, 8), (x + 64, 56)], fill=och)
        d.rectangle([x + 24, 32, x + 39, 55], fill=ind)
    band(64, 32, cre)
    for x in range(0, S, 32):
        d.rectangle([x, 72, x + 15, 87], fill=red)
    band(96, 320, red)
    for x in range(128, S + 1, 256):
        diamond(x % S if x < S else S, 256, 144, [cre, ind, och, red, ind])
    diamond(0, 256, 144, [cre, ind, och, red, ind])
    for x in range(0, S + 1, 256):
        diamond(x, 256, 48, [och, brn])
    band(416, 32, cre)
    for x in range(0, S, 64):
        d.rectangle([x, 424, x + 31, 439], fill=grn)
    band(448, 128, ind)
    for x in range(64, S, 128):
        diamond(x, 512, 56, [och, red])
    band(576, 32, cre)
    for x in range(0, S, 64):
        d.rectangle([x, 584, x + 31, 599], fill=red)
    band(608, 320, brn)
    for x in range(0, S + 1, 341):
        diamond(x, 768, 144, [och, red, cre, ind, och])
    band(928, 32, cre)
    band(960, 64, grn)
    for x in range(0, S, 64):
        d.polygon([(x, 968), (x + 32, 1016), (x + 64, 968)], fill=red)
    a = np.asarray(im, np.float32)
    # uneven dye lots along weft rows and ragged knot edges
    rows = np.repeat(rng.uniform(0.82, 1.12, S // 8), 8)[:, None, None]
    shift = (rng.integers(-3, 4, S // 4).repeat(4))
    a = np.stack([np.roll(a[i], shift[i], 0) for i in range(S)]) * rows
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    grime(im, 0.35, (80, 60, 45)).save(f"{TEX}/kilim.png")


def lace():
    S = 1024
    m = Image.new("L", (S, S), 0)
    d = ImageDraw.Draw(m)
    step = 64
    for y in range(-step, S, step // 2):
        for x in range(-step, S + step, step):
            cx = x + (step // 2 if (y // (step // 2)) % 2 else 0)
            d.ellipse([cx - 32, y - 32, cx + 32, y + 32], outline=215, width=3)
    for y in range(64, S - 180, 192):
        for x in range(64, S, 192):
            for k in range(8):
                a = k * math.pi / 4
                px, py = x + 34 * math.cos(a), y + 34 * math.sin(a)
                d.ellipse([px - 17, py - 17, px + 17, py + 17], fill=235, outline=255, width=3)
            d.ellipse([x - 15, y - 15, x + 15, y + 15], fill=40, outline=255, width=6)
    d.rectangle([0, S - 170, S, S - 150], fill=240)
    for x in range(0, S + 1, 128):
        d.pieslice([x - 64, S - 214, x + 64, S - 2], 0, 180, outline=250, width=9)
        d.pieslice([x - 40, S - 190, x + 40, S - 40], 0, 180, outline=230, width=6)
        d.ellipse([x - 12, S - 118, x + 12, S - 94], fill=250)
        d.line([x + 64, S - 150, x + 64, S - 108], fill=240, width=8)
    d.rectangle([0, 0, S, 24], fill=240)
    rgb = Image.new("RGB", (S, S), (216, 208, 188))
    rgb = grime(rgb, 0.5, (140, 110, 70))
    rgb.putalpha(m.filter(ImageFilter.GaussianBlur(0.6)))
    rgb.save(f"{TEX}/dantel.png")


def quilt():
    S = 1024
    im = Image.new("RGB", (S, S), (122, 24, 36))
    d = ImageDraw.Draw(im)
    for _ in range(190):  # woven flower motifs
        x, y, r = random.randrange(S), random.randrange(S), random.randint(9, 17)
        for ox in (-S, 0, S):
            for oy in (-S, 0, S):
                for k in range(5):
                    a = k * 2 * math.pi / 5
                    d.ellipse([x + ox + r * math.cos(a) - r * .62, y + oy + r * math.sin(a) - r * .62,
                               x + ox + r * math.cos(a) + r * .62, y + oy + r * math.sin(a) + r * .62], fill=(143, 44, 52))
                d.ellipse([x + ox - 4, y + oy - 4, x + ox + 4, y + oy + 4], fill=(176, 130, 70))
    for k in range(-S, 2 * S, 128):  # stitch lines (match the geometry dimples)
        for off in range(0, S, 14):
            for x, y in ((k + off, off), (k - off + S, off)):
                if 0 <= x < S:
                    d.ellipse([x - 2, y - 2, x + 2, y + 2], fill=(182, 140, 100))
    grime(im, 0.3, (60, 30, 25)).save(f"{TEX}/yorgan.png")

    cols = [(150, 176, 190), (205, 170, 150), (214, 200, 164), (140, 160, 126), (180, 90, 80)]
    im = Image.new("RGB", (S, S))
    d = ImageDraw.Draw(im)
    for j in range(8):
        for i in range(8):
            c = cols[(i * 2 + j * 3) % 5]
            x, y = i * 128, j * 128
            d.rectangle([x, y, x + 127, y + 127], fill=c)
            light = tuple(min(255, v + 30) for v in c)
            if (i + j) % 3 == 0:
                for a in range(16, 128, 32):
                    for b in range(16, 128, 32):
                        d.ellipse([x + a - 6, y + b - 6, x + a + 6, y + b + 6], fill=light)
            elif (i + j) % 3 == 1:
                for a in range(8, 128, 24):
                    d.line([x + a, y, x + a, y + 127], fill=light, width=6)
            for a in range(4, 128, 12):
                for p in ([x + a, y + 4, x + a + 6, y + 4], [x + 4, y + a, x + 4, y + a + 6]):
                    d.line(p, fill=(90, 70, 60), width=2)
    grime(im, 0.2, (90, 70, 50)).save(f"{TEX}/yorgan_cocuk.png")

    im = Image.new("RGB", (S, S), (196, 188, 168))
    d = ImageDraw.Draw(im)
    for x in range(0, S, 64):
        d.rectangle([x, 0, x + 17, S], fill=(88, 104, 126))
        d.rectangle([x + 26, 0, x + 30, S], fill=(88, 104, 126))
    grime(im, 0.55, (120, 90, 50), 3).save(f"{TEX}/silte.png")


def digits():
    W, H = 160, 1280
    base = np.full((H, W, 3), (176, 140, 70), np.float32)
    base *= (0.75 + 0.5 * fbm(W, H, 3))[..., None]
    im = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    f = font("oswald", 112, 700)
    for n in range(10):
        cy = (H - n * 128) % H
        for yy in (cy, cy + H, cy - H):
            d.text((W / 2 + 2, yy + 3), str(n), font=f, fill=(226, 196, 120), anchor="mm")
            d.text((W / 2, yy), str(n), font=f, fill=(22, 14, 8), anchor="mm")
        for yy in ((cy + 64) % H,):
            d.line([0, yy, W, yy], fill=(70, 52, 24), width=5)
    d.rectangle([0, 0, 8, H], fill=(90, 70, 35))
    d.rectangle([W - 9, 0, W, H], fill=(90, 70, 35))
    im.save(f"{TEX}/hane.png")


def clock_face():
    S = 1024
    im = Image.new("RGB", (S, S), (218, 204, 170))
    d = ImageDraw.Draw(im)
    c = S / 2
    for r, w in ((500, 6), (462, 3), (372, 3), (150, 2)):
        d.ellipse([c - r, c - r, c + r, c + r], outline=(40, 30, 22), width=w)
    for i in range(60):
        a = math.radians(i * 6)
        r0 = 432 if i % 5 == 0 else 446
        d.line([c + r0 * math.sin(a), c - r0 * math.cos(a), c + 462 * math.sin(a), c - 462 * math.cos(a)],
               fill=(30, 22, 16), width=12 if i % 5 == 0 else 4)
    f = font("playfair", 76, 700)
    for i, n in enumerate("XII I II III IIII V VI VII VIII IX X XI".split()):
        t = Image.new("RGBA", (260, 110), (0, 0, 0, 0))
        ImageDraw.Draw(t).text((130, 55), n, font=f, fill=(24, 18, 14, 255), anchor="mm")
        t = t.rotate(-i * 30, expand=True, resample=Image.BICUBIC)
        a = math.radians(i * 30)
        im.paste(t, (int(c + 395 * math.sin(a) - t.width / 2), int(c - 395 * math.cos(a) - t.height / 2)), t)
    for dx in (-110, 110):  # winding holes
        d.ellipse([c + dx - 26, c + 60, c + dx + 26, c + 112], fill=(60, 45, 28), outline=(140, 110, 60), width=8)
        d.rectangle([c + dx - 8, c + 77, c + dx + 8, c + 95], fill=(12, 8, 5))
    grime(im, 0.45, (130, 92, 48), 4).save(f"{TEX}/saat_kadran.png")


def car_faces():
    im = Image.new("RGB", (1024, 384), (14, 14, 15))
    d = ImageDraw.Draw(im)
    f, small = font("oswald", 34, 500), font("oswald", 24, 400)

    def gauge(cx, cy, r, labels, unit, ang):
        d.ellipse([cx - r - 12, cy - r - 12, cx + r + 12, cy + r + 12], fill=(120, 120, 122))
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(8, 8, 9))
        n = len(labels)
        for i in range((n - 1) * 5 + 1):
            a = math.radians(-130 + 260 * i / ((n - 1) * 5))
            r0 = r - (26 if i % 5 == 0 else 15)
            d.line([cx + r0 * math.sin(a), cy - r0 * math.cos(a), cx + (r - 6) * math.sin(a), cy - (r - 6) * math.cos(a)],
                   fill=(214, 210, 190), width=4 if i % 5 == 0 else 2)
        for i, t in enumerate(labels):
            a = math.radians(-130 + 260 * i / (n - 1))
            d.text((cx + (r - 48) * math.sin(a), cy - (r - 48) * math.cos(a)), t, font=f, fill=(226, 222, 200), anchor="mm")
        d.text((cx, cy + r * 0.45), unit, font=small, fill=(160, 158, 144), anchor="mm")
        a = math.radians(ang)
        d.line([cx - 20 * math.sin(a), cy + 20 * math.cos(a), cx + (r - 30) * math.sin(a), cy - (r - 30) * math.cos(a)],
               fill=(210, 72, 28), width=8)
        d.ellipse([cx - 20, cy - 20, cx + 20, cy + 20], fill=(38, 38, 40))

    gauge(330, 192, 165, ["0", "20", "40", "60", "80", "100", "120", "140", "160"], "km/h", -130)
    gauge(690, 192, 165, ["0", "1", "2", "3", "4", "5", "6"], "d/dak x1000", -130)
    gauge(78, 130, 56, ["C", "", "H"], "", -100)
    gauge(946, 130, 56, ["0", "½", "1"], "", -60)
    d.rectangle([475, 300, 548, 340], fill=(230, 226, 210))
    d.text((512, 320), "04718", font=small, fill=(20, 20, 20), anchor="mm")
    for i, c in enumerate([(120, 30, 20), (150, 110, 20), (25, 90, 35), (30, 50, 120)]):
        d.rectangle([40 + i * 44, 300, 72 + i * 44, 330], fill=c)
    grime(im, 0.12, (90, 80, 60)).save(f"{TEX}/gosterge.png")

    im = Image.new("RGB", (1024, 288), (120, 118, 112))
    d = ImageDraw.Draw(im)
    d.rectangle([12, 12, 1012, 276], fill=(20, 20, 22))
    d.rectangle([232, 34, 792, 150], fill=(196, 164, 96))
    for i, t in enumerate(["88", "92", "96", "100", "104", "108"]):
        d.text((270 + i * 96, 62), t, font=font("oswald", 30, 500), fill=(40, 25, 10), anchor="mm")
    for i, t in enumerate(["540", "700", "900", "1200", "1400", "1600"]):
        d.text((270 + i * 96, 118), t, font=font("oswald", 26, 400), fill=(40, 25, 10), anchor="mm")
    for x in range(250, 780, 12):
        d.line([x, 84, x, 98], fill=(60, 40, 16), width=2)
    d.line([566, 34, 566, 150], fill=(170, 20, 12), width=6)
    for x in range(250, 780, 90):
        d.rectangle([x, 186, x + 70, 248], fill=(150, 148, 142), outline=(60, 60, 60), width=4)
    d.text((115, 250), "SES", font=font("oswald", 24, 400), fill=(200, 198, 188), anchor="mm")
    d.text((908, 250), "İSTASYON", font=font("oswald", 24, 400), fill=(200, 198, 188), anchor="mm")
    grime(im, 0.2, (90, 80, 60)).save(f"{TEX}/radyo.png")


def frost(name, w, h, amount=1.0):
    """RGBA ice: feathery ferns growing from the edges, clearer towards the centre"""
    layer = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(layer)

    def fern(x, y, a, length, width, depth):
        steps = max(3, int(length / 9))
        for i in range(steps):
            nx, ny = x + math.cos(a) * 9, y + math.sin(a) * 9
            d.line([x, y, nx, ny], fill=int(120 + 110 * (1 - i / steps)), width=max(1, int(width * (1 - i / steps))))
            x, y = nx, ny
            a += random.uniform(-0.13, 0.13)
            if depth and i % 2 == 0:
                for s in (-1, 1):
                    fern(x, y, a + s * random.uniform(0.75, 1.05), length * (1 - i / steps) * 0.34, width * 0.6, depth - 1)

    per = 2 * (w + h)
    for _ in range(int(per / 34 * amount)):
        side = random.randrange(4)
        x, y, a = [(random.uniform(0, w), h, -math.pi / 2), (random.uniform(0, w), 0, math.pi / 2),
                   (0, random.uniform(0, h), 0.0), (w, random.uniform(0, h), math.pi)][side]
        fern(x, y, a + random.uniform(-0.9, 0.9), random.uniform(0.08, 0.34) * min(w, h) * (1.25 if side == 0 else 1), 4, 2)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    edge = np.maximum(np.abs(xx / w * 2 - 1) ** 3, np.abs(yy / h * 2 - 1) ** 2.4)
    edge = np.maximum(edge, np.clip((yy / h - 0.82) * 3.6, 0, 1))
    clouds = fbm(w, h, 6)
    ferns = np.asarray(layer.filter(ImageFilter.GaussianBlur(0.7)), np.float32) / 255
    speck = np.clip((fbm(w, h, 120, 2) - 0.62) * 6, 0, 1)
    base = np.clip(edge * 1.3 + (clouds - 0.55) * (0.3 + 0.9 * edge), 0, 1)
    alpha = np.clip(0.035 + base * 0.82 + ferns * (0.3 + 0.35 * edge) + speck * 0.3 * (0.1 + edge), 0, 0.96)
    col = np.zeros((h, w, 4), np.uint8)
    lum = np.clip(150 + ferns * 85 + clouds * 30, 0, 255)
    col[..., 0] = lum * 0.90
    col[..., 1] = lum * 0.96
    col[..., 2] = np.clip(lum * 1.07, 0, 255)
    col[..., 3] = (alpha * 255).astype(np.uint8)
    Image.fromarray(col, "RGBA").save(f"{TEX}/{name}.png")


def embers():
    S = 512
    n = fbm(S, S, 6)
    n2 = fbm(S, S, 24, 4)
    hot = np.clip((n - 0.42) * 4, 0, 1) * np.clip((n2 - 0.35) * 3, 0, 1)
    cracks = np.clip(1 - np.abs(fbm(S, S, 14, 3) - 0.5) * 14, 0, 1) * np.clip((n - 0.3) * 3, 0, 1)
    v = np.clip(hot * 0.8 + cracks, 0, 1)
    rgb = np.stack([np.clip(v * 2.2, 0, 1), np.clip(v * v * 0.95, 0, 1), np.clip((v - 0.75) * 1.6, 0, 1)], -1)
    Image.fromarray((rgb * 255).astype(np.uint8)).save(f"{TEX}/kor_emis.png")
    base = (28 + n2 * 60)[..., None] * np.array([1.0, 0.85, 0.75])
    Image.fromarray(np.clip(base, 0, 255).astype(np.uint8)).save(f"{TEX}/kor_renk.png")


def labels():
    im = Image.new("RGB", (1024, 344), (222, 212, 184))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 1024, 60], fill=(150, 52, 36))
    for y in (150, 230, 306):
        d.line([40, y, 984, y], fill=(120, 130, 150), width=3)
    grime(im, 0.3, (140, 105, 60)).save(f"{TEX}/etiket_bos.png")


def phone_dial():
    S = 512
    im = Image.new("RGB", (S, S), (206, 196, 168))
    d = ImageDraw.Draw(im)
    for i, n in enumerate("1234567890"):
        a = math.radians(60 + i * 30)
        d.text((256 + 180 * math.cos(a), 256 - 180 * math.sin(a)), n, font=font("oswald", 46, 600), fill=(20, 16, 12), anchor="mm")
    d.ellipse([176, 176, 336, 336], fill=(228, 220, 196), outline=(90, 70, 40), width=5)
    d.text((256, 242), "KÖY SANTRALİ", font=font("oswald", 19, 500), fill=(40, 30, 20), anchor="mm")
    d.text((256, 276), "37", font=font("caveat", 40, 600), fill=(30, 30, 80), anchor="mm")
    grime(im, 0.25, (120, 90, 55)).save(f"{TEX}/kadran.png")


def seat_cloth():
    S = 512
    a = np.zeros((S, S, 3), np.float32) + np.array((104, 72, 46), np.float32)
    x = np.arange(S) % 128
    for lo, hi, c in ((0, 30, (78, 52, 34)), (36, 40, (168, 128, 78)), (46, 52, (130, 56, 34)), (58, 62, (168, 128, 78)), (68, 98, (78, 52, 34))):
        a[:, (x >= lo) & (x < hi)] = c
    a *= (0.86 + 0.28 * fbm(S, S, 64, 3))[..., None]
    grime(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)), 0.2, (60, 45, 30)).save(f"{TEX}/koltuk.png")


def plates():
    for name, txt in (("plaka", "37 AT 994"),):
        im = Image.new("RGB", (520, 112), (216, 214, 204))
        d = ImageDraw.Draw(im)
        d.rectangle([4, 4, 515, 107], outline=(20, 20, 20), width=6)
        d.text((260, 57), txt, font=font("oswald", 82, 600), fill=(18, 18, 18), anchor="mm")
        grime(im, 0.6, (110, 92, 70), 3).save(f"{TEX}/{name}.png")


if __name__ == "__main__":
    kilim()
    lace()
    quilt()
    digits()
    clock_face()
    car_faces()
    frost("buz_on", 1024, 448)
    frost("buz_yan", 768, 512, 1.3)
    frost("lamba_is", 256, 256, 0)
    embers()
    labels()
    phone_dial()
    seat_cloth()
    plates()
    print("ok")
