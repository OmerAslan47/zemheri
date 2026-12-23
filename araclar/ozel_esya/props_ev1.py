"""chest, stove, cassette recorder, cassette"""
import bpy, math, random
from mathutils import Vector
from lib import *


def walnut(axis="x", **k):
    return mat("wood", srgb(78, 45, 26), axis=axis, **{"rough": 0.36, **k})


def brass(**k):
    return mat("metal", srgb(170, 132, 66), tarnish=srgb(66, 50, 26), rough=0.3, **k)


def black_iron(**k):
    return mat("iron", srgb(34, 32, 31), **{"rust": 0.6, **k})


def rosette(cx, z, y, r, m, petals=8):
    out = [cyl(r * 0.24, 0.016, (cx, y, z), m, "y", 20, 0.005),
           tube(arc((cx, y, z), r, 0, 360, 40)[:-1], 0.0055, m, 8, closed=True),
           tube(arc((cx, y, z), r * 1.14, 0, 360, 40)[:-1], 0.003, m, 6, closed=True)]
    for i in range(petals):
        a = 360 / petals * i
        p = sphere(r * 0.34, m=m, scale=(1, 0.26, 0.42), seg=14, rings=8)
        place(p, (r * 0.56, 0, 0))
        place(p, (cx, y, z), (0, a, 0))
        out.append(p)
    return out


def cypress(cx, z0, y, h, m):
    pts = []
    for i in range(13):
        t = i / 12
        w = h * 0.17 * math.sin(math.pi * min(0.96, t * 0.82 + 0.1)) * (1 - t * 0.25)
        pts.append((t, w))
    poly = [(cx + w, z0 + t * h) for t, w in pts] + [(cx - w, z0 + t * h) for t, w in reversed(pts)]
    out = [prism(poly, 0.012, m, "y", (0, y, 0), 0.004)]
    out.append(box((0.008, 0.018, h * 0.9), (cx, y, z0 + h * 0.42), m, 0.002))
    for i in range(1, 7):
        t = i / 7.5
        w = h * 0.15 * (1 - t * 0.55)
        for s in (-1, 1):
            out.append(tube([(cx, y - 0.008, z0 + t * h), (cx + s * w * 0.6, y - 0.008, z0 + t * h + w * 0.5),
                             (cx + s * w * 0.95, y - 0.008, z0 + t * h + w * 1.0)], 0.0028, m, 6))
    out.append(box((h * 0.3, 0.018, 0.016), (cx, y, z0 - 0.006), m, 0.003))
    return out


def sawtooth(x0, x1, z, y, m, s=0.022):
    n = int((x1 - x0) / s)
    s = (x1 - x0) / n
    return [prism([(x0 + i * s, z), (x0 + (i + 1) * s, z), (x0 + (i + 0.5) * s, z + s * 0.6)], 0.007, m, "y", (0, y, 0), 0.0015, seg=1)
            for i in range(n)]


