"""small hand props"""
import bpy, math, random
from mathutils import Vector, noise as mnoise
from lib import *
from props_ev1 import walnut, brass, black_iron


def circle(c, r, n=32, plane="xy"):
    return arc(c, r, 0, 360, n, plane)[:-1]


@prop
def gaz_lambasi():
    br = brass(cd=0.012)
    br2 = mat("metal", srgb(128, 96, 48), tarnish=srgb(48, 36, 20), rough=0.34, cd=0.012)
    wick = mat("fabric", srgb(24, 18, 14))
    body = [lathe([(0, 0), (0.078, 0), (0.08, 0.006), (0.072, 0.014), (0.05, 0.02), (0.024, 0.032), (0.016, 0.055),
                   (0.02, 0.07), (0.016, 0.078), (0.03, 0.085), (0.07, 0.098), (0.085, 0.12), (0.082, 0.14), (0.06, 0.158),
                   (0.028, 0.166), (0.028, 0.178), (0.02, 0.182), (0.02, 0.19), (0, 0.19)], br, 48),
            lathe([(0.02, 0.182), (0.040, 0.186), (0.043, 0.212), (0.038, 0.214), (0.036, 0.19), (0.02, 0.19)], br2, 48),
            box((0.016, 0.004, 0.012), (0, 0, 0.196), wick, 0.001),
            cyl(0.004, 0.035, (0.05, 0, 0.188), br2, "x", 10, 0.001),
            cyl(0.014, 0.006, (0.068, 0, 0.188), br2, "x", 28, 0.0015)]
    for i in range(18):
        a = i / 18 * 2 * math.pi
        body.append(box((0.006, 0.003, 0.028), (0.0425 * math.cos(a), 0.0425 * math.sin(a), 0.222), br2, 0.0008, (0, 0, math.degrees(a) + 90), seg=1))
    body.append(tube(circle((0, 0, 0.236), 0.043, 48), 0.0025, br2, 6, closed=True))
    for z in (0.012, 0.15):
        body.append(tube(circle((0, 0, z), 0.073 if z < 0.1 else 0.07, 48), 0.0022, br2, 6, closed=True))
    govde = node("govde", body)
    glass = flat_mat("lamba_cam", (0.75, 0.72, 0.65), rough=0.05, alpha=0.18, double=True)
    node("cam", lathe([(0.037, 0.212), (0.052, 0.235), (0.058, 0.265), (0.05, 0.3), (0.031, 0.335), (0.027, 0.37), (0.028, 0.42), (0.031, 0.425)],
                      glass, 48), (0, 0, 0.212), govde)
    flame = flat_mat("alev", (1.0, 0.55, 0.15), rough=1, emit=(1.0, 0.45, 0.1), emit_strength=6.0, alpha=0.9)
    node("alev", lathe([(0, 0.201), (0.008, 0.212), (0.0075, 0.224), (0.004, 0.24), (0, 0.256)], flame, 16), (0, 0, 0.201), govde)
    empty("isik_noktasi", (0, 0, 0.228), govde)
    export("gaz_lambasi", "Pirinç gaz lambası; cam ayrı düğüm, alev (alev) istenirse gizlenir.", 512)


