"""divan, cushion, wall clock, wardrobe, beds, fuse box, fuse"""
import bpy, math, random
from mathutils import Vector, noise as mnoise
from lib import *
from props_ev1 import walnut, brass, black_iron, rosette, sawtooth


def kilim_mat(scale=1.3):
    return mat("fabric", img=TEX + "/kilim.png", iscale=scale, weave=220.0, folds=1.5)


def turned(x, y, z0, h, r, m):
    """lathe-turned leg / post"""
    prof = [(0, 0), (r * 0.6, 0), (r * 0.75, h * 0.05), (r * 0.55, h * 0.12), (r, h * 0.3), (r * 0.65, h * 0.52),
            (r * 0.8, h * 0.62), (r * 0.6, h * 0.68), (r, h * 0.72), (r, h), (0, h)]
    return lathe(prof, m, 24, (x, y, z0))


@prop
def sedir():
    W, D, H = 2.00, 0.80, 0.34
    wx, wz = walnut("x", wear=0.85), walnut("z")
    parts = [box((W, 0.035, 0.15), (0, -D / 2 + 0.02, H - 0.075), wx, 0.006),
             box((W, 0.035, 0.15), (0, D / 2 - 0.02, H - 0.075), wx, 0.006)]
    for s in (-1, 1):
        parts.append(box((0.035, D - 0.07, 0.15), (s * (W / 2 - 0.018), 0, H - 0.075), walnut("y"), 0.006))
    for i in range(8):
        parts.append(box((W - 0.03, D / 8 - 0.006, 0.025), (0, -D / 2 + D / 16 + i * D / 8, H - 0.012), wx, 0.004))
    for x in (-W / 2 + 0.05, 0, W / 2 - 0.05):
        for y in (-D / 2 + 0.05, D / 2 - 0.05):
            parts.append(turned(x, y, 0, H - 0.15, 0.045, wz))
            parts.append(box((0.085, 0.085, 0.152), (x, y, H - 0.075), wz, 0.008))
    # carved apron
    fy = -D / 2 - 0.002
    for x in (-0.72, -0.36, 0.0, 0.36, 0.72):
        parts += rosette(x, H - 0.075, fy, 0.038, wx, 6)
    parts += sawtooth(-0.95, 0.95, H - 0.15, fy, wx, 0.04)
    # back rail and arm ends
    for x in (-W / 2 + 0.04, 0, W / 2 - 0.04):
        parts.append(box((0.06, 0.05, 0.50), (x, D / 2 - 0.02, H + 0.22), wz, 0.008))
        parts.append(sphere(0.034, (x, D / 2 - 0.02, H + 0.50), wx))
    parts.append(box((W - 0.08, 0.035, 0.07), (0, D / 2 - 0.02, H + 0.40), wx, 0.01))
    for i in range(23):
        x = -0.90 + i * 0.0818
        if abs(x) > 0.05:
            parts.append(turned(x, D / 2 - 0.02, H + 0.12, 0.25, 0.016, wz))
    parts.append(box((W - 0.08, 0.035, 0.04), (0, D / 2 - 0.02, H + 0.11), wx, 0.006))
    node("ahsap", parts)

    # mattress in kilim, then three back cushions and two end bolsters
    km = kilim_mat(1.25)
    wool = mat("fabric", srgb(90, 30, 26), folds=4)
    top = H + 0.09
    soft = cushion((W - 0.03, D - 0.03, 0.095), (0, 0, H + 0.045), km, 0.1, name="minder", n=30, wr=0.008)
    for i, x in enumerate((-0.6, 0.0, 0.6)):
        soft += cushion((0.56, 0.36, 0.16), (x, D / 2 - 0.15, top + 0.165), kilim_mat(2.1 + i * 0.3), 0.3, (77, 0, 0), seed=i * 5, n=18, wr=0.012)
    for s in (-1, 1):
        x = s * (W / 2 - 0.12)
        soft.append(lathe([(0, -0.30), (0.07, -0.30), (0.092, -0.27), (0.098, 0), (0.092, 0.27), (0.07, 0.30), (0, 0.30)],
                          km, 24, (x, -0.06, top + 0.09), (-90, 0, 0)))
        for k in (-0.27, 0.27):
            soft.append(tube(arc((x, -0.06 + k, top + 0.09), 0.093, 0, 360, 24)[:-1], 0.007, wool, 6, closed=True))
        soft.append(sphere(0.02, (x, -0.37, top + 0.09), wool))
    node("minderler", soft)

    # crochet lace runner hanging over the front edge
    lm = flat_mat("dantel", image=TEX + "/dantel.png", rough=0.95, blend=True, double=True)

    def lace(u, v):
        x = -0.9 + 1.8 * u
        L = 0.30 + 0.30          # 30 cm on the seat, 30 cm hanging
        s = (1 - v) * L          # v=1 at the back
        yf = -D / 2 - 0.008
        z = top + 0.012 - 0.01 * ((x / 0.98) ** 6)
        if s < 0.27:
            return (x, yf + 0.29 - s + 0.01, z + 0.002 * mnoise.noise(Vector((x * 9, s * 9, 0))))
        d = s - 0.27
        fold = 0.014 * math.sin(x * 24) * min(1, d * 7)
        return (x, yf + 0.02 - min(d, 0.04) - 0.01 * d + fold, z - max(0, d - 0.02) * 0.98 - min(d, 0.02) * 0.4)

    node("dantel", grid(90, 30, lace, lm, uvfn=lambda u, v: (u * 3, v)))
    export("sedir", "Uzun ahşap sedir: kilim minder ve yastıklar, yan yuvarlak yastıklar, sarkan dantel örtü.")


