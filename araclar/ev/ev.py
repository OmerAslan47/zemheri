"""ZEMHERI evi: konak, kiler, tunel, ahir. Blender icinde calisir:
   blender -b -P ev.py
Cikti: proje/modeller/ev/*.glb  +  proje/veri/ev.json (carpisma kutulari, kapilar, pencereler)
Butun koordinatlar Godot ekseninde (x dogu, y yukari, z guney), metre."""
import bpy, bmesh, json, math, pathlib, random
from mathutils import Vector, noise

KOK = pathlib.Path(__file__).resolve().parents[2]
CIKTI = KOK / "proje/modeller/ev"
CIKTI.mkdir(parents=True, exist_ok=True)
random.seed(22121961)

def B(p):  # godot -> blender
    return (p[0], -p[2], p[1])

MATS = {}
def mat(ad):
    if ad not in MATS:
        MATS[ad] = bpy.data.materials.new(ad)
        MATS[ad].use_nodes = True
    return MATS[ad]

CARPISMA = []   # {min,max,tip}
RAMPA = []      # {a,b,genislik,tip}
KAPILAR, PENCERELER = [], []

def carp(x0, y0, z0, x1, y1, z1, tip="ahsap", ad="duvar"):
    CARPISMA.append(dict(min=[round(min(x0, x1), 4), round(min(y0, y1), 4), round(min(z0, z1), 4)],
                         max=[round(max(x0, x1), 4), round(max(y0, y1), 4), round(max(z0, z1), 4)], tip=tip, ad=ad))


class Orgu:
    """Tek nesneye biriken mesh: konum, uv (metre), koyuluk rengi, malzeme."""
    def __init__(s, ad):
        s.ad, s.v, s.f, s.uv, s.c, s.m, s.slots, s.yumusak = ad, [], [], [], [], [], [], []

    def _slot(s, m):
        if m not in s.slots: s.slots.append(m)
        return s.slots.index(m)

    def yuz(s, pts, uvs, cols, m, yumusak=False):
        i = len(s.v)
        s.v += [B(p) for p in pts]
        s.f.append(tuple(range(i, i + len(pts))))
        s.uv.append(uvs); s.c.append(cols); s.m.append(s._slot(m)); s.yumusak.append(yumusak)

    def levha(s, o, u, v, m, n, adim=0.5, golge=None, uvdon=False, uvkay=(0, 0)):
        """o kosesinden u ve v vektorleriyle dikdortgen; n istenen normal yonu."""
        o, u, v, n = Vector(o), Vector(u), Vector(v), Vector(n)
        nu, nv = max(1, round(u.length / adim)), max(1, round(v.length / adim))
        ters = u.cross(v).dot(n) < 0
        ax = max(range(3), key=lambda k: abs(n[k]))
        def uvf(p):
            a = (p.z, p.y) if ax == 0 else (p.x, p.z) if ax == 1 else (p.x, p.y)
            a = (a[1], a[0]) if uvdon else a
            return (a[0] + uvkay[0], a[1] + uvkay[1])
        P = [[o + u * (i / nu) + v * (j / nv) for j in range(nv + 1)] for i in range(nu + 1)]
        for i in range(nu):
            for j in range(nv):
                q = [P[i][j], P[i + 1][j], P[i + 1][j + 1], P[i][j + 1]]
                if ters: q.reverse()
                cols = [golge(p) if golge else 1.0 for p in q]
                s.yuz([tuple(p) for p in q], [uvf(p) for p in q], cols, m)

    def kutu(s, x0, y0, z0, x1, y1, z1, m, pah=0.008, uvdon=False, golge=1.0, merkez=None, don=None):
        """pahli (kenari kirik) kutu. don: (eksen, aci, pivot) istege bagli."""
        if m in ("lambri", "kapi_ahsap", "zemin_tahta"): uvdon = not uvdon      # bu dokularin damari v yonunde
        x0, x1 = min(x0, x1), max(x0, x1); y0, y1 = min(y0, y1), max(y0, y1); z0, z1 = min(z0, z1), max(z0, z1)
        d = min(pah, (x1 - x0) * .4, (y1 - y0) * .4, (z1 - z0) * .4)
        lo, hi = (x0, y0, z0), (x1, y1, z1)
        boy = [hi[k] - lo[k] for k in range(3)]
        uzun = max(range(3), key=lambda k: boy[k])
        kay = (random.random() * 3, random.random() * 3)
        def nokta(isar, eks):  # koseden eks ekseni yonunde tam, digerlerinde pahli
            return Vector([(hi[k] if isar[k] > 0 else lo[k]) - (0 if k == eks else isar[k] * d) for k in range(3)])
        yuzler = []
        for k in range(3):
            a, b = (k + 1) % 3, (k + 2) % 3
            for t in (-1, 1):
                pts = []
                for sa, sb in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                    i = [0, 0, 0]; i[k], i[a], i[b] = t, sa, sb
                    pts.append(nokta(i, k))
                yuzler.append((pts, k))
        if d > 0:
            for k in range(3):       # kenar pahlari
                a, b = (k + 1) % 3, (k + 2) % 3
                for sa in (-1, 1):
                    for sb in (-1, 1):
                        i0 = [0, 0, 0]; i1 = [0, 0, 0]
                        i0[k], i0[a], i0[b] = -1, sa, sb; i1[k], i1[a], i1[b] = 1, sa, sb
                        yuzler.append(([nokta(i0, a), nokta(i1, a), nokta(i1, b), nokta(i0, b)], a))
            for sx in (-1, 1):
                for sy in (-1, 1):
                    for sz in (-1, 1):
                        i = (sx, sy, sz)
                        yuzler.append(([nokta(i, 0), nokta(i, 1), nokta(i, 2)], 1))
        c = Vector([(lo[k] + hi[k]) / 2 for k in range(3)])
        R = None
        if don:
            from mathutils import Matrix
            R = Matrix.Rotation(don[1], 3, don[0]); piv = Vector(don[2]) if don[2] else c
        for pts, k in yuzler:
            nrm = (pts[1] - pts[0]).cross(pts[2] - pts[0])
            if nrm.dot(sum(pts, Vector()) / len(pts) - c) < 0: pts = pts[::-1]
            uvs = []
            for p in pts:   # uzun kenar her zaman doku u yonunde (ahsap damari)
                dig = [e for e in range(3) if e != k]
                if uzun in dig: u_, v_ = p[uzun], p[[e for e in dig if e != uzun][0]]
                else: u_, v_ = p[dig[0]], p[dig[1]]
                if uvdon: u_, v_ = v_, u_
                uvs.append((u_ + kay[0], v_ + kay[1]))
            if R: pts = [R @ (p - piv) + piv for p in pts]
            s.yuz([tuple(p) for p in pts], uvs, [golge] * len(pts), m)

    def silindir(s, a, b, r0, r1, m, n=14, kapak=True, golge=1.0):
        a, b = Vector(a), Vector(b); e = (b - a).normalized()
        t = Vector((0, 1, 0)) if abs(e.y) < .9 else Vector((1, 0, 0))
        u = e.cross(t).normalized(); w = e.cross(u); L = (b - a).length
        for i in range(n):
            p = [2 * math.pi * (i + k) / n for k in (0, 1)]
            d = [u * math.cos(q) + w * math.sin(q) for q in p]
            pts = [a + d[0] * r0, a + d[1] * r0, b + d[1] * r1, b + d[0] * r1]
            U = [r0 * q for q in p]
            if (pts[1] - pts[0]).cross(pts[2] - pts[0]).dot(d[0] + d[1]) < 0:
                pts = pts[::-1]; uv = [(L, U[0]), (L, U[1]), (0, U[1]), (0, U[0])]
            else: uv = [(0, U[0]), (0, U[1]), (L, U[1]), (L, U[0])]
            s.yuz([tuple(q) for q in pts], uv, [golge] * 4, m, True)
        if kapak:
            for c, r, yon in ((a, r0, -1), (b, r1, 1)):
                if r <= 0: continue
                ds = [u * math.cos(2 * math.pi * i / n) + w * math.sin(2 * math.pi * i / n) for i in range(n)]
                pts = [c + d * r for d in ds]
                if (pts[1] - pts[0]).cross(pts[2] - pts[0]).dot(e * yon) < 0: pts.reverse()
                s.yuz([tuple(q) for q in pts], [(q.x, q.z + q.y) for q in pts], [golge] * n, m)

    def nesne(s, koleksiyon=None):
        me = bpy.data.meshes.new(s.ad)
        me.from_pydata(s.v, [], s.f)
        for m in s.slots: me.materials.append(mat(m))
        uvl = me.uv_layers.new(name="UVMap")
        col = me.color_attributes.new("Col", "BYTE_COLOR", "CORNER")
        li = 0
        for fi, p in enumerate(me.polygons):
            p.material_index = s.m[fi]; p.use_smooth = s.yumusak[fi]
            for k in range(p.loop_total):
                uvl.data[li].uv = s.uv[fi][k]
                g = s.c[fi][k]; g = (g, g, g) if isinstance(g, (int, float)) else g
                col.data[li].color_srgb = (g[0], g[1], g[2], 1)
                li += 1
        me.validate(); me.update()
        ob = bpy.data.objects.new(s.ad, me)
        bpy.context.scene.collection.objects.link(ob)
        bm = bmesh.new(); bm.from_mesh(me)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0002)
        bm.to_mesh(me); bm.free()
        return ob


