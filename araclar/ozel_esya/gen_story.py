"""2D story items (venv python). Needs foto_sahne.py to have run for the photo."""
import json, math, os, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from gen_tex import font, fbm, grime, TEX, rng

OUT = os.path.expanduser("~/Desktop/Oyun/proje/dokular/hikaye").replace("\\", "/")
os.makedirs(OUT, exist_ok=True)
random.seed(8)

# ------------------------------------------------------------------ crayon drawing
W, H = 1448, 1024     # drawn large, saved at 1024 wide
grain = (fbm(W, H, 260, 3) * 0.65 + rng.random((H, W)).astype(np.float32) * 0.35)


def paper(w, h, color=(232, 228, 214)):
    a = np.zeros((h, w, 3), np.float32) + np.array(color, np.float32)
    a *= (0.93 + 0.12 * fbm(w, h, 8))[..., None]
    a += (rng.random((h, w, 1)).astype(np.float32) - 0.5) * 10
    return a


img = paper(W, H)


def wax(mask, color, strength=0.93):
    """composite a stroke mask with broken, waxy coverage"""
    global img
    m = np.asarray(mask, np.float32) / 255
    cov = np.clip((grain - 0.30) * 3.2, 0, 1)
    a = (m * (0.25 + 0.75 * cov) * strength)[..., None]
    img = img * (1 - a) + np.array(color, np.float32) * a


def stroke(d, pts, width, jitter=2.0, press=255):
    out = []
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        n = max(2, int(math.hypot(x1 - x0, y1 - y0) / 14))
        for i in range(n + 1):
            t = i / n
            out.append((x0 + (x1 - x0) * t + random.gauss(0, jitter), y0 + (y1 - y0) * t + random.gauss(0, jitter)))
    d.line(out, fill=press, width=width, joint="curve")


def layer(color, fn, strength=0.93):
    m = Image.new("L", (W, H), 0)
    fn(ImageDraw.Draw(m))
    wax(m, color, strength)


