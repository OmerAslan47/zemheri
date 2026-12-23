"""outdoor and barn props"""
import bpy, math, random
from mathutils import Vector, noise as mnoise
from lib import *
from props_ev1 import black_iron, brass, rosette, cypress


def snowm():
    return mat("snow")


def cap(cx, cy, z, w, d, h, seed=0, nu=20, nv=12, rot=0):
    """lumpy snow lying on a w x d surface at height z"""
    def fn(u, v):
        x, y = (u - 0.5) * w, (v - 0.5) * d
        k = max(0.0, (1 - abs(2 * u - 1) ** 4) * (1 - abs(2 * v - 1) ** 4)) ** 0.5
        n = mnoise.noise(Vector((x * 7 + seed, y * 7, 0))) * 0.45 + mnoise.noise(Vector((x * 22, y * 22, seed))) * 0.18
        a = rad(rot)
        return (cx + x * math.cos(a) - y * math.sin(a), cy + x * math.sin(a) + y * math.cos(a), z - 0.004 + k * h * (1 + n))
    return grid(nu, nv, fn, snowm(), smooth=75)


def mound(cx, cy, z, r, h, seed=0, sx=1.0, sy=1.0):
    """soft drift: zero slope where it meets the ground"""
    def fn(u, v):
        a = u * 2 * math.pi
        rr = 1.45 * r * (1 - v) * (1 + 0.22 * mnoise.noise(Vector((math.cos(a) * 1.7 + seed, math.sin(a) * 1.7, v * 2))))
        x, y = rr * math.cos(a) * sx, rr * math.sin(a) * sy
        k = v * v * (3 - 2 * v)
        k = k ** 0.8
        return (cx + x, cy + y, z + 0.006 * v + h * k * (1 + 0.3 * mnoise.noise(Vector((x * 9 + seed, y * 9, 0)))))
    return grid(36, 14, fn, snowm(), smooth=80)


def ridge_snow(line, depth, h, seed=0, lean=(0, 0)):
    """snow sitting on a top edge given as [(x, z), ...]"""
    from mathutils import Matrix
    pts = [Vector((x, 0, z)) for x, z in line]
    lens = [(b - a).length for a, b in zip(pts, pts[1:])]
    total = sum(lens)

    def at(t):
        d = t * total
        for (a, b), L in zip(zip(pts, pts[1:]), lens):
            if d <= L:
                return a.lerp(b, d / L)
            d -= L
        return pts[-1]
    M = Matrix.Rotation(rad(lean[1]), 3, "Y") @ Matrix.Rotation(rad(lean[0]), 3, "X")

    def fn(u, v):
        p = at(u)
        w = 2 * v - 1
        y = w * (depth / 2 + 0.012)
        k = max(0.0, 1 - w * w) ** 0.55 * max(0.0, 1 - (2 * u - 1) ** 6) ** 0.5
        n = 1 + 0.45 * mnoise.noise(Vector((u * 9 + seed, v * 3, 0)))
        drip = -0.02 * abs(w) ** 4 * (1 + mnoise.noise(Vector((u * 14, seed, 0))))
        return tuple(M @ Vector((p.x, y, p.z - 0.006 + h * k * n + drip)))
    return grid(48, 12, fn, snowm(), smooth=80)


def old_wood(axis="z", **k):
    return mat("wood", srgb(86, 68, 52), axis=axis, **{"rough": 0.72, "wear": 0.5, "bare": srgb(140, 128, 110), "snowtop": True, **k})


def rough_box(size, loc, m, rot=(0, 0, 0), j=0.008, bevel=0.008):
    """weathered timber / stone block: subdivided and jittered"""
    o = box(size, m=m, bevel=bevel)
    bm = bmesh.new()
    bm.from_mesh(o.data)
    L = max(size)
    long_edges = [e for e in bm.edges if e.calc_length() > L * 0.5]
    bmesh.ops.subdivide_edges(bm, edges=long_edges, cuts=max(1, int(L / 0.2)), use_grid_fill=True)
    s = random.uniform(0, 100)
    for v in bm.verts:
        v.co += Vector((mnoise.noise(v.co * 6 + Vector((s, 0, 0))), mnoise.noise(v.co * 6 + Vector((0, s, 0))),
                        mnoise.noise(v.co * 6 + Vector((0, 0, s))))) * j
    bm.to_mesh(o.data)
    bm.free()
    o.data.set_sharp_from_angle(angle=rad(40))
    return place(o, loc, rot)


import bmesh


def rope_twist(path_fn, length, r, m, name="rope", turns_per_m=18):
    out = []
    n = max(8, int(length * 140))
    for k in range(3):
        pts = []
        for i in range(n + 1):
            t = i / n
            p = Vector(path_fn(t))
            a = t * length * turns_per_m * 2 * math.pi / 2 + k * 2.094
            d = (Vector(path_fn(min(1, t + 1e-3))) - Vector(path_fn(max(0, t - 1e-3)))).normalized()
            u = d.orthogonal().normalized()
            w = d.cross(u)
            pts.append(p + (u * math.cos(a) + w * math.sin(a)) * r * 0.55)
        out.append(tube(pts, r * 0.62, m, 6, name=name))
    return out