# ------------------------------------------------------------------ yardimcilar
def oda_golge(x0, z0, x1, z1, y0, y1, guc=0.42):
    """Kose, taban ve tavana dogru kirlenip koyulasan carpan (firinlanmis AO hissi)."""
    def f(p):
        dx = min(abs(p.x - x0), abs(x1 - p.x)); dz = min(abs(p.z - z0), abs(z1 - p.z))
        dy0, dy1 = abs(p.y - y0), abs(y1 - p.y)
        ds = sorted([dx, dz, dy0 * 1.1, dy1])
        k = 1.0
        for d in ds[1:3]: k *= 1 - guc * math.exp(-d / .28)
        n = noise.noise(Vector((p.x * .9, p.y * .9, p.z * .9))) * .10
        alt = .16 * math.exp(-dy0 / .35)
        return max(.25, min(1, k - alt + n))
    return f

def parcala(a0, a1, b0, b1, delikler):
    """dikdortgenden delikleri cikar -> dolu hucreler"""
    A = sorted({a0, a1, *[max(a0, min(a1, d[0])) for d in delikler], *[max(a0, min(a1, d[1])) for d in delikler]})
    Bs = sorted({b0, b1, *[max(b0, min(b1, d[2])) for d in delikler], *[max(b0, min(b1, d[3])) for d in delikler]})
    out = []
    for i in range(len(A) - 1):
        kol = []
        for j in range(len(Bs) - 1):
            ca, cb = (A[i] + A[i + 1]) / 2, (Bs[j] + Bs[j + 1]) / 2
            if any(d[0] < ca < d[1] and d[2] < cb < d[3] for d in delikler): continue
            if kol and abs(kol[-1][3] - Bs[j]) < 1e-6: kol[-1][3] = Bs[j + 1]
            else: kol.append([A[i], A[i + 1], Bs[j], Bs[j + 1]])
        out += kol
    return out

def duvar(org, eks, c, a0, a1, y0, y1, kal, mn, mp, bosluk=(), gn=None, gp=None, ustmat=None, tip="ahsap", adim=.5):
    """eks 'x': x=c duzlemi, z boyunca. mn/mp: negatif/pozitif taraf malzemesi (None: cizme)."""
    dl = [(b[0] - b[1] / 2, b[0] + b[1] / 2, b[2], b[3]) for b in bosluk]
    P = (lambda a, y, t: (c + t, y, a)) if eks == "x" else (lambda a, y, t: (a, y, c + t))
    N = (lambda s_: (s_, 0, 0)) if eks == "x" else (lambda s_: (0, 0, s_))
    for A0, A1, Y0, Y1 in parcala(a0, a1, y0, y1, dl):
        for t, m, g in ((-kal / 2, mn, gn), (kal / 2, mp, gp)):
            if m is None: continue
            u = (0, 0, A1 - A0) if eks == "x" else (A1 - A0, 0, 0)
            org.levha(P(A0, Y0, t), u, (0, Y1 - Y0, 0), m, N(1 if t > 0 else -1), adim, g)
        p, q = P(A0, Y0, -kal / 2), P(A1, Y1, kal / 2)
        carp(*p, *q, tip=tip)
    for d0, d1, h0, h1 in dl:      # sove yuzeyleri
        m = ustmat or "ahsap_kiris"
        kk = (kal, 0, 0) if eks == "x" else (0, 0, kal)
        uz = (0, 0, d1 - d0) if eks == "x" else (d1 - d0, 0, 0)
        na = (0, 0, 1) if eks == "x" else (1, 0, 0)
        org.levha(P(d0, h0, -kal / 2), kk, (0, h1 - h0, 0), m, na, 1, lambda p: .7)
        org.levha(P(d1, h0, -kal / 2), kk, (0, h1 - h0, 0), m, tuple(-k for k in na), 1, lambda p: .7)
        org.levha(P(d0, h1, -kal / 2), kk, uz, m, (0, -1, 0), 1, lambda p: .6)
        if h0 > y0 + .01: org.levha(P(d0, h0, -kal / 2), kk, uz, m, (0, 1, 0), 1, lambda p: .8)

def doseme(org, x0, z0, x1, z1, y, m, yon, delik=(), golge=None, uvdon=False, adim=.6):
    for A0, A1, Z0, Z1 in parcala(x0, x1, z0, z1, delik):
        org.levha((A0, y, Z0), (A1 - A0, 0, 0), (0, 0, Z1 - Z0), m, (0, yon, 0), adim, golge, uvdon)

def pervaz(org, eks, c, m0, gen, y0, y1, kal, mt="ahsap_kiris", en=.095, tas=.022, alt=False):
    """kapi/pencere cercevesi, iki yuzde"""
    for s_ in (-1, 1):
        t0, t1 = c + s_ * kal / 2, c + s_ * (kal / 2 + tas)
        def K(a0, a1, h0, h1):
            if eks == "x": org.kutu(t0, h0, a0, t1, h1, a1, mt, .006)
            else: org.kutu(a0, h0, t0, a1, h1, t1, mt, .006)
        K(m0 - gen / 2 - en, m0 - gen / 2 + .005, y0, y1 + en); K(m0 + gen / 2 - .005, m0 + gen / 2 + en, y0, y1 + en)
        K(m0 - gen / 2 - en - .02, m0 + gen / 2 + en + .02, y1 - .005, y1 + en + .015)
        if alt:
            t2 = c + s_ * (kal / 2 + .05)
            if eks == "x": org.kutu(t0, y0 - .045, m0 - gen / 2 - en - .03, t2, y0, m0 + gen / 2 + en + .03, mt, .008)
            else: org.kutu(m0 - gen / 2 - en - .03, y0 - .045, t0, m0 + gen / 2 + en + .03, y0, t2, mt, .008)

def pencere(org, cam, eks, c, m0, gen, y0, y1, kal, dis, ad):
    """dis: disari yon isareti"""
    pervaz(org, eks, c, m0, gen, y0, y1, kal, alt=True)
    t = c + dis * kal * .18
    def K(a0, a1, h0, h1, d=.022, m="pencere_ahsap"):
        if eks == "x": org.kutu(t - d, h0, a0, t + d, h1, a1, m, .005)
        else: org.kutu(a0, h0, t - d, a1, h1, t + d, m, .005)
    a, b = m0 - gen / 2, m0 + gen / 2
    K(a, a + .055, y0, y1, .03); K(b - .055, b, y0, y1, .03); K(a, b, y0, y0 + .06, .03); K(a, b, y1 - .055, y1, .03)
    K(m0 - .03, m0 + .03, y0, y1, .032)
    for f in (1 / 3, 2 / 3):
        h = y0 + (y1 - y0) * f; K(a, b, h - .012, h + .012, .014)
    u = (0, 0, gen) if eks == "x" else (gen, 0, 0)
    o = (t, y0, a) if eks == "x" else (a, y0, t)
    for yon in (1, -1):
        n = (yon, 0, 0) if eks == "x" else (0, 0, yon)
        ob = Vector(o) + Vector(n) * .003
        nn = Vector(n)
        uu, vv = Vector(u), Vector((0, y1 - y0, 0))
        q = [ob, ob + uu, ob + uu + vv, ob + vv]; uv = [(0, 0), (1, 0), (1, 1), (0, 1)]
        if uu.cross(vv).dot(nn) < 0: q.reverse(); uv.reverse()
        cam.yuz([tuple(p) for p in q], uv, [1] * 4, "cam_buzlu")
    cx = (t, (y0 + y1) / 2, m0) if eks == "x" else (m0, (y0 + y1) / 2, t)
    e = (.06, y1 - y0, gen) if eks == "x" else (gen, y1 - y0, .06)
    carp(cx[0] - e[0] / 2, y0, cx[2] - e[2] / 2, cx[0] + e[0] / 2, y1, cx[2] + e[2] / 2, "cam", "cam")
    PENCERELER.append(dict(ad=ad, eksen=eks, konum=[round(k, 3) for k in cx], gen=gen, yuk=y1 - y0, dis=dis))

def kapi(org, ad, eks, c, m0, gen, yuk, y0, kal, tur, mentese=-1, ac=1, kilit="", pervazli=True):
    """mentese: bosluk merkezine gore mentese tarafi; ac: acilma yonu (+/-1, eksenin pozitif tarafina +1)"""
    if pervazli: pervaz(org, eks, c, m0, gen, y0, y0 + yuk, kal)
    if eks == "x": org.kutu(c - kal / 2, y0 - .002, m0 - gen / 2, c + kal / 2, y0 + .016, m0 + gen / 2, "ahsap_kiris", .006)
    else: org.kutu(m0 - gen / 2, y0 - .002, c - kal / 2, m0 + gen / 2, y0 + .016, c + kal / 2, "ahsap_kiris", .006)
    p = [c, y0, m0 + mentese * gen / 2] if eks == "x" else [m0 + mentese * gen / 2, y0, c]
    KAPILAR.append(dict(ad=ad, eksen=eks, mentese=[round(k, 4) for k in p], merkez=[c, y0, m0] if eks == "x" else [m0, y0, c],
                        taraf=mentese, ac=ac, gen=gen, yuk=yuk, tur=tur, kilit=kilit))