@prop
def minder():
    km = kilim_mat(2.2)
    wool = mat("fabric", srgb(160, 116, 50), folds=3)
    parts = cushion((0.60, 0.60, 0.15), (0, 0, 0.078), km, 0.24, n=26, wr=0.01)
    for x, y in ((-0.29, -0.29), (0.29, -0.29), (0.29, 0.29), (-0.29, 0.29)):
        parts.append(sphere(0.016, (x, y, 0.078), wool))
        for k in range(7):
            a = math.atan2(y, x) + (k - 3) * 0.16
            parts.append(tube([(x, y, 0.078), (x + 0.04 * math.cos(a), y + 0.04 * math.sin(a), 0.05),
                               (x + 0.065 * math.cos(a), y + 0.065 * math.sin(a), 0.006)], 0.0028, wool, 5))
    parts.append(sphere(0.022, (0, 0, 0.128), wool, (1, 1, 0.45)))
    node("minder", parts)
    export("minder", "Kilim kaplı, püsküllü yer minderi.")


@prop
def duvar_saati():
    """pendulum wall clock; hands modelled at 12, node rotation shows 03:20"""
    wz, wx = walnut("z", rough=0.28), walnut("x", rough=0.28)
    br = brass()
    D = 0.15
    parts = []
    # case (back wall of the clock at +Y)
    parts.append(box((0.36, 0.015, 0.78), (0, D / 2 - 0.008, 0.47), wz, 0.003))
    for s in (-1, 1):
        parts.append(box((0.022, D, 0.76), (s * 0.169, 0, 0.47), wz, 0.004))
        parts.append(turned(s * 0.165, -D / 2 - 0.012, 0.12, 0.70, 0.018, wz))
    for z, w, h in ((0.095, 0.42, 0.028), (0.855, 0.43, 0.03), (0.082, 0.38, 0.02), (0.878, 0.39, 0.022), (0.50, 0.34, 0.02)):
        parts.append(box((w, D + 0.045, h), (0, -0.012, z), wx, 0.008, seg=3))
    crest = [(-0.17, 0.885), (-0.16, 0.92), (-0.09, 0.925), (-0.055, 0.975), (0, 0.995), (0.055, 0.975), (0.09, 0.925),
             (0.16, 0.92), (0.17, 0.885)]
    parts.append(prism(crest, 0.03, wx, "y", (0, -0.04, 0), 0.008))
    parts += rosette(0, 0.93, -0.06, 0.022, br, 6)
    parts.append(lathe([(0, 0), (0.016, 0.004), (0.008, 0.02), (0.014, 0.034), (0, 0.055)], wx, 20, (0, -0.04, 0.99)))
    drop = [(-0.15, 0.07), (-0.11, 0.03), (-0.04, 0.02), (0, 0.0), (0.04, 0.02), (0.11, 0.03), (0.15, 0.07)]
    parts.append(prism(drop, 0.03, wx, "y", (0, -0.04, 0), 0.008))
    # door frames with glass
    fy = -D / 2 - 0.004
    for x in (-0.135, 0.135):
        parts.append(box((0.028, 0.018, 0.74), (x, fy, 0.475), wz, 0.004))
    for z in (0.12, 0.495, 0.835):
        parts.append(box((0.245, 0.0175, 0.028), (0, fy, z), wx, 0.004))
    for x in (-1, 1):
        for z in (0.55, 0.78):
            parts.append(prism([(x * 0.121, z), (x * 0.121, z + 0.04 * (1 if z < 0.6 else -1)), (x * 0.08, z)], 0.012, wx, "y", (0, fy, 0), 0.002))
    cz = 0.665
    dial_y = -0.035
    parts.append(box((0.30, 0.01, 0.31), (0, dial_y + 0.008, cz), wz, 0.002))
    parts.append(tube(arc((0, dial_y - 0.004, cz), 0.117, 0, 360, 48)[:-1], 0.006, br, 8, closed=True))
    face = flat_mat("kadran", image=TEX + "/saat_kadran.png", rough=0.55)
    n = 48
    verts = [(0.114 * math.cos(2 * math.pi * i / n), dial_y, cz + 0.114 * math.sin(2 * math.pi * i / n)) for i in range(n)]
    uvs = [[(0.5 + 0.5 * math.cos(2 * math.pi * i / n), 0.5 + 0.5 * math.sin(2 * math.pi * i / n)) for i in range(n)]]
    parts.append(obj_from("face", verts, [tuple(range(n))], face, uvs))
    glass = flat_mat("saat_cam", (0.6, 0.66, 0.68), rough=0.04, alpha=0.08)
    for z0, z1 in ((0.135, 0.48), (0.51, 0.82)):
        parts.append(quad((-0.121, fy + 0.004, z0), (0.121, fy + 0.004, z0), (0.121, fy + 0.004, z1), (-0.121, fy + 0.004, z1), glass))
    parts.append(cyl(0.006, 0.012, (0.152 - 0.02, fy - 0.014, 0.36), br, "y", 14, 0.002))
    govde = node("govde", parts)

    steel = mat("metal", srgb(24, 24, 30), tarnish=srgb(12, 10, 9), rough=0.35, grime=0.1)

    def hand(name, poly, y):
        h = [prism(poly, 0.0022, steel, "y", (0, y, cz), 0.0006, seg=1), cyl(0.008, 0.004, (0, y, cz), steel, "y", 20, 0.001)]
        return node(name, h, (0, y, cz), govde)

    a = hand("akrep", [(-0.004, -0.022), (0.004, -0.022), (0.0035, 0.038), (0.012, 0.047), (0, 0.068), (-0.012, 0.047), (-0.0035, 0.038)], dial_y - 0.006)
    y = hand("yelkovan", [(-0.0035, -0.03), (0.0035, -0.03), (0.0022, 0.085), (0, 0.104), (-0.0022, 0.085)], dial_y - 0.011)
    a.rotation_euler = (0, rad(100), 0)     # 3:20 -> 100 degrees clockwise
    y.rotation_euler = (0, rad(120), 0)
    pz = 0.54
    pen = [tube([(0, -0.012, pz), (0, -0.012, 0.27)], 0.0032, br, 8),
           cyl(0.052, 0.012, (0, -0.012, 0.235), br, "y", 40, 0.005), cyl(0.033, 0.016, (0, -0.012, 0.235), br, "y", 40, 0.006),
           sphere(0.006, (0, -0.012, 0.175), br)]
    node("sarkac", pen, (0, -0.012, pz), govde)
    export("duvar_saati", "Sarkaçlı duvar saati, 03:20'de durmuş. Pivot alt ortada; arka yüz -Z yönünde duvara gelir.")


