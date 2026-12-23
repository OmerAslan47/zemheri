"""boxy 1980s family sedan. Front = -Y, driver on +X (left-hand drive)."""
import bpy, math, random
from mathutils import Vector, Matrix, noise as mnoise
from lib import *
import lib

INTERIOR = set()


def ic(*a, **k):
    m = mat(*a, **k)
    INTERIOR.add(m.name)
    return m


def lerp(a, b, t):
    return a + (b - a) * t


def interp(y, pts):
    if y <= pts[0][0]:
        return pts[0][1]
    for (a, za), (b, zb) in zip(pts, pts[1:]):
        if y <= b:
            return lerp(za, zb, (y - a) / (b - a))
    return pts[-1][1]


def belt(y):
    return interp(y, [(-2.09, 0.815), (-1.95, 0.845), (-0.76, 0.915), (-0.70, 0.925), (1.25, 0.935), (1.9, 0.93), (2.12, 0.895)])


def side_x(z):
    return interp(z, [(0.20, 0.755), (0.33, 0.785), (0.45, 0.808), (0.69, 0.810), (0.715, 0.792), (0.74, 0.806), (0.96, 0.772)])


def sill(y):
    z = 0.27
    for yc in (-1.32, 1.17):
        d = abs(y - yc)
        if d < 0.365:
            z = max(z, 0.29 + math.sqrt(0.365 ** 2 - d * d))
    return z


def panel(s, y0, y1, m, nu=34, thick=0.014, name="panel", inset=0.0):
    """curved outer side panel between y0 and y1, wheel arches cut into the bottom edge"""
    def fn(u, v):
        y = lerp(y0, y1, u if s > 0 else 1 - u)
        b, t = sill(y), belt(y)
        j = round(v * 12)
        z = lerp(b, 0.69, j / 6) if j <= 6 else (0.715, 0.74, 0.79, 0.84, lerp(0.84, t, 0.55), t)[j - 7]
        return (s * (side_x(z) - inset), y, z)
    return grid(nu, 12, fn, m, solid=thick, name=name, smooth=30)


def sheet(c00, c10, c01, c11, m, nu=16, nv=12, bulge=(0, 0, 0), solid=0.0, name="sheet", uv=True):
    """bilinear patch: c00 bottom-left, c10 bottom-right, c01 top-left, c11 top-right"""
    c00, c10, c01, c11, b = map(Vector, (c00, c10, c01, c11, bulge))

    def fn(u, v):
        p = c00.lerp(c10, u).lerp(c01.lerp(c11, u), v)
        return p + b * (1 - (2 * u - 1) ** 2)
    return grid(nu, nv, fn, m, solid=solid, name=name)


def frame(pts, r, m, seg=8):
    return tube(pts, r, m, seg, closed=True, smooth=50)