def supurgelik(org, x0, z0, x1, z1, y, delikler, kal=.08, m="ahsap_kiris", h=.13):
    """oda ic cevresi; delikler: (kenar 'k','g','b','d', merkez, genislik)"""
    d = .018
    for ken, eks, c, a0, a1, ic in (("k", "z", z0 + kal, x0 + kal, x1 - kal, 1), ("g", "z", z1 - kal, x0 + kal, x1 - kal, -1),
                                    ("b", "x", x0 + kal, z0 + kal, z1 - kal, 1), ("d", "x", x1 - kal, z0 + kal, z1 - kal, -1)):
        ks = sorted((q[1] - q[2] / 2 - .095, q[1] + q[2] / 2 + .095) for q in delikler if q[0] == ken)
        s_ = a0
        for k0, k1 in ks + [(a1, a1)]:
            if k0 - s_ > .05:
                if eks == "z": org.kutu(s_, y, c, k0, y + h, c + ic * d, m, .005, golge=.75)
                else: org.kutu(c, y, s_, c + ic * d, y + h, k0, m, .005, golge=.75)
            s_ = max(s_, k1)

def kirisler(org, x0, z0, x1, z1, y, eks, aral=.95, en=.13, yuk=.16, m="ahsap_kiris"):
    a0, a1 = (z0, z1) if eks == "x" else (x0, x1)
    n = max(1, round((a1 - a0) / aral)); d = (a1 - a0) / n
    for i in range(n):
        c = a0 + d * (i + .5) + random.uniform(-.03, .03); w = en * random.uniform(.9, 1.1)
        if eks == "x": org.kutu(x0, y - yuk, c - w / 2, x1, y + .01, c + w / 2, m, .015, golge=.8)
        else: org.kutu(c - w / 2, y - yuk, z0, c + w / 2, y + .01, z1, m, .015, golge=.8)

def lambri(org, eks, c, yon, a0, a1, y0, h, delikler, m="lambri"):
    s_ = a0
    for k0, k1 in sorted((d - g / 2 - .095, d + g / 2 + .095) for d, g in delikler) + [(a1, a1)]:
        if k0 - s_ > .06:
            n = max(1, round((k0 - s_) / .115)); w = (k0 - s_) / n
            for i in range(n):
                p0, p1 = s_ + w * i + .0015, s_ + w * (i + 1) - .0015
                g = random.uniform(.72, 1)
                if eks == "x": org.kutu(c, y0, p0, c + yon * .016, y0 + h, p1, m, .005, golge=g)
                else: org.kutu(p0, y0, c, p1, y0 + h, c + yon * .016, m, .005, golge=g)
            if eks == "x": org.kutu(c, y0 + h, s_, c + yon * .035, y0 + h + .045, k0, m, .01)
            else: org.kutu(s_, y0 + h, c, k0, y0 + h + .045, c + yon * .035, m, .01)
        s_ = max(s_, k1)

def merdiven(org, eks, bas, yon, w0, w1, y0, y1, basamak, derin, m, mr, acik=False):
    """eks yonunde, bas noktasindan yon isaretiyle yukselir; w0..w1 genislik araligi"""
    h = (y1 - y0) / basamak
    for i in range(basamak):
        a0 = bas + yon * derin * i; a1 = a0 + yon * derin; yt = y0 + h * (i + 1)
        def K(p0, p1, h0, h1, q0, q1, mm, pah=.006, g=1.0):
            if eks == "z": org.kutu(q0, h0, p0, q1, h1, p1, mm, pah, golge=g)
            else: org.kutu(p0, h0, q0, p1, h1, q1, mm, pah, golge=g)
        if i < basamak - 1:
            K(a0 - yon * .025, a1, yt - .035, yt, w0, w1, m, .01, random.uniform(.8, 1))
            if not acik: K(a0, a0 + yon * .02, yt - h, yt - .034, w0, w1, mr, .003, .7)
        elif not acik: K(a0, a0 + yon * .02, yt - h, yt - .036, w0, w1, mr, .003, .7)
    L = derin * (basamak - 1)
    if acik and eks == "x":      # acik merdivenin iki yanindaki egik tasiyici kiris (basamak uclari icine girer)
        aci = math.atan2(h * yon, derin * yon); x0 = bas - yon * .05; x1 = bas + yon * (L - .02); boy = math.hypot(x1 - x0, abs(x1 - x0) / derin * h)
        cx = (x0 + x1) / 2; cy = y0 + h - .018 + (abs(cx - bas) - derin / 2) / derin * h
        for k0, k1 in ((w0 - .012, w0 + .045), (w1 - .045, w1 + .012)): org.kutu(cx - boy / 2, cy - .12, k0, cx + boy / 2, cy + .12, k1, m, .008, golge=.85, don=("Z", aci if yon > 0 else math.pi - aci, None))
    a, b = [0, y0, 0], [0, y1, 0]; k = 2 if eks == "z" else 0; g = 0 if eks == "z" else 2
    a[k], b[k] = bas - yon * derin * .5, bas + yon * (L + derin * .02); a[g] = b[g] = (w0 + w1) / 2
    a[1] = y0 - h * .0; RAMPA.append(dict(a=[round(q, 4) for q in a], b=[round(q, 4) for q in b], gen=abs(w1 - w0), tip="ahsap" if m != "tas_zemin" else "tas"))
    return L


# ================================================================== KONAK
T, DT = .16, .40   # ic ve dis duvar kalinligi
ZT, UY, UT = 2.7, 3.0, 5.6
KAPI_G, KAPI_H = .92, 2.08

ic, cam, dis = Orgu("ev_ic"), Orgu("ev_cam"), Orgu("ev_dis")
R = dict(hol=(-1.5, -5, 1.5, 5), soba=(1.5, 0, 7, 5), mutfak=(1.5, -5, 7, 0), nine=(-7, 0, -1.5, 5), sandik=(-7, -5, -1.5, 0))
def G(oda, y0, y1, guc=.42): return oda_golge(*R[oda], y0, y1, guc)

# --- zemin kat ic duvarlar
kd = lambda m0, g=KAPI_G, y=0, h=KAPI_H: (m0, g, y, y + h)
duvar(ic, "x", -1.5, 0, 4.9, 0, ZT, T, "duvar_siva_yesil", "duvar_siva", [kd(2.8)], G("nine", 0, ZT), G("hol", 0, ZT))
duvar(ic, "x", -1.5, -4.9, 0, 0, ZT, T, "duvar_ahsap", "duvar_siva", [kd(-4.2)], G("sandik", 0, ZT), G("hol", 0, ZT))
duvar(ic, "x", 1.5, 0, 4.9, 0, ZT, T, "duvar_siva", "duvar_siva", [kd(2.5)], G("hol", 0, ZT), G("soba", 0, ZT))
duvar(ic, "x", 1.5, -4.9, 0, 0, ZT, T, "duvar_siva", "duvar_siva", [kd(-2.5)], G("hol", 0, ZT), G("mutfak", 0, ZT))
duvar(ic, "z", 0, 1.5, 6.9, 0, ZT, T, "duvar_siva", "duvar_siva", [kd(5.5)], G("mutfak", 0, ZT), G("soba", 0, ZT))
duvar(ic, "z", 0, -6.9, -1.5, 0, ZT, T, "duvar_ahsap", "duvar_siva_yesil", [kd(-5.5)], G("sandik", 0, ZT), G("nine", 0, ZT))
# kiler merdiven kulubesi
duvar(ic, "z", -3.7, -6.8, -3.0, 0, ZT, .08, "tas_duvar", "duvar_ahsap", [], oda_golge(-7, -5, -3, -3.7, -2.8, ZT), G("sandik", 0, ZT))
duvar(ic, "x", -3.0, -4.8, -3.7, 0, ZT, .08, "tas_duvar", "duvar_ahsap", [kd(-4.27, .84, 0, 2.0)], oda_golge(-7, -5, -3, -3.7, -2.8, ZT), G("sandik", 0, ZT))
kapi(ic, "kiler", "x", -3.0, -4.27, .84, 2.0, 0, .08, "tahta", mentese=-1, ac=1, kilit="anahtar_kiler")
kapi(ic, "nine", "x", -1.5, 2.8, KAPI_G, KAPI_H, 0, T, "ic", mentese=1, ac=-1)
kapi(ic, "sandik", "x", -1.5, -4.2, KAPI_G, KAPI_H, 0, T, "ic", mentese=-1, ac=-1)
kapi(ic, "soba", "x", 1.5, 2.5, KAPI_G, KAPI_H, 0, T, "ic", mentese=-1, ac=1)
kapi(ic, "mutfak", "x", 1.5, -2.5, KAPI_G, KAPI_H, 0, T, "ic", mentese=1, ac=1)
kapi(ic, "soba_mutfak", "z", 0, 5.5, KAPI_G, KAPI_H, 0, T, "ic", mentese=1, ac=-1)
kapi(ic, "nine_sandik", "z", 0, -5.5, KAPI_G, KAPI_H, 0, T, "ic", mentese=-1, ac=-1)

# --- dis duvarlar: ic yuz sivali, dis yuz tas (zemin) / ahsap (ust)
def dis_duvar(y0, y1, odalar, dism, bos, tip):
    for eks, c, a0, a1, oda, icm, ic_yon in odalar:
        bl = [b[1:] for b in bos if b[0] == (eks, c) and a0 <= b[1] <= a1]
        g = oda_golge(*oda, y0, y1)
        mn, mp = (icm, None) if ic_yon < 0 else (None, icm)
        c2 = c + ic_yon * 0
        duvar(ic, eks, c2, a0, a1, y0, y1, DT, mn, mp, bl, g, g, tip=tip)