@prop
def dolap():
    W, D, H = 1.24, 0.70, 2.22
    t = 0.028
    wz, wx = walnut("z", wear=0.6), walnut("x")
    inner = mat("wood", srgb(98, 66, 38), axis="z", rough=0.75, seed=9)
    br, iron = brass(), black_iron()
    fy = -D / 2
    parts = []
    for s in (-1, 1):
        parts.append(box((t, D, H - 0.06), (s * (W / 2 - t / 2), 0, H / 2 + 0.03), wz, 0.004))
        for y0 in (-0.16, 0.16):   # raised side panels
            parts.append(box((0.012, 0.24, 1.75), (s * (W / 2 + 0.002), y0, 1.14), wz, 0.006, seg=3))
    for i in range(7):   # plank back, inside visible
        w = (W - 2 * t) / 7
        parts.append(box((w - 0.004, 0.018, H - 0.2), (-W / 2 + t + w * (i + 0.5), D / 2 - 0.012, H / 2 + 0.02), inner, 0.003))
    parts.append(box((W - 2 * t, D - 0.03, 0.025), (0, 0, 0.12), inner, 0.003))       # floor, top at 0.1325
    parts.append(box((W - 2 * t, D - 0.03, 0.025), (0, 0, 2.10), inner, 0.003))       # ceiling, bottom at 2.0875
    parts.append(box((W - 2 * t, 0.028, 0.075), (0, fy + 0.016, 0.095), wx, 0.004))
    parts.append(box((W - 2 * t, 0.028, 0.085), (0, fy + 0.016, 2.13), wx, 0.004))
    # plinth, feet, cornice, crest
    parts.append(box((W + 0.05, D + 0.05, 0.07), (0, 0, 0.075), wx, 0.016, seg=3))
    for sx in (-1, 1):
        for sy in (-1, 1):
            parts.append(lathe([(0, 0), (0.035, 0), (0.055, 0.02), (0.045, 0.045), (0, 0.045)], wx, 24, (sx * (W / 2 - 0.05), sy * (D / 2 - 0.05), 0)))
    for k, (dw, z, h) in enumerate(((0.02, 2.19, 0.035), (0.07, 2.222, 0.03), (0.12, 2.25, 0.028))):
        parts.append(box((W + dw, D + dw, h), (0, 0, z), wx, 0.01, seg=3))
    crest = [(-0.5, 2.26), (-0.46, 2.29), (-0.25, 2.30), (-0.14, 2.36), (0, 2.385), (0.14, 2.36), (0.25, 2.30), (0.46, 2.29), (0.5, 2.26)]
    parts.append(prism(crest, 0.03, wx, "y", (0, fy - 0.02, 0), 0.008))
    parts += rosette(0, 2.32, fy - 0.038, 0.032, walnut("x", wear=0.9))
    # clothes rail pushed to the very back, two empty hangers and a folded blanket on top
    parts.append(tube([(-W / 2 + t, 0.22, 1.93), (W / 2 - t, 0.22, 1.93)], 0.012, iron, 12))
    for x in (-0.46, -0.37):
        parts.append(tube([(x, 0.22, 1.945), (x, 0.22, 1.90), (x - 0.0, 0.05, 1.83), (x, 0.3, 1.83), (x, 0.22, 1.90)], 0.004, iron, 6))
    govde = node("govde", parts)

    dw = (W - 2 * t) / 2 - 0.002
    dz0, dz1 = 0.135, 2.085
    for side, s in (("kapi_sol", -1), ("kapi_sag", 1)):
        x_out = s * (W / 2 - t - 0.001)
        xc = x_out - s * dw / 2
        y = fy - 0.004
        st = 0.085
        d = []
        for x in (x_out - s * st / 2, x_out - s * (dw - st / 2)):
            d.append(box((st, 0.032, dz1 - dz0), (x, y, (dz0 + dz1) / 2), wz, 0.005))
        iw = dw - 2 * st
        for z, h in ((dz0 + 0.05, 0.10), (0.93, 0.11), (1.43, 0.08), (dz1 - 0.05, 0.10)):
            d.append(box((iw + 0.004, 0.0315, h), (xc, y, z), wx, 0.005))
        for z0, z1 in ((dz0 + 0.10, 0.875), (0.985, 1.39)):     # raised solid panels
            d.append(box((iw + 0.006, 0.014, z1 - z0 + 0.006), (xc, y + 0.002, (z0 + z1) / 2), wz, 0.004))
            d.append(box((iw - 0.07, 0.022, z1 - z0 - 0.07), (xc, y - 0.004, (z0 + z1) / 2), wz, 0.011, seg=2))
        # open louvres: real gaps to look through (eye height 1.47 .. 1.99)
        z = 1.490
        while z < 1.975:
            d.append(box((iw + 0.006, 0.040, 0.0075), (xc, y, z), walnut("x", dust=0.0, wear=0.0, er=0.001, rough=0.68), 0.002, (38, 0, 0), seg=1))
            z += 0.040
        hx = x_out - s * (dw - 0.04)
        d.append(prism([(-0.014, -0.045), (0.014, -0.045), (0.019, 0), (0.014, 0.045), (-0.014, 0.045), (-0.019, 0)],
                       0.004, br, "y", (hx, y - 0.018, 1.10), 0.001))
        d.append(sphere(0.019, (hx, y - 0.04, 1.12), br, (1, 0.8, 1)))
        d.append(cyl(0.007, 0.025, (hx, y - 0.028, 1.12), br, "y", 12))
        for z in (0.35, 1.1, 1.85):
            d.append(cyl(0.008, 0.09, (x_out + s * 0.001, y - 0.016, z), iron, "z", 14, 0.002))
        node(side, d, (x_out, y - 0.016, dz0), govde)
    empty("saklanma_noktasi", (0, 0.02, 0.1325), govde)
    empty("goz_noktasi", (0.27, -0.14, 1.69), govde)
    export("dolap", "İçine saklanılabilen eski uzun gardırop; iki kapakta gerçek aralıklı panjur yarıkları.")