@prop
def sandik():
    W, D, H, F = 1.10, 0.54, 0.58, 0.09   # width, depth, top of box, floor clearance
    wx, wz, carve = walnut("x"), walnut("z"), walnut("x", wear=0.95, grime=0.85, cd=0.03, er=0.004)
    iron, br = black_iron(), brass()
    t = 0.028
    body = []
    # hollow carcass
    body.append(box((W, t, H - F), (0, -D / 2 + t / 2, (H + F) / 2), wx, 0.004))
    body.append(box((W, t, H - F), (0, D / 2 - t / 2, (H + F) / 2), wx, 0.004))
    for s in (-1, 1):
        body.append(box((t, D - 2 * t, H - F), (s * (W / 2 - t / 2), 0, (H + F) / 2), wz, 0.004))
    body.append(box((W - 2 * t, D - 2 * t, 0.022), (0, 0, F + 0.03), wx, 0.002))
    # plinth, bracket feet
    body.append(box((W + 0.04, D + 0.04, 0.035), (0, 0, F + 0.005), wx, 0.012, seg=3))
    for sx in (-1, 1):
        for sy in (-1, 1):
            poly = [(0, 0), (0.05, 0), (0.062, 0.035), (0.13, F - 0.012), (0, F - 0.012)]
            p = prism([(sx * (W / 2 + 0.012 - u), v) for u, v in poly], 0.06, wx, "y", (0, sy * (D / 2 - 0.02), 0), 0.008)
            body.append(p)
    # front: frame-and-panel with carvings
    fy = -D / 2 - 0.006
    for z, hh in ((H - 0.028, 0.05), (F + 0.05, 0.05)):
        body.append(box((W - 0.01, 0.014, hh), (0, fy, z), wx, 0.004))
    for x in (-0.54, -0.19, 0.19, 0.54):
        body.append(box((0.045, 0.0138, H - F - 0.07), (x, fy, (H + F) / 2 + 0.01), wz, 0.004))
    zc = (H + F) / 2 + 0.012
    for x in (-0.365, 0.365):
        body += rosette(x, zc, fy - 0.001, 0.118, carve, 8)
        for sx in (-1, 1):
            for sz in (-1, 1):
                p = sphere(0.022, (x + sx * 0.115, fy, zc + sz * 0.13), carve, (1, 0.35, 1), 12, 6)
                body.append(p)
    body += cypress(-0.095, F + 0.10, fy, 0.265, carve)
    body += cypress(0.095, F + 0.10, fy, 0.265, carve)
    body += rosette(0, F + 0.20, fy - 0.001, 0.038, carve, 6)
    body += sawtooth(-0.515, 0.515, F + 0.076, fy - 0.004, carve)
    for x0, x1 in ((-0.515, -0.215), (0.215, 0.515)):
        body += [o for o in sawtooth(x0, x1, H - 0.066, fy - 0.004, carve)]
    # sides: one diamond panel each, iron handles
    for s in (-1, 1):
        x = s * (W / 2 + 0.005)
        body.append(prism([(-0.16, zc), (0, zc - 0.15), (0.16, zc), (0, zc + 0.15)], 0.012, carve, "x", (x, 0, 0), 0.004))
        body.append(tube([(x + s * 0.008, -0.07, H - 0.1), (x + s * 0.035, -0.055, H - 0.15), (x + s * 0.04, 0, H - 0.165),
                          (x + s * 0.035, 0.055, H - 0.15), (x + s * 0.008, 0.07, H - 0.1)], 0.008, iron))
        for yy in (-0.07, 0.07):
            body.append(cyl(0.02, 0.012, (x + s * 0.002, yy, H - 0.1), iron, "x", 16))
    # corner straps with nails
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * (W / 2 - 0.02), sy * (D / 2)
            for z in (F + 0.06, H - 0.04):
                body.append(box((0.085, 0.006, 0.038), (x - sx * 0.02, y + sy * 0.012, z), iron, 0.0015))
                body.append(box((0.006, 0.085, 0.038), (sx * (W / 2 + 0.008), y - sy * 0.022, z), iron, 0.0015))
                for k in (-1, 1):
                    body.append(sphere(0.006, (x - sx * 0.02 + k * 0.025, y + sy * 0.017, z), br, seg=10, rings=6))
    # folded textile lining visible when opened
    linen = mat("fabric", srgb(198, 186, 160), folds=5)
    red = mat("fabric", srgb(128, 34, 30))
    body += cushion((0.5, 0.42, 0.07), (-0.23, 0.0, F + 0.085), linen, 0.14, name="kumas")
    body += cushion((0.46, 0.40, 0.06), (0.26, 0.0, F + 0.08), red, 0.14, seed=4)
    body += cushion((0.40, 0.34, 0.035), (0.24, 0.01, F + 0.135), linen, 0.14, seed=9)
    govde = node("govde", body)

    # ---- lid
    lz = H + 0.004
    lid = [box((W + 0.045, D + 0.045, 0.032), (0, 0, lz + 0.016), wx, 0.012, seg=3),
           box((W - 0.05, D - 0.05, 0.026), (0, 0, lz + 0.042), wx, 0.012, seg=3),
           box((W - 0.19, D - 0.17, 0.018), (0, 0, lz + 0.06), walnut("x", wear=0.9, dust=0.35), 0.008)]
    for x in (-0.33, 0.33):
        lid.append(box((0.055, D + 0.058, 0.008), (x, 0, lz + 0.072), iron, 0.002))
        for y in (-D / 2 - 0.026, D / 2 + 0.026):
            lid.append(box((0.055, 0.007, 0.075), (x, y, lz + 0.035), iron, 0.0015))
        for y in (-0.2, -0.07, 0.07, 0.2):
            lid.append(sphere(0.0065, (x, y, lz + 0.077), br, seg=10, rings=6))
    hasp_y = -D / 2 - 0.031
    lid.append(prism([(-0.035, lz + 0.03), (0.035, lz + 0.03), (0.028, lz - 0.012), (0, lz - 0.03), (-0.028, lz - 0.012)],
                     0.006, br, "y", (0, hasp_y, 0), 0.0015))
    node("kapak", lid, (0, D / 2, lz), govde)

    # ---- combination lock
    r, dz, dy = 0.026, H - 0.078, -D / 2 - 0.016
    lock = [box((0.205, 0.008, 0.088), (0, -D / 2 - 0.016, dz), br, 0.002)]
    xs = [-0.066, -0.022, 0.022, 0.066]
    for x in (-0.088, -0.044, 0, 0.044, 0.088):
        lock.append(box((0.011, 0.034, 0.064), (x, -D / 2 - 0.029, dz), br, 0.004))
    for z in (dz + 0.036, dz - 0.036):
        lock.append(box((0.19, 0.03, 0.012), (0, -D / 2 - 0.027, z), br, 0.004))
    for x in (-0.096, 0.096):
        for z in (dz - 0.036, dz + 0.036):
            lock.append(sphere(0.006, (x, -D / 2 - 0.022, z), iron, seg=10, rings=6))
    kilit = node("kilit", lock, (0, -D / 2 - 0.02, dz), govde)

    hm = flat_mat("hane", image=TEX + "/hane.png", rough=0.34, metal=0.85)
    axis_y = -D / 2 - 0.026
    for i, x in enumerate(xs):
        n = 60
        w = 0.0325

        def f(u, v, x=x):
            a = 2 * math.pi * (v - 0.05)
            return (x - w / 2 + u * w, axis_y - r * math.cos(a), dz + r * math.sin(a))

        drum = grid(1, n, f, hm, name="d", uvfn=lambda u, v: (u, v - 0.05))
        caps = [cyl(r - 0.001, 0.002, (x + s * w / 2, axis_y, dz), br, "x", 40, 0.0005) for s in (-1, 1)]
        node(f"hane_{i + 1}", [drum] + caps, (x, axis_y, dz), kilit)
    empty("ic_yuva", (0, 0, F + 0.17), govde)
    export("sandik", "Oymalı ceviz çeyiz sandığı; kapak arkadan menteşeli, dört çarklı şifreli kilit.")