P0, P1 = .92, 2.12
W = 1.0
zemin_bos = [(("z", 5), 0, 1.1, 0, 2.15), (("z", -5), .55, .98, 0, KAPI_H),
             (("z", 5), 3.05, W, P0, P1), (("z", 5), 5.5, W, P0, P1), (("x", 7), 2.5, W, P0, P1), (("x", 7), -2.5, W, P0, P1),
             (("z", -5), 4.3, W, P0, P1), (("z", 5), -3.05, W, P0, P1), (("z", 5), -5.5, W, P0, P1), (("x", -7), 2.5, W, P0, P1), (("x", -7), -1.9, .8, 1.2, 2.0)]
dis_duvar(0, ZT, [("z", 5, -7, -1.5, R["nine"], "duvar_siva_yesil", -1), ("z", 5, -1.5, 1.5, R["hol"], "duvar_siva", -1), ("z", 5, 1.5, 7, R["soba"], "duvar_siva", -1),
                  ("z", -5, -7, -3.0, (-7, -5, -3, -3.7), "tas_duvar", 1), ("z", -5, -3.0, -1.5, R["sandik"], "duvar_ahsap", 1), ("z", -5, -1.5, 1.5, R["hol"], "duvar_siva", 1), ("z", -5, 1.5, 7, R["mutfak"], "duvar_siva", 1),
                  ("x", -7, 0, 5, R["nine"], "duvar_siva_yesil", 1), ("x", -7, -3.7, 0, R["sandik"], "duvar_ahsap", 1), ("x", -7, -5, -3.7, (-7, -5, -3, -3.7), "tas_duvar", 1),
                  ("x", 7, 0, 5, R["soba"], "duvar_siva", -1), ("x", 7, -5, 0, R["mutfak"], "duvar_siva", -1)], "tas_duvar", zemin_bos, "tas")
kapi(ic, "on", "z", 5, 0, 1.1, 2.15, 0, DT, "on", mentese=1, ac=-1, kilit="surgu")
kapi(ic, "arka", "z", -5, .55, .98, KAPI_H, 0, DT, "arka", mentese=1, ac=1, kilit="anahtar_ahir")

# --- ust kat
RU = {k: v for k, v in R.items()}
def GU(o): return oda_golge(*R[o], UY, UT)
ku = lambda m0: (m0, KAPI_G, UY, UY + KAPI_H)
duvar(ic, "x", -1.5, 0, 4.9, UY, UT, T, "duvar_siva_yesil", "lambri", [ku(2.8)], GU("nine"), GU("hol"))
duvar(ic, "x", -1.5, -4.9, 0, UY, UT, T, "duvar_ahsap", "lambri", [ku(-4.2)], GU("sandik"), GU("hol"))
duvar(ic, "x", 1.5, 0, 4.9, UY, UT, T, "lambri", "duvar_siva", [ku(2.5)], GU("hol"), GU("soba"))
duvar(ic, "x", 1.5, -4.9, 0, UY, UT, T, "lambri", "duvar_ahsap", [ku(-2.5)], GU("hol"), GU("mutfak"))
duvar(ic, "z", 0, 1.5, 6.9, UY, UT, T, "duvar_ahsap", "duvar_siva", [ku(5.5)], GU("mutfak"), GU("soba"))
duvar(ic, "z", 0, -6.9, -1.5, UY, UT, T, "duvar_ahsap", "duvar_siva_yesil", [], GU("sandik"), GU("nine"))
kapi(ic, "hasan", "x", -1.5, 2.8, KAPI_G, KAPI_H, UY, T, "ic", mentese=1, ac=-1, kilit="anahtar_hasan")
kapi(ic, "ust_sandik", "x", -1.5, -4.2, KAPI_G, KAPI_H, UY, T, "ic", mentese=-1, ac=-1)
kapi(ic, "misafir", "x", 1.5, 2.5, KAPI_G, KAPI_H, UY, T, "ic", mentese=-1, ac=1)
kapi(ic, "dokuma", "x", 1.5, -2.5, KAPI_G, KAPI_H, UY, T, "ic", mentese=1, ac=1)
kapi(ic, "misafir_dokuma", "z", 0, 5.5, KAPI_G, KAPI_H, UY, T, "ic", mentese=1, ac=-1)
Q0, Q1 = UY + .85, UY + 2.0
ust_bos = [(("z", 5), 0, W, Q0, Q1), (("z", -5), .3, W, Q0, Q1), (("z", 5), 3.05, W, Q0, Q1), (("z", 5), 5.5, W, Q0, Q1), (("x", 7), 2.5, W, Q0, Q1), (("x", 7), -2.5, W, Q0, Q1),
           (("z", -5), 4.3, W, Q0, Q1), (("z", 5), -3.05, W, Q0, Q1), (("z", 5), -5.5, W, Q0, Q1), (("x", -7), 2.5, W, Q0, Q1), (("x", -7), -2.5, .8, Q0 + .2, Q1)]
dis_duvar(UY, UT, [("z", 5, -7, -1.5, R["nine"], "duvar_siva_yesil", -1), ("z", 5, -1.5, 1.5, R["hol"], "lambri", -1), ("z", 5, 1.5, 7, R["soba"], "duvar_siva", -1),
                   ("z", -5, -7, -1.5, R["sandik"], "duvar_ahsap", 1), ("z", -5, -1.5, 1.5, R["hol"], "lambri", 1), ("z", -5, 1.5, 7, R["mutfak"], "duvar_ahsap", 1),
                   ("x", -7, 0, 5, R["nine"], "duvar_siva_yesil", 1), ("x", -7, -5, 0, R["sandik"], "duvar_ahsap", 1),
                   ("x", 7, 0, 5, R["soba"], "duvar_siva", -1), ("x", 7, -5, 0, R["mutfak"], "duvar_ahsap", -1)], "duvar_ahsap", ust_bos, "ahsap")

# --- pencereler
for i, ((eks, c), m0, g, h0, h1) in enumerate(b for b in zemin_bos + ust_bos if b[3] > 0 and b[3] != UY):
    if h0 in (0,): continue
    ck = Orgu("cam_mutfak") if (eks, c, m0, h0) == ("z", -5, 4.3, P0) else cam
    pencere(ic, ck, eks, c, m0, g, h0, h1, DT, 1 if c > 0 else -1, f"p{i}")
    if ck is not cam: cam_m = ck

# --- dis kabuk (disaridan gorunen yuz)
def kabuk(y0, y1, m, bos, pay, golge):
    for eks, c, a0, a1 in (("z", 5, -7, 7), ("z", -5, -7, 7), ("x", 7, -5, 5), ("x", -7, -5, 5)):
        s_ = 1 if c > 0 else -1; t = c + s_ * (DT / 2 + pay)
        dl = [(b[1] - b[2] / 2, b[1] + b[2] / 2, b[3], b[4]) for b in bos if b[0] == (eks, c)]
        e = DT / 2 + pay
        for A0, A1, Y0, Y1 in parcala(a0 - e, a1 + e, y0, y1, dl):
            if eks == "z": dis.levha((A0, Y0, t), (A1 - A0, 0, 0), (0, Y1 - Y0, 0), m, (0, 0, s_), .6, golge)
            else: dis.levha((t, Y0, A0), (0, 0, A1 - A0), (0, Y1 - Y0, 0), m, (s_, 0, 0), .6, golge)
def dgolge(p):
    return max(.35, min(1, .92 - .35 * math.exp(-abs(p.y + .3) / .5) - .35 * math.exp(-abs(5.75 - p.y) / .35) + noise.noise(p * .7) * .14))
kabuk(-.6, 2.85, "tas_duvar", zemin_bos, 0.0, dgolge)
kabuk(2.85, 5.85, "duvar_ahsap", ust_bos, .03, dgolge)
for y in (2.85,):   # kat silmesi
    e = DT / 2 + .07
    dis.kutu(-7 - e, y - .11, 5 + e - .1, 7 + e, y + .11, 5 + e, "ahsap_kiris", .02); dis.kutu(-7 - e, y - .11, -5 - e, 7 + e, y + .11, -5 - e + .1, "ahsap_kiris", .02)
    dis.kutu(-7 - e, y - .11, -5 - e, -7 - e + .1, y + .11, 5 + e, "ahsap_kiris", .02); dis.kutu(7 + e - .1, y - .11, -5 - e, 7 + e, y + .11, 5 + e, "ahsap_kiris", .02)
for sx in (-1, 1):
    for sz in (-1, 1):
        x, z = sx * (7 + DT / 2 + .03), sz * (5 + DT / 2 + .03)
        dis.kutu(x - .11, 2.9, z - .11, x + .11, 5.85, z + .11, "ahsap_kiris", .02)
for (eks, c), m0, g, h0, h1 in [b for b in zemin_bos + ust_bos if b[3] > 0 and b[3] != UY]:   # kepenkler ve denizlik kari
    s_ = 1 if c > 0 else -1; t = c + s_ * (DT / 2 + .035)
    for yan in (-1, 1):
        a = m0 + yan * (g / 2 + .10 + g / 4); egik = random.uniform(-.02, .02)
        for k in range(4):
            w = g / 2 / 4; p = a - g / 4 + w * k
            q = (t, h0 - .04, p + .002, t + s_ * .025, h1 + .04, p + w - .002) if eks == "x" else (p + .002, h0 - .04, t, p + w - .002, h1 + .04, t + s_ * .025)
            dis.kutu(*q, "kapi_ahsap", .004, golge=random.uniform(.55, .85))
        for h in (h0 + .15, h1 - .2):
            q = (t + s_ * .025, h, a - g / 4 + .02, t + s_ * .045, h + .08, a + g / 4 - .02) if eks == "x" else (a - g / 4 + .02, h, t + s_ * .025, a + g / 4 - .02, h + .08, t + s_ * .045)
            dis.kutu(*q, "kapi_ahsap", .005, golge=.6)
    q = (c + s_ * .06, h0, m0 - g / 2, c + s_ * (DT / 2 + .09), h0 + .07, m0 + g / 2) if eks == "x" else (m0 - g / 2, h0, c + s_ * .06, m0 + g / 2, h0 + .07, c + s_ * (DT / 2 + .09))
    dis.kutu(*q, "kar", .03)