@prop
def kuyu():
    random.seed(21)
    stones = [mat("stone", srgb(*c), seed=i * 9 + 1) for i, c in enumerate(((96, 92, 84), (82, 80, 76), (108, 100, 88)))]
    parts = []
    R, H = 0.72, 0.78
    z, row = 0.0, 0
    for h in (0.22, 0.18, 0.2, 0.17):
        n = 13
        for i in range(n):
            a = (i + 0.5 * (row % 2)) / n * 2 * math.pi
            w = 2 * math.pi * R / n * random.uniform(0.9, 0.99)
            parts.append(rough_box((w, random.uniform(0.19, 0.24), h - 0.008), ((R - 0.11) * math.cos(a), (R - 0.11) * math.sin(a), z + h / 2),
                                   random.choice(stones), (0, 0, math.degrees(a) + 90), 0.018, 0.03))
        z += h
        row += 1
    parts.append(lathe([(R - 0.02, 0), (R - 0.03, z - 0.03)], mat("stone", srgb(40, 38, 34), grime=0.8), 40))
    parts.append(lathe([(0.52, z - 0.02), (0.50, 0.02), (0, 0.02)], mat("stone", srgb(26, 26, 24), lichen=(0.01, 0.02, 0.005), grime=0.9), 40))
    for i in range(10):  # coping
        a = i / 10 * 2 * math.pi
        parts.append(rough_box((0.46, 0.28, 0.07), (0.62 * math.cos(a), 0.62 * math.sin(a), z + 0.035), stones[i % 3], (0, 0, math.degrees(a) + 90), 0.014, 0.022))
    ztop = z + 0.07
    wd = old_wood("z")
    for s in (-1, 1):
        parts.append(rough_box((0.11, 0.11, 1.95), (s * 0.80, 0, 0.975), wd, j=0.008, bevel=0.015))
        parts.append(rough_box((0.07, 0.07, 0.62), (s * 0.80, 0.19, 0.3), wd, (30, 0, 0)))
        parts.append(rough_box((1.04, 0.05, 0.62 * 0 + 0.028), (s * 0.45, 0, 2.11), old_wood("x"), (0, s * 27, 0)))
    for s in (-1, 1):   # little gable roof
        for k in range(4):
            y = s * (0.06 + k * 0.105)
            parts.append(rough_box((1.95, 0.13, 0.022), (0, y, 2.30 - k * 0.055), old_wood("x"), (-s * 28, 0, 0), 0.006, 0.004))
        parts.append(cap(0, s * 0.01 + s * 0.20, 2.31 - 0.11, 1.9, 0.42, 0.05, seed=3 + s, nu=40) if False else
                     grid(40, 8, lambda u, v, s=s: ((u - 0.5) * 1.95, s * (0.0 + v * 0.43),
                          2.335 - v * 0.228 + 0.075 * max(0, 1 - abs(2 * u - 1) ** 6) * (1 - v ** 4) * (1 + 0.35 * mnoise.noise(Vector((u * 9, v * 4, s))))), snowm(), solid=0.01))
    parts.append(rough_box((1.95, 0.07, 0.08), (0, 0, 2.30), old_wood("x")))
    for s in (-1, 1):
        parts.append(rough_box((0.09, 0.09, 0.42), (s * 0.80, 0, 2.08), wd))
    def rim(u, v):      # one continuous ragged ring of snow on the coping
        a = u * 2 * math.pi
        k = math.sin(math.pi * v) ** 0.6
        n = mnoise.noise(Vector((math.cos(a) * 3.1, math.sin(a) * 3.1, v * 2)))
        r = 0.62 - (v - 0.5) * (0.25 + 0.05 * n)
        return (r * math.cos(a), r * math.sin(a), ztop - 0.008 + k * max(0.012, 0.045 + 0.05 * n + 0.015 * mnoise.noise(Vector((a * 7, v * 5, 1)))))
    parts.append(grid(120, 10, rim, snowm(), smooth=80))
    for i in range(14):
        a = i / 14 * 2 * math.pi
        parts.append(mound(0.80 * math.cos(a), 0.80 * math.sin(a), -0.01, random.uniform(0.18, 0.28), random.uniform(0.05, 0.13), i + 20))
    govde = node("govde", parts)
    iron = black_iron()
    drum = [cyl(0.085, 1.18, (0, 0, 1.45), old_wood("x", snowtop=False), "x", 18, 0.012),
            cyl(0.018, 1.82, (0.05, 0, 1.45), iron, "x", 12),
            tube([(0.95, 0, 1.45), (0.97, 0, 1.45), (0.97, -0.02, 1.20), (1.13, -0.02, 1.20)], 0.017, iron, 10)]
    hemp = mat("rope", srgb(128, 100, 62))
    for k in range(16):
        drum.append(tube(arc((-0.16 + k * 0.021, 0, 1.45), 0.096, 0, 360, 24, "yz")[:-1], 0.010, hemp, 6, closed=True))
    node("cikrik", drum, (0, 0, 1.45), govde)
    bz = 0.90
    staves = old_wood("z", snowtop=False, seed=40)
    b = [lathe([(0, bz), (0.12, bz), (0.152, bz + 0.27), (0.138, bz + 0.27), (0.11, bz + 0.025), (0, bz + 0.025)], staves, 20, (0.14, 0, 0), smooth=25)]
    for zz, r in ((bz + 0.05, 0.127), (bz + 0.21, 0.146)):
        b.append(tube(arc((0.14, 0, zz), r, 0, 360, 32, "xy")[:-1], 0.008, iron, 6, closed=True))
    b.append(tube([(0.14 - 0.148, 0, bz + 0.26), (0.14 - 0.09, 0, bz + 0.36), (0.14, 0, bz + 0.39), (0.14 + 0.09, 0, bz + 0.36), (0.14 + 0.148, 0, bz + 0.26)], 0.008, iron, 8))
    node("kova", b, (0.14, 0, bz + 0.39), govde)
    node("kuyu_ipi", rope_twist(lambda t: (0.14, -0.096 * (1 - t), 1.45 - t * (1.45 - bz - 0.39)), 0.2, 0.01, hemp), (0.14, 0, 1.45), govde)
    export("kuyu", "Taş kuyu: ahşap çıkrık (cikrik, X ekseninde döner), kova, ip, küçük çatı ve kar.")


