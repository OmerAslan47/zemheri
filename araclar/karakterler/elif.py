"""ELIF -> elif.glb. Args after --: model anim render=turn|anim:frac,..."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ortak import *

HEIGHT = 1.27
BLEND = SCRATCH + "/elif.blend"
V = Vector


def loft(name, rings, sides=36, cap=(True, True), power=2.3):
    """rings: list of (centre(x,y,z), rx, ry_front, ry_back): horizontal super-ellipses."""
    verts, faces = [], []
    for c, rx, rf, rb in rings:
        for s in range(sides):
            t = 2 * math.pi * s / sides
            ct, st = math.cos(t), math.sin(t)
            ex = math.copysign(abs(ct) ** (2 / power), ct) * rx
            ey = math.copysign(abs(st) ** (2 / power), st) * (rb if st > 0 else rf)
            verts.append((c[0] + ex, c[1] + ey, c[2]))
    n = len(rings)
    for i in range(n - 1):
        for s in range(sides):
            s2 = (s + 1) % sides
            faces.append((i * sides + s, i * sides + s2, (i + 1) * sides + s2, (i + 1) * sides + s))
    if cap[0]:
        faces.append(tuple(range(sides))[::-1])
    if cap[1]:
        faces.append(tuple((n - 1) * sides + s for s in range(sides)))
    return new_object(name, verts, faces)


def limb_tube(name, pts, radii, sides=20, steps=6):
    P, Rr = [], []
    for i in range(len(pts) - 1):
        for k in range(steps):
            t = k / steps
            P.append(V(pts[i]).lerp(V(pts[i + 1]), t))
            Rr.append(radii[i] + (radii[i + 1] - radii[i]) * t)
    P.append(V(pts[-1]))
    Rr.append(radii[-1])
    return tube(name, P, Rr, sides)


def build():
    clear()
    targets = [("head/head-round", 0.35), ("head/head-scale-vert-decr", 0.1),
               ("eyes/l-eye-scale-incr", 0.25), ("eyes/r-eye-scale-incr", 0.25),
               ("cheek/l-cheek-volume-incr", 0.25), ("cheek/r-cheek-volume-incr", 0.25),
               ("nose/nose-scale-vert-decr", 0.3), ("mouth/mouth-angles-down", 0.15),
               ("mouth/mouth-upperlip-volume-decr", 0.8), ("mouth/mouth-lowerlip-volume-decr", 0.9),
               ("mouth/mouth-scale-vert-decr", 0.35), ("mouth/mouth-scale-depth-decr", 0.25),
               ("eyes/l-eye-height2-incr", 0.45), ("eyes/r-eye-height2-incr", 0.45)]
    o, rig = make_human(dict(gender=0.0, age=0.135, muscle=0.45, weight=0.45, height=0.5, proportions=0.55,
                             race=dict(caucasian=0.85, asian=0.1, african=0.05)), targets)
    body_mask = group_weights(o, "body") > 0.5
    co = coords(o)
    k = HEIGHT / (co[body_mask][:, 2].max() - co[body_mask][:, 2].min())
    transform_all([o], rig, Matrix.Scale(k, 4))
    co = coords(o)
    B = {b.name: (np.array(b.head_local), np.array(b.tail_local)) for b in rig.data.bones}
    mouth = joint(o, "joint-mouth", co)
    eyes = [joint(o, f"joint-{s}-eye", co) for s in "lr"]
    eyer = np.linalg.norm(co[group_weights(o, "helper-l-eye") > 0.5] - eyes[0], axis=1).mean()
    lash = []
    for s in "lr":
        g = group_weights(o, f"helper-{s}-eyelashes-1") + group_weights(o, f"helper-{s}-eyelashes-2") > 0.5
        lash.append(co[g])
    delete_verts(o, body_mask)
    W, names = all_weights(o, rig)
    co = coords(o)
    nrm = normals(o)
    bi = {n: i for i, n in enumerate(names)}
    armw = sum(W[:, i] for i, n in enumerate(names) if any(n.startswith(p) for p in ("upperarm", "lowerarm", "hand", "thumb") + FINGERS))
    headw = W[:, bi["head"]] + W[:, bi["neck_01"]]
    body_co, body_W = co.copy(), W.copy()
    print("eyes", eyes, "mouth", mouth, "eyer", eyer)

    def section(z, dz=0.012):
        m = (np.abs(co[:, 2] - z) < dz) & (armw < 0.2) & (headw < 0.9)
        p = co[m]
        return np.abs(p[:, 0]).max(), p[:, 1].min(), p[:, 1].max()

    neck = B["neck_01"][0]
    hipz = B["thigh_l"][0][2]
    kneez = B["calf_l"][0][2]
    should = B["upperarm_l"][0]

    # ---------------- coat: torso + skirt + sleeves, fused
    zs = np.linspace(hipz - 0.02, should[2] - 0.01, 12)
    rings = []
    for z in zs:
        hx, y0, y1 = section(z)
        cy = (y0 + y1) / 2
        hx = min(hx, abs(should[0]) * 0.93)
        rings.append(((0, cy, z), hx + 0.022, cy - y0 + 0.022, y1 - cy + 0.022))
    cy0 = rings[0][0][1]
    hx0, rf0, rb0 = rings[0][1], rings[0][2], rings[0][3]
    skirt = []
    for t in np.linspace(1, 0.12, 8):
        z = hipz - 0.02 - (hipz - 0.02 - (kneez - 0.005)) * t
        skirt.append(((0, cy0, z), hx0 + 0.052 * t, rf0 + 0.04 * t, rb0 + 0.04 * t))
    top = [((0, neck[1] - 0.002, should[2] + 0.022), abs(should[0]) * 0.86, 0.062, 0.062),
           ((0, neck[1], neck[2] + 0.004), 0.072, 0.056, 0.058),
           ((0, neck[1], neck[2] + 0.028), 0.047, 0.046, 0.048)]
    parts = [loft("coat", skirt + rings + top)]
    for s in "lr":
        a, b, c = B[f"upperarm_{s}"][0], B[f"lowerarm_{s}"][0], B[f"hand_{s}"][0]
        wr = c + (c - b) * 0.02
        parts.append(limb_tube("slv", [a + (np.array([0, 0, -0.008])), b, wr], [0.052, 0.040, 0.035]))
        parts.append(ellipsoid("sh", a + np.array([-0.012 * np.sign(a[0]), 0, -0.006]), (0.053, 0.05, 0.05)))
    coat = remesh(join(parts), 0.0055, 5)
    hem = min(r[0][2] for r in skirt)
    # open the hem
    bm = bmesh.new()
    bm.from_mesh(coat.data)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_center_median().z < hem + 0.012 and f.normal.z < -0.6], context='FACES')
    bm.to_mesh(coat.data)
    bm.free()
    m = coat.modifiers.new("d", 'DECIMATE')
    m.ratio = min(1.0, 9000 / tri_count(coat))
    apply_mod(coat, m)
    coat.name = "palto"

    # ---------------- collar, buttons, placket, pockets
    tree = bvh_of(coat)

    def on_front(x, z, off=0.004):
        hit = tree.ray_cast(V((x, -1, z)), V((0, 1, 0)))
        if hit[0] is None:
            hit = tree.find_nearest(V((x, -0.2, z)))
        return hit[0] + hit[1] * off
    zc = [hem + 0.02 + i * (neck[2] - 0.03 - hem - 0.02) / 30 for i in range(31)]
    placket = tube("placket", [on_front(0.012, z, 0.0015) for z in zc], [(0.011, 0.0028)] * len(zc), sides=8)
    buttons = []
    for z in (neck[2] - 0.055, neck[2] - 0.125, neck[2] - 0.195, neck[2] - 0.265):
        b = ellipsoid("btn", on_front(0.006, z, 0.008), (0.012, 0.005, 0.012), 14, 8)
        buttons.append(b)
    flaps = []
    for sx in (-1, 1):
        zf = hipz - 0.01
        flaps.append(tube("flap", [on_front(sx * x, zf - 0.004 * sx * 0, 0.002) for x in np.linspace(0.05, 0.115, 7)],
                          [(0.003, 0.009)] * 7, sides=8))

    # ---------------- trousers
    parts = []
    for s in "lr":
        a, b, c = B[f"thigh_{s}"][0], B[f"calf_{s}"][0], B[f"foot_{s}"][0]
        parts.append(limb_tube("leg", [a * np.array([0.85, 1, 1]), b, c + np.array([0, 0, 0.035])], [0.05, 0.043, 0.036]))
    parts.append(ellipsoid("seat", (0, cy0, hipz + 0.01), (hx0 * 0.72, rf0 * 0.72, 0.05)))
    trousers = remesh(join(parts), 0.006, 3, 2600)
    trousers.name = "pantolon"
    tc_ = coords(trousers)
    lim = np.where(tc_[:, 2] > hipz - 0.16, hx0 * 0.82, 10.0)
    tc_[:, 0] = np.clip(tc_[:, 0], -lim, lim)
    set_coords(trousers, tc_)

    # ---------------- boots
    boots = []
    for s in "lr":
        ank, ball = B[f"foot_{s}"][0], B[f"ball_{s}"][0]
        d = V(ball - ank)
        d.z = 0
        d.normalize()
        parts = [limb_tube("sh", [ank + np.array([0, 0, 0.085]), ank + np.array([0, 0, -0.005])], [0.042, 0.043], steps=4),
                 limb_tube("ft", [V(ank) + V((0, 0.012, -ank[2] + 0.03)), V((ball[0], ball[1], 0.03)) + d * 0.035], [0.040, 0.036], steps=5),
                 ellipsoid("heel", (ank[0], ank[1] + 0.008, 0.032), (0.042, 0.045, 0.034))]
        bt = remesh(join(parts), 0.0045, 3, 1100)
        c = coords(bt)
        c[:, 2] = np.maximum(c[:, 2], 0.0)
        set_coords(bt, c)
        cuff = tube("cuff", [V(ank) + V((0.046 * math.cos(t), 0.046 * math.sin(t), 0.08)) for t in np.linspace(0, 2 * math.pi, 25)],
                    [0.007] * 25, sides=8, cap=False)
        sole = loft("sole", [((ank[0] + d.x * 0.045, ank[1] + d.y * 0.045, z), 0.043, 0.092, 0.07) for z in (0.0, 0.014)], 24, power=2.6)
        boots.append((s, bt, cuff, sole))

    # ---------------- mittens
    mitts = []
    for s in "lr":
        hand = B[f"hand_{s}"][0]
        mid = B[f"middle_02_{s}"][0]
        tip = B[f"middle_03_{s}"][1]
        d = V(tip - hand).normalized()
        side = V(B[f"index_01_{s}"][0] - B[f"pinky_01_{s}"][0])
        side = (side - d * side.dot(d)).normalized()
        nn = d.cross(side).normalized()
        L = (V(tip) - V(hand)).length
        seq = [(0.0, 0.022, 0.017), (0.3, 0.033, 0.018), (0.6, 0.036, 0.017), (0.85, 0.030, 0.015), (1.0, 0.017, 0.011), (1.04, 0.004, 0.003)]
        pts = [V(hand) + d * (L * t) for t, _, _ in seq]
        sides_n = 18
        verts, faces = [], []
        for (t, a, b), p in zip(seq, pts):
            for i in range(sides_n):
                an = 2 * math.pi * i / sides_n
                verts.append(p + side * math.cos(an) * a + nn * math.sin(an) * b)
        for r in range(len(seq) - 1):
            for i in range(sides_n):
                j = (i + 1) % sides_n
                faces.append((r * sides_n + i, r * sides_n + j, (r + 1) * sides_n + j, (r + 1) * sides_n + i))
        faces.append(tuple(range(sides_n))[::-1])
        faces.append(tuple((len(seq) - 1) * sides_n + i for i in range(sides_n)))
        palm = new_object("mp", verts, faces)
        th = limb_tube("th", [V(B[f"thumb_01_{s}"][0]), V(B[f"thumb_02_{s}"][0]) + side * 0.006, V(B[f"thumb_03_{s}"][1]) + side * 0.004],
                       [0.017, 0.015, 0.011], sides=12, steps=4)
        mt = remesh(join([palm, th]), 0.003, 3, 1100)
        cuff = limb_tube("mc", [V(hand) - d * 0.035, V(hand) + d * 0.012], [0.0355, 0.031], sides=20, steps=3)
        mitts.append((s, mt, cuff))

    # ---------------- head accessories
    head_c = co[headw > 0.9]
    top_z = co[:, 2].max()
    hy = (co[(co[:, 2] > top_z - 0.08)][:, 1].min() + co[(co[:, 2] > top_z - 0.08)][:, 1].max()) / 2
    brow_z = eyes[0][2] + 0.022
    hat = o.copy()
    hat.data = o.data.copy()
    hat.name = "bere"
    bpy.context.collection.objects.link(hat)
    front_y = co[(np.abs(co[:, 2] - brow_z) < 0.01) & (np.abs(co[:, 0]) < 0.02)][:, 1].min()
    # slanted rim: high on the forehead, low at the nape
    rim = lambda y: brow_z + 0.026 - 0.075 * np.clip((y - front_y) / 0.15, 0, 1)
    keep = (co[:, 2] > rim(co[:, 1])) & (headw > 0.5)
    delete_verts(hat, keep)
    hc = coords(hat)
    hn = normals(hat)
    hgt = np.clip((hc[:, 2] - rim(hc[:, 1])) / (top_z - rim(hc[:, 1]) + 1e-6), 0, 1)
    hc = hc + hn * (0.011 + 0.006 * smoothstep(0.3, 1, hgt))[:, None]
    set_coords(hat, hc)
    sm = hat.modifiers.new("s", 'SMOOTH')
    sm.iterations = 6
    sm.factor = 0.5
    apply_mod(hat, sm)
    for p in hat.data.polygons:
        p.use_smooth = True
    hc2 = coords(hat)
    near = hc2[hc2[:, 2] < rim(hc2[:, 1]) + 0.03]
    ang = np.arctan2(near[:, 0], -(near[:, 1] - hy))
    rad = np.hypot(near[:, 0], near[:, 1] - hy)
    ts = np.linspace(-math.pi, math.pi, 64, endpoint=False)
    rr = np.array([rad[np.abs(np.angle(np.exp(1j * (ang - t)))) < 0.2].max() for t in ts])
    for _ in range(6):
        rr = (np.roll(rr, 1) + rr * 2 + np.roll(rr, -1)) / 4
    ring = [V((math.sin(t) * (r + 0.001), hy - math.cos(t) * (r + 0.001), float(rim(hy - math.cos(t) * r)) + 0.011)) for t, r in zip(ts, rr)]
    # closed loop, seam at the back
    brim = tube("brim", ring + ring[:2], [(0.008, 0.016)] * (len(ring) + 2), sides=12, cap=False)
    pom = ellipsoid("pom", (0, hy + 0.012, hc[:, 2].max() + 0.026), (0.036, 0.036, 0.034), 28, 20)
    pc = coords(pom)
    pn = normals(pom)
    set_coords(pom, pc + pn * ((fbm(pc, 160, 3, 4) - 0.5) * 0.022)[:, None])

    # scarf: wrapped twice around the neck, one end hanging in front
    ct = bvh_of(coat)
    nk = V(neck)

    def ring_pts(z, rx, ry, phase, amp):
        return [V((rx * math.sin(t), nk.y - 0.004 + ry * math.cos(t), z + amp * math.sin(t + phase))) for t in np.linspace(0, 2 * math.pi, 41)]
    sc_parts = [tube("sc1", ring_pts(nk.z + 0.012, 0.062, 0.058, 0.3, 0.008), [(0.019, 0.022)] * 41, sides=12, cap=False),
                tube("sc2", ring_pts(nk.z + 0.038, 0.054, 0.050, 2.4, 0.007), [(0.015, 0.018)] * 41, sides=12, cap=False)]
    end = [V((0.03, nk.y - 0.06, nk.z + 0.005))]
    for i in range(1, 9):
        z = nk.z - 0.033 * i
        hit = ct.ray_cast(V((0.038 + 0.002 * i, -1, z)), V((0, 1, 0)))
        end.append(hit[0] + V((0, -0.016, 0)) if hit[0] is not None else V((0.04, nk.y - 0.1, z)))
    sc_parts.append(tube("scend", end, [(0.028, 0.008)] * len(end), sides=12))
    scarf = join(sc_parts)
    scarf.name = "atki"

    # ---------------- face parts
    eye_obs = []
    for i, e in enumerate(eyes):
        eb = ellipsoid(f"eye{i}", (0, 0, 0), (eyer * 0.96,) * 3, 32, 20)
        uvl = eb.data.uv_layers.active.data
        c = coords(eb)
        for p in eb.data.polygons:
            for li in p.loop_indices:
                v = c[eb.data.loops[li].vertex_index]
                front = v[1] < 0
                r = math.hypot(v[0], v[2]) / eyer
                a = math.atan2(v[2], v[0])
                rr = r * 0.5 if front else 0.5
                uvl[li].uv = (0.5 + rr * math.cos(a), 0.5 + rr * math.sin(a))
        set_coords(eb, c + e)
        eye_obs.append(eb)
    n = 512
    yy, xx = np.mgrid[0:n, 0:n] / n - 0.5
    r = np.hypot(xx, yy)
    a = np.arctan2(yy, xx)
    P = np.stack([xx, yy, np.zeros_like(xx)], -1)
    col = np.ones((n, n, 3)) * np.array([0.72, 0.68, 0.65])
    col = lerp(col, np.array([0.62, 0.42, 0.38]), smoothstep(0.3, 0.48, r))
    iris = 0.25
    ic = lerp(np.ones((n, n, 3)) * np.array([0.20, 0.11, 0.05]), np.array([0.42, 0.26, 0.11]),
              smoothstep(0.45, 0.7, fbm(np.stack([np.cos(a) * 3, np.sin(a) * 3, r * 9], -1), 3, 3, 2)))
    ic = lerp(ic, np.array([0.06, 0.03, 0.02]), smoothstep(iris * 0.75, iris, r))
    col = lerp(col, ic, smoothstep(iris + 0.008, iris - 0.008, r))
    col = lerp(col, np.array([0.008, 0.006, 0.006]), smoothstep(0.112, 0.098, r))
    eye_img = save_png("elif_goz", col)
    em = material("elif_goz", eye_img, roughness=0.06)
    for eb in eye_obs:
        set_mat(eb, em)
    lash_m = material("elif_kirpik", color=(0.045, 0.022, 0.014), roughness=0.6)
    brow_obs = []
    ftree = bvh_of(o)
    for i, e in enumerate(eyes):
        ev = V(e)
        sx = 1 if ev.x > 0 else -1
        # upper lid margin: first skin hit around the eyeball
        pts = []
        for t in np.linspace(-1.0, 1.0, 9):
            x = ev.x + t * eyer * 0.93
            zz = ev.z - 0.004
            while zz < ev.z + 0.02:
                hit = ftree.ray_cast(V((x, -1, zz)), V((0, 1, 0)))
                if hit[0] is not None and hit[0].y < ev.y - math.sqrt(max(eyer**2 - (x - ev.x)**2 - (zz - ev.z)**2, 0)) * 0.96 - 0.0006:
                    break
                zz += 0.0005
            if hit[0] is not None:
                pts.append(hit[0] + V((0, -0.0008, 0)))
        if len(pts) > 3:
            for _ in range(3):
                pts = [pts[0]] + [(pts[j - 1] + pts[j] * 2 + pts[j + 1]) / 4 for j in range(1, len(pts) - 1)] + [pts[-1]]
            brow_obs.append(tube(f"lash{i}", pts, [0.0002] + [0.00055] * (len(pts) - 2) + [0.0002], sides=6))
            set_mat(brow_obs[-1], lash_m)

    # hair: bangs, side locks, braid
    rng = np.random.default_rng(3)
    htree = bvh_of(o)
    strips = []
    for x in np.linspace(-0.055, 0.055, 26):
        start = V((x, -1, float(rim(front_y)) + 0.01))
        hit = htree.ray_cast(start, V((0, 1, 0)))
        if hit[0] is None:
            continue
        p = hit[0] + V((0, -0.008, 0))
        pts = grow(htree, p, V((x * 3 + 0.25, -0.4, -0.6)), rng.uniform(0.028, 0.045), 5, stiff=0.6, jitter=0.03, rng=rng, lift=0.004)
        strips.append(lock_strip(htree, pts, rng.uniform(0.012, 0.018), 0.4))
    for sx in (-1, 1):
        for i in range(22):
            y = rng.uniform(front_y + 0.04, front_y + 0.11)
            z = float(rim(y)) + 0.012
            hit = htree.ray_cast(V((sx, y, z)), V((-sx, 0, 0)))
            if hit[0] is None:
                continue
            pts = grow(htree, hit[0] + V((sx * 0.012, 0, 0)), V((sx * 0.3, 0.05, -1)), rng.uniform(0.07, 0.14), 6, stiff=0.55, jitter=0.04, rng=rng, lift=0.011)
            # drop locks that the ear collision kicked sideways
            if any((b - a_).normalized().z > -0.6 for a_, b in zip(pts, pts[1:])):
                continue
            strips.append(lock_strip(htree, pts, rng.uniform(0.014, 0.022), 0.4))
    hair_img = strand_texture("elif_sac_doku", (0.155, 0.078, 0.038), (0.27, 0.15, 0.072), strands=150, seed=5)
    hair_m = material("elif_sac", hair_img, alpha_clip=True, roughness=0.42, spec=0.35)
    hair = cards("sac_tutam", strips, seed=4)
    set_mat(hair, hair_m)
    # braid from the nape down the back
    start = V((0, co[(np.abs(co[:, 2] - (eyes[0][2] - 0.04)) < 0.01) & (np.abs(co[:, 0]) < 0.02)][:, 1].max(), eyes[0][2] - 0.035))
    spine = [start]
    for i in range(1, 29):
        z = start.z - i * 0.0105
        hit = ct.ray_cast(V((0, 1, z)), V((0, -1, 0)))
        ytarget = (hit[0].y + 0.022) if hit[0] is not None else spine[-1].y
        spine.append(V((0, max(ytarget, spine[-1].y - 0.012) if z < nk.z + 0.05 else spine[-1].y + 0.001, z)))
    braid = []
    for k3 in range(3):
        pts, rads = [], []
        for i, p in enumerate(spine):
            t = i / (len(spine) - 1)
            ph = i * 0.85 + k3 * 2 * math.pi / 3
            sc_ = 1 - 0.45 * t
            pts.append(p + V((0.013 * math.sin(ph) * sc_, 0.006 * math.sin(2 * ph) * sc_, 0)))
            rads.append((0.012 * sc_, 0.010 * sc_))
        braid.append(tube("braid", pts, rads, sides=10, uv_scale=(1.0, 3.0)))
    tie = limb_tube("tie", [spine[-3], spine[-2]], [0.0115, 0.0105], sides=12, steps=2)
    for i in range(14):
        an = i / 14 * 6.28
        d = V((math.cos(an) * 0.22, math.sin(an) * 0.22, -1)).normalized()
        braid_end = [spine[-2] + d * 0.012 * j for j in range(5)]
        strips_end = lock_strip(htree, braid_end, 0.012, 0.3)
        c_ = cards("be", [strips_end], seed=i)
        set_mat(c_, hair_m)
        braid.append(c_)

    # ---------------- textures
    mid = co[(np.abs(co[:, 0]) < 0.004) & (np.abs(co[:, 2] - eyes[0][2] + 0.03) < 0.015)]
    nose_tip = mid[mid[:, 1].argmin()]

    def skin(P, N, m):
        col = np.broadcast_to(np.array([0.74, 0.535, 0.44]), P.shape).copy()
        col = lerp(col, np.array([0.80, 0.60, 0.50]), smoothstep(0.4, 0.65, fbm(P, 45, 4, 1)))
        col = lerp(col, np.array([0.68, 0.45, 0.40]), smoothstep(0.45, 0.7, fbm(P, 90, 3, 2)) * 0.6)
        cheek = 0
        for e in eyes:
            c = e + np.array([0.008 * np.sign(e[0]), -0.004, -0.036])
            cheek = np.maximum(cheek, smoothstep(0.036, 0.004, np.linalg.norm(P - c, axis=1)))
        col = lerp(col, np.array([0.76, 0.34, 0.31]), cheek * 0.55)
        tipn = nose_tip
        col = lerp(col, np.array([0.76, 0.36, 0.32]), smoothstep(0.022, 0.006, np.linalg.norm(P - tipn, axis=1)) * 0.5)
        lips = np.clip(m["lips"], 0, 1)
        col = lerp(col, np.array([0.66, 0.36, 0.34]), lips * 0.7)
        brow = 0
        for e in eyes:
            dx = (P[:, 0] - e[0]) * np.sign(e[0])
            bz = e[2] + 0.0165 - 7.0 * (dx - 0.003) ** 2
            b = smoothstep(0.0045, 0.001, np.abs(P[:, 2] - bz)) * smoothstep(0.022, 0.012, np.abs(dx - 0.002)) * (P[:, 1] < e[1] + 0.012)
            brow = np.maximum(brow, b)
        hairs = 0.55 + 0.45 * smoothstep(0.35, 0.65, vnoise(P * np.array([700, 700, 2200]), 1.0, 7))
        col = lerp(col, np.array([0.19, 0.11, 0.07]), brow * hairs * 0.8)
        ed = np.minimum(*[np.linalg.norm((P - e) * (1, 1, 1.25), axis=1) for e in eyes])
        col = lerp(col, np.array([0.55, 0.36, 0.34]), smoothstep(0.024, 0.014, ed) * 0.3)
        freck = smoothstep(0.73, 0.8, vnoise(P, 420, 13)) * smoothstep(0.05, 0.02, np.abs(P[:, 2] - eyes[0][2] + 0.028))
        col = lerp(col, np.array([0.56, 0.36, 0.26]), freck * 0.1)
        rough = 0.55 - 0.1 * lips + 0.1 * (fbm(P, 130, 2, 8) - 0.5)
        h = fbm(P, 420, 2, 9) * 0.00025 + lips * np.sin(P[:, 0] * 1900) * 0.00012
        return col, h, rough

    face_keep = (W[:, bi["head"]] + W[:, bi["neck_01"]]) > 0.35
    delete_verts(o, face_keep)
    attrs = {"lips": group_weights(o, "lips")}
    scale_uv_where(o, group_weights(o, "head") > 0.5, 2.5)
    pack_uv(o)
    alb, nor, rou = bake(o, "elif_ten", 1024, skin, attrs)
    set_mat(o, material("elif_ten", alb, nor, rou, spec=0.35))

    def cloth(base, kind, sheen=0.0):
        base = np.array(base)

        def f(P, N, m):
            col = np.broadcast_to(base, P.shape).copy()
            col = col * (0.82 + 0.36 * fbm(P, 30, 4, 21))[:, None]
            if kind == "wool":
                weave = (np.sin((P[:, 0] + P[:, 1] + P[:, 2]) * 1250) * np.sin((P[:, 0] + P[:, 1] - P[:, 2]) * 1250))
                col = col * (1 + 0.14 * (vnoise(P, 520, 3) - 0.5) * 2 + 0.05 * weave)[:, None]
                col = lerp(col, base * 1.9, smoothstep(0.76, 0.86, vnoise(P, 900, 5)) * 0.35)
                h = weave * 0.00022 + vnoise(P, 600, 4) * 0.0005 + (fbm(P, 22, 3, 6) - 0.5) * 0.006
                rough = np.full(len(P), 0.93)
            elif kind == "knit":
                r = np.hypot(P[:, 0], P[:, 1] - hy)
                ang = np.arctan2(P[:, 0], -(P[:, 1] - hy))
                rib = np.abs(np.sin(ang * 34))
                stitch = np.abs(np.sin(P[:, 2] * 820 + np.abs(((ang * 34 / math.pi) % 1) - 0.5) * 5))
                h = rib ** 0.5 * 0.0022 + stitch * 0.0008
                col = col * (0.72 + 0.22 * rib ** 0.5 + 0.12 * stitch)[:, None]
                rough = np.full(len(P), 0.95)
            elif kind == "leather":
                cr = smoothstep(0.1, 0.0, voronoi_edge(P, 150, 2))
                col = col * (1 - 0.35 * cr)[:, None]
                col = lerp(col, np.array([0.25, 0.2, 0.16]), smoothstep(0.6, 0.75, fbm(P, 60, 3, 33)) * 0.45)
                h = -cr * 0.0005 + (fbm(P, 30, 3, 34) - 0.5) * 0.004
                rough = 0.45 + 0.3 * fbm(P, 50, 3, 35)
            else:
                tw = np.sin((P[:, 2] + P[:, 0] * 0.8) * 1500)
                col = col * (1 + 0.1 * tw)[:, None]
                h = tw * 0.00015 + (fbm(P, 25, 3, 36) - 0.5) * 0.006
                rough = np.full(len(P), 0.88)
            return np.clip(col, 0, 1), h, rough
        return f

    def textured(obs, name, size, shader, uvs=True):
        ob = join(obs) if len(obs) > 1 else obs[0]
        if uvs:
            smart_uv(ob)
        a, n, r_ = bake(ob, name, size, shader)
        set_mat(ob, material(name, a, n, r_, spec=0.2, double=True))
        ob.name = name
        return ob

    coat_tex = textured([coat, placket] + flaps, "elif_palto", 2048, cloth((0.27, 0.022, 0.032), "wool"))
    hat_tex = textured([hat, brim, pom], "elif_bere", 1024, cloth((0.74, 0.68, 0.55), "knit"))
    scarf_tex = textured([scarf], "elif_atki", 1024, cloth((0.66, 0.58, 0.44), "wool"))
    trousers_tex = textured([trousers], "elif_pantolon", 512, cloth((0.045, 0.05, 0.075), "twill"))
    for s_, bt, _, _ in boots:
        textured([bt], f"elif_bot_{s_}", 512, cloth((0.085, 0.045, 0.027), "leather"))
    cuffs = [b[2] for b in boots]
    soles = [b[3] for b in boots]
    btn_m = material("elif_dugme", color=(0.035, 0.018, 0.012), roughness=0.25)
    for b in buttons:
        set_mat(b, btn_m)
    sole_m = material("elif_taban", color=(0.015, 0.013, 0.012), roughness=0.8)
    for s_ in soles:
        set_mat(s_, sole_m)
    for c in cuffs:
        set_mat(c, material("elif_bot_kurk", color=(0.33, 0.25, 0.17), roughness=1.0))
    tie_m = material("elif_toka", color=(0.3, 0.02, 0.02), roughness=0.6)
    set_mat(tie, tie_m)
    for b in braid[:3]:
        set_mat(b, bpy.data.materials.get("elif_orgu") or material("elif_orgu", color=(0.055, 0.022, 0.009), roughness=0.5, spec=0.25))

    # ---------------- snow layer (separate node so it can be toggled)
    def snow_from(src, zmin, nz, count, seed):
        g = np.random.default_rng(seed)
        me = src.data
        cen = np.array([p.center for p in me.polygons])
        nn = np.array([p.normal for p in me.polygons])
        area = np.array([p.area for p in me.polygons])
        clump = fbm(cen, 28, 3, seed)
        w = area * (cen[:, 2] > zmin) * smoothstep(nz - 0.2, nz + 0.25, nn[:, 2]) * smoothstep(0.38, 0.62, clump)
        cc = coords(src)
        verts, faces = [], []
        for fi in g.choice(len(w), count, p=w / w.sum()):
            vids = list(me.polygons[fi].vertices)
            p = V((cc[vids] * g.dirichlet(np.ones(len(vids)))[:, None]).sum(0))
            n = V(nn[fi])
            a = n.orthogonal().normalized()
            b = n.cross(a)
            r = g.uniform(0.0022, 0.0065)
            base = len(verts)
            for i in range(5):
                t = i / 5 * 6.283 + g.uniform(-0.3, 0.3)
                verts.append(p + (a * math.cos(t) + b * math.sin(t)) * r * g.uniform(0.6, 1.2) + n * 0.0004)
            verts.append(p + n * r * g.uniform(0.3, 0.55))
            for i in range(5):
                faces.append((base + i, base + (i + 1) % 5, base + 5))
        return new_object("snow", verts, faces)
    snow = [snow_from(coat_tex, should[2] - 0.05, 0.6, 480, 41), snow_from(hat_tex, brow_z + 0.02, 0.6, 170, 43)]
    snow_m = material("kar", color=(0.82, 0.85, 0.9), roughness=0.75)
    for s_ in snow:
        set_mat(s_, snow_m)

    # ---------------- weights
    def give(ob, bones):
        w = np.zeros((len(ob.data.vertices), len(names)))
        for b, v in bones.items():
            w[:, bi[b]] = v
        assign_weights(ob, rig, w, names)

    def cloth_weights(ob):
        c = coords(ob)
        arm_cols = [i for i, n in enumerate(names) if any(n.startswith(p) for p in ("lowerarm", "upperarm", "hand", "thumb") + FINGERS)]
        Wc = transfer_weights(body_co, body_W, c, 8)
        Wc = smooth_weights(ob, Wc, 4)
        # fingers belong to the hand
        for s in "lr":
            for i, n in enumerate(names):
                if n.endswith("_" + s) and any(n.startswith(p) for p in FINGERS + ("thumb",)):
                    Wc[:, bi[f"hand_{s}"]] += Wc[:, i]
                    Wc[:, i] = 0
        # coat skirt: hips and thighs, smooth across the middle
        t = smoothstep(hipz + 0.02, hipz - 0.14, c[:, 2])
        notarm = 1 - Wc[:, arm_cols].sum(1)
        sel = (c[:, 2] < hipz + 0.02) & (notarm > 0.5)
        left = smoothstep(-0.07, 0.07, c[:, 0])
        sk = np.zeros_like(Wc)
        sk[:, bi["pelvis"]] = 1 - 0.85 * t
        sk[:, bi["thigh_l"]] = 0.85 * t * left
        sk[:, bi["thigh_r"]] = 0.85 * t * (1 - left)
        Wc[sel] = sk[sel]
        assign_weights(ob, rig, Wc, names)

    cloth_weights(coat_tex)
    cloth_weights(snow[0])
    for ob in buttons:
        cloth_weights(ob)
    tw_ = transfer_weights(body_co, body_W, coords(trousers_tex), 8)
    assign_weights(trousers_tex, rig, smooth_weights(trousers_tex, tw_, 3), names)
    for s, bt, cuff, sole in boots:
        c = coords(bt)
        ank = B[f"foot_{s}"][0]
        ball = B[f"ball_{s}"][0]
        tb = smoothstep(ball[1] + 0.02, ball[1] - 0.015, c[:, 1])
        tc = smoothstep(ank[2] + 0.015, ank[2] + 0.06, c[:, 2])
        for ob in (bt, sole):
            cc = coords(ob)
            tb = smoothstep(ball[1] + 0.02, ball[1] - 0.015, cc[:, 1])
            tc = smoothstep(ank[2] + 0.015, ank[2] + 0.06, cc[:, 2])
            give(ob, {f"calf_{s}": tc, f"ball_{s}": tb * (1 - tc), f"foot_{s}": (1 - tc) * (1 - tb)})
        give(cuff, {f"calf_{s}": 1.0})
    mitt_m = None
    mitt_obs = []
    for s, mt, cuff in mitts:
        j = textured([mt, cuff], f"elif_eldiven_{s}", 512, cloth((0.5, 0.44, 0.33), "wool"))
        give(j, {f"hand_{s}": 1.0})
        mitt_obs.append(j)
    for ob in [hat_tex, snow[1], o] + eye_obs + brow_obs + [hair]:
        if ob is o:
            continue
        give(ob, {"head": 1.0})
    cloth_weights(scarf_tex)
    c = coords(scarf_tex)
    w, _ = all_weights(scarf_tex, rig)
    up = smoothstep(neck[2] - 0.04, neck[2] + 0.01, c[:, 2])
    target = np.zeros_like(w)
    target[:, bi["neck_01"]] = 0.6
    target[:, bi["spine_03"]] = 0.4
    w = w * (1 - up[:, None]) + target * up[:, None]
    w[(c[:, 2] < neck[2] - 0.04)] = 0
    w[(c[:, 2] < neck[2] - 0.04), bi["spine_03"]] = 1
    assign_weights(scarf_tex, rig, w, names)
    # braid: head at the nape, spine lower down
    for ob in braid + [tie]:
        cc = coords(ob)
        t = smoothstep(nk.z + 0.05, nk.z - 0.07, cc[:, 2])
        give(ob, {"head": 1 - t, "spine_03": t})

    # triangle budget (15-30k): collapse the dense parts, keep cards and braid untouched
    def thin(ob, ratio):
        m = ob.modifiers.new("budget", 'DECIMATE')
        m.ratio = ratio
        m.use_collapse_triangulate = True
        apply_mod(ob, m)
    for ob, ratio in [(coat_tex, 0.68), (hat_tex, 0.6), (scarf_tex, 0.6), (o, 0.8), (trousers_tex, 0.55)] \
            + [(b, 0.65) for _, b, _, _ in boots] + [(b, 0.55) for b in mitt_obs] + [(e, 0.45) for e in eye_obs]:
        thin(ob, ratio)
    kar = join(snow)
    kar.name = "elif_kar"
    body = join([coat_tex, o, hat_tex, scarf_tex, trousers_tex] + eye_obs + brow_obs + buttons + mitt_obs
                + [b for _, b, _, _ in boots] + cuffs + soles + braid + [tie, hair])
    body.name = "elif_govde"
    body.data.name = "elif_govde"
    for ob in (body, kar):
        bind(ob, rig)
    rig.name = "Iskelet"
    rig.data.name = "Iskelet"
    print("TRIS", tri_count(body), "snow", tri_count(kar), "height", coords(body)[:, 2].max())
    bpy.ops.wm.save_as_mainfile(filepath=BLEND)


# ---------------------------------------------------------------- animation
def animate():
    bpy.ops.wm.open_mainfile(filepath=BLEND)
    rig = bpy.data.objects["Iskelet"]
    if rig.animation_data:
        rig.animation_data_clear()
    for a in list(bpy.data.actions):
        bpy.data.actions.remove(a)
    bpy.context.scene.render.fps = FPS
    P = Pose(rig)
    hip = P.head["thigh_l"].z
    leg = (P.head["calf_l"] - P.head["thigh_l"]).length + (P.head["foot_l"] - P.head["calf_l"]).length
    S_ = lambda s: SIDE[s]

    def arm(p, s, up, low):
        limb_dir(p, f"upperarm_{s}", f"lowerarm_{s}", f"hand_{s}", (up[0] * S_(s), up[1], up[2]), (low[0] * S_(s), low[1], low[2]))

    def arm_to(p, s, target, pole):
        p.ik(f"upperarm_{s}", f"lowerarm_{s}", f"hand_{s}", target, pole, V((0, 1, 0)))
        p.set_abs(f"hand_{s}", p.world(f"lowerarm_{s}")[0])

    def mitten(p, c=14):
        for s in "lr":
            curl(p, s, c, 8)

    def idle(p, t, u):
        b = math.sin(2 * math.pi * u * 2)
        plant(p, drop=0.004, shift=(0.006 * math.sin(2 * math.pi * u), 0, 0), width=0.8)
        p.r("spine_02", x=1.2 * b + 1)
        p.r("spine_03", x=b)
        p.r("head", x=3 + 2 * math.sin(2 * math.pi * u), z=7 * keys(u, [(0, 0), (0.3, 0), (0.42, 1), (0.62, 1), (0.74, -0.5), (0.9, -0.5), (1, 0)]))
        for s in "lr":
            arm(p, s, (0.24, 0.02, -1), (0.1, -0.12, -1))
        mitten(p)

    def walk(p, t, u):
        stride = hip * 0.66
        gait(p, u, stride, 0.62, hip * 0.13, hip * 0.015, width=0.62, heel=28, bob=hip * 0.014 * math.cos(4 * math.pi * (u - 0.06)))
        tw = math.sin(2 * math.pi * u)
        p.r("pelvis", z=5 * tw, y=2.5 * tw)
        p.r("spine_02", z=-6 * tw, y=-2 * tw, x=3)
        p.r("spine_03", z=-4 * tw)
        p.r("head", z=4 * tw, x=2)
        for s in "lr":
            a = math.sin(2 * math.pi * (u - 0.05)) * S_(s)
            arm(p, s, (0.24, 0.3 * a, -1), (0.1, 0.34 * a - 0.14, -1))
        mitten(p)

    def huddle(p, lift, shiver, t):
        """Crouch hugging the knees. lift 0 = face hidden."""
        foot_z = p.head["foot_l"].z
        drop = hip - (foot_z + leg * 0.30)
        plant(p, drop=drop, shift=(0, 0.075, 0), width=0.55)
        sh = shiver * math.sin(t * 55) * (0.5 + 0.5 * wob(t, 1.3, 4))
        p.r("pelvis", x=4)
        p.r("spine_01", x=17 - 4 * lift)
        p.r("spine_02", x=18 - 6 * lift + sh * 0.6)
        p.r("spine_03", x=17 - 6 * lift + sh * 0.6)
        p.r("neck_01", x=16 - 18 * lift)
        p.r("head", x=22 - 56 * lift, y=sh)
        knee = p.world("calf_l")[1]
        for s in "lr":
            k = p.world(f"calf_{s}")[1]
            arm_to(p, s, V((-0.055 * S_(s), k.y - 0.07, k.z - 0.075 - (0.035 if s == "r" else 0))), V((S_(s), 0.1, -0.35)))
        mitten(p, 30)

    def crouch(p, t, u):
        huddle(p, 0.0 + 0.02 * math.sin(2 * math.pi * u), 1.6, t)

    def stand_up(p, t, u):
        lift = keys(u, [(0, 0), (0.1, 0), (0.34, 1), (1, 1)])
        s = keys(u, [(0, 0), (0.45, 0), (0.95, 1), (1, 1)])
        a = Pose(rig)
        huddle(a, lift, 0.4 * (1 - lift), t)
        b = Pose(rig)
        idle(b, 0, 0)
        lean = math.sin(math.pi * s)
        for n in p.rest:
            da = a.world(n)[0].to_quaternion()
            db = b.world(n)[0].to_quaternion()
            p.set_abs(n, da.slerp(db, s).to_matrix())
        offA = a.off.get("pelvis", V())
        offB = b.off.get("pelvis", V())
        p.move("pelvis", offA.lerp(offB, s) + V((0, -0.05 * lean, 0)))
        for sd in "lr":
            leg_ik(p, sd, p.head[f"foot_{sd}"] * 1.0 - V((p.head[f"foot_{sd}"].x * (1 - (0.55 + 0.25 * s)), 0, 0)))

    def sit(p, t, u):
        b = math.sin(2 * math.pi * u * 2)
        buttocks = 0.10
        foot_z = p.head["foot_l"].z
        p.move("pelvis", (0, 0.1, -(hip - buttocks)))
        p.r("pelvis", x=-8)
        p.r("spine_01", x=8)
        p.r("spine_02", x=9 + b)
        p.r("spine_03", x=8 + b)
        p.r("neck_01", x=4)
        p.r("head", x=6 + 2 * math.sin(2 * math.pi * u), y=5, z=6 * math.sin(2 * math.pi * u))
        for s in "lr":
            a = V((p.head[f"foot_{s}"].x * 0.8, -leg * 0.54 + (0.03 if s == "r" else 0), foot_z + 0.0))
            leg_ik(p, s, a, knee_out=0.02)
        for s in "lr":
            k = p.world(f"calf_{s}")[1]
            arm_to(p, s, V((0.025 * S_(s), k.y - 0.055, k.z - 0.085)), V((S_(s), 0.3, -0.3)))
        mitten(p, 25)

    def carried(p, t, u):
        b = math.sin(2 * math.pi * u * 2)
        sway = math.sin(2 * math.pi * u)
        p.move("pelvis", (0.008 * sway, 0.02, 0.006 * b))
        p.r("spine_01", x=5)
        p.r("spine_02", x=7 + b * 0.8, y=sway)
        p.r("spine_03", x=8 + b * 0.8)
        p.r("neck_01", x=6, y=14)
        p.r("head", y=20, z=-22, x=6)
        for s in "lr":
            hp = p.world(f"thigh_{s}")[1]
            leg_ik(p, s, V((S_(s) * 0.17, hp.y - 0.04 + 0.006 * sway * S_(s), hp.z - leg * 0.55)), foot_pitch=28, knee_out=0.0)
            p.ik(f"thigh_{s}", f"calf_{s}", f"foot_{s}", V((S_(s) * 0.17, -0.02, hp.z - leg * 0.6)), V((S_(s) * 0.55, -1, 0.15)), V((0, -1, 0)))
            p.set_abs(f"foot_{s}", R(x=30))
            sp = p.world(f"upperarm_{s}")[1]
            arm_to(p, s, V((-0.02 * S_(s), sp.y - 0.23 + (0.03 if s == "r" else 0), sp.z + 0.02 - (0.045 if s == "r" else 0))), V((S_(s), 0.1, -0.45)))
        mitten(p, 30)

    def turn(p, t, u):
        a = keys(u, [(0, 0), (0.15, 0), (0.86, 1), (1, 1)])
        plant(p, drop=0.004, width=0.8)
        p.r("spine_02", x=1)
        for s in "lr":
            arm(p, s, (0.24, 0.02, -1), (0.1, -0.12, -1))
        mitten(p)
        p.r("neck_01", z=28 * (1 - a))
        p.r("head", z=52 * (1 - a), y=9 * smoothstep(0.8, 1.0, u), x=8 * (1 - a) + 7 * a)

    clips = [("bekle-loop", 6.0, idle), ("yuru-loop", 1.0, walk), ("cokuk-loop", 4.0, crouch), ("cokuk_kalk", 3.4, stand_up),
             ("otur-loop", 5.0, sit), ("kucak-loop", 4.0, carried), ("bak", 5.0, turn)]
    for n, s, f in clips:
        make_anim(rig, P, n, s, f)
    print("SPEED yuru", hip * 0.66 / 0.62)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND)
    export_glb(OUT + "/elif.glb", [rig, bpy.data.objects["elif_govde"], bpy.data.objects["elif_kar"]])


def preview(which):
    bpy.ops.wm.open_mainfile(filepath=BLEND)
    rig = bpy.data.objects["Iskelet"]
    d = ONIZ + "/elif"
    os.makedirs(d, exist_ok=True)
    head = rig.data.bones["head"].head_local
    if which == "turn":
        files = []
        for name, ang in [("on", 0), ("yan", 90), ("arka", 180), ("34", 40)]:
            a = math.radians(ang)
            f = f"{d}/turn_{name}.png"
            render(f, (2.7 * math.sin(a), -2.7 * math.cos(a), 0.75), (0, 0, 0.66), "studio", 60, (520, 900), 24)
            files.append(f)
        sheet(f"{d}/turn.png", files, 4)
        files = []
        for i, (pos, mode) in enumerate([((0.0, -0.66, head.z + 0.06), "studio"), ((0.36, -0.55, head.z + 0.07), "studio"), ((0.05, -0.8, head.z + 0.2), "torch")]):
            f = f"{d}/yuz_{i}.png"
            render(f, pos, (0, head.y, head.z + 0.045), mode, 70, (720, 800), 32)
            files.append(f)
        sheet(f"{d}/yuz.png", files, 3)
    else:
        files = []
        for spec in which.split(","):
            name, frac = spec.split(":")
            set_frame_of(rig, name, float(frac))
            for view, ang in (("f", 30), ("s", 90)):
                a = math.radians(ang)
                f = f"{d}/a_{name}_{frac}_{view}.png"
                render(f, (2.8 * math.sin(a), -2.8 * math.cos(a), 1.0), (0, 0, 0.6), "studio", 60, (480, 640), 10)
                files.append(f)
        sheet(f"{d}/anim.png", files, 6)


args = sys.argv[sys.argv.index("--") + 1:]
if "model" in args:
    build()
if "anim" in args:
    animate()
for a in args:
    if a.startswith("render="):
        preview(a[7:])