@prop
def cay_takimi():
    """double teapot + two tulip glasses on a tray"""
    steel = mat("metal", srgb(176, 176, 172), tarnish=srgb(100, 90, 72), rough=0.2, cd=0.015, seed=2)
    tray = mat("metal", srgb(150, 148, 140), tarnish=srgb(80, 68, 48), rough=0.3, cd=0.015, seed=5)
    black = mat("plastic", srgb(18, 16, 15), rough=0.4)
    porc = mat("porcelain", srgb(214, 208, 196), craze=140.0)
    redp = mat("porcelain", srgb(150, 36, 28), craze=140.0)
    parts = [lathe([(0, 0), (0.205, 0), (0.215, 0.008), (0.222, 0.016), (0.216, 0.018), (0.206, 0.008), (0, 0.006)], tray, 64)]
    parts.append(tube(circle((0, 0, 0.007), 0.165, 64), 0.0018, tray, 6, closed=True))

    def pot(cx, cy, z, r, h, lid):
        p = [lathe([(0, 0), (r * 0.82, 0), (r * 0.98, h * 0.12), (r, h * 0.45), (r * 0.82, h * 0.86), (r * 0.66, h),
                    (r * 0.70, h + 0.006), (r * 0.62, h + 0.008)], steel, 48, (cx, cy, z))]
        sp = [(cx - r * 0.85, cy, z + h * 0.28), (cx - r * 1.35, cy, z + h * 0.45), (cx - r * 1.55, cy, z + h * 0.78), (cx - r * 1.85, cy, z + h * 1.0)]
        p.append(tube(sp, 0.012, steel, 16, radii=[0.018, 0.013, 0.010, 0.007], caps=False))
        hd = [(cx + r * 0.72, cy, z + h * 0.88), (cx + r * 1.45, cy, z + h * 0.92), (cx + r * 1.62, cy, z + h * 0.55), (cx + r * 1.35, cy, z + h * 0.24), (cx + r * 0.95, cy, z + h * 0.24)]
        p.append(tube(hd, 0.0085, black, 12))
        if lid:
            p.append(lathe([(r * 0.66, h), (r * 0.60, h + 0.016), (r * 0.3, h + 0.028), (0.009, h + 0.030), (0.007, h + 0.038),
                            (0.015, h + 0.048), (0.012, h + 0.058), (0, h + 0.060)], steel, 48, (cx, cy, z)))
        return p
    parts += pot(-0.035, 0.065, 0.006, 0.072, 0.125, False)
    parts += pot(-0.035, 0.065, 0.137, 0.052, 0.082, True)
    saucers = ((0.11, -0.05), (-0.05, -0.115))
    for cx, cy in saucers:
        parts.append(lathe([(0, 0.008), (0.028, 0.008), (0.05, 0.018), (0.052, 0.021), (0.048, 0.021), (0.028, 0.012), (0, 0.011)], porc, 48, (cx, cy, 0)))
        parts.append(tube(circle((cx, cy, 0.0215), 0.0495, 48), 0.0013, redp, 6, closed=True))
        parts.append(box((0.085, 0.006, 0.002), (cx + 0.01, cy - 0.047, 0.023), steel, 0.0008, (0, 0, -12)))
        parts.append(sphere(0.008, (cx + 0.052, cy - 0.056, 0.0235), steel, (1.4, 1, 0.3)))
    govde = node("govde", parts)
    glass = flat_mat("bardak_cam", (0.82, 0.88, 0.88), rough=0.02, alpha=0.2, double=True)
    tea = flat_mat("cay", (0.26, 0.04, 0.004), rough=0.05, alpha=0.93)
    prof = [(0, 0), (0.019, 0), (0.021, 0.004), (0.027, 0.02), (0.020, 0.043), (0.0185, 0.052), (0.022, 0.068), (0.028, 0.086)]
    for i, (cx, cy) in enumerate(saucers):
        g = lathe(prof + [(0.0265, 0.086), (0.0207, 0.068), (0.0172, 0.052), (0.0187, 0.043), (0.0255, 0.02), (0.019, 0.006), (0, 0.006)], glass, 48, (cx, cy, 0.0115))
        n = node(f"bardak_{i + 1}", g, (cx, cy, 0.0115), govde)
        h = 0.043 if i == 0 else 0.009      # one half full, one only dregs
        liq = [(0, 0.0065), (0.0186, 0.0065)] + [(r - 0.0022, z) for r, z in prof[3:] if z < h]
        liq += [(liq[-1][0], h + 0.0005), (0, h + 0.0005)]
        node(f"cay_{i + 1}", lathe(liq, tea, 48, (cx, cy, 0.0115)), (cx, cy, 0.0115), n)
    export("cay_takimi", "Tepside çaydanlık-demlik ve iki ince belli bardak; biri yarım dolu.", 512)