def gravestone(name, poly, th, lean, snow_line, seed, decor, desc):
    random.seed(seed)
    st = mat("stone", srgb(118, 112, 100), seed=seed, grime=0.75, dust=0.3)
    st2 = mat("stone", srgb(100, 96, 86), seed=seed + 4, grime=0.75, dust=0.3)
    top = max(z for _, z in poly)
    parts = [prism(poly, th, st, "y", bevel=0.018, seg=2)]
    parts += decor(st2, -th / 2)
    xs = [x for x, _ in poly]
    for o in parts:
        place(o, (0, 0, 0), (lean[0], lean[1], 0))
    parts.append(rough_box((max(xs) - min(xs) + 0.16, th + 0.14, 0.10), (0, 0, 0.05), st2, j=0.014, bevel=0.025))
    parts.append(ridge_snow(snow_line, th, 0.055, seed, lean))
    for i in range(7):
        parts.append(mound(random.uniform(-0.25, 0.25), random.uniform(-0.14, 0.14), -0.012, random.uniform(0.12, 0.24), random.uniform(0.05, 0.14), seed + i))
    node(name, parts)
    export(name, desc)


def engraved(lines, zs, size, y):
    m = mat("stone", srgb(34, 32, 28), grime=0.3)
    return [text_mesh(t, size, m, (0, y - 0.0016, z), (90, 0, 0), 0.0022, SC + "/dl/fonts/playfair.ttf") for t, z in zip(lines, zs)]


@prop
def mezar_tasi_1():
    poly = [(-0.17, 0.05), (0.17, 0.05), (0.19, 0.80), (0.14, 0.84), (0.17, 0.92), (0.09, 1.02), (0, 1.08), (-0.09, 1.02), (-0.17, 0.92), (-0.14, 0.84), (-0.19, 0.80)]

    def decor(m, y):
        out = rosette(0, 0.90, y - 0.002, 0.052, m, 6)
        out += engraved(["HÜVEL BAKİ", "MERYEM KIZI", "HATİCE KARACA", "1887 - 1949", "RUHUNA FATİHA"], [0.76, 0.66, 0.59, 0.50, 0.38], 0.038, y)
        return out
    gravestone("mezar_tasi_1", poly, 0.09, (2, -4), [(-0.17, 0.92), (-0.09, 1.02), (0, 1.08), (0.09, 1.02), (0.17, 0.92)], 31, decor, "Sivri alınlıklı eski mezar taşı, hafif yatık, karlı.")


@prop
def mezar_tasi_2():
    """turbaned headstone"""
    poly = [(-0.12, 0.05), (0.12, 0.05), (0.14, 0.82), (0.07, 0.88), (0.055, 0.96), (-0.055, 0.96), (-0.07, 0.88), (-0.14, 0.82)]

    def decor(m, y):
        out = [lathe([(0.055, 0.95), (0.11, 0.975), (0.125, 1.03), (0.10, 1.09), (0.055, 1.12), (0, 1.13)], m, 28)]
        for k in range(5):
            out.append(tube(arc((0, 0, 0.985 + k * 0.026), 0.118 - abs(k - 1.5) * 0.012, 0, 360, 32, "xy")[:-1], 0.012, m, 6, closed=True))
        out += cypress(0, 0.12, y - 0.001, 0.30, m)
        out += engraved(["AH MİNEL MEVT", "ALİ OĞLU", "OSMAN KARACA", "1941"], [0.74, 0.65, 0.58, 0.49], 0.028, y)
        return out
    gravestone("mezar_tasi_2", poly, 0.10, (-3, 3), [(-0.075, 1.098), (-0.04, 1.122), (0, 1.132), (0.04, 1.122), (0.075, 1.098)], 57, decor, "Kavuklu (sarıklı) eski erkek mezar taşı, karlı.")