@prop
def araba():
    INTERIOR.clear()
    random.seed(5)
    paint = mat("paint", srgb(92, 20, 22), chip=0.735, rough=0.20, under=(0.06, 0.022, 0.01), dust=0.1, seed=2, grime=0.7)
    chrome = mat("metal", srgb(186, 186, 184), tarnish=srgb(96, 84, 66), rough=0.16)
    trim = mat("plastic", srgb(20, 20, 21), rough=0.5, seed=3)
    rubber = mat("plastic", srgb(16, 15, 15), rough=0.82, grain=1.0, seed=7)
    under = mat("iron", srgb(20, 18, 17), rust=0.5, metal=0.4)
    steel = mat("paint", srgb(150, 150, 148), chip=0.68, rough=0.35, under=(0.07, 0.025, 0.01), seed=11)
    snow = mat("snow")

    vinyl = ic("leather", srgb(42, 30, 24), grain=420.0, er=0.004)
    dashp = ic("plastic", srgb(30, 25, 22), rough=0.45, grain=0.6, er=0.004, seed=13)
    black = ic("plastic", srgb(16, 15, 15), rough=0.34, er=0.003, seed=15)
    cloth = ic("fabric", img=TEX + "/koltuk.png", iscale=2.4, weave=380.0, folds=1.2, er=0.003)
    head = ic("fabric", srgb(158, 148, 126), weave=200.0, folds=0.6, grime=0.35, dust=0, er=0.003)
    carpet = ic("fabric", srgb(34, 28, 24), weave=110.0, folds=1.0, seed=19)
    ichrome = ic("metal", srgb(170, 168, 162), tarnish=srgb(90, 78, 58), rough=0.25, er=0.002, cd=0.02)
    cream = ic("plastic", srgb(190, 180, 154), rough=0.4, er=0.002)

    glass_f = flat_mat("cam", image=TEX + "/buz_on.png", rough=0.12, blend=True, double=True)
    glass_s = flat_mat("cam_yan", image=TEX + "/buz_yan.png", rough=0.12, blend=True, double=True)
    lens = flat_mat("far", (0.75, 0.76, 0.72), rough=0.08, metal=0.6, emit=(1.0, 0.86, 0.6), emit_strength=0.0)
    amber = flat_mat("sinyal", (0.6, 0.23, 0.01), rough=0.15)
    red = flat_mat("stop", (0.25, 0.008, 0.006), rough=0.12)
    plate = flat_mat("plaka", image=TEX + "/plaka.png", rough=0.4)
    gauges = flat_mat("gosterge", image=TEX + "/gosterge.png", rough=0.25, emit_image=TEX + "/gosterge.png", emit_strength=0.06)
    radio = flat_mat("radyo", image=TEX + "/radyo.png", rough=0.3, emit_image=TEX + "/radyo.png", emit_strength=0.04)
    mirror = flat_mat("ayna", (0.55, 0.57, 0.6), rough=0.03, metal=1.0)
    dome = flat_mat("tavan_isik", (0.7, 0.66, 0.55), rough=0.3, emit=(1.0, 0.8, 0.5), emit_strength=0.0)
    blue = flat_mat("nazar_mavi", (0.004, 0.03, 0.22), rough=0.05)
    white = flat_mat("nazar_beyaz", (0.7, 0.72, 0.75), rough=0.1)

    body = []
    for s in (-1, 1):
        body += [panel(s, -2.075, -0.722, paint, 60), panel(s, 0.283, 1.075, paint, 30), panel(s, 1.081, 2.11, paint, 40)]
        for yc in (-1.32, 1.17):
            a = [(s * (side_x(sill(yc + 0.364 * math.cos(t))) + 0.004), yc + 0.364 * math.cos(t), 0.29 + 0.364 * math.sin(t))
                 for t in [i / 32 * math.pi for i in range(33)]]
            body.append(tube(a, 0.011, trim, 8))
            # wheel well
            well = [(s * 0.79, yc + 0.38 * math.cos(t), 0.29 + 0.38 * math.sin(t)) for t in [i / 16 * math.pi for i in range(17)]]
            body.append(grid(16, 1, lambda u, v, w=well, s=s: (Vector(w[round(u * 16)]) - Vector((s * 0.26 * v, 0, 0))), under, solid=0.008))
            body.append(box((0.01, 0.74, 0.40), (s * 0.525, yc, 0.47), under, 0.001))
        # side rubbing strip + rocker
        for y0, y1 in ((-0.94, -0.73), (0.29, 0.80), (1.54, 2.09), (-2.06, -1.70)):
            body.append(box((0.014, y1 - y0, 0.04), (s * 0.812, (y0 + y1) / 2, 0.60), trim, 0.005))
        body.append(box((0.05, 1.74, 0.065), (s * 0.755, -0.07, 0.255), trim, 0.012))
        # rear door seams handle
        body.append(box((0.018, 0.12, 0.028), (s * 0.808, 0.93, 0.80), chrome, 0.007))
    # hood with cowl vents
    body.append(grid(40, 40, lambda u, v: (lerp(-0.772, 0.772, u), lerp(-2.078, -0.775, v),
                     belt(lerp(-2.078, -0.775, v)) + 0.026 * (1 - (2 * u - 1) ** 6) + 0.012 * max(0, 1 - abs(abs(2 * u - 1) - 0.55) * 12)),
                     paint, solid=0.012, smooth=30))
    body.append(box((1.53, 0.075, 0.02), (0, -0.745, 0.915), trim, 0.006))
    for i in range(26):
        body.append(box((0.018, 0.05, 0.006), (-0.55 + i * 0.044, -0.745, 0.927), black, 0.002, seg=1))
    # trunk
    body.append(grid(30, 20, lambda u, v: (lerp(-0.772, 0.772, u), lerp(1.285, 2.118, v),
                     belt(lerp(1.285, 2.118, v)) + 0.022 * (1 - (2 * u - 1) ** 6)), paint, solid=0.012, smooth=30))
    body.append(box((0.04, 0.02, 0.02), (0, 2.11, 0.875), chrome, 0.005))
    # nose
    body.append(box((1.56, 0.03, 0.075), (0, -2.068, 0.775), paint, 0.012))
    body.append(box((1.54, 0.04, 0.20), (0, -2.05, 0.40), paint, 0.014))
    body.append(box((1.52, 0.02, 0.27), (0, -2.01, 0.62), black if False else trim, 0.002))
    for s in (-1, 1):
        body.append(box((0.07, 0.04, 0.26), (s * 0.742, -2.052, 0.62), paint, 0.012))
    for k in range(7):
        body.append(box((0.66, 0.014, 0.009), (0, -2.062, 0.535 + k * 0.032), chrome, 0.003, seg=1))
    body.append(frame([(-0.34, -2.07, 0.505), (0.34, -2.07, 0.505), (0.34, -2.07, 0.745), (-0.34, -2.07, 0.745)], 0.009, chrome))
    body.append(cyl(0.033, 0.014, (0, -2.078, 0.63), chrome, "y", 32, 0.004))
    # tail
    body.append(box((1.56, 0.03, 0.44), (0, 2.105, 0.665), paint, 0.012))
    body.append(box((1.54, 0.05, 0.16), (0, 2.075, 0.38), paint, 0.014))
    lamps_r = []
    for s in (-1, 1):
        lamps_r.append(box((0.30, 0.025, 0.15), (s * 0.57, 2.122, 0.70), trim, 0.008))
        lamps_r.append(box((0.19, 0.018, 0.12), (s * 0.525, 2.138, 0.70), red, 0.006))
        lamps_r.append(box((0.08, 0.018, 0.12), (s * 0.668, 2.138, 0.70), amber, 0.006))
    body += lamps_r
    # bumpers
    for y, sg in ((-2.11, -1), (2.14, 1)):
        path = [(-0.815, y - sg * 0.20, 0.44), (-0.80, y - sg * 0.04, 0.44), (-0.70, y + sg * 0.012, 0.44), (0.70, y + sg * 0.012, 0.44),
                (0.80, y - sg * 0.04, 0.44), (0.815, y - sg * 0.20, 0.44)]
        body.append(tube(path, 0.047, chrome, 14, smooth=50))
        body.append(tube([(p[0] * 1.002, p[1] + sg * 0.038, p[2]) for p in path[1:-1]], 0.017, rubber, 8))
        body.append(quad((sg * -0.26, y + sg * 0.062, 0.385), (sg * 0.26, y + sg * 0.062, 0.385), (sg * 0.26, y + sg * 0.062, 0.497),
                         (sg * -0.26, y + sg * 0.062, 0.497), plate))
    # underside
    body.append(box((1.50, 2.12, 0.03), (0, 0.02, 0.255), under, 0.003))
    body.append(box((1.0, 0.75, 0.04), (0, -1.45, 0.30), under, 0.003))
    body.append(box((1.0, 0.75, 0.04), (0, 1.55, 0.36), under, 0.003))
    body.append(tube([(-0.45, 0.6, 0.20), (-0.45, 1.8, 0.23), (-0.45, 2.19, 0.26)], 0.028, under, 10))
    # ---------------- greenhouse
    roof_z = lambda u, v: 1.388 + 0.048 * (1 - (2 * u - 1) ** 4) - 0.018 * (abs(2 * v - 1) ** 6)
    body.append(grid(30, 24, lambda u, v: (lerp(-0.645, 0.645, u), lerp(-0.305, 0.915, v), roof_z(u, v)), paint, solid=0.018, smooth=40))
    for s in (-1, 1):
        body.append(tube([(s * 0.752, -0.757, 0.915), (s * 0.695, -0.53, 1.16), (s * 0.632, -0.295, 1.388)], 0.028, paint, 12))
        # filler between the A pillar and the door's window frame
        body.append(sheet((s * 0.757, -0.757, 0.918), (s * 0.766, -0.645, 0.934), (s * 0.634, -0.300, 1.386), (s * 0.647, -0.255, 1.372),
                          paint, 2, 8, solid=0.022))
        body.append(tube([(s * 0.766, 0.305, 0.90), (s * 0.642, 0.305, 1.395)], 0.028, trim, 10))
        body.append(sheet((s * 0.768, 1.06, 0.92), (s * 0.765, 1.31, 0.92), (s * 0.642, 0.83, 1.392), (s * 0.632, 0.93, 1.392),
                          paint, 8, 10, (s * 0.01, 0, 0), solid=0.035))
        body.append(tube([(s * 0.70, -0.52, 1.19), (s * 0.645, -0.29, 1.402), (s * 0.645, 0.3, 1.405), (s * 0.645, 0.86, 1.397)], 0.010, chrome, 8))
        # rear door glass + seal
        pts = [(s * 0.764, 0.335, 0.937), (s * 0.764, 1.045, 0.937), (s * 0.650, 0.815, 1.368), (s * 0.650, 0.335, 1.368)]
        body.append(sheet(pts[0], pts[1], pts[3], pts[2], glass_s, 1, 1))
        body.append(frame(pts, 0.012, rubber))
        body.append(box((0.03, 2.0, 0.012), (s * 0.768, 0.175 + 0.14, 0.928), chrome, 0.003) if False else
                    tube([(s * 0.772, -0.70, 0.93), (s * 0.772, 1.06, 0.938)], 0.007, chrome, 6))
    ws = [(-0.728, -0.752, 0.935), (0.728, -0.752, 0.935), (-0.612, -0.30, 1.385), (0.612, -0.30, 1.385)]
    body.append(sheet(*ws, glass_f, 24, 8, (0, -0.035, 0)))
    rw = [(0.73, 1.295, 0.945), (-0.73, 1.295, 0.945), (0.612, 0.915, 1.384), (-0.612, 0.915, 1.384)]
    body.append(sheet(*rw, glass_f, 16, 6, (0, 0.035, 0)))
    for c, b in ((ws, -0.035), (rw, 0.035)):
        c0, c1, c2, c3 = map(Vector, c)
        bl = Vector((0, b, 0))
        loop = [c0.lerp(c1, i / 16) + bl * (1 - (i / 8 - 1) ** 2) for i in range(17)]
        loop += [c3.lerp(c2, i / 16) + bl * (1 - (i / 8 - 1) ** 2) for i in range(17)]
        body.append(frame(loop, 0.016, rubber))
    govde = node("govde", body)

    # ---------------- front doors
    for name, s in (("kapi_sol_on", 1), ("kapi_sag_on", -1)):
        d = [panel(s, -0.715, 0.277, paint, 36)]
        d.append(box((0.014, 0.97, 0.04), (s * 0.812, -0.22, 0.60), trim, 0.005))
        d.append(box((0.018, 0.12, 0.028), (s * 0.808, 0.16, 0.80), chrome, 0.007))
        d.append(cyl(0.011, 0.008, (s * 0.805, 0.16, 0.755), chrome, "x", 16, 0.002))
        pts = [(s * 0.764, -0.655, 0.937), (s * 0.764, 0.265, 0.937), (s * 0.650, 0.265, 1.368), (s * 0.645, -0.265, 1.368)]
        d.append(sheet(pts[0], pts[1], pts[3], pts[2], glass_s, 1, 1))
        d.append(frame(pts, 0.014, rubber))
        d.append(frame([(p[0] + s * 0.006, p[1], p[2]) for p in pts], 0.006, chrome))
        d.append(tube([(s * 0.735, 0.262, 0.93), (s * 0.63, 0.262, 1.355)], 0.014, black, 8))
        # inner card
        d.append(box((0.035, 0.955, 0.62), (s * 0.738, -0.22, 0.60), vinyl, 0.012, seg=3))
        d.append(box((0.05, 0.97, 0.035), (s * 0.737, -0.22, 0.915), black, 0.012, seg=3))
        d.append(box((0.022, 0.62, 0.22), (s * 0.716, -0.24, 0.66), cloth, 0.01, seg=3))
        d.append(box((0.08, 0.40, 0.045), (s * 0.695, -0.14, 0.64), black, 0.018, seg=3))
        d.append(box((0.03, 0.55, 0.13), (s * 0.715, -0.33, 0.42), dashp, 0.012, seg=3))
        for k in range(8):
            d.append(box((0.006, 0.16, 0.006), (s * 0.699, -0.5, 0.385 + k * 0.012), black, 0.002, seg=1))
        d.append(box((0.008, 0.10, 0.05), (s * 0.718, 0.05, 0.80), black, 0.003))
        d.append(tube([(s * 0.712, 0.02, 0.80), (s * 0.695, 0.02, 0.80), (s * 0.695, 0.085, 0.80)], 0.007, ichrome, 8))
        d.append(cyl(0.026, 0.02, (s * 0.712, -0.42, 0.66), ichrome, "x", 20, 0.004))
        d.append(tube([(s * 0.70, -0.42, 0.66), (s * 0.685, -0.37, 0.625), (s * 0.68, -0.345, 0.607)], 0.007, ichrome, 8))
        d.append(sphere(0.016, (s * 0.67, -0.345, 0.607), black, (1.2, 1, 1)))
        d.append(cyl(0.006, 0.028, (s * 0.737, 0.19, 0.945), ichrome, "z", 10, 0.001))
        # wing mirror on the door's front corner
        d.append(tube([(s * 0.78, -0.66, 0.91), (s * 0.85, -0.67, 0.965), (s * 0.875, -0.675, 0.99)], 0.014, trim, 10))
        d.append(box((0.14, 0.085, 0.092), (s * 0.905, -0.665, 1.015), trim, 0.025, seg=3))
        d.append(quad((s * 0.905 + 0.055, -0.622, 0.98), (s * 0.905 - 0.055, -0.622, 0.98), (s * 0.905 - 0.055, -0.622, 1.05), (s * 0.905 + 0.055, -0.622, 1.05), mirror))
        node(name, d, (s * 0.79, -0.715, 0.35), govde)

    # ---------------- wheels
    for nm, x, y in (("tekerlek_on_sol", 0.69, -1.32), ("tekerlek_on_sag", -0.69, -1.32), ("tekerlek_arka_sol", 0.69, 1.17), ("tekerlek_arka_sag", -0.69, 1.17)):
        s = 1 if x > 0 else -1
        tyre = lathe([(0.175, -0.075), (0.23, -0.088), (0.268, -0.085), (0.288, -0.066), (0.29, -0.04), (0.283, -0.034), (0.29, -0.028),
                      (0.29, 0.028), (0.283, 0.034), (0.29, 0.04), (0.288, 0.066), (0.268, 0.085), (0.23, 0.088), (0.175, 0.075)], rubber, 48)
        rim = lathe([(0.177, -0.076), (0.18, 0.074), (0.165, 0.08), (0.155, 0.055), (0.10, 0.045), (0.095, 0.065), (0.07, 0.085), (0, 0.095)], steel, 48)
        w = [tyre, rim]
        for i in range(8):
            a = i / 8 * 2 * math.pi
            w.append(cyl(0.02, 0.008, (0.128 * math.cos(a), 0.128 * math.sin(a), 0.05), black if False else trim, "z", 14, 0.001))
        w.append(lathe([(0.075, 0.084), (0.068, 0.095), (0.03, 0.104), (0, 0.106)], chrome, 40))
        for o in w:
            place(o, rot=(0, 90 * s, 0))
            place(o, (x, y, 0.29))
        node(nm, w, (x, y, 0.29), govde)

    # ---------------- headlights
    for nm, s in (("far_sol", 1), ("far_sag", -1)):
        x = s * 0.545
        f = [box((0.34, 0.03, 0.19), (x, -2.052, 0.635), chrome, 0.012),
             sheet((x - 0.15, -2.07, 0.56), (x + 0.15, -2.07, 0.56), (x - 0.15, -2.07, 0.71), (x + 0.15, -2.07, 0.71), lens, 12, 8, (0, -0.012, 0)),
             box((0.29, 0.014, 0.045), (x, -2.062, 0.505), amber, 0.005)]
        for k in range(1, 6):
            f.append(tube([(x - 0.15 + k * 0.05, -2.083, 0.565), (x - 0.15 + k * 0.05, -2.083, 0.705)], 0.0015, chrome, 4))
        node(nm, f, (x, -2.07, 0.635), govde)
    # ---------------- wipers (rest on the windscreen base)
    for nm, x in (("silecek_sol", 0.50), ("silecek_sag", -0.12)):
        p0 = Vector((x, -0.80, 0.94))
        w = [cyl(0.018, 0.03, tuple(p0), trim, "y", 14, 0.003),
             tube([p0, (x - 0.22, -0.795, 0.965), (x - 0.40, -0.785, 0.985)], 0.006, trim, 8),
             tube([(x - 0.13, -0.780, 0.975), (x - 0.58, -0.762, 0.978)], 0.008, rubber, 8)]
        node(nm, w, tuple(p0), govde)

    # ---------------- interior shell
    it = [box((1.48, 2.06, 0.02), (0, 0.27, 0.282), carpet, 0.003)]
    it.append(box((0.26, 1.55, 0.14), (0, 0.03, 0.31), carpet, 0.06, seg=4))          # tunnel
    it.append(box((1.50, 0.03, 0.62), (0, -0.775, 0.59), carpet, 0.005))              # firewall
    for s in (-1, 1):
        it.append(box((0.03, 0.10, 0.62), (s * 0.737, -0.755, 0.59), vinyl, 0.01))    # kick panel
        it.append(box((0.04, 0.77, 0.62), (s * 0.740, 0.68, 0.60), vinyl, 0.012, seg=3))  # rear card
        it.append(box((0.07, 0.34, 0.045), (s * 0.70, 0.62, 0.64), black, 0.018, seg=3))
        it.append(box((0.05, 0.78, 0.035), (s * 0.737, 0.685, 0.915), black, 0.012, seg=3))
        it.append(box((0.045, 0.06, 0.62), (s * 0.738, 0.29, 0.60), black, 0.012))
        it.append(tube([(s * 0.745, 0.30, 0.91), (s * 0.615, 0.30, 1.375)], 0.026, head, 10))
        it.append(tube([(s * 0.728, -0.74, 0.93), (s * 0.668, -0.51, 1.17), (s * 0.605, -0.28, 1.372)], 0.022, head, 10))
        it.append(sheet((s * 0.745, 1.07, 0.93), (s * 0.742, 1.29, 0.93), (s * 0.62, 0.83, 1.372), (s * 0.608, 0.91, 1.372), head, 4, 6, solid=0.012))
        it.append(tube([(s * 0.61, -0.28, 1.38), (s * 0.622, 0.3, 1.382), (s * 0.618, 0.86, 1.376)], 0.022, head, 8))
        for y in (0.06, 0.52):
            it.append(tube([(s * 0.62, y, 1.36), (s * 0.59, y + 0.02, 1.325), (s * 0.59, y + 0.14, 1.325), (s * 0.62, y + 0.16, 1.36)], 0.007, cream, 8)) if s < 0 or y > 0.3 else None
    it.append(grid(20, 16, lambda u, v: (lerp(-0.625, 0.625, u), lerp(-0.295, 0.90, v), 1.362 + 0.04 * (1 - (2 * u - 1) ** 4) - 0.012 * abs(2 * v - 1) ** 6), head, solid=0.006))
    it.append(box((1.24, 0.03, 0.03), (0, -0.285, 1.375), head, 0.01))
    for x in (0.34, -0.34):   # sun visors folded up
        it.append(box((0.42, 0.14, 0.022), (x, -0.20, 1.36), cream, 0.01, (-4, 0, 0), seg=3))
        it.append(tube([(x - 0.20, -0.265, 1.368), (x + 0.20, -0.265, 1.368)], 0.006, ichrome, 6))
    it.append(box((0.10, 0.06, 0.012), (0, 0.33, 1.393), cream, 0.005))
    it.append(box((0.07, 0.042, 0.012), (0, 0.33, 1.385), dome, 0.005))
    # parcel shelf + child's blanket and pillow in the back
    it.append(box((1.46, 0.27, 0.025), (0, 1.17, 0.90), vinyl, 0.008))
    for s in (-1, 1):
        it.append(cyl(0.07, 0.012, (s * 0.45, 1.17, 0.915), black, "z", 32, 0.004))
        it.append(tube(arc((s * 0.45, 1.17, 0.922), 0.055, 0, 360, 24, "xy")[:-1], 0.004, black, 6, closed=True))
    wool = ic("fabric", srgb(172, 62, 44), weave=90.0, folds=5, seed=23)
    it += cushion((0.34, 0.30, 0.09), (-0.45, 0.86, 0.60), wool, 0.2, (0, 0, 14), seed=2, wr=0.02)
    it += cushion((0.55, 0.36, 0.05), (-0.22, 0.84, 0.545), ic("fabric", srgb(70, 92, 108), weave=90.0, folds=6, seed=29), 0.12, (0, 0, -8), seed=6, wr=0.025)

    # rear bench
    it.append(box((1.38, 0.52, 0.16), (0, 0.93, 0.37), black, 0.04))
    it += cushion((1.40, 0.52, 0.14), (0, 0.90, 0.47), cloth, 0.12, n=28)
    it += cushion((1.40, 0.56, 0.16), (0, 1.155, 0.70), cloth, 0.12, (76, 0, 0), n=28)
    for x in (-0.35, 0.0, 0.35):
        it.append(tube([(x, 0.69, 0.536), (x, 0.90, 0.548), (x, 1.04, 0.54), (x, 1.078, 0.62), (x, 1.14, 0.87)], 0.008, vinyl, 6))
    # front seats
    for x in (0.37, -0.37):
        it.append(box((0.46, 0.46, 0.09), (x, 0.17, 0.355), black, 0.02))
        it += cushion((0.52, 0.52, 0.15), (x, 0.13, 0.455), cloth, 0.14, (4, 0, 0), n=22)
        it += cushion((0.52, 0.60, 0.14), (x, 0.47, 0.76), cloth, 0.13, (77, 0, 0), n=22, seed=3)
        for dx in (-0.24, 0.24):
            it.append(tube([(x + dx, -0.08, 0.47), (x + dx, 0.12, 0.505), (x + dx, 0.35, 0.50)], 0.038, vinyl, 12))
            it.append(tube([(x + dx * 1.02, 0.39, 0.52), (x + dx * 1.04, 0.45, 0.78), (x + dx * 0.9, 0.52, 1.02)], 0.036, vinyl, 12))
        for dx in (-0.07, 0.07):
            it.append(cyl(0.008, 0.10, (x + dx, 0.53, 1.075), ichrome, "z", 10, 0.001, rot=(0, 0, 0)))
        it += cushion((0.27, 0.15, 0.085), (x, 0.545, 1.15), vinyl, 0.25, (82, 0, 0), n=12, seed=8)
        for dx in (-0.2, 0.2):
            it.append(box((0.035, 0.5, 0.02), (x + dx, 0.17, 0.30), black, 0.004))
    # ---------------- dashboard
    prof = [(-0.765, 0.905), (-0.60, 0.915), (-0.475, 0.895), (-0.45, 0.875), (-0.448, 0.835), (-0.475, 0.825), (-0.465, 0.69), (-0.50, 0.645), (-0.765, 0.645)]
    it.append(prism(prof, 1.44, dashp, "x", bevel=0.014, seg=3))
    it.append(box((1.40, 0.22, 0.012), (0, -0.62, 0.917), vinyl, 0.005))
    it.append(box((1.42, 0.02, 0.022), (0, -0.446, 0.832), black, 0.008))
    it.append(box((1.36, 0.006, 0.010), (0, -0.461, 0.775), ichrome, 0.002))
    # binnacle hood + gauges, facing the driver
    bx = 0.37
    hood_prof = [(bx - 0.215, 0.86), (bx - 0.205, 0.955), (bx - 0.14, 0.99), (bx, 1.002), (bx + 0.14, 0.99), (bx + 0.205, 0.955), (bx + 0.215, 0.86),
                 (bx + 0.19, 0.86), (bx + 0.18, 0.945), (bx + 0.13, 0.972), (bx, 0.982), (bx - 0.13, 0.972), (bx - 0.18, 0.945), (bx - 0.19, 0.86)]
    it.append(prism(hood_prof, 0.095, black, "y", (0, -0.508, 0), 0.006))
    it.append(box((0.40, 0.02, 0.15), (bx, -0.545, 0.90), black, 0.004))
    gw, gy = 0.178, -0.50
    it.append(quad((bx + gw, -0.462, 0.838), (bx - gw, -0.462, 0.838), (bx - gw, gy - 0.02, 0.971), (bx + gw, gy - 0.02, 0.971), gauges))
    it.append(box((0.39, 0.02, 0.025), (bx, -0.447, 0.828), black, 0.008))
    # centre stack: radio, heater levers, vents
    cx = -0.02
    it.append(box((0.27, 0.05, 0.25), (cx, -0.462, 0.705), black, 0.012, seg=3))
    it.append(quad((cx + 0.115, -0.4355, 0.705), (cx - 0.115, -0.4355, 0.705), (cx - 0.115, -0.4355, 0.77), (cx + 0.115, -0.4355, 0.77), radio))
    for dx in (-0.098, 0.098):
        it.append(cyl(0.014, 0.022, (cx + dx, -0.428, 0.728), ichrome, "y", 20, 0.003))
        it.append(box((0.003, 0.004, 0.018), (cx + dx, -0.4165, 0.732), black, 0.001))
    for z in (0.665, 0.63):
        it.append(box((0.18, 0.004, 0.006), (cx, -0.437, z), ic("plastic", srgb(4, 4, 4)), 0.001))
        it.append(box((0.022, 0.022, 0.014), (cx + (0.04 if z > 0.65 else -0.055), -0.428, z), cream, 0.004))
    for vx, w in ((-0.02, 0.22), (-0.63, 0.13), (0.65, 0.11)):
        it.append(box((w, 0.02, 0.066), (vx, -0.455, 0.860 if vx == -0.02 else 0.775), black, 0.006))
        for k in range(4):
            it.append(box((w - 0.02, 0.012, 0.005), (vx, -0.443, (0.838 if vx == -0.02 else 0.753) + k * 0.0145), dashp, 0.0015, seg=1))
    # glovebox + ashtray
    it.append(box((0.40, 0.014, 0.13), (-0.40, -0.464, 0.725), dashp, 0.008, seg=3))
    it.append(box((0.07, 0.012, 0.018), (-0.40, -0.452, 0.775), ichrome, 0.005))
    it.append(box((0.11, 0.016, 0.035), (cx, -0.455, 0.58), ichrome, 0.006))
    for i, x in enumerate((0.60, 0.645, 0.135)):
        it.append(cyl(0.012, 0.03, (x, -0.447, 0.70), cream if i == 2 else black, "y", 16, 0.003))
    # column, stalks, pedals, gear lever, handbrake
    wc, tilt = Vector((0.37, -0.215, 0.815)), 24
    axis = Vector((0, math.cos(rad(tilt)), math.sin(rad(tilt))))
    it.append(tube([wc - axis * 0.36, wc - axis * 0.04], 0.034, black, 16))
    it.append(tube([wc - axis * 0.13, wc - axis * 0.06], 0.052, black, 20))
    for s, L in ((1, 0.15), (-1, 0.13)):
        base = wc - axis * 0.10
        tip = base + Vector((s * L, 0.015, 0.02))
        it.append(tube([base, tip], 0.008, black, 8))
        it.append(sphere(0.013, tuple(tip), black))
    for x, w in ((0.49, 0.06), (0.37, 0.085), (0.24, 0.05)):
        it.append(tube([(x, -0.74, 0.55), (x, -0.62, 0.40)], 0.008, under, 8))
        it.append(box((w, 0.02, 0.09 if x == 0.24 else 0.055), (x, -0.615, 0.39), rubber, 0.006, (-28, 0, 0)))
    it.append(lathe([(0.075, 0), (0.05, 0.035), (0.022, 0.07), (0.012, 0.09), (0, 0.09)], vinyl, 24, (0, -0.17, 0.375)))
    it.append(tube([(0, -0.17, 0.45), (0, -0.14, 0.55), (0, -0.09, 0.64)], 0.01, ichrome, 10))
    it.append(sphere(0.028, (0, -0.088, 0.652), black, (1, 1, 0.9)))
    it.append(tube([(0.07, 0.34, 0.40), (0.07, 0.15, 0.47), (0.07, 0.08, 0.49)], 0.016, black, 10))
    for x in (0.37, -0.37):
        it.append(box((0.46, 0.45, 0.012), (x, -0.45, 0.297), rubber, 0.004))
        for k in range(12):
            it.append(box((0.40, 0.012, 0.006), (x, -0.645 + k * 0.036, 0.304), rubber, 0.002, seg=1))
    # rear-view mirror with a nazar charm
    mc = Vector((0.02, -0.285, 1.275))
    it.append(tube([(0.0, -0.33, 1.345), tuple(mc + Vector((0, -0.02, 0.02)))], 0.007, black, 8))
    it.append(box((0.23, 0.035, 0.068), tuple(mc), black, 0.016, (0, 0, -9), seg=3))
    q = [Vector((x, 0.019, z)) for x, z in ((0.10, -0.024), (-0.10, -0.024), (-0.10, 0.024), (0.10, 0.024))]
    q = [Matrix.Rotation(rad(-9), 3, "Z") @ p + mc for p in q]
    it.append(quad(*q, mirror))
    govde_ic = node("ic_mekan", it, (0, 0, 0), govde)
    h = mc + Vector((0.0, -0.002, -0.035))
    bead = h + Vector((0, 0, -0.14))
    ch = [tube([h, bead + Vector((0, 0, 0.028))], 0.0012, ic("rope", srgb(150, 30, 24)), 5),
          sphere(0.026, tuple(bead), blue, (1, 0.28, 1)), sphere(0.017, tuple(bead + Vector((0, 0.004, 0))), white, (1, 0.28, 1)),
          sphere(0.0105, tuple(bead + Vector((0, 0.0064, 0))), flat_mat("nazar_acik", (0.05, 0.3, 0.6), rough=0.05), (1, 0.28, 1)),
          sphere(0.0055, tuple(bead + Vector((0, 0.0086, 0))), flat_mat("nazar_siyah", (0.002, 0.002, 0.004), rough=0.05), (1, 0.28, 1))]
    for k in range(3):
        ch.append(sphere(0.006, tuple(h + Vector((0, 0, -0.035 - k * 0.022))), cream))
    node("nazarlik", ch, tuple(h), govde)

    # ---------------- steering wheel (turn about its local Z in Godot)
    wh = [tube([(0.18 * math.cos(a), 0, 0.18 * math.sin(a)) for a in [i / 64 * 2 * math.pi for i in range(64)]], 0.0155, black, 14, closed=True)]
    for a in (-8, 188):
        e = (0.172 * math.cos(rad(a)), 0, 0.172 * math.sin(rad(a)))
        wh.append(tube([(0, -0.028, 0), (e[0] * 0.5, -0.02, e[2] * 0.5 - 0.012), e], 0.016, black, 10, radii=[0.03, 0.02, 0.013]))
    wh.append(box((0.15, 0.035, 0.095), (0, -0.012, -0.008), dashp, 0.016, seg=3))
    wh.append(cyl(0.02, 0.006, (0, 0.008, -0.008), ichrome, "y", 24, 0.002))
    for o in wh:
        place(o, rot=(tilt, 0, 0))
        place(o, tuple(wc))
    node("direksiyon", wh, tuple(wc), govde, rot=tilt)

    # ---------------- snow
    def snow_cap(name, x0, x1, y0, y1, zf, thick, seed, nu=44, nv=44):
        def fn(u, v):
            x, y = lerp(x0, x1, u), lerp(y0, y1, v)
            k = max(0.0, (1 - abs(2 * u - 1) ** 5) * (1 - abs(2 * v - 1) ** 5)) ** 0.45
            n = mnoise.noise(Vector((x * 2.4 + seed, y * 2.4, 0))) * 0.7 + mnoise.noise(Vector((x * 7, y * 7, seed))) * 0.3 + mnoise.noise(Vector((x * 19, y * 19, seed))) * 0.09
            ragged = mnoise.noise(Vector((x * 6 + seed, y * 6, 4))) * 0.035 * (1 - k)
            return (x + ragged, y + ragged, zf(x, y, u, v) - 0.006 + k * thick * (1 + n))
        return node(name, grid(nu, nv, fn, snow, smooth=75), (0, (y0 + y1) / 2, zf(0, (y0 + y1) / 2, 0.5, 0.5)), govde)

    snow_cap("kar_tavan", -0.635, 0.635, -0.29, 0.90, lambda x, y, u, v: roof_z((x + 0.645) / 1.29, (y + 0.305) / 1.22) + 0.012, 0.095, 1)
    hz = lambda x, y, u, v: belt(y) + 0.026 * (1 - (x / 0.772) ** 6) + 0.012
    snow_cap("kar_kaput", -0.69, 0.69, -2.0, -0.87, hz, 0.058, 7)
    snow_cap("kar_bagaj", -0.73, 0.73, 1.33, 2.09, lambda x, y, u, v: belt(y) + 0.022 * (1 - (x / 0.772) ** 6) + 0.008, 0.085, 3, 36, 26)
    snow_cap("kar_cam_alti", -0.74, 0.74, -0.805, -0.73, lambda x, y, u, v: 0.925 + (y + 0.805) * 0.25, 0.05, 9, 60, 8)

    empty("goz_surucu", (0.37, 0.31, 1.185), govde)
    empty("koltuk_surucu", (0.37, 0.15, 0.53), govde)
    empty("arka_koltuk", (-0.3, 0.88, 0.54), govde)
    outside = set(lib.BAKE) - INTERIOR
    export("araba", "1980'ler köşeli aile sedanı (bordo), buzlu camlar, üstü karlı, ayrıntılı iç mekan; sol direksiyon.",
           2048, {"dis": outside, "ic": set(INTERIOR)})