@prop
def telefon():
    bk = mat("plastic", srgb(22, 20, 20), rough=0.22, er=0.004)
    br = brass(cd=0.01)
    cord = mat("fabric", srgb(30, 24, 20), weave=400.0)
    W = 0.22
    side = [(-0.11, 0.008), (0.11, 0.008), (0.105, 0.075), (0.07, 0.115), (0.015, 0.115), (-0.11, 0.035)]   # (y,z)
    body = [prism(side, W * 0.86, bk, "x", bevel=0.016, seg=4),
            box((W, 0.232, 0.014), (0, 0, 0.012), bk, 0.006, seg=3)]
    for s in (-1, 1):
        body.append(box((0.028, 0.03, 0.04), (s * 0.062, 0.05, 0.128), bk, 0.008, seg=3))
        body.append(box((0.05, 0.034, 0.012), (s * 0.064, 0.05, 0.150), bk, 0.005, seg=3))
    for x in (-0.085, 0.085):
        for y in (-0.095, 0.095):
            body.append(cyl(0.011, 0.006, (x, y, 0.003), bk, "z", 14))
    govde = node("govde", body)
    # rotary dial lies on the sloped front face
    a, b = Vector((0, -0.11, 0.035)), Vector((0, 0.015, 0.115))
    ang = math.degrees(math.atan2(b.z - a.z, b.y - a.y))
    d = (b - a).normalized()
    nrm = Vector((0, -d.z, d.y))
    c = (a + b) / 2 + nrm * 0.002
    face = flat_mat("tel_kadran", image=TEX + "/kadran.png", rough=0.3)
    n = 64
    R = 0.062

    def P(u, v, h):
        return c + Vector((1, 0, 0)) * u + d * v + nrm * h
    disc = obj_from("disc", [P(R * math.cos(2 * math.pi * i / n), R * math.sin(2 * math.pi * i / n), 0.002) for i in range(n)],
                    [tuple(range(n))], face, [[(0.5 + 0.5 * math.cos(2 * math.pi * i / n), 0.5 + 0.5 * math.sin(2 * math.pi * i / n)) for i in range(n)]])
    node("kadran", disc, tuple(c), govde, rot=ang)
    wheel = []
    for i in range(10):
        an = rad(60 + i * 30)
        u, v = 0.0444 * math.cos(an), 0.0444 * math.sin(an)
        wheel.append(tube([P(u + 0.0098 * math.cos(t), v + 0.0098 * math.sin(t), 0.009) for t in [k / 20 * 2 * math.pi for k in range(20)]], 0.0022, br, 6, closed=True))
    for rr in (0.058, 0.031):
        wheel.append(tube([P(rr * math.cos(t), rr * math.sin(t), 0.009) for t in [k / 48 * 2 * math.pi for k in range(48)]], 0.0028, br, 8, closed=True))
    wheel.append(tube([P(0.05 * math.cos(rad(-35)), 0.05 * math.sin(rad(-35)), 0.012), P(0.067 * math.cos(rad(-35)), 0.067 * math.sin(rad(-35)), 0.013)], 0.003, br, 8))
    node("cevirme_diski", wheel, tuple(c), govde, rot=ang)
    hs = [tube([(-0.095, 0.05, 0.168), (-0.06, 0.05, 0.186), (0, 0.05, 0.192), (0.06, 0.05, 0.186), (0.095, 0.05, 0.168)], 0.0135, bk, 16)]
    for s in (-1, 1):
        hs.append(lathe([(0, -0.02), (0.031, -0.018), (0.033, -0.008), (0.026, 0.008), (0.015, 0.02), (0, 0.022)], bk, 32, (s * 0.098, 0.05, 0.167), (0, -s * 14, 0)))
    node("ahize", hs, (0, 0.05, 0.158), govde)
    coil = []
    path = [Vector(p) for p in ((-0.105, 0.05, 0.15), (-0.155, 0.04, 0.06), (-0.165, -0.01, 0.012), (-0.14, -0.06, 0.012), (-0.10, -0.075, 0.025))]
    N = 420
    for i in range(N):
        t = i / (N - 1) * (len(path) - 1)
        k = min(int(t), len(path) - 2)
        f = t - k
        p = path[k].lerp(path[k + 1], f)
        ph = i * 0.62
        coil.append(p + Vector((math.cos(ph) * 0.007, math.sin(ph) * 0.004, math.sin(ph) * 0.007)))
    node("kablo", tube(coil, 0.0022, cord, 6), (0, 0, 0), govde)
    export("telefon", "Eski çevirmeli telefon; ahize ayrı (kaldırılabilir), çevirme diski ayrı.", 512)