def iron_bed(prop_name, L, W, child):
    paint = mat("paint", srgb(34, 38, 36) if not child else srgb(120, 142, 138), chip=0.67, rough=0.4, seed=3, dust=0.3,
                under=(0.035, 0.016, 0.008))
    br = brass()
    zf = 0.46 if not child else 0.44          # underside of the frame = clearance
    hh, fh = (1.12, 0.82) if not child else (0.92, 0.70)
    parts = []
    hx, hy = W / 2, L / 2
    for s in (-1, 1):                          # side rails (angle iron)
        parts.append(box((0.035, L, 0.05), (s * (hx - 0.015), 0, zf + 0.025), paint, 0.006))
    for y in (-hy + 0.02, hy - 0.02):
        parts.append(box((W, 0.035, 0.05), (0, y, zf + 0.025), paint, 0.006))
    for i in range(int(L / 0.14)):             # slats / springs
        parts.append(box((W - 0.05, 0.05, 0.004), (0, -hy + 0.1 + i * 0.14, zf + 0.045), black_iron(), 0.001, seg=1))
    for end, top in ((1, hh), (-1, fh)):       # head at +Y, foot at -Y
        y = end * hy
        for s in (-1, 1):
            parts.append(tube([(s * hx, y, 0.03), (s * hx, y, top)], 0.022, paint, 16))
            parts.append(sphere(0.036, (s * hx, y, top + 0.028), br))
            parts.append(cyl(0.028, 0.012, (s * hx, y, top + 0.004), br, "z", 20, 0.003))
            parts.append(sphere(0.028, (s * hx, y, 0.03), black_iron(), (1, 1, 1.05)))
        arch = [(x, y, top - 0.12 + 0.11 * math.cos(x / hx * math.pi / 2)) for x in [-hx + i * W / 24 for i in range(25)]]
        parts.append(tube(arch, 0.015, paint, 12))
        parts.append(tube([(-hx, y, zf + 0.10), (hx, y, zf + 0.10)], 0.012, paint, 12))
        n = 7 if not child else 6
        for i in range(1, n):
            x = -hx + i * W / n
            zt = top - 0.12 + 0.11 * math.cos(x / hx * math.pi / 2)
            parts.append(tube([(x, y, zf + 0.10), (x, y, zt)], 0.008, paint, 8))
            parts.append(sphere(0.013, (x, y, (zf + 0.10 + zt) / 2), br, (1, 1, 1.5)))
        for s in (-1, 1):                      # scrolls
            cx, cz = s * W * 0.13, top - 0.11
            sc = [(cx + s * math.cos(a) * (0.012 + a * 0.011), y, cz + math.sin(a) * (0.012 + a * 0.011))
                  for a in [i * 0.25 for i in range(30)]]
            parts.append(tube(sc, 0.0055, paint, 6))
    node("karyola", parts)

    ticking = mat("fabric", img=TEX + "/silte.png", iscale=1.6, folds=2)
    mz = zf + 0.052
    soft = cushion((W - 0.05, L - 0.08, 0.19), (0, 0, mz + 0.088), ticking, 0.07, n=32, wr=0.006)
    top = mz + 0.182
    white = mat("fabric", srgb(202, 196, 182), folds=5, seed=8)
    ps = (W * 0.72, 0.34, 0.13) if not child else (0.46, 0.28, 0.10)
    soft += cushion(ps, (0, hy - 0.30, top + ps[2] * 0.42), white, 0.28, (6, 0, 2), n=20, wr=0.014, seed=3)
    node("silte_yastik", soft)

    qm = mat("fabric", img=TEX + ("/yorgan_cocuk.png" if child else "/yorgan.png"), iscale=1.0 if child else 0.85,
             weave=300.0, folds=1.0)
    half = W / 2 - 0.025
    y0, y1 = -hy + 0.045, hy - 0.52
    drop = min(0.24, top - zf - 0.005)
    amp = 0.25 if child else 1.0

    def quilt(u, v):
        s = (u - 0.5) * (2 * half + 2 * drop + 0.04)
        y = y0 + v * (y1 - y0)
        a = abs(s) - half
        stitch = 0.016 * abs(math.sin((s + y) * 12.3) * math.sin((s - y) * 12.3)) ** 0.5
        wr = amp * 0.022 * mnoise.noise(Vector((s * 4.2, y * 4.2, 0.7 + child))) + amp * 0.008 * mnoise.noise(Vector((s * 13, y * 9, 3)))
        base = top + 0.012 + stitch + wr
        if a <= 0:
            return (s, y, base)
        r = 0.05
        sg = 1 if s > 0 else -1
        if a < r * 1.57:
            an = a / r
            return (sg * (half + r * math.sin(an) + stitch * 0.5), y, base - r * (1 - math.cos(an)))
        d = a - r * 1.57
        fold = amp * 0.018 * math.sin(y * 17 + sg) * min(1, d * 9)
        return (sg * (half + r + 0.008 + abs(fold) + stitch * 0.4), y, max(base - r - d, zf - 0.005))

    q = [grid(90, 110, quilt, qm, solid=0.014)]
    fold = mat("fabric", srgb(198, 190, 172), folds=4, seed=12)
    q.append(grid(60, 10, lambda u, v: (quilt(u, 1)[0] * (1 + 0.006), y1 - 0.13 + v * 0.16,
                                        quilt(u, (y1 - 0.13 + v * 0.16 - y0) / (y1 - y0))[2] + 0.014), fold, solid=0.012))
    node("yorgan", q)
    extra = ""
    if child:   # a rag doll left on the pillow end of the quilt
        cloth = mat("fabric", srgb(190, 150, 118), folds=3)
        red = mat("fabric", srgb(140, 30, 28), folds=3)
        hair = mat("rope", srgb(40, 24, 14))
        bx, by, bz = 0.14, y1 - 0.26, top + 0.06
        doll = [lathe([(0, 0), (0.052, 0.005), (0.026, 0.13), (0, 0.14)], red, 20, (bx, by, bz), (-80, 0, 12))]
        hx2, hy2 = bx - 0.035, by + 0.17
        doll.append(sphere(0.042, (hx2, hy2, bz + 0.008), cloth, (1, 1, 0.8)))
        doll.append(sphere(0.046, (hx2, hy2 + 0.012, bz), hair, (1.02, 1, 0.66)))
        for sx in (-1, 1):
            doll.append(sphere(0.0045, (hx2 + sx * 0.014, hy2 - 0.003, bz + 0.041), hair))
            doll.append(tube([(bx - 0.02 + sx * 0.02, by + 0.09, bz), (bx - 0.02 + sx * 0.085, by + 0.05, bz - 0.02)], 0.011, cloth, 8))
            doll.append(tube([(bx + sx * 0.018, by - 0.0, bz), (bx + sx * 0.04, by - 0.085, bz - 0.022)], 0.012, cloth, 8))
        node("bebek", doll, (bx, by, bz))
        extra = " Özenle yapılmış, üstünde bez bebek."
    export(prop_name, ("Demir çocuk karyolası." if child else "Demir karyola, şilte, yastık ve yorgan.") + extra +
           f" Altında {zf:.2f} m boşluk; yatak başı -Z yönünde.")