@prop
def mezar_tasi_3():
    """small child's stone: Hasan"""
    poly = [(-0.18, 0.05), (0.18, 0.05), (0.18, 0.52)] + [(0.18 * math.cos(a), 0.52 + 0.18 * math.sin(a)) for a in [i / 12 * math.pi for i in range(1, 12)]] + [(-0.18, 0.52)]

    def decor(m, y):
        out = [tube([(x, y - 0.002, z) for x, z in [(-0.155, 0.08), (-0.155, 0.52)] + [(0.155 * math.cos(math.pi - i / 16 * math.pi), 0.52 + 0.155 * math.sin(i / 16 * math.pi)) for i in range(17)] + [(0.155, 0.08)]], 0.008, m, 8)]
        out += rosette(0, 0.56, y - 0.002, 0.036, m, 6)
        out += engraved(["HASAN", "KARACA", "1951 - 1961", "MELEK OLDU"], [0.44, 0.37, 0.29, 0.19], 0.043, y)
        return out
    gravestone("mezar_tasi_3", poly, 0.085, (1, 2), [(0.18 * math.cos(math.pi - i / 12 * math.pi), 0.52 + 0.18 * math.sin(i / 12 * math.pi)) for i in range(1, 12)], 83, decor, "Küçük çocuk mezarı: HASAN KARACA 1951-1961.")


@prop
def bahce_kapisi():
    random.seed(33)
    wz, wx = old_wood("z"), old_wood("x")
    iron = black_iron()
    st = mat("stone", srgb(100, 94, 84), snowtop=True, grime=0.7)
    posts = []
    for s in (-1, 1):
        z = 0.0
        k = 0
        for h in (0.34, 0.27, 0.31, 0.29, 0.28, 0.30, 0.22):
            posts.append(rough_box((0.34 + random.uniform(-0.03, 0.02), 0.34 + random.uniform(-0.03, 0.02), h - 0.01),
                                   (s * 1.68, 0, z + h / 2), st, (0, 0, random.uniform(-3, 3)), 0.016, 0.03))
            z += h
            k += 1
        posts.append(rough_box((0.44, 0.44, 0.08), (s * 1.68, 0, z + 0.04), st, j=0.012, bevel=0.025))
        posts.append(mound(s * 1.68, 0, z + 0.065, 0.24, 0.14, 2 + s))
        posts.append(mound(s * 1.72, -0.1, -0.01, 0.32, 0.18, 9 + s))
        for hz in (0.42, 1.42):
            posts.append(cyl(0.022, 0.09, (s * 1.49, 0, hz), iron, "z", 14, 0.003))
            posts.append(box((0.07, 0.04, 0.035), (s * 1.52, 0, hz - 0.035), iron, 0.006))
    root = node("direkler", posts)
    for name, s in (("kanat_sol", -1), ("kanat_sag", 1)):
        parts = []
        x0, x1 = s * 1.475, s * 0.008
        n = 9
        w = abs(x1 - x0) / n
        for i in range(n):
            x = x0 - s * w * (i + 0.5)
            t = 1 - (i + 0.5) / n           # 1 at hinge, 0 at centre
            h = 1.55 + 0.28 * (1 - t) ** 2 + random.uniform(-0.035, 0.02)
            parts.append(rough_box((w - 0.016, 0.034, h - 0.08), (x, random.uniform(-0.004, 0.004), 0.08 + (h - 0.08) / 2), wz, (0, random.uniform(-0.7, 0.7), 0), 0.006, 0.007))
            parts.append(mound(x, 0, h - 0.012, w * 0.5, 0.045, i, 1.0, 0.45))
        xc = (x0 + x1) / 2
        L = abs(x1 - x0) - 0.03
        for z in (0.42, 1.42):
            parts.append(rough_box((L, 0.04, 0.13), (xc, 0.038, z), wx, j=0.005))
            parts.append(box((0.62, 0.008, 0.045), (x0 - s * 0.31, -0.023, z), iron, 0.002))
            parts.append(cyl(0.028, 0.07, (x0 + s * 0.012, 0, z + 0.075), iron, "z", 14, 0.003))
            for k in range(6):
                parts.append(sphere(0.011, (x0 - s * (0.05 + k * 0.1), -0.028, z), iron, (1, 0.6, 1), 10, 6))
            for i in range(n):
                parts.append(sphere(0.009, (x0 - s * w * (i + 0.5), 0.06, z), iron, (1, 0.5, 1), 8, 5))
        ang = math.degrees(math.atan2(1.0 - 0.14, L - 0.1))
        parts.append(rough_box((math.hypot(L - 0.1, 0.86), 0.034, 0.11), (xc, 0.037, 0.92), wx, (0, s * ang, 0), 0.004))
        parts.append(tube(arc((x1 + s * 0.14, -0.035, 1.02), 0.055, 0, 360, 28)[:-1], 0.009, iron, 8, closed=True))
        parts.append(box((0.05, 0.02, 0.05), (x1 + s * 0.14, -0.025, 1.08), iron, 0.008))
        node(name, parts, (x0 + s * 0.012, 0, 0), root)
    export("bahce_kapisi", "Çift kanatlı ahşap bahçe kapısı, taş dikmeler arasında 3 m; karlı. Kanatlar ayrı.")