# --- dosemeler ve tavanlar
MD = (-1.40, -.30, -3.4, 1.2)     # ust kat merdiven boslugu (x0,x1,z0,z1)
KD = (-6.76, -3.04, -4.8, -3.74)  # kiler merdiven boslugu
for o, m, d in (("hol", "zemin_tahta", False), ("soba", "zemin_tahta", True), ("mutfak", "mutfak_karo", False), ("nine", "zemin_tahta", True), ("sandik", "zemin_tahta_koyu", False)):
    x0, z0, x1, z1 = R[o]
    doseme(ic, x0, z0, x1, z1, 0, m, 1, [KD] if o == "sandik" else [], oda_golge(*R[o], -9, 9, .5), d)
    doseme(ic, x0, z0, x1, z1, ZT, "tavan_tahta", -1, [MD] if o == "hol" else [], lambda p: .8, not d)
for o, m, d in (("hol", "zemin_tahta", False), ("soba", "zemin_tahta", True), ("mutfak", "zemin_tahta_koyu", True), ("nine", "zemin_tahta", True), ("sandik", "zemin_tahta_koyu", False)):
    x0, z0, x1, z1 = R[o]
    doseme(ic, x0, z0, x1, z1, UY, m, 1, [MD] if o == "hol" else [], oda_golge(*R[o], -9, 19, .5), d)
    doseme(ic, x0, z0, x1, z1, UT, "tavan_tahta", -1, [], lambda p: .8, not d)
for A0, A1, Z0, Z1 in parcala(-7.2, 7.2, -5.2, 5.2, [KD]): carp(A0, -.4, Z0, A1, 0, Z1, "ahsap", "zemin")
for A0, A1, Z0, Z1 in parcala(-7.2, 7.2, -5.2, 5.2, [MD]): carp(A0, ZT, Z0, A1, UY, Z1, "ahsap", "zemin")
carp(-7.2, UT, -5.2, 7.2, UT + .2, 5.2, "ahsap", "tavan")
for x0, z0, x1, z1, h0, h1 in ((MD[0], MD[2], MD[1], MD[3], ZT, UY), (KD[0], KD[2], KD[1], KD[3], -.4, 0)):  # bosluk kenar alinlari
    ic.levha((x0, h0, z0), (x1 - x0, 0, 0), (0, h1 - h0, 0), "ahsap_kiris", (0, 0, 1), 1, lambda p: .7); ic.levha((x0, h0, z1), (x1 - x0, 0, 0), (0, h1 - h0, 0), "ahsap_kiris", (0, 0, -1), 1, lambda p: .7)
    ic.levha((x0, h0, z0), (0, 0, z1 - z0), (0, h1 - h0, 0), "ahsap_kiris", (1, 0, 0), 1, lambda p: .7); ic.levha((x1, h0, z0), (0, 0, z1 - z0), (0, h1 - h0, 0), "ahsap_kiris", (-1, 0, 0), 1, lambda p: .7)
for o in ("soba", "mutfak", "nine", "sandik"):
    x0, z0, x1, z1 = R[o]; e = "z"
    kz0 = -3.65 if o == "sandik" else z0 + .2 if z0 < 0 else z0 + T / 2
    kirisler(ic, x0 + (.2 if x0 < -2 else T / 2), kz0, x1 - (.2 if x1 > 2 else T / 2), z1 - (.2 if z1 > 1 else T / 2), ZT, e)
    kirisler(ic, x0 + (.2 if x0 < -2 else T / 2), z0 + (.2 if z0 < 0 else T / 2), x1 - (.2 if x1 > 2 else T / 2), z1 - (.2 if z1 > 1 else T / 2), UT, e)
kirisler(ic, -1.42, 1.3, 1.42, 4.8, ZT, "x"); kirisler(ic, -.28, -3.4, 1.42, 1.2, ZT, "x"); kirisler(ic, -1.42, -4.8, 1.42, 4.8, UT, "x")

# --- supurgelik ve hol lambrisi
S = lambda o, y, d: supurgelik(ic, *R[o], y, d)
KG = KAPI_G
for o, y, d in (("soba", 0, [("b", 2.5, KG), ("k", 5.5, KG)]), ("mutfak", 0, [("b", -2.5, KG), ("g", 5.5, KG)]), ("nine", 0, [("d", 2.8, KG), ("k", -5.5, KG)]),
                ("soba", UY, [("b", 2.5, KG), ("k", 5.5, KG)]), ("mutfak", UY, [("b", -2.5, KG), ("g", 5.5, KG)]), ("nine", UY, [("d", 2.8, KG)]), ("sandik", UY, [("d", -4.2, KG)]),
                ("hol", UY, [("b", 2.8, KG), ("b", -4.2, KG), ("d", 2.5, KG), ("d", -2.5, KG)])):
    S(o, y, d)
lambri(ic, "x", -1.42, 1, 1.25, 4.8, 0, .95, [(2.8, KG)]); lambri(ic, "x", -1.42, 1, -4.8, -3.45, 0, .95, [(-4.2, KG)])
lambri(ic, "x", 1.42, -1, -4.8, 4.8, 0, .95, [(2.5, KG), (-2.5, KG)])
lambri(ic, "z", 4.8, -1, -1.42, 1.42, 0, .95, [(0, 1.1)]); lambri(ic, "z", -4.8, 1, -1.42, 1.42, 0, .95, [(.55, .98)])

# --- ana merdiven (kuzeye yukselir), korkuluk
merdiven(ic, "z", 1.2, -1, -1.40, -.36, 0, UY, 17, .2875, "zemin_tahta_koyu", "lambri")
def egim(z): return (1.2 - z) / 4.6 * UY
ic.kutu(-.36, 0, 1.22, -.31, .30, 1.10, "ahsap_kiris", .008)
for i in range(24):     # yan kaplama
    z1 = 1.2 - 4.6 * i / 24; z0 = 1.2 - 4.6 * (i + 1) / 24; h = egim(z1) + .06
    if h > .08: ic.kutu(-.345, 0, z0 + .001, -.315, min(h, ZT), z1 - .001, "lambri", .003, golge=random.uniform(.7, .95))
carp(-.36, 0, -3.4, -.31, 1.9, -1.2, "ahsap", "merdiven_yan")
def babalar(p0, p1, y0f, n, m="ahsap_kiris"):
    for i in range(n + 1):
        f = i / n; x = p0[0] + (p1[0] - p0[0]) * f; z = p0[1] + (p1[1] - p0[1]) * f; y = y0f(z)
        ic.silindir((x, y, z), (x, y + .30, z), .017, .021, m, 8, False); ic.silindir((x, y + .30, z), (x, y + .55, z), .021, .013, m, 8, False)
        ic.silindir((x, y + .55, z), (x, y + .88, z), .013, .017, m, 8, False)
babalar((-.33, 1.05), (-.33, -2.95), lambda z: egim(z) + .05, 24)
n = 20
for i in range(n):  # egimli kupeste
    za, zb = 1.15 - 4.25 * i / n, 1.15 - 4.25 * (i + 1) / n
    ic.silindir((-.33, egim(za) + .93, za), (-.33, egim(zb) + .93, zb), .034, .034, "ahsap_kiris", 10, i in (0, n - 1))
def baba_direk(x, z, y, h=1.1):
    ic.kutu(x - .05, y, z - .05, x + .05, y + h, z + .05, "ahsap_kiris", .012); ic.kutu(x - .065, y + h, z - .065, x + .065, y + h + .035, z + .065, "ahsap_kiris", .012)
baba_direk(-.33, 1.24, 0, 1.12)
babalar((-.25, -3.3), (-.25, 1.2), lambda z: UY, 30); ic.silindir((-.25, UY + .92, -3.4), (-.25, UY + .92, 1.27), .034, .034, "ahsap_kiris", 10)
babalar((-1.35, 1.27), (-.25, 1.27), lambda z: UY, 8); ic.silindir((-1.42, UY + .92, 1.27), (-.25, UY + .92, 1.27), .034, .034, "ahsap_kiris", 10)
baba_direk(-.25, 1.27, UY, 1.02); baba_direk(-.25, -3.42, UY, 1.02)
carp(-.29, UY, -3.46, -.21, UY + 1.0, 1.31, "ahsap", "korkuluk"); carp(-1.42, UY, 1.23, -.21, UY + 1.0, 1.31, "ahsap", "korkuluk")
KORKULUK_EGIK = dict(a=[-.33, .5, 1.2], b=[-.33, UY + .5, -3.4], gen=.06, yuk=1.0)

# --- kiler merdiveni (batiya iner = doguya yukselir)
KY = -2.8
merdiven(ic, "x", -6.72, 1, -4.76, -3.76, KY, 0, 15, .2606, "ahsap_kiris", "ahsap_kiris", acik=True)

# --- giris basamaklari
for i, (d, h) in enumerate(((.95, -.15), (1.35, -.30))):
    dis.kutu(-1.0 - i * .2, -.7, 5.2, 1.0 + i * .2, h + .0, 5.2 + d - .2 + .2, "tas_duvar", .02); carp(-1.0 - i * .2, -.7, 5.2, 1.0 + i * .2, h, 5.2 + d, "tas", "basamak")