def key_mesh(L, mtl, ornate=False, ring_r=None, wards=1):
    """key lying flat: bow toward -X, blade toward +X, total length L"""
    t = L * 0.035
    z = L * 0.045
    rr = ring_r or L * 0.17
    bow = Vector((-L / 2 + rr, 0, z))
    p = [tube([bow + Vector((rr * math.cos(a), rr * 1.12 * math.sin(a), 0)) for a in [i / 40 * 2 * math.pi for i in range(40)]], z * 0.8, mtl, 12, closed=True)]
    if ornate:
        for a in (90, 180, 270):
            c = bow + Vector((math.cos(rad(a)), 1.12 * math.sin(rad(a)), 0)) * rr * 1.28
            p.append(tube([c + Vector((rr * 0.3 * math.cos(i / 24 * 2 * math.pi), rr * 0.3 * math.sin(i / 24 * 2 * math.pi), 0)) for i in range(24)], z * 0.5, mtl, 8, closed=True))
        p.append(tube([bow + Vector((-rr, 0, 0)), bow + Vector((rr, 0, 0))], z * 0.45, mtl, 8))
    x0 = bow.x + rr
    p.append(tube([(x0 - t, 0, z), (L / 2, 0, z)], z, mtl, 16))
    for dx, k in ((0.0, 1.7), (z * 1.6, 1.35), (L * 0.3, 1.3)):
        p.append(cyl(z * k, z * 0.9, (x0 + dx + z * 0.3, 0, z), mtl, "x", 20, z * 0.2))
    bw, bh = L * 0.2, L * 0.17
    bx = L / 2 - bw * 0.62
    pts = [(-0.5, 0), (-0.5, 1), (-0.18, 1), (-0.18, 0.55), (0.06, 0.55), (0.06, 0.85), (0.24, 0.85), (0.24, 0.45), (0.32, 0.45), (0.32, 1), (0.5, 1), (0.5, 0)]
    if wards == 2:
        pts = [(-0.5, 0), (-0.5, 0.75), (-0.3, 0.75), (-0.3, 1), (0.0, 1), (0.0, 0.4), (0.2, 0.4), (0.2, 1), (0.5, 1), (0.5, 0.6), (0.35, 0.6), (0.35, 0.3), (0.5, 0.3), (0.5, 0)]
    p.append(prism([(bx + u * bw, -v * bh) for u, v in pts], z * 0.95, mtl, "z", (0, 0, z), t * 0.25, seg=2))
    return p


@prop
def anahtar_1():
    node("anahtar", key_mesh(0.085, mat("metal", srgb(150, 118, 62), tarnish=srgb(46, 34, 18), rough=0.33, cd=0.004, er=0.0015)))
    export("anahtar_1", "Küçük pirinç anahtar (8,5 cm), yatık durur.", 512)


@prop
def anahtar_2():
    iron = mat("iron", srgb(46, 42, 38), rust=0.55, er=0.002, cd=0.006)
    node("anahtar", key_mesh(0.17, iron, ornate=True, ring_r=0.024, wards=2))
    export("anahtar_2", "Büyük dövme demir anahtar (17 cm), yatık durur.", 512)