@prop
def cit():
    random.seed(44)
    wz, wx = old_wood("z"), old_wood("x")
    parts = [rough_box((0.12, 0.12, 1.30), (-0.94, 0.0, 0.65), wz, j=0.012, bevel=0.022)]
    parts.append(mound(-0.94, 0, 1.285, 0.09, 0.08, 1))
    for z in (0.40, 0.92):
        parts.append(rough_box((2.0, 0.045, 0.085), (0, 0.055, z), wx, j=0.006))
        parts.append(grid(60, 4, lambda u, v, z=z: ((u - 0.5) * 2.0, 0.055 + (v - 0.5) * 0.06,
                          z + 0.04 + 0.04 * math.sin(math.pi * v) * (0.55 + 0.6 * mnoise.noise(Vector((u * 14, z * 9, 0))))), snowm(), smooth=75))
    for i in range(11):
        x = -0.82 + i * 0.17
        h = random.uniform(0.98, 1.16)
        w = random.uniform(0.075, 0.105)
        r = random.uniform(-2.5, 2.5)
        o = prism([(-w / 2, 0.04), (w / 2, 0.04), (w / 2, h - 0.07), (0, h), (-w / 2, h - 0.07)], 0.022, wz, "y", bevel=0.005)
        parts.append(place(o, (x, 0.02, 0), (0, r, 0)))
        parts.append(mound(x + h * math.sin(rad(r)), 0.02, h - 0.035, 0.05, 0.045, i, 1, 0.5))
    for i in range(8):
        parts.append(mound(-0.86 + i * 0.245, random.uniform(-0.03, 0.05), -0.015, 0.17, random.uniform(0.05, 0.10), i + 5, 1.0, 0.9))
    node("cit", parts)
    export("cit", "2 m ahşap çit parçası; X yönünde 2.0 m aralıkla yan yana dizilir (dikme sol uçta).")


def lantern(cx, cy, z, parts_name, parent):
    """storm lantern, bottom at z"""
    tin = mat("paint", srgb(70, 84, 62), chip=0.66, rough=0.4, under=(0.07, 0.03, 0.012), seed=17)
    iron = black_iron()
    p = [lathe([(0, 0), (0.078, 0), (0.082, 0.012), (0.07, 0.05), (0.04, 0.062), (0.042, 0.075), (0, 0.075)], tin, 32, (cx, cy, z)),
         lathe([(0.046, 0.21), (0.062, 0.218), (0.02, 0.25), (0.026, 0.262), (0.03, 0.285), (0, 0.29)], tin, 32, (cx, cy, z))]
    for s in (-1, 1):
        p.append(tube([(cx + s * 0.065, cy, z + 0.04), (cx + s * 0.092, cy, z + 0.09), (cx + s * 0.09, cy, z + 0.19), (cx + s * 0.05, cy, z + 0.235)], 0.008, tin, 8))
    p.append(tube([(cx - 0.066, cy, z + 0.23), (cx - 0.07, cy, z + 0.30), (cx, cy, z + 0.385), (cx + 0.07, cy, z + 0.30), (cx + 0.066, cy, z + 0.23)], 0.0035, iron, 8))
    for zz in (0.11, 0.17):
        p.append(tube(arc((cx, cy, z + zz), 0.055, 0, 360, 32, "xy")[:-1], 0.0022, iron, 6, closed=True))
    p.append(cyl(0.012, 0.005, (cx + 0.092, cy, z + 0.045), iron, "x", 16, 0.001))
    f = node(parts_name, p, (cx, cy, z + 0.385), parent)
    glass = flat_mat("fener_cam", (0.7, 0.62, 0.45), rough=0.05, alpha=0.2, double=True)
    node("cam", lathe([(0.038, 0.072), (0.055, 0.10), (0.06, 0.14), (0.048, 0.19), (0.042, 0.215)], glass, 32, (cx, cy, z)), (cx, cy, z + 0.14), f)
    flame = flat_mat("alev", (1.0, 0.55, 0.15), rough=1, emit=(1.0, 0.45, 0.1), emit_strength=6.0, alpha=0.9)
    node("alev", lathe([(0, 0.082), (0.011, 0.098), (0.008, 0.118), (0, 0.14)], flame, 14, (cx, cy, z)), (cx, cy, z + 0.082), f)
    empty("isik_noktasi", (cx, cy, z + 0.11), f)