@prop
def karyola():
    iron_bed("karyola", 2.00, 1.05, False)


@prop
def karyola_cocuk():
    iron_bed("karyola_cocuk", 1.55, 0.78, True)


@prop
def sigorta_panosu():
    """wall fuse board; pivot at bottom centre of its back, faces +Z"""
    wood = walnut("z", rough=0.55)
    steel = mat("paint", srgb(96, 104, 98), chip=0.64, rough=0.5, under=(0.04, 0.018, 0.008), seed=4)
    porc = mat("porcelain", srgb(206, 200, 182))
    br, iron = brass(), black_iron()
    bakelite = mat("plastic", srgb(34, 18, 12), rough=0.3)
    D = 0.12
    b = [box((0.46, 0.02, 0.58), (0, 0.05, 0.29), wood, 0.004)]
    for s in (-1, 1):
        b.append(box((0.016, D, 0.54), (s * 0.20, -0.01, 0.29), steel, 0.003))
        b.append(box((0.40, D, 0.016), (0, -0.01, 0.29 + s * 0.262), steel, 0.003))
    b.append(box((0.384, 0.008, 0.508), (0, 0.036, 0.29), mat("stone", srgb(62, 60, 56), lichen=(0.05, 0.05, 0.045), grime=0.7), 0.002))
    for x in (-0.11, 0.0, 0.11):  # porcelain sockets
        b.append(box((0.07, 0.022, 0.095), (x, 0.022, 0.38), porc, 0.008, seg=3))
        b.append(lathe([(0.033, 0), (0.034, 0.022), (0.028, 0.03), (0.020, 0.03), (0.019, 0.006), (0, 0.006)], porc, 32, (x, 0.012, 0.38), (90, 0, 0)))
        b.append(tube(arc((x, -0.012, 0.38), 0.019, 0, 360, 24)[:-1], 0.0025, br, 6, closed=True))
        for z in (0.343, 0.417):
            b.append(cyl(0.006, 0.008, (x, 0.009, z), br, "y", 10, 0.001))
        b.append(tube([(x, 0.015, 0.33), (x * 0.9, 0.022, 0.27), (x * 0.5, 0.025, 0.22), (x * 0.3, 0.022, 0.185)], 0.005,
                      mat("fabric", srgb(40, 34, 28)), 8))
        b.append(tube([(x, 0.015, 0.43), (x, 0.022, 0.49), (x * 0.8, 0.03, 0.55), (x * 0.8, 0.02, 0.62)], 0.005, mat("fabric", srgb(40, 34, 28)), 8))
    for i, x in enumerate((-0.11, 0.0, 0.11)):
        b.append(box((0.04, 0.004, 0.018), (x, 0.008, 0.455), br, 0.001))
        b.append(text_mesh(str(i + 1), 0.015, iron, (x, 0.005, 0.455)))
    # knife switch seat
    b.append(box((0.19, 0.02, 0.11), (0, 0.022, 0.14), porc, 0.007, seg=3))
    for x in (-0.055, 0.055):
        for z in (0.105, 0.178):
            b.append(box((0.02, 0.022, 0.02), (x, 0.004, z), br, 0.002))
    for s in (-1, 1):
        for z in (0.12, 0.46):
            b.append(cyl(0.009, 0.05, (s * 0.212, -0.072, z), iron, "z", 14, 0.002))
    govde = node("govde", b)
    for i, x in enumerate((-0.11, 0.0, 0.11)):
        empty(f"yuva_{i + 1}", (x, -0.008, 0.38), govde)
    # lever modelled UP (circuit on); rotate about local X (+) to pull it down
    piv = (0, -0.002, 0.107)
    lv = []
    for x in (-0.055, 0.055):
        lv.append(box((0.01, 0.008, 0.085), (x, -0.006, 0.142), br, 0.0015))
    lv.append(box((0.14, 0.016, 0.018), (0, -0.01, 0.185), bakelite, 0.004))
    lv.append(cyl(0.008, 0.035, (0, -0.032, 0.185), br, "y", 14, 0.001))
    lv.append(cyl(0.018, 0.07, (0, -0.052, 0.185), bakelite, "x", 24, 0.007))
    node("salter", lv, piv, govde)
    door = [box((0.42, 0.012, 0.545), (0, -0.078, 0.29), steel, 0.005),
            box((0.34, 0.007, 0.46), (0, -0.0855, 0.29), steel, 0.003),
            cyl(0.014, 0.02, (0.17, -0.094, 0.29), br, "y", 20, 0.003),
            box((0.022, 0.006, 0.006), (0.17, -0.105, 0.29), br, 0.001)]
    door.append(prism([(-0.045, 0.33), (0.045, 0.33), (0, 0.41)], 0.003, mat("paint", srgb(176, 136, 20), chip=0.66), "y", (0, -0.090, 0), 0.001))
    door.append(prism([(0.002, 0.392), (-0.012, 0.36), (0.0, 0.362), (-0.005, 0.34), (0.013, 0.37), (0.001, 0.368), (0.01, 0.392)], 0.002, iron, "y", (0, -0.0925, 0), 0.0003, seg=1))
    door.append(text_mesh("DİKKAT\nYÜKSEK GERİLİM", 0.027, iron, (0, -0.0895, 0.24), font=SC + "/dl/fonts/oswald.ttf"))
    for z in (0.12, 0.46):
        door.append(cyl(0.0095, 0.04, (-0.212, -0.08, z), iron, "z", 14, 0.002))
    node("kapak", door, (-0.212, -0.08, 0.29), govde)
    export("sigorta_panosu", "Eski sac elektrik panosu: kapak, bıçaklı şalter (salter), üç porselen sigorta yuvası.")