@prop
def soba():
    """rectangular Turkish wood stove: dark enamel panels in a cast-iron frame"""
    iron = black_iron(rust=0.63)
    enamel = mat("enamel", srgb(74, 36, 22), chip=0.69, rough=0.14, seed=5, dust=0.3)
    top = black_iron(rust=0.54, er=0.008, dust=0.25)
    chrome = mat("metal", srgb(168, 166, 160), tarnish=srgb(80, 68, 50), rough=0.24)
    wood = mat("wood", srgb(96, 62, 34), axis="x")
    W, D, z0, z1 = 0.62, 0.42, 0.17, 0.66
    fy = -D / 2
    body = []
    # firebox shell (open front hole)
    body.append(box((W, 0.025, z1 - z0), (0, D / 2 - 0.0125, (z0 + z1) / 2), enamel, 0.008))
    for s in (-1, 1):
        body.append(box((0.025, D - 0.03, z1 - z0), (s * (W / 2 - 0.0125), 0.0, (z0 + z1) / 2), enamel, 0.008))
        for y in (-D / 2 + 0.016, D / 2 - 0.016):  # corner columns
            body.append(cyl(0.028, z1 - z0 + 0.01, (s * (W / 2 - 0.012), y, (z0 + z1) / 2), iron, "z", 20, 0.004))
        # side louvre ornament
        for k in range(5):
            body.append(box((0.008, 0.2, 0.012), (s * (W / 2 + 0.001), 0, 0.30 + k * 0.055), iron, 0.003))
        body.append(tube([(s * (W / 2), -0.15, 0.27), (s * (W / 2), 0.15, 0.27), (s * (W / 2), 0.15, 0.56), (s * (W / 2), -0.15, 0.56)],
                         0.008, iron, 8, closed=True, smooth=80))
    body.append(box((W, D, 0.03), (0, 0, z0 + 0.015), iron, 0.008))
    # front face around door (door opening x -0.17..0.17, z 0.34..0.60)
    body.append(box((W - 0.05, 0.022, 0.06), (0, fy + 0.011, 0.63), iron, 0.006))
    body.append(box((W - 0.05, 0.022, 0.05), (0, fy + 0.011, 0.315), iron, 0.006))
    for s in (-1, 1):
        body.append(box((0.125, 0.022, 0.265), (s * 0.234, fy + 0.011, 0.47), enamel, 0.006))
        body.append(prism([(s * 0.234 - 0.035, 0.47), (s * 0.234, 0.41), (s * 0.234 + 0.035, 0.47), (s * 0.234, 0.53)],
                          0.008, iron, "y", (0, fy - 0.002, 0), 0.0025))
    # ash drawer
    body.append(box((0.36, 0.02, 0.10), (0, fy + 0.008, 0.245), enamel, 0.008))
    body.append(box((0.385, 0.012, 0.125), (0, fy + 0.018, 0.245), iron, 0.004))
    body.append(tube([(-0.07, fy - 0.004, 0.25), (-0.06, fy - 0.03, 0.25), (0.06, fy - 0.03, 0.25), (0.07, fy - 0.004, 0.25)], 0.008, chrome))
    for s in (-1, 1):
        body.append(box((0.11, 0.022, 0.12), (s * 0.239, fy + 0.012, 0.25), iron, 0.006))
    # interior brick liner and grate
    liner = mat("stone", srgb(46, 34, 28), lichen=(0.02, 0.015, 0.012), grime=0.8)
    body.append(box((0.54, 0.02, 0.28), (0, 0.15, 0.48), liner, 0.004))
    for s in (-1, 1):
        body.append(box((0.02, 0.32, 0.28), (s * 0.265, -0.01, 0.48), liner, 0.004))
    body.append(box((0.54, 0.34, 0.015), (0, -0.01, 0.335), liner, 0.003))
    for x in [-0.2 + 0.05 * i for i in range(9)]:
        body.append(box((0.018, 0.30, 0.012), (x, -0.02, 0.35), iron, 0.003))
    # top plate with stove rings
    body.append(box((W + 0.07, D + 0.06, 0.04), (0, 0, z1 + 0.02), top, 0.012, seg=3))
    tz = z1 + 0.04
    for cx, rr in ((-0.14, 0.105), (0.155, 0.08)):
        body.append(lathe([(rr + 0.018, tz), (rr + 0.016, tz + 0.008), (rr + 0.004, tz + 0.008), (rr + 0.002, tz)], top, 48, (cx, -0.01, 0)))
        for k, q in enumerate((1.0, 0.66, 0.34)):
            body.append(lathe([(0, tz + 0.009), (rr * q - 0.006, tz + 0.009), (rr * q - 0.003, tz + 0.006), (rr * q - 0.003, tz)],
                              top, 48, (cx, -0.01, k * 0.0012)))
        body.append(tube(arc((cx, -0.01, tz + 0.014), 0.016, 0, 180, 8), 0.004, chrome, 6))
    # towel rail
    body.append(tube([(-0.34, fy - 0.02, 0.665), (-0.34, fy - 0.075, 0.665), (0.34, fy - 0.075, 0.665), (0.34, fy - 0.02, 0.665)], 0.009, chrome))
    # curved legs
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * (W / 2 - 0.04), sy * (D / 2 - 0.04)
            path = [(x, y, z0 + 0.02), (x + sx * 0.02, y + sy * 0.015, 0.125), (x + sx * 0.012, y + sy * 0.008, 0.065),
                    (x + sx * 0.03, y + sy * 0.025, 0.018)]
            body.append(tube(path, 0.02, iron, 12, radii=[0.034, 0.026, 0.017, 0.02]))
            body.append(cyl(0.028, 0.016, (x + sx * 0.032, y + sy * 0.027, 0.008), iron, "z", 16, 0.005))
        body.append(tube([(sx * (W / 2 - 0.05), -0.17, z0 - 0.005), (sx * (W / 2 - 0.05), 0, 0.12), (sx * (W / 2 - 0.05), 0.17, z0 - 0.005)],
                         0.01, iron))
    body.append(cyl(0.078, 0.035, (0.10, 0.09, tz + 0.015), iron, "z", 32))   # flue collar
    body.append(box((0.34, 0.025, 0.02), (0, fy - 0.01, 0.19), iron, 0.006))
    # logs lying in the firebox
    bark = mat("wood", srgb(44, 28, 18), axis="x", rough=0.85, grime=0.3)
    for i, (x, y, z, a, b) in enumerate(((-0.03, -0.01, 0.385, 8, 4), (0.02, 0.07, 0.388, -12, -3), (0.0, 0.03, 0.445, 34, 10))):
        l = cyl(0.033, 0.33 - i * 0.04, m=bark, axis="x", seg=11, bevel=0.008)
        body.append(place(l, (x, y, z), (0, b, a)))
    govde = node("govde", body)

    # glowing embers
    kor = flat_mat("kor", image=TEX + "/kor_renk.png", rough=0.9, emit_image=TEX + "/kor_emis.png", emit_strength=4.0, double=True)
    ember = []
    bed = grid(40, 26, lambda u, v: (-0.24 + 0.48 * u, -0.16 + 0.28 * v,
                                     0.362 + 0.03 * max(0, mnoise.noise(Vector((u * 9, v * 6, 2)))) + 0.012 * mnoise.noise(Vector((u * 30, v * 20, 5)))), kor)
    ember.append(bed)
    for i in range(46):
        x, y = random.uniform(-0.2, 0.2), random.uniform(-0.14, 0.08)
        s = random.uniform(0.012, 0.03)
        c = box((s * 1.5, s, s * 0.8), m=kor, bevel=s * 0.25, rot=(random.uniform(-30, 30), random.uniform(-30, 30), random.uniform(0, 180)))
        place(c, (x, y, 0.385 + s * 0.3))
        ember.append(c)
    for o in ember:  # box-project UVs
        uvl = o.data.uv_layers[0]
        for p in o.data.polygons:
            for li in p.loop_indices:
                co = o.data.vertices[o.data.loops[li].vertex_index].co
                uvl.data[li].uv = (co.x * 3.1 + co.z * 1.7, co.y * 3.1 + co.z * 2.3)
    node("kor", ember, (0, -0.02, 0.38), govde)

    # door with vent slits
    dy = fy - 0.008
    door = []
    x0, x1, a, b = -0.175, 0.175, 0.335, 0.605
    door.append(box((0.35, 0.022, 0.075), (0, dy, b - 0.0375), iron, 0.007))
    door.append(box((0.35, 0.022, 0.085), (0, dy, a + 0.0425), iron, 0.007))
    for s in (-1, 1):
        door.append(box((0.06, 0.0215, 0.12), (s * 0.145, dy, 0.475), iron, 0.004))
    for k in range(5):     # bars: the glow shows between them
        door.append(box((0.016, 0.014, 0.125), (-0.084 + k * 0.042, dy + 0.002, 0.475), iron, 0.004))
    door.append(tube([(x0 + 0.02, dy - 0.012, a + 0.02), (x1 - 0.02, dy - 0.012, a + 0.02), (x1 - 0.02, dy - 0.012, b - 0.02),
                      (x0 + 0.02, dy - 0.012, b - 0.02)], 0.006, iron, 8, closed=True))
    door += rosette(0, b - 0.04, dy - 0.012, 0.026, iron, 6)
    for z in (a + 0.04, b - 0.04):
        door.append(cyl(0.012, 0.05, (x0 - 0.006, dy - 0.006, z), iron, "z", 16))
    door.append(box((0.03, 0.025, 0.02), (x1 - 0.015, dy - 0.02, 0.47), iron, 0.004))
    door.append(tube([(x1 - 0.015, dy - 0.03, 0.47), (x1 - 0.015, dy - 0.052, 0.47), (x1 - 0.015, dy - 0.052, 0.40)], 0.0065, chrome))
    door.append(cyl(0.015, 0.06, (x1 - 0.015, dy - 0.052, 0.40), wood, "z", 16, 0.008))
    node("kapak", door, (x0 - 0.006, dy - 0.006, 0.47), govde)

    # stove pipe
    pipe_m = mat("iron", srgb(62, 58, 55), rust=0.57, metal=0.8, dust=0.4)
    R = 0.062
    cx, cy = 0.10, 0.09

    def hollow(points):
        return tube(points, R, pipe_m, 32, caps=False, smooth=60)

    bend = [(cx, cy + 0.11 - 0.11 * math.cos(rad(a)), 2.14 + 0.11 * math.sin(rad(a))) for a in range(0, 91, 10)]
    pipe = [hollow([(cx, cy, tz + 0.02), (cx, cy, 2.14)]), hollow(bend), hollow([(cx, cy + 0.11, 2.25), (cx, 0.52, 2.25)])]
    for z in (tz + 0.05, 1.25, 1.28, 2.12):
        pipe.append(tube(arc((cx, cy, z), R + 0.003, 0, 360, 32, "xy")[:-1], 0.006, pipe_m, 8, closed=True))
    for y in (cy + 0.11, 0.5):
        pipe.append(tube(arc((cx, y, 2.25), R + 0.003, 0, 360, 32)[:-1], 0.006, pipe_m, 8, closed=True))
    pipe.append(lathe([(R, 0), (R + 0.045, 0.004), (R + 0.045, 0.012), (R, 0.016)], pipe_m, 32, (cx, 0.51, 2.25), (-90, 0, 0)))
    pipe.append(box((0.11, 0.006, 0.014), (cx, cy - R - 0.012, 1.10), black_iron(), 0.002))  # damper
    pipe.append(tube([(cx - 0.05, cy - R - 0.012, 1.10), (cx - 0.05, cy - R - 0.012, 1.05)], 0.004, black_iron()))
    node("boru", pipe, (cx, cy, tz + 0.02), govde)
    export("soba", "Döküm ve emaye odun sobası; kapak soldan menteşeli, içinde köz (kor), ayrı soba borusu.")