dis.kutu(-.3, -.7, -5.2, 1.4, -.15, -6.1, "tas_duvar", .02); carp(-.3, -.7, -6.1, 1.4, -.15, -5.2, "tas", "basamak")
# giris sundurmasi
for x in (-1.25, 1.25):
    dis.kutu(x - .07, -.3, 6.55, x + .07, 2.42, 6.69, "ahsap_kiris", .015); carp(x - .07, -.4, 6.55, x + .07, 2.42, 6.69, "ahsap", "direk")
    dis.kutu(x - .05, 2.32, 5.2, x + .05, 2.44, 6.75, "ahsap_kiris", .012)
dis.kutu(-1.4, 2.40, 6.54, 1.4, 2.54, 6.70, "ahsap_kiris", .015)

def cati_yuz(org, p, m, kal, uv=1):
    a, b, c, d = [Vector(q) for q in p]
    n = (b - a).cross(d - a).normalized()
    if n.y < 0: a, b, c, d = b, a, d, c; n = -n
    nu, nv = max(1, round((b - a).length / .6)), max(1, round((d - a).length / .6))
    e1 = (b - a).normalized(); L1, L2 = (b - a).length, (d - a).length
    def P(i, j, t):
        u, v = i / nu, j / nv
        q = (a * (1 - u) + b * u) * (1 - v) + (d * (1 - u) + c * u) * v
        if t and m == "kar":
            k = min(1, min(u, 1 - u) * L1 / .35, min(v, 1 - v) * L2 / .35); k = math.sin(k * math.pi / 2)
            return q + n * (.02 + t * k * (1 + .35 * noise.noise(q * .55)))
        return q + n * t
    for i in range(nu):
        for j in range(nv):
            q = [P(i, j, kal), P(i + 1, j, kal), P(i + 1, j + 1, kal), P(i, j + 1, kal)]
            if (q[1] - q[0]).cross(q[3] - q[0]).dot(n) < 0: q.reverse()
            uvs = [((k - a).dot(e1), (k - a).dot(n.cross(e1))) for k in q]
            org.yuz([tuple(k) for k in q], uvs, [1] * 4, m, m == "kar")
    if m != "kar":
        for p0, p1 in ((a, b), (b, c), (c, d), (d, a)):
            q = [p0, p1, p1 + n * kal, p0 + n * kal]
            orta = (a + b + c + d) / 4
            if (q[1] - q[0]).cross(q[3] - q[0]).dot((p0 + p1) / 2 - orta) < 0: q.reverse()
            org.yuz([tuple(k) for k in q], [(0, 0), ((p1 - p0).length, 0), ((p1 - p0).length, kal), (0, kal)], [.7] * 4, "ahsap_kiris")
        q = [a, b, c, d]
        if (b - a).cross(d - a).dot(-n) < 0: q.reverse()
        org.yuz([tuple(k) for k in q], [(k.x, k.z) for k in q], [.45] * 4, "tavan_tahta")

for m, k in (("cati", .06), ("kar", .30)):   # ana cati + sundurma
    y = 5.75 + (.06 if m == "kar" else 0)
    cati_yuz(dis, ((-8.1, y - .35, 6.2), (8.1, y - .35, 6.2), (8.1, y + 2.9, 0), (-8.1, y + 2.9, 0)), m, k)
    cati_yuz(dis, ((-8.1, y - .35, -6.2), (8.1, y - .35, -6.2), (8.1, y + 2.9, 0), (-8.1, y + 2.9, 0)), m, k)
    cati_yuz(dis, ((-1.6, 2.5 + y - 5.75, 7.0), (1.6, 2.5 + y - 5.75, 7.0), (1.6, 2.82 + y - 5.75, 5.2), (-1.6, 2.82 + y - 5.75, 5.2)), m, k * .7)
for sx in (-1, 1):   # kalkan duvarlari
    x = sx * 7.23
    for i in range(20):
        z0, z1 = -5.2 + 10.4 * i / 20, -5.2 + 10.4 * (i + 1) / 20
        h = lambda z: 5.8 + 2.75 * (1 - abs(z) / 5.6)
        p = [(x, 5.8, z0), (x, 5.8, z1), (x, h(z1), z1), (x, h(z0), z0)]
        if sx > 0: p.reverse()
        dis.yuz(p, [(q[2], q[1]) for q in p], [.7] * 4, "duvar_ahsap")
dis.kutu(4.0, 5.5, .6, 4.8, 10.0, 1.4, "tas_duvar", .03); dis.kutu(3.9, 10.0, .5, 4.9, 10.15, 1.5, "tas_duvar", .03); dis.kutu(3.92, 10.15, .52, 4.88, 10.4, 1.48, "kar", .09)

# ================================================================== KILER + TUNEL
kl = Orgu("kiler")
kx0, kx1, kz0, kz1, kt = -8.0, 1.5, -5.0, 2.0, -.4
gk = oda_golge(kx0, kz0, kx1, kz1, KY, kt, .5)
TX, TW, TH = -1.0, 1.7, 2.2      # tunel girisi z merkezi, genislik, yukseklik
duvar(kl, "z", kz1, kx0, kx1, KY, kt, .4, "tas_duvar", None, [], gk, None, tip="tas"); duvar(kl, "z", kz0, kx0, kx1, KY, kt, .4, None, "tas_duvar", [], None, gk, tip="tas")
duvar(kl, "x", kx1, kz0, kz1, KY, kt, .4, "tas_duvar", None, [], gk, None, tip="tas")
duvar(kl, "x", kx0, kz0, kz1, KY, kt, .4, None, "tas_duvar", [(TX, 1.3, KY, KY + 2.0)], None, gk, ustmat="tas_duvar", tip="tas")
kapi(kl, "tunel", "x", kx0, TX, 1.3, 2.0, KY, .4, "tahta", mentese=-1, ac=-1, kilit="surgu_kiler")
doseme(kl, kx0, kz0, kx1, kz1, KY, "tas_zemin", 1, [], oda_golge(kx0, kz0, kx1, kz1, -20, 20, .5)); carp(kx0 - .3, KY - .3, kz0 - .3, kx1 + .3, KY, kz1 + .3, "tas", "zemin")
doseme(kl, kx0, kz0, kx1, kz1, kt, "tavan_tahta", -1, [KD], lambda p: .55); kirisler(kl, kx0 + .2, -3.6, kx1 - .2, kz1 - .2, kt, "z", 1.0, .16, .2)
for x, z in ((-4.6, -1.0), (-1.6, -1.0), (-4.6, -3.45), (-1.6, -3.45)):
    kl.kutu(x - .1, KY, z - .1, x + .1, kt - .2, z + .1, "ahsap_kiris", .02); carp(x - .1, KY, z - .1, x + .1, kt, z + .1, "ahsap", "direk")
for z in (-1.0, -3.45): kl.kutu(kx0 - .05, kt - .42, z - .1, kx1 + .05, kt - .19, z + .1, "ahsap_kiris", .02)
kl.kutu(-.1, KY, -2.2, .1, kt, -4.8, "tas_duvar", .02); carp(-.1, KY, -4.8, .1, kt, -2.2, "tas", "duvar")    # komurluk bolmesi

def tonoz(x0, z0, x1, z1):
    """a->b dogrultusunda tonozlu tunel"""
    a, b = Vector((x0, KY, z0)), Vector((x1, KY, z1)); e = (b - a).normalized(); L = (b - a).length; s_ = Vector((e.z, 0, -e.x)); r = TW / 2
    prof = [(-r, 0), (-r, .5), (-r, 1.0), (-r, 1.35)] + [(-r * math.cos(t * math.pi / 10), 1.35 + r * math.sin(t * math.pi / 10)) for t in range(1, 10)] + [(r, 1.35), (r, 1.0), (r, .5), (r, 0)]
    nL = max(1, round(L / .55))
    def P(i, j):
        w, h = prof[j]; q = a + e * (L * i / nL) + s_ * w + Vector((0, h, 0))
        if 0 < i < nL and h > .05: q += (s_ * -math.copysign(1, w) * .5 + Vector((0, -.4 if h > 1.4 else 0, 0))) * (.05 + .07 * noise.noise(q * 2.1))
        return q
    u = [0]
    for j in range(1, len(prof)): u.append(u[-1] + math.dist(prof[j], prof[j - 1]))
    for i in range(nL):
        for j in range(len(prof) - 1):
            q = [P(i, j), P(i + 1, j), P(i + 1, j + 1), P(i, j + 1)]; uv = [(L * i / nL, u[j]), (L * (i + 1) / nL, u[j]), (L * (i + 1) / nL, u[j + 1]), (L * i / nL, u[j + 1])]
            c = sum(q, Vector()) / 4; ic_ = a + e * ((c - a).dot(e)) + Vector((0, 1.1, 0))
            if (q[1] - q[0]).cross(q[3] - q[0]).dot(ic_ - c) < 0: q.reverse(); uv.reverse()
            g = .55 + .35 * min(1, prof[j][1] / .5) - (.25 if prof[j][1] > 1.8 else 0)
            kl.yuz([tuple(k) for k in q], uv, [g] * 4, "tas_duvar", True)
    for i, yon in ((0, -1), (nL, 1)):     # kemer ile dikdortgen kapi boslugu arasindaki koseler
        for j in range(3, len(prof) - 4):
            q = [P(i, j), P(i, j + 1)]; q += [Vector((k.x, KY + 2.24, k.z)) for k in reversed(q)]; uv = [((k - a).dot(s_), k.y - KY) for k in q]
            if (q[1] - q[0]).cross(q[3] - q[0]).dot(e * yon) < 0: q.reverse(); uv.reverse()
            kl.yuz([tuple(k) for k in q], uv, [.5] * 4, "tas_duvar"); kl.yuz([tuple(k) for k in reversed(q)], uv[::-1], [.5] * 4, "tas_duvar")
    for w in (-1, 1):
        o = (a + b) / 2 + s_ * w * (r + .15); hx, hz = abs(e.x) * L / 2 + abs(s_.x) * .15, abs(e.z) * L / 2 + abs(s_.z) * .15
        carp(o.x - hx, KY, o.z - hz, o.x + hx, KY + 2.4, o.z + hz, "tas", "tunel")
    hx, hz = abs(e.x) * L / 2 + abs(s_.x) * r, abs(e.z) * L / 2 + abs(s_.z) * r; o = (a + b) / 2
    kl.levha((o.x - hx, KY, o.z - hz), (2 * hx, 0, 0), (0, 0, 2 * hz), "toprak_zemin", (0, 1, 0), .55, lambda p: .75)
    carp(o.x - hx, KY - .3, o.z - hz, o.x + hx, KY, o.z + hz, "toprak", "zemin"); carp(o.x - hx, KY + 2.2, o.z - hz, o.x + hx, KY + 2.5, o.z + hz, "tas", "tavan")
    k = 1.4
    while k < L - .8:     # ahsap iksa
        c = a + e * k
        for w in (-1, 1):
            q = c + s_ * w * (r - .09); kl.kutu(q.x - .06, KY, q.z - .06, q.x + .06, KY + 1.72, q.z + .06, "ahsap_kiris", .015, golge=.8)
        hx, hz = abs(e.x) * .07 + abs(s_.x) * (r - .02), abs(e.z) * .07 + abs(s_.z) * (r - .02)
        kl.kutu(c.x - hx, KY + 1.72, c.z - hz, c.x + hx, KY + 1.88, c.z + hz, "ahsap_kiris", .015, golge=.8); k += 2.6