@prop
def fener_direk():
    random.seed(9)
    wz = old_wood("z")
    iron = black_iron()
    parts = [rough_box((0.12, 0.12, 2.05), (0, 0, 1.025), wz, j=0.014, bevel=0.028),
             rough_box((0.46, 0.06, 0.07), (0.20, 0, 1.91), old_wood("x"), j=0.004),
             rough_box((0.30, 0.045, 0.05), (0.14, 0, 1.79), old_wood("x"), (0, -42, 0), 0.003),
             tube([(0.38, 0, 1.875), (0.38, 0, 1.845)], 0.005, iron),
             tube(arc((0.38, 0, 1.828), 0.017, 0, 360, 20)[:-1], 0.0045, iron, 8, closed=True),
             mound(0, 0, 2.035, 0.09, 0.09, 3), mound(0.24, 0, 1.94, 0.2, 0.035, 5, 1.0, 0.18)]
    for i in range(5):
        parts.append(mound(random.uniform(-0.12, 0.12), random.uniform(-0.12, 0.12), -0.015, 0.2, random.uniform(0.06, 0.12), i + 40))
    # rope ring at hand height
    parts.append(cyl(0.012, 0.05, (0, -0.078, 1.12), iron, "y", 12, 0.002))
    parts.append(tube(arc((0, -0.105, 1.075), 0.045, 0, 360, 28)[:-1], 0.008, iron, 8, closed=True))
    root = node("direk", parts)
    empty("ip_halkasi", (0, -0.105, 1.035), root)
    lantern(0.38, 0, 1.425, "fener", root)
    export("fener_direk", "Asılı gemici fenerli direk ve ip halkası; fener (fener) pivotu askıda, sallanabilir.", 512)


@prop
def ip():
    node("ip", rope_twist(lambda t: (t - 0.5, 0, 0), 1.0, 0.012, mat("rope", srgb(130, 102, 64), cd=0.005), turns_per_m=14), (0, 0, 0))
    export("ip", "1 m düz bükümlü halat, X ekseni boyunca, pivot ortada; scale.x ile iki nokta arası gerilir.", 512)


@prop
def elektrik_diregi():
    random.seed(12)
    wz = mat("wood", srgb(70, 52, 38), axis="z", rough=0.8, bare=srgb(130, 118, 100), snowtop=True)
    iron = black_iron()
    porc = mat("porcelain", srgb(190, 188, 176))

    def trunk(u, v):
        a = u * 2 * math.pi
        z = v * 7.0
        r = 0.135 - 0.045 * v + 0.006 * mnoise.noise(Vector((a * 5, z * 0.7, 0))) + 0.003 * math.sin(a * 17 + z * 0.4)
        return (r * math.cos(a) + 0.02 * math.sin(z * 0.55), r * math.sin(a), z)
    parts = [grid(36, 80, trunk, wz, smooth=45)]
    parts.append(lathe([(0.092, 6.985), (0.06, 7.02), (0, 7.03)], wz, 36, (0.02 * math.sin(3.85), 0, 0)))
    for z, w in ((6.62, 1.5), (6.12, 1.1)):
        parts.append(rough_box((w, 0.09, 0.10), (0, -0.11, z), old_wood("x"), j=0.006))
        parts.append(cap(0, -0.11, z + 0.05, w, 0.1, 0.05, int(z * 3), 40, 6))
        for s in (-1, 1):
            parts.append(tube([(s * w * 0.3, -0.11, z - 0.05), (0, -0.11, z - 0.36)], 0.012, iron, 8))
        for x in (-w * 0.44, -w * 0.22, w * 0.22, w * 0.44):
            parts.append(cyl(0.012, 0.1, (x, -0.11, z + 0.09), iron, "z", 10, 0.002))
            parts.append(lathe([(0.03, 0), (0.038, 0.01), (0.022, 0.028), (0.036, 0.045), (0.028, 0.07), (0.012, 0.085), (0, 0.085)], porc, 24, (x, -0.11, z + 0.11)))
    for i in range(6):
        parts.append(tube([(0.135, 0, 2.6 + i * 0.45), (0.23, 0, 2.6 + i * 0.45), (0.23, 0, 2.64 + i * 0.45)], 0.011, iron, 8))
    parts.append(mound(0, 0, -0.02, 0.45, 0.2, 77))
    root = node("direk", parts)
    for i, x in enumerate((-0.66, -0.33, 0.33, 0.66)):
        empty(f"tel_{i + 1}", (x, -0.11, 6.78), root)
    export("elektrik_diregi", "7 m ahşap elektrik direği, porselen izolatörler; tel_1..4 noktaları kablo bağlantısı.")


@prop
def ahir_bolme():
    random.seed(15)
    wz = mat("wood", srgb(78, 56, 36), axis="z", rough=0.75, grime=0.75)
    wx = mat("wood", srgb(88, 62, 40), axis="x", rough=0.72, grime=0.75, seed=14)
    iron = black_iron()
    parts = [rough_box((0.14, 0.14, 1.85), (-1.03, 0, 0.925), wz, j=0.012, bevel=0.025),
             rough_box((0.14, 0.14, 1.45), (1.03, 0, 0.725), wz, j=0.012, bevel=0.025)]
    z = 0.10
    for h in (0.19, 0.21, 0.18, 0.20, 0.19):
        parts.append(rough_box((1.95, 0.042, h), (0, random.uniform(-0.008, 0.008), z + h / 2), wx, (0, random.uniform(-0.6, 0.6), 0), 0.006))
        z += h + 0.022
    parts.append(rough_box((2.2, 0.09, 0.09), (0, 0, 1.36), wx, j=0.006, bevel=0.02))
    for x in (-0.55, 0.45):
        parts.append(rough_box((0.09, 0.03, 1.14), (x, -0.038, 0.70), wz))
        for k in range(8):
            parts.append(sphere(0.010, (x, -0.056, 0.2 + k * 0.145), iron, (1, 0.5, 1), 8, 5))
    parts.append(tube(arc((-1.03, -0.092, 1.15), 0.05, 0, 360, 28)[:-1], 0.009, iron, 8, closed=True))
    parts.append(cyl(0.012, 0.05, (-1.03, -0.075, 1.205), iron, "y", 10))
    node("bolme", parts)
    export("ahir_bolme", "Ahır bölmesi: kalın dikmeler ve tahtalar (2,2 m).")