@prop
def teyp():
    """flat portable cassette recorder, c. 1980 (lies on a table, keys toward the player)"""
    black = mat("plastic", srgb(30, 30, 31), rough=0.34, er=0.0025, seed=4)
    silver = mat("metal", srgb(160, 160, 156), tarnish=srgb(104, 100, 90), rough=0.32)
    dark = mat("plastic", srgb(15, 15, 16), rough=0.55)
    red = mat("plastic", srgb(150, 36, 24), rough=0.3)
    cream = mat("plastic", srgb(196, 190, 170), rough=0.35)
    W, D, H = 0.176, 0.290, 0.062
    body = []
    z = 0.006
    # shell built as a tray so the cassette well is really hollow
    wx0, wx1, wy0, wy1 = -0.058, 0.058, -0.072, 0.012     # cassette well
    body.append(box((W, D, 0.02), (0, 0, z + 0.010), black, 0.006, seg=3))
    top0, top1 = z + 0.018, z + H - 0.008
    hh = top1 - top0
    zc = (top0 + top1) / 2
    body.append(box((W, D / 2 - wy1, hh), (0, (wy1 + D / 2) / 2, zc), black, 0.005))
    body.append(box((W, wy0 + D / 2, hh), (0, (-D / 2 + wy0) / 2, zc), black, 0.005))
    for x0, x1 in ((-W / 2, wx0), (wx1, W / 2)):
        body.append(box((x1 - x0, wy1 - wy0 + 0.001, hh), ((x0 + x1) / 2, (wy0 + wy1) / 2, zc), black, 0.004))
    zt = top1
    body.append(box((0.116, 0.084, 0.003), (0, -0.030, top0 + 0.001), dark, 0.0005))
    # aluminium speaker panel with slots
    body.append(box((W - 0.016, 0.116, 0.004), (0, 0.080, zt + 0.0015), silver, 0.0015))
    for i in range(17):
        x = -0.064 + i * 0.008
        L = 0.092 if 0 < i < 16 else 0.078
        body.append(box((0.0036, L, 0.0016), (x, 0.078, zt + 0.0033), dark, 0.0007, seg=1))
    body.append(cyl(0.0042, 0.003, (0.066, 0.033, zt + 0.004), red, "z", 16, 0.001))
    body.append(cyl(0.0022, 0.003, (-0.066, 0.033, zt + 0.004), dark, "z", 12))
    body.append(text_mesh("ÇINAR  TK-80", 0.0085, silver, (0, 0.0215, zt + 0.0004), (0, 0, 0), 0.0004, SC + "/dl/fonts/oswald.ttf"))
    # key deck
    body.append(box((0.150, 0.052, 0.005), (0, -0.112, zt + 0.001), silver, 0.0015))
    for i, t in enumerate(("KAYIT", "◄◄", "ÇAL", "►►", "DUR")):
        body.append(text_mesh(t, 0.0062, black, (-0.054 + i * 0.027, -0.083, zt + 0.0004), (0, 0, 0), 0.0003, SC + "/dl/fonts/oswald.ttf"))
    # side wheel, jacks, carry handle
    body.append(cyl(0.017, 0.006, (W / 2 - 0.001, -0.02, z + 0.035), dark, "x", 40, 0.0012))
    for k, y in enumerate((0.04, 0.065, 0.09)):
        body.append(cyl(0.0055, 0.006, (-W / 2 - 0.0005, y, z + 0.035), silver, "x", 16, 0.001))
        body.append(cyl(0.003, 0.007, (-W / 2 - 0.001, y, z + 0.035), dark, "x", 12))
    hy = D / 2
    body.append(tube([(-0.066, hy - 0.004, z + 0.028), (-0.066, hy + 0.022, z + 0.028), (-0.054, hy + 0.034, z + 0.028),
                      (0.054, hy + 0.034, z + 0.028), (0.066, hy + 0.022, z + 0.028), (0.066, hy - 0.004, z + 0.028)], 0.0075, silver, 12))
    body.append(cyl(0.0115, 0.085, (0, hy + 0.034, z + 0.028), black, "x", 20, 0.004))
    for sx in (-1, 1):
        for sy in (-1, 1):
            body.append(cyl(0.008, 0.008, (sx * 0.065, sy * 0.12, 0.004), dark, "z", 16, 0.002))
            body.append(cyl(0.0032, 0.001, (sx * 0.072, sy * 0.132 + 0.004 * -sy, zt + 0.0006), silver, "z", 14, 0.0003))
    body.append(cyl(0.004, 0.008, (0, -0.055, top0 + 0.006), silver, "z", 14, 0.001))  # capstan
    body.append(box((0.03, 0.009, 0.01), (0, -0.067, top0 + 0.007), silver, 0.002))     # head
    govde = node("govde", body)
    # spindles
    for i, x in enumerate((-0.0212, 0.0212)):
        sp = [cyl(0.0052, 0.012, (x, -0.030, top0 + 0.008), cream, "z", 18, 0.001)]
        for k in range(3):
            a = k * 120
            sp.append(box((0.0042, 0.0018, 0.010), (x + 0.0062 * math.cos(rad(a)), -0.030 + 0.0062 * math.sin(rad(a)), top0 + 0.008),
                          cream, 0.0004, (0, 0, a)))
        sp.append(cyl(0.011, 0.0025, (x, -0.030, top0 + 0.0038), dark, "z", 24, 0.0006))
        node(f"makara_{i + 1}", sp, (x, -0.030, top0 + 0.008), govde)
    empty("kaset_yuva", (0, -0.030, top0 + 0.0085), govde)
    # lid with window, hinged at its back edge
    lw, l0, l1 = wx1 - wx0 - 0.002, wy0 + 0.001, wy1 - 0.001
    lz = zt + 0.0022
    lid = [box((lw, 0.016, 0.005), (0, l1 - 0.008, lz), black, 0.0016),
           box((lw, 0.020, 0.005), (0, l0 + 0.010, lz), black, 0.0016)]
    for s in (-1, 1):
        lid.append(box((0.016, l1 - l0 - 0.034, 0.005), (s * (lw / 2 - 0.008), (l0 + l1) / 2 - 0.002, lz), black, 0.0012))
    glass = flat_mat("teyp_cam", (0.55, 0.6, 0.62), rough=0.06, alpha=0.16)
    lid.append(box((lw - 0.03, l1 - l0 - 0.034, 0.0012), (0, (l0 + l1) / 2 - 0.002, lz), glass, 0.0003, seg=1))
    lid.append(box((0.026, 0.006, 0.002), (0, l0 + 0.008, lz + 0.0032), silver, 0.0006))
    node("kapak", lid, (0, l1, lz - 0.0025), govde)
    # piano keys (press: move down about 8 mm)
    names = ("tus_kayit", "tus_geri", "tus_cal", "tus_ileri", "tus_dur")
    for i, n in enumerate(names):
        x = -0.054 + i * 0.027
        m = red if i == 0 else (cream if n in ("tus_cal", "tus_dur") else silver)
        key = [box((0.0235, 0.040, 0.010), (x, -0.119, zt + 0.0105), m, 0.0024),
               box((0.020, 0.012, 0.003), (x, -0.131, zt + 0.0155), m, 0.0012)]
        node(n, key, (x, -0.119, zt + 0.0105), govde)
    export("teyp", "1980'ler taşınabilir kasetçalar; kapak, piyano tuşlar, makara milleri ve kaset yuvası ayrı.")