@prop
def tasma():
    le = mat("leather", srgb(96, 44, 20), er=0.002, cd=0.008)
    stitch = mat("rope", srgb(196, 170, 120))
    br = brass(er=0.0015, cd=0.006)
    iron = mat("iron", srgb(60, 54, 46), rust=0.55, er=0.001, cd=0.004)
    R, w, th = 0.085, 0.032, 0.0055
    N = 120

    def band(a, off, zz):
        r = R + off + 0.005 * math.sin(2 * a + 1) + 0.006 * math.sin(a) ** 2
        return Vector((r * math.cos(a) * 1.08, r * math.sin(a) * 0.94, zz + 0.002 * math.sin(3 * a)))
    a0, a1 = rad(-80), rad(285)
    parts = []
    loops = [(th / 2, w), (th / 2, 0.001), (-th / 2, 0.001), (-th / 2, w)]
    verts, faces = [], []
    for i in range(N + 1):
        a = a0 + (a1 - a0) * i / N
        for off, zz in loops:
            off2 = off + (th * 1.2 if i > N - 12 else 0) * min(1, (i - (N - 12)) / 6)
            verts.append(band(a, off2, zz))
    for i in range(N):
        for k in range(4):
            j = (k + 1) % 4
            faces.append((i * 4 + k, i * 4 + j, (i + 1) * 4 + j, (i + 1) * 4 + k))
    faces += [(0, 3, 2, 1), tuple(N * 4 + k for k in range(4))]
    from lib import _finish
    parts.append(_finish(obj_from("band", verts, faces, le), 0.0016, 2))
    for zz in (0.005, w - 0.004):
        for i in range(2, 95):
            a = a0 + (a1 - a0) * i / 100
            parts.append(tube([band(a, th / 2 + 0.0004, zz), band(a + rad(2.2), th / 2 + 0.0004, zz)], 0.0007, stitch, 5))
    for k in range(6):   # holes
        parts.append(cyl(0.0026, 0.0004, m=iron, axis="y", seg=10) if False else sphere(0.0028, band(a0 + rad(14 + k * 7), th / 2, w / 2), mat("plastic", srgb(8, 5, 4)), (1, 1, 1)))
    # buckle
    bc = band(rad(-84), th, w / 2)
    fr = [bc + Vector(p) for p in ((-0.016, 0, -0.021), (0.016, 0, -0.021), (0.016, 0, 0.021), (-0.016, 0, 0.021))]
    parts.append(tube(fr, 0.0032, br, 10, closed=True, smooth=70))
    parts.append(tube([bc + Vector((-0.016, -0.002, 0)), bc + Vector((0.014, -0.006, 0))], 0.002, br, 8))
    # tag + ring + small key hanging at the front, lying on the floor
    rc = band(rad(-35), th, 0.012)
    parts.append(tube(arc((rc.x + 0.008, rc.y - 0.008, 0.004), 0.012, 0, 360, 24, "xy")[:-1], 0.0022, iron, 8, closed=True))
    parts.append(lathe([(0, 0), (0.017, 0), (0.018, 0.0012), (0.017, 0.0025), (0, 0.0028)], br, 32, (rc.x + 0.038, rc.y - 0.004, 0.0005)))
    parts.append(text_mesh("KARABAŞ", 0.0082, mat("plastic", srgb(20, 12, 6)), (rc.x + 0.038, rc.y - 0.004, 0.0034), (0, 0, 8), 0.0002, SC + "/dl/fonts/oswald.ttf"))
    govde = node("tasma", parts)
    k = node("kucuk_anahtar", key_mesh(0.048, br), (0, 0, 0), None)
    k.location = (rc.x + 0.016, rc.y - 0.034, 0)
    k.rotation_euler = (0, 0, rad(-62))
    bpy.context.view_layer.update()
    export("tasma", "Yıpranmış deri köpek tasması, KARABAŞ künyesi ve yanında küçük anahtar (ayrı düğüm).", 512)


@prop
def oyuncak_at():
    wood = mat("wood", srgb(150, 98, 48), axis="x", wear=0.9)
    dark = mat("wood", srgb(70, 40, 20), axis="z")
    red = mat("paint", srgb(146, 30, 24), chip=0.62, under=(0.12, 0.06, 0.025), undermetal=0.0)
    mane = mat("rope", srgb(34, 22, 14))
    body_poly = [(-0.085, 0.085), (-0.06, 0.065), (0.035, 0.065), (0.062, 0.088), (0.078, 0.135), (0.11, 0.14), (0.125, 0.126), (0.135, 0.14),
                 (0.102, 0.185), (0.085, 0.215), (0.078, 0.195), (0.055, 0.18), (0.03, 0.13), (-0.055, 0.125), (-0.09, 0.112)]
    p = [prism(body_poly, 0.038, wood, "y", bevel=0.01, seg=4)]
    for s in (-1, 1):
        for x0, x1 in ((-0.06, -0.078), (0.04, 0.06)):
            p.append(prism([(x0 - 0.012, 0.09), (x0 + 0.012, 0.09), (x1 + 0.009, 0.018), (x1 - 0.009, 0.018)], 0.012, wood, "y", (0, s * 0.024, 0), 0.004))
        p.append(box((0.19, 0.016, 0.014), (-0.008, s * 0.028, 0.013), red, 0.004))
        p.append(sphere(0.0045, (0.096, s * 0.0195, 0.176), mat("plastic", srgb(10, 8, 8), rough=0.2)))
        for x in (-0.075, 0.062):
            p.append(cyl(0.017, 0.01, (x, s * 0.042, 0.017), dark, "y", 28, 0.002))
            p.append(cyl(0.004, 0.012, (x, s * 0.044, 0.017), red, "y", 12, 0.001))
    p.append(box((0.055, 0.041, 0.012), (-0.01, 0, 0.128), red, 0.004))
    for i in range(16):
        t = i / 15
        x, z = 0.082 - 0.06 * t, 0.205 - 0.08 * t
        p.append(tube([(x, 0, z), (x - 0.018, random.uniform(-0.012, 0.012), z + 0.006), (x - 0.028, random.uniform(-0.016, 0.016), z - 0.014)], 0.0035, mane, 5))
    for i in range(9):
        p.append(tube([(-0.088, 0, 0.11), (-0.11, (i - 4) * 0.003, 0.095), (-0.118 - random.uniform(0, 0.012), (i - 4) * 0.006, 0.045)], 0.003, mane, 5))
    node("at", p)
    export("oyuncak_at", "Tekerlekli küçük ahşap oyuncak at.", 512)