def straws(n, fn, m, L=0.14, r=0.0016):
    out = []
    for _ in range(n):
        p, d = fn()
        d = Vector(d).normalized()
        d = (d + Vector((random.uniform(-.8, .8), random.uniform(-.8, .8), random.uniform(-.5, .6)))).normalized()
        a = Vector(p)
        l = random.uniform(0.5, 1.2) * L
        mid = a + d * l * 0.5 + Vector((0, 0, random.uniform(-0.012, 0.012)))
        out.append(tube([a, mid, a + d * l], r, m, 3, caps=False))
    return out


def straw_dry():
    return mat("plastic", srgb(184, 150, 74), rough=0.75, grime=0.3, seed=61)


@prop
def yemlik():
    random.seed(16)
    wx = mat("wood", srgb(86, 62, 40), axis="x", rough=0.75, grime=0.75)
    wz = mat("wood", srgb(70, 50, 34), axis="z", rough=0.78, grime=0.75)
    iron = black_iron()
    L = 1.6
    parts = []
    for s in (-1, 1):
        for k, (y, z) in enumerate(((0.19, 0.405), (0.235, 0.53))):
            parts.append(rough_box((L, 0.03, 0.14), (0, s * y, z), wx, (-s * 19, 0, 0), 0.005, 0.006))
        for x in (-L / 2 + 0.02, 0, L / 2 - 0.02):
            parts.append(box((0.035, 0.008, 0.28), (x, s * 0.235, 0.47), iron, 0.002, (-s * 19, 0, 0)))
    parts.append(rough_box((L, 0.33, 0.03), (0, 0, 0.33), wx, j=0.004))
    for x in (-L / 2 - 0.012, L / 2 + 0.012):
        parts.append(prism([(-0.18, 0.31), (0.18, 0.31), (0.29, 0.61), (-0.29, 0.61)], 0.035, wz, "x", (x, 0, 0), 0.006))
    for x in (-L / 2 + 0.1, L / 2 - 0.1):
        for s in (-1, 1):
            parts.append(rough_box((0.075, 0.06, 0.40), (x, s * 0.17, 0.165), wz, (-s * 24, 0, 0)))
        parts.append(rough_box((0.07, 0.36, 0.05), (x, 0, 0.29), wz))
    node("yemlik", parts)
    sm = mat("straw")
    hay = [grid(60, 20, lambda u, v: ((u - 0.5) * (L - 0.03), (v - 0.5) * 0.42,
                0.45 + 0.06 * math.sin(math.pi * v) * (1 + 1.2 * mnoise.noise(Vector((u * 8, v * 3, 1)))) + 0.02 * mnoise.noise(Vector((u * 40, v * 12, 2)))), sm, smooth=75)]
    hay += straws(420, lambda: ((random.uniform(-0.72, 0.72), random.uniform(-0.15, 0.15), random.uniform(0.47, 0.52)), (random.choice((-1, 1)), 0, 0.1)), straw_dry())
    node("saman", hay, (0, 0, 0.45))
    export("yemlik", "Ahşap yemlik (1,6 m), içinde saman (ayrı düğüm).")


@prop
def saman_balya():
    random.seed(17)
    sm = mat("straw")
    W, D, H = 0.95, 0.46, 0.36
    o = box((W, D, H), (0, 0, H / 2 + 0.008), sm, 0.05, seg=3)
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges, cuts=9, use_grid_fill=True)
    for v in bm.verts:
        v.co += Vector((mnoise.noise(v.co * 9), mnoise.noise(v.co * 9 + Vector((7, 0, 0))), mnoise.noise(v.co * 9 + Vector((0, 9, 0))))) * 0.022
        for x in (-0.22, 0.22):   # twine cinches the bale
            k = max(0.0, 1 - abs(v.co.x - x) / 0.06)
            v.co.y *= 1 - 0.07 * k
            v.co.z = H / 2 + (v.co.z - H / 2) * (1 - 0.08 * k)
    bm.to_mesh(o.data)
    bm.free()
    parts = [o]
    tw = mat("rope", srgb(178, 92, 36))
    for x in (-0.22, 0.22):
        parts.append(tube([(x, -D * 0.495, 0.03), (x, -D * 0.50, H - 0.03), (x, -D * 0.43, H + 0.008), (x, D * 0.43, H + 0.008),
                           (x, D * 0.50, H - 0.03), (x, D * 0.495, 0.03), (x, D * 0.42, 0.012), (x, -D * 0.42, 0.012)], 0.0075, tw, 6, closed=True))

    def pick():
        f = random.choice(("top", "top", "front", "back", "l", "r"))
        x, y, z = random.uniform(-W / 2, W / 2) * 0.93, random.uniform(-D / 2, D / 2) * 0.9, random.uniform(0.02, H - 0.02)
        return {"top": ((x, y, H - 0.005), (1, 0.2, 0.08)), "front": ((x, -D / 2 + 0.012, z), (1, -0.15, 0)), "back": ((x, D / 2 - 0.012, z), (1, 0.15, 0)),
                "l": ((-W / 2 + 0.02, y, z), (-1, 0, 0)), "r": ((W / 2 - 0.02, y, z), (1, 0, 0))}[f]
    parts += straws(650, pick, straw_dry(), 0.09, 0.0014)
    node("balya", parts)
    export("saman_balya", "İple bağlı saman balyası (95x46x36 cm).", 512)