@prop
def kaset():
    shell = mat("plastic", srgb(44, 40, 36), rough=0.3, er=0.0012, cd=0.004, grime=0.3, seed=6)
    dark = mat("plastic", srgb(13, 11, 10), rough=0.5, cd=0.004, grime=0.2)
    cream = mat("plastic", srgb(212, 206, 190), rough=0.3, cd=0.004, grime=0.3)
    screw = mat("metal", srgb(130, 130, 126), rough=0.3, cd=0.004)
    body = [box((0.1004, 0.0638, 0.0088), (0, 0, 0.0045), shell, 0.0022, seg=3),
            box((0.060, 0.017, 0.0118), (0, -0.0225, 0.0062), shell, 0.0008)]
    top = 0.0089
    body.append(box((0.064, 0.0165, 0.0006), (0, -0.005, top + 0.0002), dark, 0.0002))   # window
    for s in (-1, 1):
        x = s * 0.0212
        body.append(cyl(0.0068, 0.001, (x, -0.005, top + 0.0007), cream, "z", 24, 0.0003))
        body.append(cyl(0.0042, 0.0012, (x, -0.005, top + 0.0009), dark, "z", 6, 0.0001))
        body.append(cyl(0.0085, 0.0005, (s * 0.008, -0.005, top + 0.0004), mat("plastic", srgb(58, 36, 24), rough=0.4), "z", 24, 0.0001))
    for x in (-0.046, 0.046):
        for y in (-0.0275, 0.0275):
            body.append(cyl(0.0021, 0.0008, (x, y, top + 0.0002), screw, "z", 14, 0.0002))
            body.append(box((0.0028, 0.0005, 0.0004), (x, y, top + 0.0007), dark, 0.0001, (0, 0, 35)))
    for x in (-0.019, -0.008, 0.008, 0.019):
        body.append(cyl(0.0028, 0.001, (x, -0.025, 0.0122), dark, "z", 12, 0.0002))
    # label: one quad covering the upper face; UV 0..1, 89 x 29.9 mm
    lab = flat_mat("etiket", image=TEX + "/etiket_bos.png", rough=0.8)
    y0, y1, zl = 0.0042, 0.0282, top + 0.0004
    w = 0.040
    body.append(quad((-w, y0, zl), (w, y0, zl), (w, y1, zl), (-w, y1, zl), lab))
    node("kaset", body)
    export("kaset", "Kompakt kaset; 'etiket' malzemesine el yazısı etiket dokusu atanır (80x24 mm, oran 3,33).", 512)


from mathutils import noise as mnoise