@prop
def mektup():
    paper = mat("paper", srgb(208, 194, 158), cd=0.01)
    ink = mat("paint", srgb(22, 24, 50), chip=0.99, rough=0.6, cd=0.004, er=0.0002, dust=0)

    def f(u, v):
        x, y = (u - 0.5) * 0.15, (v - 0.5) * 0.19
        z = 0.0015 + abs(x) * 0.055 + 0.012 * max(0, abs(y) - 0.032) + 0.001 * mnoise.noise(Vector((x * 60, y * 60, 0)))
        return (x, y, z)
    p = [grid(20, 36, f, paper, solid=0.0005)]
    random.seed(11)
    for line in range(15):
        y = 0.068 - line * 0.0095
        x = -0.062
        end = 0.062 if line % 5 != 4 else 0.0
        while x < end:
            L = random.uniform(0.006, 0.018)
            pts = []
            for k in range(int(L / 0.0012) + 2):
                xx = x + k * 0.0012
                yy = y + 0.0013 * math.sin(k * 2.3 + line) * random.uniform(0.3, 1)
                pts.append((xx, yy, f(xx / 0.15 + 0.5, yy / 0.19 + 0.5)[2] + 0.0006))
            p.append(tube(pts, 0.00032, ink, 4))
            x += L + 0.004
    node("mektup", p)
    export("mektup", "Katlanmış eski mektup (15x19 cm), üstünde okunmayan el yazısı satırları.", 512)


@prop
def resim_cercevesi():
    wx = walnut("x", wear=0.9, cd=0.01)
    br = brass(cd=0.008)
    W, H, fw = 0.26, 0.20, 0.028
    p = []
    for z in (fw / 2, H - fw / 2):
        p.append(box((W, 0.018, fw), (0, 0, z), wx, 0.006, seg=3))
    for s in (-1, 1):
        p.append(box((fw, 0.0178, H - fw * 1.6), (s * (W - fw) / 2, 0, H / 2), walnut("z", wear=0.9, cd=0.01), 0.006, seg=3))
    ix, iz0, iz1 = W / 2 - fw, fw, H - fw
    p.append(tube([(-ix, -0.008, iz0), (ix, -0.008, iz0), (ix, -0.008, iz1), (-ix, -0.008, iz1)], 0.0028, br, 8, closed=True, smooth=70))
    for sx in (-1, 1):
        for z in (fw / 2, H - fw / 2):
            p.append(sphere(0.006, (sx * (W - fw) / 2, -0.009, z), br, (1, 0.5, 1)))
    p.append(box((W - 0.03, 0.004, H - 0.03), (0, 0.006, H / 2), mat("paper", srgb(96, 74, 48)), 0.001))
    photo = flat_mat("foto", image=ROOT + "/proje/dokular/hikaye/foto_kardesler.png", rough=0.45)
    p.append(quad((-ix, 0.001, iz0), (ix, 0.001, iz0), (ix, 0.001, iz1), (-ix, 0.001, iz1), photo))
    govde = node("cerceve", p)
    glass = flat_mat("cerceve_cam", (0.6, 0.63, 0.65), rough=0.03, alpha=0.07)
    node("cam", quad((-ix, -0.005, iz0), (ix, -0.005, iz0), (ix, -0.005, iz1), (-ix, -0.005, iz1), glass), (0, -0.005, H / 2), govde)
    stand = box((0.05, 0.006, 0.15), (0, 0.04, 0.07), mat("paper", srgb(70, 52, 34)), 0.002, (20, 0, 0))
    node("ayak", stand, (0, 0.012, 0.14), govde)
    export("resim_cercevesi", "Masa üstü çerçeve (26x20 cm); 'foto' malzemesi 4:3'e yakın (204x144 mm) fotoğraf alır.", 512)