@prop
def saman_yigin():
    random.seed(18)
    sm = mat("straw")

    def surf(u, v):
        a = u * 2 * math.pi
        rr = 1.15 * (1 - v) * (1 + 0.18 * mnoise.noise(Vector((math.cos(a) * 1.7, math.sin(a) * 1.7, v * 2))))
        x, y = rr * math.cos(a), rr * math.sin(a) * 0.82
        z = 0.78 * (1 - (1 - v) ** 1.7) * (1 + 0.22 * mnoise.noise(Vector((x * 2.6, y * 2.6, 4)))) + 0.035 * mnoise.noise(Vector((x * 11, y * 11, 1)))
        return (x, y, max(0.004, z))
    parts = [grid(72, 24, surf, sm, smooth=70)]

    def pick():
        u, v = random.random(), random.random() ** 1.3
        p = Vector(surf(u, v))
        a = u * 2 * math.pi
        return (p + Vector((0, 0, 0.004)), (-math.sin(a) + 0.6 * math.cos(a), math.cos(a) + 0.6 * math.sin(a), -0.2))
    parts += straws(1700, pick, straw_dry(), 0.17, 0.0018)
    node("yigin", parts)
    export("saman_yigin", "Saman yığını (yaklaşık 2,4 x 2 x 0,8 m); çarpışma için basit şekil kullan.")


@prop
def zincir():
    rust = mat("iron", srgb(56, 46, 38), rust=0.52, cd=0.02, er=0.003)

    def link_(i, z):
        r, l, th = 0.022, 0.024, 0.0065
        pts = [(r * math.cos(a), 0, l / 2 + r * math.sin(a)) for a in [math.pi * k / 8 for k in range(9)]]
        pts += [(r * math.cos(a), 0, -l / 2 + r * math.sin(a)) for a in [math.pi + math.pi * k / 8 for k in range(9)]]
        o = tube(pts, th, rust, 8, closed=True)
        return place(o, (0, 0, z), (0, 0, 90 * (i % 2) + random.uniform(-8, 8)))
    random.seed(19)
    parts = []
    step = 0.053
    n = 26
    for i in range(n):
        parts.append(link_(i, -0.04 - i * step))
    end = -0.04 - n * step
    parts.append(tube([(0, 0, end + 0.01), (0, 0, end - 0.05), (0.03, 0, end - 0.09), (0.055, 0, end - 0.065), (0.052, 0, end - 0.035)], 0.009, rust, 10,
                      radii=[0.009, 0.009, 0.009, 0.007, 0.003]))
    parts.append(cyl(0.012, 0.05, (0, 0, 0.0), rust, "z", 12, 0.002))
    parts.append(tube(arc((0, 0, -0.024), 0.02, 0, 360, 24, "yz")[:-1], 0.006, rust, 8, closed=True))
    node("zincir", parts, (0, 0, 0.025))
    export("zincir", "Ucu kancalı asılı zincir (1,5 m); DİKKAT: pivot ÜSTTE (tavan bağlantısı).", 512)


@prop
def merdiven_ahsap():
    random.seed(20)
    wz = mat("wood", srgb(104, 80, 54), axis="z", rough=0.72)
    wx = mat("wood", srgb(96, 72, 48), axis="x", rough=0.7, seed=33)
    H = 3.0
    parts = []
    for s in (-1, 1):
        parts.append(rough_box((0.055, 0.075, H), (s * 0.235, 0, H / 2), wz, j=0.006, bevel=0.012))
    for i in range(10):
        z = 0.27 + i * 0.28
        parts.append(rough_box((0.50, 0.035, 0.045), (0, 0, z), wx, (random.uniform(-6, 6), random.uniform(-0.8, 0.8), 0), 0.004, 0.012))
        for s in (-1, 1):
            parts.append(sphere(0.008, (s * 0.235, -0.039, z), black_iron(), (1, 0.5, 1), 8, 5))
    node("merdiven", parts)
    export("merdiven_ahsap", "3 m ahşap el merdiveni (basamak aralığı 28 cm), dik modellenmiş.", 512)