def oda_kutu(cx, cz, r, acik, h=2.4):
    """tunel dugum odasi; acik: 'k','g','b','d' kenarlari"""
    g = oda_golge(cx - r, cz - r, cx + r, cz + r, KY, KY + h, .5); b = [(0, TW, KY, KY + 2.2)]
    for ken, eks, c, m0 in (("k", "z", cz - r, cx), ("g", "z", cz + r, cx), ("b", "x", cx - r, cz), ("d", "x", cx + r, cz)):
        yon = 1 if ken in "kb" else -1
        duvar(kl, eks, c - yon * .1, m0 - r, m0 + r, KY, KY + h, .2, "tas_duvar" if yon < 0 else None, "tas_duvar" if yon > 0 else None,
              [(m0, TW, KY, KY + 2.2)] if ken in acik else [], g, g, ustmat="tas_duvar", tip="tas")
    doseme(kl, cx - r, cz - r, cx + r, cz + r, KY, "toprak_zemin", 1, [], g); doseme(kl, cx - r, cz - r, cx + r, cz + r, KY + h, "tas_duvar", -1, [], lambda p: .5)
    carp(cx - r, KY - .3, cz - r, cx + r, KY, cz + r, "toprak", "zemin"); carp(cx - r, KY + h, cz - r, cx + r, KY + h + .2, cz + r, "tas", "tavan")

tonoz(-8.2, TX, -15.8, TX); oda_kutu(-17, TX, 1.2, "dk"); tonoz(-17, TX - 1.2, -17, -8.3); oda_kutu(-17, -9.5, 1.2, "gb"); tonoz(-18.2, -9.5, -32.6, -9.5)
# ================================================================== AHIR
ah = Orgu("ahir"); ax0, az0, ax1, az1, AY = -42, -14, -32, -5, 3.0
AD = (-37.5, -33.4, -10.25, -8.75)   # dosemedeki tunel cikisi
merdiven(kl, "x", -33.5, -1, -10.2, -8.8, KY, 0, 15, .2714, "ahsap_kiris", "tas_duvar")
kl.levha((-37.5, KY, -10.25), (4.9, 0, 0), (0, 2.8, 0), "tas_duvar", (0, 0, 1), .5, lambda p: .7); kl.levha((-37.5, KY, -8.75), (4.9, 0, 0), (0, 2.8, 0), "tas_duvar", (0, 0, -1), .5, lambda p: .7)
kl.levha((-37.5, KY, -10.25), (0, 0, 1.5), (0, 2.8, 0), "tas_duvar", (1, 0, 0), .5, lambda p: .7)
kl.levha((-33.4, -.35, -10.25), (0, 0, 1.5), (0, .35, 0), "ahsap_kiris", (-1, 0, 0), .5, lambda p: .7); kl.levha((-33.4, KY + 2.2, -10.25), (0, 0, 1.5), (0, .25, 0), "tas_duvar", (-1, 0, 0), .5, lambda p: .6)
doseme(kl, -33.5, -10.25, -32.6, -8.75, KY, "toprak_zemin", 1); carp(-33.6, KY - .3, -10.4, -32.5, KY, -8.6, "toprak", "zemin"); doseme(kl, -33.4, -10.25, -32.6, -8.75, KY + 2.2, "tas_duvar", -1)
carp(-37.7, KY, -10.45, -32.6, 0, -10.25, "tas"); carp(-37.7, KY, -8.75, -32.6, 0, -8.55, "tas"); carp(-37.7, KY, -10.4, -37.5, -.01, -8.6, "tas")
gA = oda_golge(ax0, az0, ax1, az1, 0, 4.5, .5); AK = (-7.0, 1.7, 0, 2.3)
for y0, y1, m, tip in ((0, 1.1, "tas_duvar", "tas"), (1.1, AY, "duvar_ahsap", "ahsap")):
    k = [AK] if y0 == 0 else [(AK[0], AK[1], 1.1, 2.3)]
    duvar(ah, "x", ax1, az0, az1, y0, y1, .3, m, m, k, gA, dgolge, tip=tip); duvar(ah, "x", ax0, az0, az1, y0, y1, .3, m, m, [], dgolge, gA, tip=tip)
    duvar(ah, "z", az1, ax0, ax1, y0, y1, .3, m, m, [], gA, dgolge, tip=tip); duvar(ah, "z", az0, ax0, ax1, y0, y1, .3, m, m, [], dgolge, gA, tip=tip)
def ah_kabartma():
    """dis cephe: tahta birlesim citalari, kose direkleri, kusak ve kapi sovesi; gece uzaktan duz kutu gorunmesin"""
    D = .15; r_ = random.Random(4); cita = lambda *k: ah.kutu(*k, "ahsap_kiris", .008, golge=.85)
    h = lambda z: AY + (RY_ - AY) * (1 - abs(z - (az0 + az1) / 2) / 4.75); RY_ = 5.6
    for x, s in ((ax1 + D, 1), (ax0 - D, -1)):
        z = az0 + .1
        while z < az1:
            if not (s > 0 and AK[0] - .95 < z < AK[0] + .95): cita(min(x, x + s * .035), 1.12, z - .028, max(x, x + s * .035), h(z) - .12, z + .028)
            elif h(z) > 2.5: cita(min(x, x + s * .035), 2.42, z - .028, max(x, x + s * .035), h(z) - .12, z + .028)
            z += .42 + r_.uniform(-.03, .03)
        for z in (az0 - .02, az1 + .02): cita(min(x, x + s * .06), 0, z - .1, max(x, x + s * .06), AY - .05, z + .1)
        cita(min(x, x + s * .06), AY - .1, az0 - .1, max(x, x + s * .06), AY + .08, az1 + .1); cita(min(x, x + s * .07), 1.02, az0 - .1, max(x, x + s * .07), 1.14, (AK[0] - .95) if s > 0 else az1 + .1)
        if s > 0: cita(x, 1.02, AK[0] + .95, x + .07, 1.14, az1 + .1); cita(x, 0, AK[0] - .97, x + .07, 2.36, AK[0] - .85); cita(x, 0, AK[0] + .85, x + .07, 2.36, AK[0] + .97); cita(x, 2.32, AK[0] - 1.05, x + .09, 2.46, AK[0] + 1.05)
    for z, s in ((az1 + D, 1), (az0 - D, -1)):
        x = ax0 + .1
        while x < ax1: cita(x - .028, 1.12, min(z, z + s * .035), x + .028, AY - .1, max(z, z + s * .035)); x += .42 + r_.uniform(-.03, .03)
        cita(ax0 - .1, 1.02, min(z, z + s * .07), ax1 + .1, 1.14, max(z, z + s * .07))
import random
ah_kabartma()
kapi(ah, "ahir", "x", ax1, AK[0], AK[1], AK[3], 0, .3, "ahir", mentese=1, ac=1, kilit="")
doseme(ah, ax0, az0, ax1, az1, 0, "saman", 1, [AD], oda_golge(ax0, az0, ax1, az1, -20, 20, .5))
for A0, A1, Z0, Z1 in parcala(ax0 - .2, ax1 + .2, az0 - .2, az1 + .2, [AD]): carp(A0, -.35, Z0, A1, 0, Z1, "toprak", "zemin")
ah.kutu(AD[0] - .1, -.02, AD[2] - .1, AD[1] + .1, .05, AD[2], "ahsap_kiris", .01); ah.kutu(AD[0] - .1, -.02, AD[3], AD[1] + .1, .05, AD[3] + .1, "ahsap_kiris", .01)
zc = (az0 + az1) / 2; RY = 5.6
for m, k in (("cati", .05), ("kar", .28)):
    y = AY + (.05 if m == "kar" else 0)
    for s_ in (-1, 1): cati_yuz(ah, ((ax0 - .6, y - .32, zc + s_ * 5.1), (ax1 + .6, y - .32, zc + s_ * 5.1), (ax1 + .6, y + RY - AY, zc), (ax0 - .6, y + RY - AY, zc)), m, k)