def scribble(color, poly, gap=13, width=13, ang=55, strength=0.85):
    """child's colouring: zigzag hatching that spills a bit over the shape"""
    xs, ys = [p[0] for p in poly], [p[1] for p in poly]
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    r = math.hypot(max(xs) - min(xs), max(ys) - min(ys)) / 2 + 20
    hatch = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(hatch)
    a = math.radians(ang)
    u, v = (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a))
    k, side, pts = -r, 1, []
    while k < r:
        pts.append((cx + u[0] * side * r + v[0] * k, cy + u[1] * side * r + v[1] * k))
        side = -side
        k += gap * random.uniform(0.7, 1.3)
    stroke(d, pts, width, 3, 230)
    clip = Image.new("L", (W, H), 0)
    ImageDraw.Draw(clip).polygon(poly, fill=255)
    clip = clip.filter(ImageFilter.MaxFilter(7))
    wax(Image.fromarray((np.asarray(hatch, np.uint16) * np.asarray(clip, np.uint16) // 255).astype(np.uint8)), color, strength)


def outline(color, pts, width=9, closed=False):
    if closed:
        pts = pts + [pts[0], pts[1]]
    layer(color, lambda d: stroke(d, pts, width, 1.8))


def ellipse_pts(cx, cy, rx, ry, n=22):
    return [(cx + rx * math.cos(2 * math.pi * i / n), cy + ry * math.sin(2 * math.pi * i / n)) for i in range(n)]


def shape(pts, fill, line=(40, 34, 30), width=8, **k):
    scribble(fill, pts, **k)
    outline(line, pts, width, True)


def write(text, x, y, size, color, jit=1.0, fnt="patrick"):
    m = Image.new("L", (W, H), 0)
    f = font(fnt, size)
    for ch in text:
        t = Image.new("L", (size * 2, size * 2), 0)
        ImageDraw.Draw(t).text((size * 0.5, size * 1.4), ch, font=f, fill=255, anchor="ls", stroke_width=max(1, size // 36), stroke_fill=255)
        t = t.rotate(random.uniform(-9, 9) * jit, resample=Image.BICUBIC, center=(size, size))
        m.paste(255, (int(x - size * 0.5), int(y - size * 1.4 + random.uniform(-4, 4) * jit)), t)
        x += f.getlength(ch) * 1.04
    wax(m.filter(ImageFilter.MaxFilter(3)), color, 1.0)


# sky and snow
x0 = -30
while x0 < W:
    wd = random.randint(170, 420)
    scribble((66, 92, 150), [(x0, 0), (x0 + wd, 0), (x0 + wd + random.randint(-40, 60), 130 + random.randint(-40, 70)), (x0 + random.randint(-50, 40), 150 + random.randint(-30, 40))],
             random.randint(17, 30), 14, random.randint(8, 52), 0.62)
    x0 += wd - random.randint(20, 90)
scribble((150, 176, 205), [(0, 800), (380, 770), (900, 810), (W, 780), (W, H), (0, H)], 30, 12, 12, 0.55)
outline((90, 120, 165), [(0, 800), (380, 772), (900, 808), (W, 780)], 8)
# house
shape([(540, 420), (1010, 420), (1012, 800), (538, 802)], (150, 96, 52), gap=17, ang=8)
for y in (490, 560, 630, 700):
    outline((96, 58, 34), [(545, y), (1005, y + random.randint(-6, 6))], 5)
shape([(500, 430), (775, 215), (1055, 428)], (168, 46, 38), gap=14, ang=-40)
outline((236, 236, 240), [(505, 418), (640, 312), (775, 206), (905, 308), (1050, 416)], 30)
outline((120, 150, 190), [(505, 402), (775, 190), (1050, 400)], 5)
shape([(900, 240), (955, 240), (955, 345), (900, 302)], (110, 80, 66))
layer((90, 88, 92), lambda d: stroke(d, [(928, 226), (955, 195), (920, 172), (962, 145), (940, 112), (990, 90), (1010, 60)], 10, 3), 0.75)
for wx0 in (575, 905):
    shape([(wx0, 500), (wx0 + 80, 500), (wx0 + 80, 578), (wx0, 578)], (240, 190, 50), gap=10, ang=30)
    outline((60, 40, 25), [(wx0 + 40, 500), (wx0 + 40, 578)], 6)
    outline((60, 40, 25), [(wx0, 539), (wx0 + 80, 539)], 6)
shape([(718, 590), (832, 590), (834, 800), (716, 801)], (84, 48, 30), gap=10, ang=75)
layer((220, 190, 60), lambda d: d.ellipse([806, 690, 822, 708], fill=255))
# the visitor: far too tall, scribbled black, arms down to the ground, standing at the door
BLK = (16, 14, 18)
body = [(848, 335), (868, 318), (897, 330), (903, 372), (918, 420), (912, 610), (926, 800), (892, 806), (880, 640), (866, 806), (834, 804), (850, 620), (842, 430), (860, 385)]
scribble(BLK, body, 6, 11, 80, 1.0)
scribble(BLK, body, 9, 9, -35, 0.9)
outline(BLK, body, 8, True)
for pts in ([(852, 430), (808, 540), (790, 660), (772, 762)], [(908, 430), (945, 560), (952, 690), (968, 790)]):
    outline(BLK, pts, 13)
    for k in range(-2, 3):
        outline(BLK, [pts[-1], (pts[-1][0] + k * 13 - 4, pts[-1][1] + 34 - abs(k) * 5)], 5)
for x in (862, 888):
    layer((225, 225, 222), lambda d, x=x: stroke(d, ellipse_pts(x, 352, 6, 8, 10) + [ellipse_pts(x, 352, 6, 8, 10)[0]], 4, 0.6))
# father
SKIN = (214, 156, 118)
for s in (-1, 1):
    outline((52, 44, 60), [(215 + s * 16, 700), (215 + s * 34, 852)], 20)
shape([(170, 540), (262, 540), (280, 712), (152, 712)], (48, 70, 128), gap=11)
outline((48, 70, 128), [(175, 555), (130, 650)], 18)
outline((48, 70, 128), [(258, 555), (305, 640), (348, 668)], 18)
shape(ellipse_pts(216, 488, 50, 54), SKIN, gap=10)
outline((40, 28, 20), [(168, 468), (182, 436), (215, 426), (252, 438), (266, 470)], 17)
outline((40, 28, 20), [(190, 512), (216, 503), (244, 512)], 11)
for x in (198, 236):
    layer((35, 28, 26), lambda d, x=x: d.ellipse([x - 6, 474, x + 6, 488], fill=255))
outline((150, 60, 50), [(200, 525), (216, 531), (234, 524)], 6)
# Elif: cream hat, red coat, holding father's hand
for s in (-1, 1):
    outline((60, 46, 44), [(400 + s * 12, 780), (400 + s * 20, 862)], 15)
shape([(378, 668), (424, 668), (458, 792), (344, 792)], (196, 34, 40), gap=9, ang=65)
outline((196, 34, 40), [(382, 684), (348, 668)], 15)
outline((196, 34, 40), [(420, 684), (456, 738)], 15)
shape(ellipse_pts(400, 630, 38, 40), SKIN, gap=10)
shape([(358, 615), (366, 580), (400, 562), (436, 580), (443, 615), (400, 602)], (226, 204, 150), (130, 104, 60), 6, gap=8)
shape(ellipse_pts(400, 556, 14, 14, 12), (226, 204, 150), (130, 104, 60), 5, gap=6)
for s in (-1, 1):
    outline((96, 56, 26), [(400 + s * 36, 630), (400 + s * 50, 668), (400 + s * 44, 694)], 10)
for x in (386, 414):
    layer((35, 28, 26), lambda d, x=x: d.ellipse([x - 5, 624, x + 5, 636], fill=255))
outline((160, 50, 50), [(386, 650), (400, 658), (415, 649)], 6)
# Karabas
DOG = (22, 18, 18)
dog = ellipse_pts(1165, 795, 96, 52)
shape(dog, DOG, DOG, gap=7, ang=20, strength=1.0)
scribble(DOG, dog, 9, 9, -50, 0.9)
head = ellipse_pts(1072, 732, 46, 42)
shape(head, DOG, DOG, gap=7, strength=1.0)
for e in ([(1042, 705), (1030, 660), (1064, 695)], [(1085, 694), (1116, 665), (1108, 718)]):
    shape(e, DOG, DOG, gap=6, width=6)
for x in (1112, 1148, 1195, 1232):
    outline(DOG, [(x, 825), (x + random.randint(-8, 8), 885)], 16)
outline(DOG, [(1250, 778), (1300, 740), (1292, 700)], 16)
layer((230, 230, 228), lambda d: d.ellipse([1050, 718, 1066, 734], fill=255))
layer((190, 50, 50), lambda d: stroke(d, [(1040, 752), (1034, 776), (1046, 780)], 9, 1), 0.95)
# snowflakes
for _ in range(95):
    x, y, r = random.randrange(W), random.randrange(10, 780), random.randint(5, 10)
    for k in range(3):
        a = k * math.pi / 3 + random.uniform(-0.3, 0.3)
        layer((250, 250, 255) if y < 190 else (120, 150, 200), lambda d: d.line([x - r * math.cos(a), y - r * math.sin(a), x + r * math.cos(a), y + r * math.sin(a)], fill=255, width=4), 0.8)
# labels
write("BABAM", 135, 935, 58, (40, 60, 130))
write("BEN", 362, 955, 58, (170, 30, 36))
write("KARABAŞ", 1060, 958, 62, (24, 20, 20))
write("dışarıdaki amca", 1010, 250, 66, (18, 14, 20), 1.2)
layer((18, 14, 20), lambda d: (stroke(d, [(1070, 272), (975, 318), (912, 350)], 7, 2), stroke(d, [(940, 320), (912, 350), (952, 352)], 7, 2)))
write("Elif  8 yaşında", 40, 1000, 44, (60, 110, 60))
# paper creases and a tea ring
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
for d, s in ((xx - W * 0.502 + (yy - H / 2) * 0.012, 1), (yy - H * 0.49 - (xx - W / 2) * 0.008, 1)):
    img += (np.exp(-((d - 3) / 4) ** 2) * 16 - np.exp(-((d + 3) / 4) ** 2) * 20)[..., None]
ring = np.exp(-((np.hypot(xx - 1340, yy - 120) - 86) / 5) ** 2) * fbm(W, H, 30)
img = img * (1 - ring[..., None] * 0.6) + np.array((150, 108, 60)) * ring[..., None] * 0.6
edge = np.clip((np.maximum(np.abs(xx / W * 2 - 1) ** 9, np.abs(yy / H * 2 - 1) ** 9)) * 0.7, 0, 1)[..., None]
img = img * (1 - edge) + np.array((172, 150, 112)) * edge
Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).resize((1024, 724), Image.LANCZOS).save(f"{OUT}/elif_resmi.png")


# ------------------------------------------------------------------ calendar leaf
def calendar():
    W, H = 768, 1024
    im = Image.fromarray(np.clip(paper(W, H, (218, 204, 164)), 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    ink, red = (38, 30, 24), (140, 34, 26)

    def t(xy, s, size, fnt="playfair", w=None, c=ink, a="mm"):
        d.text(xy, s, font=font(fnt, size, w), fill=c, anchor=a)
    d.rectangle([36, 62, W - 36, H - 40], outline=ink, width=5)
    d.rectangle([48, 74, W - 48, H - 52], outline=ink, width=2)
    t((W / 2, 128), "ARALIK", 74, "oswald", 600)
    t((110, 128), "1961", 36, "oswald", 500, red)
    t((W - 110, 128), "1961", 36, "oswald", 500, red)
    d.line([48, 182, W - 48, 182], fill=ink, width=4)
    t((W / 2, 420), "22", 420, "playfair", 900)
    t((W / 2, 670), "CUMA", 92, "oswald", 600)
    d.line([120, 728, W - 120, 728], fill=ink, width=2)
    t((W / 2, 786), "Zemheri başlangıcı", 58, "playfair", 700, red)
    t((W / 2, 848), "Erbain. En uzun geceler.", 30, "playfair", 400)
    d.line([48, 884, W - 48, 884], fill=ink, width=2)
    for x, a, b in ((150, "Hicrî", "14 Recep 1381"), (W - 150, "Rumî", "9 K. Evvel 1377")):
        t((x, 914), a, 26, "oswald", 500, red)
        t((x, 950), b, 27, "playfair", 500)
    d.line([W / 2, 884, W / 2, H - 52], fill=ink, width=2) if False else None
    t((W / 2, 914), "Gün: 356", 26, "oswald", 400)
    t((W / 2, 950), "Kalan: 9", 26, "oswald", 400)
    im = grime(im, 0.45, (132, 98, 52), 4)
    # torn top edge and stub holes (transparent)
    alpha = Image.new("L", (W, H), 255)
    a = ImageDraw.Draw(alpha)
    tear = [(0, 0)] + [(x, 20 + random.uniform(-9, 13) + 6 * math.sin(x / 53)) for x in range(0, W + 8, 8)] + [(W, 0)]
    a.polygon(tear, fill=0)
    for x in (230, W - 230):
        a.ellipse([x - 13, 34, x + 13, 60], fill=0)
    a.polygon([(W, H), (W - 70, H), (W, H - 54)], fill=0)
    im.putalpha(alpha)
    im.save(f"{OUT}/takvim_1961.png")


# ------------------------------------------------------------------ cassette labels (80 x 24 mm)
def label(n, l1, l2, size1=118, size2=92):
    W, H = 1024, 308
    im = Image.fromarray(np.clip(paper(W, H, (224, 214, 186)), 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W, 40], fill=(146, 50, 34))
    d.text((24, 20), "C-60  •  DÜŞÜK GÜRÜLTÜ", font=font("oswald", 26, 500), fill=(230, 220, 196), anchor="lm")
    d.text((W - 24, 20), "A", font=font("oswald", 32, 700), fill=(230, 220, 196), anchor="rm")
    for y in (170, 278):
        d.line([30, y, W - 30, y], fill=(130, 140, 156), width=3)
    ink = Image.new("L", (W, H), 0)
    k = ImageDraw.Draw(ink)
    k.text((W / 2, 118), l1, font=font("caveat", size1, 600), fill=255, anchor="mm")
    k.text((W / 2 + 30, 228), l2, font=font("caveat", size2, 500), fill=255, anchor="mm")
    ink = ink.rotate(random.uniform(-0.7, 0.7), resample=Image.BICUBIC, center=(W / 2, H / 2))
    a = np.asarray(im, np.float32)
    m = (np.asarray(ink, np.float32) / 255 * (0.72 + 0.4 * fbm(W, H, 40, 3)))[..., None]
    m = np.clip(m, 0, 1)
    a = a * (1 - m) + np.array((24, 34, 96), np.float32) * m
    grime(Image.fromarray(a.astype(np.uint8)), 0.3, (136, 100, 56), 5).save(f"{OUT}/kaset_etiket_{n}.png")


# ------------------------------------------------------------------ the 1961 photograph
def photo():
    raw = Image.open(f"{TEX}/foto_ham.png").convert("L")
    heads = json.load(open(f"{TEX}/foto_yuz.json"))
    W, H = raw.size
    soft = raw.filter(ImageFilter.GaussianBlur(1.0))
    a = np.asarray(soft, np.float32) / 255
    smear = np.asarray(raw.filter(ImageFilter.GaussianBlur(3.6)), np.float32) / 255
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    for hx, hy in heads:      # faces washed out: unreadable
        k = np.exp(-(((xx - hx) / 12) ** 2 + ((yy - hy - 2) / 13) ** 2) ** 2) * 0.82
        a = a * (1 - k) + (smear * 0.75 + 0.2) * k
    a = np.clip((a - 0.5) * 1.12 + 0.53, 0, 1)
    a = 0.13 + a * 0.76                                             # faded blacks and whites
    r = np.hypot((xx - W / 2) / W, (yy - H / 2) / H)
    a *= 1 - np.clip(r - 0.34, 0, 1) * 0.75                          # vignette
    fade = np.clip((fbm(W, H, 3) - 0.52) * 2.6, 0, 1)
    a = a * (1 - fade * 0.55) + 0.86 * fade * 0.55
    leak = np.clip(1 - np.hypot(xx - W * 0.98, (yy - H * 0.06) * 1.3) / (W * 0.33), 0, 1)
    a = a + leak * 0.4
    a += (fbm(W, H, 300, 2) - 0.5) * 0.19                            # grain
    stain = np.clip((fbm(W, H, 5) - 0.6) * 5, 0, 1)
    rim = np.clip(1 - np.abs(fbm(W, H, 5) - 0.6) * 22, 0, 1)
    marks = Image.new("L", (W, H), 128)
    d = ImageDraw.Draw(marks)
    for _ in range(16):
        x, y = random.uniform(0, W), random.uniform(0, H)
        pts = [(x, y)]
        ang = random.uniform(0, math.tau)
        for _ in range(random.randint(2, 7)):
            ang += random.uniform(-0.35, 0.35)
            x, y = x + 22 * math.cos(ang), y + 22 * math.sin(ang)
            pts.append((x, y))
        d.line(pts, fill=random.choice((196, 205, 70)), width=1)
    for _ in range(230):
        x, y, s = random.uniform(0, W), random.uniform(0, H), random.choice((0.8, 1, 1, 1.5, 2.6))
        d.ellipse([x - s, y - s, x + s, y + s], fill=random.choice((230, 215, 40)))
    crease = [(0, H * 0.20), (W * 0.11, H * 0.12), (W * 0.19, 0)]
    d.line(crease, fill=238, width=4)
    d.line([(W * 0.64, H), (W * 0.69, H * 0.8), (W * 0.665, H * 0.62), (W * 0.70, H * 0.5)], fill=215, width=2)
    a += (np.asarray(marks.filter(ImageFilter.GaussianBlur(0.5)), np.float32) - 128) / 255 * 0.8
    a = np.clip(a, 0, 1)
    tone = np.stack([a * 1.0 + 0.012, a * 0.955 + 0.008, a * 0.875], -1)   # yellowed silver print
    tone = tone * (1 - stain[..., None] * 0.22 * np.array((0.3, 0.6, 1.0))) - rim[..., None] * 0.05
    rgb = np.clip(tone * 255, 0, 255)
    border = 30
    edge = np.minimum(np.minimum(xx, W - 1 - xx), np.minimum(yy, H - 1 - yy))
    jag = border + 3 * np.sin(xx / 9) * np.sin(yy / 9)
    bm = np.clip(jag - edge, 0, 1)[..., None]
    white = paper(W, H, (222, 213, 190)) - (fade * 0 + stain * 40)[..., None]
    rgb = rgb * (1 - bm) + white * bm
    torn = np.clip(1 - (xx + (H - yy)) / (90 + 26 * fbm(W, H, 40)), 0, 1)
    rgb = np.where((torn > 0.02)[..., None], np.array((52, 40, 28), np.float32), rgb)
    Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)).save(f"{OUT}/foto_kardesler.png")


calendar()
label(1, "Zehra Karaca - Kaset 1", "14.8.1978", 112)
label(2, "Kaset 2", "Zehra Karaca  •  1978", 140, 80)
label(3, "Yusuf'a", "ninenden", 160, 74)
photo()
print("ok")