@prop
def sigorta():
    """porcelain screw fuse; screws into yuva_* along -Z (axis = local Z after import)"""
    porc = mat("porcelain", srgb(212, 206, 188), craze=300.0, er=0.0015, cd=0.005)
    br = mat("metal", srgb(172, 134, 66), tarnish=srgb(66, 50, 26), rough=0.3, cd=0.004, er=0.001)
    red = mat("paint", srgb(150, 30, 22), rough=0.3, cd=0.004, er=0.0006)
    y0 = 0.0
    p = [lathe([(0, 0), (0.0075, 0), (0.008, 0.008), (0.012, 0.01), (0.012, 0.012)], br, 32),
         lathe([(0.012, 0.012), (0.0165, 0.016), (0.0165, 0.036), (0.022, 0.039), (0.022, 0.056), (0.019, 0.059), (0.0135, 0.059)], porc, 40),
         lathe([(0.0135, 0.059), (0.0145, 0.064), (0.011, 0.066), (0.006, 0.066)], br, 40),
         lathe([(0.006, 0.066), (0.0055, 0.068), (0, 0.068)], red, 24)]
    turns = [(0.0088 * math.cos(a), 0.0088 * math.sin(a), 0.0012 + a / (2 * math.pi) * 0.0045) for a in [i * 0.3 for i in range(40)]]
    p.append(tube(turns, 0.0012, br, 6))
    for i in range(16):
        a = i / 16 * 2 * math.pi
        p.append(box((0.004, 0.004, 0.014), (0.0216 * math.cos(a), 0.0216 * math.sin(a), 0.047), porc, 0.0012, (0, 0, math.degrees(a)), seg=1))
    node("sigorta", p)
    export("sigorta", "Eski porselen buşonlu sigorta, 6,8 cm.", 512)