for x, s_ in ((ax0, -1), (ax1, 1)):
    for t, yon in ((s_ * .15, s_), (-s_ * .15, -s_)):
        for i in range(18):
            z0, z1 = az0 + 9 * i / 18, az0 + 9 * (i + 1) / 18; h = lambda z: AY + (RY - AY) * (1 - abs(z - zc) / 4.75)
            p = [(x + t, AY, z0), (x + t, AY, z1), (x + t, h(z1), z1), (x + t, h(z0), z0)]
            if yon > 0: p.reverse()
            ah.yuz(p, [(q[2], q[1]) for q in p], [.6] * 4, "duvar_ahsap")
for x in (-40.6, -38.0, -35.4, -33.2):   # makaslar ve direkler
    ah.kutu(x - .09, AY - .22, az0 + .15, x + .09, AY, az1 - .15, "ahsap_kiris", .02); ah.kutu(x - .07, AY, zc - .07, x + .07, RY - .1, zc + .07, "ahsap_kiris", .02)
    for s_ in (-1, 1):
        a, b = Vector((x, AY, zc + s_ * 4.3)), Vector((x, RY - .15, zc)); n = 8
        L = (b - a).length; ang = math.atan2(b.y - a.y, abs(b.z - a.z)); o = (a + b) / 2
        ah.kutu(x - .06, o.y - .08, o.z - L / 2, x + .06, o.y + .08, o.z + L / 2, "ahsap_kiris", .015, don=("X", s_ * ang, None))
for x, z in ((-40.6, -11.6), (-38.0, -11.6), (-35.4, -11.6), (-40.6, -7.4), (-38.0, -7.4)):
    ah.kutu(x - .1, 0, z - .1, x + .1, AY - .2, z + .1, "ahsap_kiris", .02); carp(x - .1, 0, z - .1, x + .1, AY, z + .1, "ahsap", "direk")

# ================================================================== KAPI KANATLARI
def demir(o, x0, y0, z0, x1, y1, z1, p=.003): o.kutu(x0, y0, z0, x1, y1, z1, "metal_pasli", p)
def kol(o, x, y, d):
    for s_ in (-1, 1):
        t = s_ * d / 2
        demir(o, x - .022, y - .10, t, x + .022, y + .10, t + s_ * .006); o.silindir((x, y + .03, t), (x, y + .03, t + s_ * .055), .010, .010, "metal_pasli", 10)
        o.silindir((x + .012, y + .03, t + s_ * .05), (x - .115, y + .022, t + s_ * .05), .011, .008, "metal_pasli", 10)
        o.kutu(x - .006, y - .075, t + s_ * .0061, x + .006, y - .045, t + s_ * .0068, "siyah", 0)
def kanat_ic():      # +x yonunde uzanir, mentese x=0
    o = Orgu("kapi_ic"); w, h, d = KAPI_G - .012, KAPI_H - .02, .042
    st = .11
    for x0, x1 in ((0, st), (w - st, w), (w / 2 - .045, w / 2 + .045)): o.kutu(x0 + .004, .008, -d / 2, x1, h, d / 2, "kapi_ahsap", .005, golge=random.uniform(.85, 1))
    for y0, y1 in ((.008, .20), (.92, 1.07), (h - .12, h)): o.kutu(st, y0, -d / 2 + .001, w - st, y1, d / 2 - .001, "kapi_ahsap", .005, golge=random.uniform(.85, 1))
    for x0, x1 in ((st, w / 2 - .045), (w / 2 + .045, w - st)):
        for y0, y1 in ((.20, .92), (1.07, h - .12)):
            o.kutu(x0 - .004, y0 - .004, -.009, x1 + .004, y1 + .004, .009, "kapi_ahsap", 0, golge=.75); o.kutu(x0 + .035, y0 + .035, -.016, x1 - .035, y1 - .035, .016, "kapi_ahsap", .012, golge=.95)
    kol(o, w - .06, 1.0, d)
    for y in (.25, h - .25): o.silindir((.0, y - .05, d / 2 + .004), (.0, y + .05, d / 2 + .004), .008, .008, "metal_pasli", 8)
    return o
def kanat_tahta(ad, w, h, d, n, capraz=True, gozetleme=False, golge=.8):
    o = Orgu(ad); gw = w / n
    for i in range(n):
        g = random.uniform(golge - .15, golge + .12)
        if gozetleme and i == n // 2:   # gozetleme deligi: kucuk kare bosluk
            o.kutu(gw * i + .0015, .01, -d / 2, gw * (i + 1) - .0015, 1.50, d / 2, "kapi_ahsap", .006, golge=g); o.kutu(gw * i + .0015, 1.56, -d / 2, gw * (i + 1) - .0015, h, d / 2, "kapi_ahsap", .006, golge=g)
            o.kutu(gw * i + .0015, 1.50, -d / 2, gw * (i + .5) - .03, 1.56, d / 2, "kapi_ahsap", 0, golge=g); o.kutu(gw * (i + .5) + .03, 1.50, -d / 2, gw * (i + 1) - .0015, 1.56, d / 2, "kapi_ahsap", 0, golge=g)
        else: o.kutu(gw * i + .0015, .01, -d / 2, gw * (i + 1) - .0015, h - random.uniform(0, .006), d / 2, "kapi_ahsap", .006, golge=g)
    for y in (.28, h - .36):
        for s_ in (-1, 1): o.kutu(.03, y, s_ * d / 2, w - .03, y + .12, s_ * (d / 2 + .022), "ahsap_kiris", .006)
    if capraz:
        L = math.hypot(w - .1, h - .76); a = math.atan2(h - .76, w - .1)
        o.kutu(w / 2 - L / 2, h / 2 - .02 - .05, d / 2, w / 2 + L / 2, h / 2 - .02 + .05, d / 2 + .02, "ahsap_kiris", .006, don=("Z", a, None))
    for y in (.34, h - .30):   # demir menteseler
        for s_ in (-1, 1): demir(o, 0, y - .02, s_ * (d / 2 + .022), w * .62, y + .02, s_ * (d / 2 + .028))
    for yy in (.34, h - .30):
        for k in range(4):
            for s_ in (-1, 1): o.silindir((.08 + k * w * .16, yy, s_ * (d / 2 + .027)), (.08 + k * w * .16, yy, s_ * (d / 2 + .034)), .009, .005, "metal_pasli", 8)
    return o
def surgu():
    o = Orgu("surgu"); o.silindir((-.17, 0, 0), (.17, 0, 0), .014, .014, "metal_pasli", 12); o.silindir((.10, 0, 0), (.10, .0, .055), .009, .009, "metal_pasli", 10); o.silindir((.10, 0, .05), (.10, 0, .07), .014, .014, "metal_pasli", 10)
    return o

# ================================================================== DISA AKTAR
def aktar(ad, orgular):
    bpy.ops.object.select_all(action="DESELECT")
    ucg = 0
    for o in orgular:
        ob = o.nesne(); ob.select_set(True); ucg += sum(len(p.vertices) - 2 for p in ob.data.polygons)
    bpy.ops.export_scene.gltf(filepath=str(CIKTI / f"{ad}.glb"), export_format="GLB", use_selection=True, export_yup=True, export_apply=True,
                              export_materials="EXPORT", export_vertex_color="ACTIVE", export_all_vertex_colors=True, export_active_vertex_color_when_no_material=True)
    print(f"[ev] {ad}: {ucg} ucgen")
    bpy.ops.object.select_all(action="SELECT"); bpy.ops.object.delete()

bpy.ops.object.select_all(action="SELECT"); bpy.ops.object.delete()
aktar("ev_ic", [ic]); aktar("ev_cam", [cam, cam_m]); aktar("ev_dis", [dis]); aktar("kiler", [kl]); aktar("ahir", [ah])
aktar("kapi_ic", [kanat_ic()])
kon = kanat_tahta("kapi_on", 1.088, 2.13, .06, 7, gozetleme=True); kol(kon, 1.088 - .09, 1.0, .06); aktar("kapi_on", [kon])
kar = kanat_tahta("kapi_arka", .968, KAPI_H - .02, .05, 6); kol(kar, .968 - .09, 1.0, .05); aktar("kapi_arka", [kar])
kti = kanat_tahta("kapi_tahta", .828, 1.98, .04, 6); kol(kti, .828 - .08, 1.0, .04); aktar("kapi_tahta", [kti])
aktar("kapi_tunel", [kanat_tahta("kapi_tunel", 1.288, 1.98, .05, 8)])
aktar("kapi_ahir", [kanat_tahta("kapi_ahir", 1.688, 2.28, .05, 10, golge=.7)]); aktar("surgu", [surgu()])
(KOK / "proje/veri/ev.json").write_text(json.dumps(dict(carpisma=CARPISMA, rampa=RAMPA, korkuluk=KORKULUK_EGIK, kapilar=KAPILAR, pencereler=PENCERELER), ensure_ascii=False, indent=0), "utf-8")
print("[ev] carpisma", len(CARPISMA), "kapi", len(KAPILAR), "pencere", len(PENCERELER))
