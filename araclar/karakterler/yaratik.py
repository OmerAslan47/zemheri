"""KARAKONCOLOS -> yaratik.glb. Args after --: [model] [anim] [render]"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ortak import *

HEIGHT = 2.25
BLEND = SCRATCH + "/yaratik.blend"
EYE_Y, EYE_Z = -0.147, 2.118      # eye centres in the rest pose (printed by build)
FACE = (0.0, -0.85, 1.58)         # where the eyes end up in "yakala"


def build():
    clear()
    sides = lambda rel, w: [(rel.format(s), w) for s in ("l", "r")]
    targets = [
        *sides("cheek/{}-cheek-inner-decr", 1.0), *sides("cheek/{}-cheek-volume-decr", 1.0),
        *sides("cheek/{}-cheek-bones-incr", 0.8), *sides("eyes/{}-eye-push1-in", 0.9),
        *sides("eyes/{}-eye-bag-incr", 0.5), *sides("eyes/{}-eye-scale-decr", 0.25),
        ("chin/chin-jaw-drop-incr", 1.0), ("chin/chin-height-incr", 0.7), ("chin/chin-width-decr", 0.3),
        ("mouth/mouth-scale-horiz-incr", 0.45), ("mouth/mouth-angles-down", 0.5),
        ("expression/units/caucasian/mouth-open", 1.0),
        ("head/head-scale-vert-incr", 0.35), ("head/head-fat-decr", 1.0),
    ]
    o, rig = make_human(dict(gender=1.0, age=0.62, muscle=0.32, weight=0.02, height=0.6, proportions=0.5), targets)

    co0 = coords(o)
    mouth = joint(o, "joint-mouth", co0)
    eyes = [joint(o, f"joint-{s}-eye", co0) for s in "lr"]
    eyer = np.linalg.norm(co0[group_weights(o, "helper-l-eye") > 0.5] - eyes[0], axis=1).mean()

    # ---- split off teeth and tongue, then drop helper geometry
    def part(name, groups):
        keep = np.zeros(len(o.data.vertices), bool)
        for g in groups:
            keep |= group_weights(o, g) > 0.5
        c = o.copy()
        c.data = o.data.copy()
        c.name = name
        bpy.context.collection.objects.link(c)
        delete_verts(c, keep)
        return c
    teeth = part("teeth", ["helper-upper-teeth", "helper-lower-teeth"])
    tongue = part("tongue", ["helper-tongue"])
    delete_verts(o, group_weights(o, "body") > 0.5)

    # per-vertex masks that survive reshaping
    co = coords(o)
    lips = group_weights(o, "lips")
    face = smoothstep(0.3, 0.8, group_weights(o, "head")) * smoothstep(mouth[1] + 0.085, mouth[1] + 0.04, co[:, 1]) \
        * smoothstep(mouth[2] + 0.15, mouth[2] + 0.11, co[:, 2])
    nrm = normals(o)
    # mouth interior: inside a small box behind the lips
    lp = co[lips > 0.5]
    inner = ((np.abs(co[:, 0]) < 0.026) & (co[:, 2] > lp[:, 2].min() + 0.002) & (co[:, 2] < lp[:, 2].max() - 0.008)
             & (co[:, 1] > lp[:, 1].min() + 0.016) & (co[:, 1] < lp[:, 1].min() + 0.085) & (lips < 0.5)).astype(float)
    eye_d = np.minimum(*[np.linalg.norm((co - e) * (0.85, 1.0, 1.1), axis=1) for e in eyes])
    socket = smoothstep(0.034, 0.015, eye_d)
    masks = {"face": face, "lips": lips, "inner": inner, "socket": socket,
             "nail": np.maximum(group_weights(o, "fingernails"), group_weights(o, "toenails"))}

    # ---- emaciation sculpt (in MPFB scale, metres)
    Wt = group_weights(o, "spine_02") + group_weights(o, "spine_03")
    zsp = [rig.data.bones[n].head_local.z for n in ("spine_01", "spine_02", "spine_03", "neck_01")]
    z = co[:, 2]
    disp = np.zeros(len(co))
    ribzone = smoothstep(zsp[1], zsp[1] + 0.05, z) * smoothstep(zsp[2] + 0.11, zsp[2] + 0.05, z) * smoothstep(0.1, 0.5, Wt) * (1 - face)
    phase = (z - 0.35 * np.abs(co[:, 0])) / 0.034 * 2 * math.pi
    disp += ribzone * (np.clip(np.sin(phase), -0.3, 1) - 0.45) * 0.0085 * smoothstep(0.012, 0.035, np.abs(co[:, 0]))
    belly = smoothstep(0.14, 0.04, np.abs(co[:, 0])) * smoothstep(zsp[0] - 0.02, zsp[0] + 0.05, z) * smoothstep(zsp[1] + 0.05, zsp[1] - 0.02, z) * smoothstep(0.2, 0.8, -nrm[:, 1])
    disp -= belly * 0.03
    spine = smoothstep(0.02, 0.0, np.abs(co[:, 0])) * smoothstep(0.3, 0.8, nrm[:, 1]) * smoothstep(zsp[0], zsp[0] + 0.05, z) * smoothstep(zsp[3] + 0.05, zsp[3], z)
    disp += spine * np.maximum(np.sin(z / 0.038 * 2 * math.pi), 0) * 0.014
    cheek_d = np.minimum(*[np.linalg.norm(co - (e + np.array([0.008 * np.sign(e[0]), 0.004, -0.052])), axis=1) for e in eyes])
    disp -= smoothstep(0.034, 0.008, cheek_d) * 0.008
    disp -= socket * smoothstep(eyer * 1.15, eyer * 1.7, eye_d) * 0.006
    co = co + nrm * disp[:, None]
    # flatten the groin
    gen = group_weights(o, "genitals")
    if gen.max() > 0:
        hip_y = np.percentile(co[(np.abs(co[:, 2] - rig.data.bones["thigh_l"].head_local.z) < 0.03) & (np.abs(co[:, 0]) < 0.05)][:, 1], 25)
        low = gen > 0.2
        co[low, 1] = np.maximum(co[low, 1], hip_y + 0.012)
    set_coords(o, co)
    for n, v in masks.items():
        a = o.data.attributes.new("m_" + n, 'FLOAT', 'POINT')
        a.data.foreach_set("value", v.astype(np.float32))

    # ---- wrongly long limbs
    F = {}
    for s in "lr":
        F.update({f"upperarm_{s}": (1.27, 0.82), f"lowerarm_{s}": (1.45, 0.84), f"hand_{s}": (1.25, 1.02),
                  f"thigh_{s}": (1.15, 0.84), f"calf_{s}": (1.24, 0.82), f"foot_{s}": (1.22, 1.0), f"ball_{s}": (1.25, 1.0),
                  f"clavicle_{s}": (1.08, 0.95), f"thumb_01_{s}": (1.35, 0.9), f"thumb_02_{s}": (1.45, 0.85), f"thumb_03_{s}": (1.5, 0.85)})
        for f in FINGERS:
            F.update({f"{f}_01_{s}": (1.5, 0.82), f"{f}_02_{s}": (1.65, 0.8), f"{f}_03_{s}": (1.75, 0.78)})
    F.update({"neck_01": (1.3, 0.85), "spine_01": (1.1, 0.88), "spine_02": (1.06, 0.95), "spine_03": (1.02, 0.97)})
    helpers = [teeth, tongue]
    eyeb = []
    for i, e in enumerate(eyes):
        eb = ellipsoid(f"eye{i}", e + np.array([0, 0.003, 0]), (eyer * 0.93,) * 3, 24, 16)
        g = eb.vertex_groups.new(name="head")
        g.add(range(len(eb.data.vertices)), 1.0, 'REPLACE')
        eyeb.append(eb)
    body_names = [o] + helpers + eyeb
    W0, names = all_weights(o, rig)
    pre = coords(o)
    for h in helpers:
        h.vertex_groups.clear()
        g = h.vertex_groups.new(name="head")
        g.add(range(len(h.data.vertices)), 1.0, 'REPLACE')
    # move head attachments with the head bone
    head0 = np.array(rig.data.bones["head"].head_local)
    reshape(o, rig, F)
    head1 = np.array(rig.data.bones["head"].head_local)
    for h in helpers + eyeb:
        set_coords(h, coords(h) + (head1 - head0))
    eyes = [e + (head1 - head0) for e in eyes]
    mouth = mouth + (head1 - head0)

    co = coords(o)
    zmin, zmax = co[:, 2].min(), co[:, 2].max()
    k = HEIGHT / (zmax - zmin)
    M = Matrix.Scale(k, 4) @ Matrix.Translation((0, 0, -zmin))
    transform_all(body_names, rig, M)
    conv = lambda p: (np.asarray(p) - (0, 0, zmin)) * k
    eyes = [conv(e) for e in eyes]
    mouth = conv(mouth)
    eyer *= k
    print("scale", k, "eyes", eyes, "mouth", mouth, "eyer", eyer)

    # ---- UV + textures
    W, names = all_weights(o, rig)
    head_mask = W[:, names.index("head")] > 0.5
    scale_uv_where(o, head_mask, 2.0)
    pack_uv(o, 0.003)
    attrs = {}
    for n in ("face", "lips", "inner", "socket", "nail"):
        a = np.empty(len(o.data.vertices), np.float32)
        o.data.attributes["m_" + n].data.foreach_get("value", a)
        attrs[n] = a.astype(np.float64)

    def skin(P, N, m):
        warp = np.stack([fbm(P, 9, 3, 5), fbm(P, 9, 3, 6), fbm(P, 9, 3, 7)], -1) - 0.5
        Q = P + warp * 0.06
        base = np.array([0.075, 0.062, 0.062])
        col = lerp(np.broadcast_to(base, P.shape).copy(), np.array([0.13, 0.085, 0.10]), smoothstep(0.45, 0.62, fbm(Q, 14, 4, 11)))
        col = lerp(col, np.array([0.035, 0.03, 0.035]), smoothstep(0.5, 0.65, fbm(Q, 6, 4, 23)))
        patch = smoothstep(0.50, 0.57, fbm(Q, 4.6, 5, 31))
        face = m["face"]
        patch = np.maximum(patch, face * smoothstep(0.30, 0.48, fbm(Q, 17, 4, 41)))
        pale = lerp(np.broadcast_to(np.array([0.36, 0.42, 0.47]), P.shape).copy(), np.array([0.58, 0.63, 0.66]), smoothstep(0.4, 0.65, fbm(Q, 25, 4, 43)))
        pale = lerp(pale, np.array([0.28, 0.25, 0.33]), smoothstep(0.52, 0.68, fbm(Q, 33, 3, 44)))
        col = lerp(col, pale, patch * 0.93)
        rim = smoothstep(0.02, 0.5, patch) * smoothstep(0.98, 0.5, patch)
        col = lerp(col, np.array([0.02, 0.015, 0.02]), rim * 0.55)
        cr = smoothstep(0.075, 0.0, voronoi_edge(Q, 27, 3)) * smoothstep(0.4, 0.55, fbm(Q, 8, 3, 51))
        cr2 = smoothstep(0.09, 0.0, voronoi_edge(Q, 85, 8)) * 0.6
        crack = np.clip(cr + cr2 * patch, 0, 1) * (1 - 0.5 * face)
        col = lerp(col, np.array([0.012, 0.008, 0.012]), crack * 0.9)
        frost = smoothstep(0.58, 0.72, fbm(P, 130, 3, 61)) * smoothstep(0.46, 0.66, fbm(Q, 7, 4, 63) + 0.12 * N[:, 2])
        col = lerp(col, np.array([0.68, 0.75, 0.82]), frost * 0.8)
        # face: dark sunken sockets, veins, black lips and mouth
        vein = smoothstep(0.06, 0.0, voronoi_edge(Q, 48, 12)) * face * smoothstep(0.45, 0.6, fbm(P, 20, 3, 71))
        col = lerp(col, np.array([0.14, 0.13, 0.22]), vein * 0.6)
        sk = np.clip(m["socket"] * 1.25, 0, 1)
        col = lerp(col, np.array([0.045, 0.02, 0.03]), sk * 0.92)
        col = lerp(col, np.array([0.085, 0.045, 0.06]), np.clip(m["lips"], 0, 1) * 0.92)
        col = lerp(col, np.array([0.018, 0.006, 0.008]), np.clip(m["inner"], 0, 1))
        col = lerp(col, np.array([0.11, 0.09, 0.065]), np.clip(m["nail"], 0, 1))
        rough = 0.40 + 0.16 * patch + 0.12 * (fbm(P, 40, 3, 81) - 0.5) + 0.35 * frost
        rough = rough * (1 - m["inner"]) + 0.16 * m["inner"]
        rough = rough * (1 - 0.6 * np.clip(m["lips"] + m["nail"], 0, 1)) + 0.12
        wr = np.abs(fbm(Q * np.array([1.0, 1.0, 2.6]), 38, 3, 91) - 0.5)
        h = (wr * 0.0045 + fbm(P, 190, 2, 93) * 0.0009 - crack * 0.0017 + patch * 0.0006 + frost * 0.0008
             + (fbm(Q, 24, 3, 95) - 0.5) * 0.004)
        return np.clip(col, 0, 1), h, np.clip(rough, 0.08, 1)

    alb, nor, rou = bake(o, "yaratik_deri", 2048, skin, attrs)
    set_mat(o, material("yaratik_deri", alb, nor, rou, spec=0.4))

    # ---- eyes: wet, dark, a small pale reflective pupil
    for i, eb in enumerate(eyeb):
        c = Vector(eyes[i]) + Vector((0, 0.003 * k, 0))
        eb.data.materials.append(material("goz_islak", color=(0.035, 0.028, 0.026), roughness=0.03) if i == 0 else bpy.data.materials["goz_islak"])
        r = eyer * 0.93
        pm = bpy.data.materials.get("goz_bebek") or material("goz_bebek", color=(0.5, 0.55, 0.6), roughness=0.03,
                                                              emission=((0.55, 0.65, 0.75), 0.3))
        pu = ellipsoid(f"pupil{i}", c + Vector((0.0015 * (1 if c.x < 0 else -1), -r * 0.975, 0)), (r * 0.115, r * 0.045, r * 0.115), 12, 8)
        set_mat(pu, pm)
        g = pu.vertex_groups.new(name="head")
        g.add(range(len(pu.data.vertices)), 1.0, 'REPLACE')
        helpers.append(pu)

    # teeth: uneven, stained
    tm = material("dis", color=(0.24, 0.19, 0.11), roughness=0.22)
    co = coords(teeth)
    jit = np.stack([fbm(co, 140, 2, 3), fbm(co, 140, 2, 4), fbm(co, 90, 2, 5)], 1) - 0.5
    set_coords(teeth, co + jit * np.array([0.006, 0.006, 0.018]))
    set_mat(teeth, tm)
    set_mat(tongue, material("dil", color=(0.05, 0.012, 0.018), roughness=0.2))

    # broken nails
    nail_m = material("tirnak", color=(0.075, 0.06, 0.042), roughness=0.28)
    rng = np.random.default_rng(5)
    nails = []
    for s in "lr":
        for f in FINGERS + ("thumb",):
            bn = f"{f}_03_{s}"
            b = rig.data.bones[bn]
            d = (b.tail_local - b.head_local).normalized()
            n = Vector((0, 0, 1)) - d * d.z
            tip = b.head_local.lerp(b.tail_local, 0.72) + n.normalized() * 0.007
            L = rng.uniform(0.022, 0.058)
            bend = tip + d * L * 0.6 + n.normalized() * 0.003
            end = tip + d * L - n.normalized() * rng.uniform(0.0, 0.012) + Vector(rng.normal(0, 0.003, 3))
            nl = tube(f"nail_{bn}", [tip - d * 0.01, bend, end], [(0.0062, 0.0028), (0.005, 0.002), (rng.uniform(0.0006, 0.0025), 0.0007)], sides=6)
            g = nl.vertex_groups.new(name=bn)
            g.add(range(len(nl.data.vertices)), 1.0, 'REPLACE')
            set_mat(nl, nail_m)
            nails.append(nl)

    hair = make_hair(o, rig, eyes, mouth, k)
    mesh = join([o] + helpers + eyeb[:2] + nails)
    mesh.name = "yaratik_govde"
    mesh.data.name = "yaratik_govde"
    for n in [a.name for a in mesh.data.attributes if a.name.startswith("m_")]:
        mesh.data.attributes.remove(mesh.data.attributes[n])
    hair.name = "yaratik_sac"
    bind(mesh, rig)
    bind(hair, rig)
    rig.name = "Iskelet"
    rig.data.name = "Iskelet"
    print("TRIS body", tri_count(mesh), "hair", tri_count(hair), "height", coords(mesh)[:, 2].max())
    bpy.ops.wm.save_as_mainfile(filepath=BLEND)


def make_hair(o, rig, eyes, mouth, k):
    rng = np.random.default_rng(11)
    tree = bvh_of(o)
    co = coords(o)
    nrm = normals(o)
    W, names = all_weights(o, rig)
    bi = {n: i for i, n in enumerate(names)}
    head_w = W[:, bi["head"]]
    eye_z = eyes[0][2]
    # ---- long wet matted head hair
    top = co[head_w > 0.6][:, 2].max()
    cy = co[head_w > 0.9][:, 1].mean()
    hw = np.abs(co[head_w > 0.9][:, 0]).max()
    scalp_mask = (head_w > 0.5) & (((co[:, 2] > eye_z + 0.055 * k) & (co[:, 1] > eyes[0][1] + 0.012)) |
                                   ((co[:, 2] > eye_z - 0.03 * k) & (co[:, 1] > cy + 0.01)))
    scalp = np.nonzero(scalp_mask)[0]
    strips, roots = [], []
    for vi in rng.choice(scalp, 230, replace=len(scalp) < 230):
        p = Vector(co[vi]) + Vector(rng.normal(0, 0.006, 3))
        n = Vector(nrm[vi])
        long = rng.uniform(0.38, 0.78)
        out = (n * 0.6 + Vector((0, 0, -0.15)) + Vector((np.sign(p.x) * 0.25, 0.12 if p.y > eyes[0][1] + 0.03 else 0.0, 0)))
        pts = grow(tree, p + n * 0.006, out, long, 12, stiff=0.6, jitter=0.028, rng=rng, lift=0.007 + rng.uniform(0, 0.008))
        # keep the eyes and mouth visible: push front locks to the sides
        for q in pts:
            if q.y < eyes[0][1] + 0.02 and q.z < eye_z + 0.04 and abs(q.x) < 0.058:
                q.x = math.copysign(0.058 + rng.uniform(0, 0.02), q.x if abs(q.x) > 0.004 else p.x + 1e-4)
        strips.append(lock_strip(tree, pts, rng.uniform(0.022, 0.05), 0.35))
        roots.append("head")
    # a few thin strands across the face
    for _ in range(9):
        x = rng.uniform(-0.05, 0.05)
        start = Vector((x * 0.6, eyes[0][1] + 0.01, top - 0.02))
        hit = tree.find_nearest(start)
        pts = grow(tree, hit[0] + hit[1] * 0.008, Vector((x * 2, -1, -0.3)), rng.uniform(0.25, 0.45), 10, stiff=0.45, jitter=0.02, rng=rng, lift=0.008)
        strips.append(lock_strip(tree, pts, rng.uniform(0.006, 0.012), 0.3))
        roots.append("head")
    hairtex = strand_texture("yaratik_sac_doku", (0.022, 0.02, 0.021), (0.05, 0.047, 0.05), strands=190, seed=2, frost=0.03)
    long_hair = cards("sac", strips)
    set_mat(long_hair, material("yaratik_sac", hairtex, alpha_clip=True, roughness=0.56, spec=0.08))
    nhead = sum((len(s[0]) * 2) for s in strips)
    # weights: scalp follows head, hanging ends follow the torso
    Wh = np.zeros((len(long_hair.data.vertices), len(names)))
    vi = 0
    for pts, ws, sides in strips:
        root = pts[0]
        for i, p in enumerate(pts):
            drop = smoothstep(0.12, 0.42, np.array((root - p).length)) * 0.8
            for _ in range(2):
                Wh[vi, bi["head"]] = 1 - drop
                Wh[vi, bi["neck_01"]] = drop * 0.45
                Wh[vi, bi["spine_03"]] = drop * 0.55
                vi += 1
    assign_weights(long_hair, rig, Wh, names)

    # ---- ice crusted fur on shoulders, back, forearms, hips
    fstr, fw = [], []
    area_pick = []

    def pick(mask, count, length, width, dirfn, stiff, lift):
        idx = np.nonzero(mask)[0]
        for v in rng.choice(idx, count, replace=len(idx) < count):
            p = Vector(co[v]) + Vector(rng.normal(0, 0.008, 3))
            n = Vector(nrm[v])
            down = dirfn(v)
            L = rng.uniform(*length)
            pts = grow(tree, p + n * 0.003, n * 0.5 + down * 0.8 + Vector(rng.normal(0, 0.22, 3)), L, 4, stiff=stiff, jitter=0.2, rng=rng, lift=lift, down=down)
            fstr.append(lock_strip(tree, pts, rng.uniform(*width), 0.3))
            fw.append(v)
    z = co[:, 2]
    s2 = W[:, bi["spine_03"]] + W[:, bi["clavicle_l"]] + W[:, bi["clavicle_r"]]
    back = nrm[:, 1] > 0.1
    dz = lambda v: Vector((0, 0, -1))
    pick((s2 > 0.4) & (nrm[:, 2] > 0.15), 330, (0.11, 0.27), (0.035, 0.07), lambda v: Vector((nrm[v][0] * 0.3, 0.25, -1)).normalized(), 0.62, 0.02)
    pick((s2 + W[:, bi["spine_02"]] > 0.4) & back, 190, (0.1, 0.26), (0.03, 0.065), dz, 0.45, 0.01)
    up = W[:, bi["upperarm_l"]] + W[:, bi["upperarm_r"]]
    pick((up > 0.5) & (nrm[:, 2] > 0.0), 70, (0.07, 0.15), (0.025, 0.045), dz, 0.55, 0.01)
    for s in "lr":
        b = rig.data.bones[f"lowerarm_{s}"]
        axis = (b.tail_local - b.head_local).normalized()
        pick((W[:, bi[f"lowerarm_{s}"]] > 0.55) & ((nrm[:, 1] > -0.2)), 85, (0.06, 0.17), (0.018, 0.04),
             lambda v, axis=axis: (Vector((0, 0.35, -1)) - axis * 0.3).normalized(), 0.62, 0.006)
    hips = (W[:, bi["pelvis"]] + W[:, bi["thigh_l"]] + W[:, bi["thigh_r"]] > 0.6) & (z > rig.data.bones["thigh_l"].head_local.z - 0.17)
    pick(hips, 190, (0.07, 0.24), (0.025, 0.055), dz, 0.45, 0.012)
    furtex = strand_texture("yaratik_kurk_doku", (0.035, 0.031, 0.033), (0.16, 0.17, 0.2), size=1024, strands=110, seed=9, frost=0.32)
    fur = cards("kurk", fstr, seed=8)
    set_mat(fur, material("yaratik_kurk", furtex, alpha_clip=True, roughness=0.62, spec=0.18))
    Wf = np.zeros((len(fur.data.vertices), len(names)))
    vi = 0
    for (pts, ws, sides), v in zip(fstr, fw):
        for _ in range(len(pts) * 2):
            Wf[vi] = W[v]
            vi += 1
    assign_weights(fur, rig, Wf, names)
    return join([long_hair, fur])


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
    V = Vector

    def arms(p, l=((0.22, 0.04, -1), (0.05, -0.12, -1)), r=((-0.22, 0.04, -1), (-0.05, -0.12, -1))):
        limb_dir(p, "upperarm_l", "lowerarm_l", "hand_l", *l)
        limb_dir(p, "upperarm_r", "lowerarm_r", "hand_r", *r)

    def hunch(p, a=1.0, head_up=1.0):
        p.r("spine_01", x=6 * a)
        p.r("spine_02", x=8 * a)
        p.r("spine_03", x=10 * a)
        p.r("neck_01", x=10 * a)
        p.r("head", x=-26 * a * head_up)
        p.r("clavicle_l", y=7 * a, z=-6 * a)
        p.r("clavicle_r", y=-7 * a, z=6 * a)

    def hands(p, c_l=(14, 20, 28, 36), c_r=(14, 20, 28, 36), th=10):
        curl(p, "l", list(c_l), th, 4)
        curl(p, "r", list(c_r), th, 4)

    def idle(p, t, u):
        breathe = math.sin(2 * math.pi * u * 2)
        plant(p, drop=0.05, width=1.05)
        hunch(p, 1.0)
        p.r("spine_03", x=breathe * 1.2)
        tilt = keys(u, [(0, 0), (0.12, 0), (0.135, 15), (0.16, 13), (0.36, 13), (0.372, 24), (0.52, 24), (0.545, -5),
                        (0.57, -2), (0.74, -2), (0.755, -14), (0.9, -12), (0.93, 0), (1, 0)])
        turn = keys(u, [(0, 0), (0.36, 0), (0.375, 9), (0.74, 9), (0.755, -7), (0.9, -7), (0.93, 0), (1, 0)])
        p.r("head", y=tilt, z=turn)
        arms(p)
        tw = keys(u, [(0, 0), (0.6, 0), (0.62, 30), (0.66, 0), (0.68, 22), (0.72, 0), (1, 0)])
        hands(p, (14, 20 + tw, 28, 36 + tw * 0.5))

    def walk(p, t, u):
        S = hip * 0.82
        ph = gait(p, u, S, 0.66, hip * 0.11, hip * 0.05, offsets=(0.0, 0.46), lift_r=hip * 0.045, width=0.85,
                  bob=hip * 0.018 * math.cos(4 * math.pi * (u - 0.08)) + hip * 0.02 * max(0, math.sin(2 * math.pi * (u - 0.5))), back=-0.04)
        tw = math.sin(2 * math.pi * u)
        p.r("pelvis", z=6 * tw, y=4 * math.sin(2 * math.pi * u + 0.6))
        p.r("spine_01", z=-4 * tw)
        hunch(p, 1.25)
        p.r("spine_02", y=-6 * math.sin(2 * math.pi * u + 1.0), z=-6 * tw)
        p.r("head", y=14 + keys(u, [(0, 0), (0.45, 0), (0.5, 9), (0.56, 2), (1, 0)]), z=3 * tw)
        a = math.sin(2 * math.pi * (u - 0.12))
        b = math.sin(2 * math.pi * (u - 0.57))
        arms(p, ((0.2, 0.05 + 0.2 * a, -1), (0.05, -0.1 + 0.26 * a, -1)),
             ((-0.17, 0.02 + 0.09 * b, -1), (-0.03, -0.05 + 0.1 * b, -1)))
        hands(p)

    def run(p, t, u):
        S = hip * 1.02
        gait(p, u, S, 0.34, hip * 0.36, hip * 0.15, width=0.62, heel=40,
             bob=-hip * 0.06 * math.cos(4 * math.pi * (u - 0.17)) + hip * 0.02, back=0.05)
        tw = math.sin(2 * math.pi * u)
        p.r("pelvis", x=18, z=9 * tw)
        p.r("spine_01", x=12)
        p.r("spine_02", x=12, z=-8 * tw)
        p.r("spine_03", x=8, z=-8 * tw)
        p.r("neck_01", x=-6)
        p.r("head", x=-42, z=5 * tw, y=8)
        a = math.sin(2 * math.pi * (u - 0.05))
        # long arms swinging low, almost grazing the floor
        arms(p, ((0.3, -0.15 + 0.75 * -a, -0.75), (0.1, -0.7 + 0.55 * -a, -0.6)),
             ((-0.3, -0.15 + 0.75 * a, -0.75), (-0.1, -0.7 + 0.55 * a, -0.6)))
        hands(p, (8, 14, 20, 26), (8, 14, 20, 26))

    def search(p, t, u):
        down = keys(u, [(0, 0), (0.36, 0), (0.5, 1), (0.68, 1), (0.8, 0), (1, 0)])
        look = keys(u, [(0, 0), (0.06, 0), (0.14, 48), (0.22, 44), (0.28, -52), (0.36, -46), (0.44, 0),
                        (0.55, 28), (0.62, -30), (0.72, 0), (0.86, 0), (0.9, 30), (0.94, 30), (1, 0)])
        plant(p, drop=0.06 + hip * 0.36 * down, shift=(0, 0.22 * down, 0), width=1.1 + 0.25 * down)
        hunch(p, 1.0 - 0.3 * down)
        p.r("spine_01", x=28 * down)
        p.r("spine_02", x=22 * down, z=look * 0.2)
        p.r("spine_03", x=18 * down, z=look * 0.25)
        p.r("neck_01", z=look * 0.3, x=-10 * down)
        p.r("head", z=look * 0.45, x=-32 * down, y=look * 0.2 + 24 * down * math.sin(2 * math.pi * u * 3))
        arms(p, ((0.22 + 0.25 * down, 0.04 - 0.35 * down, -1), (0.05, -0.12 - 0.5 * down, -1)),
             ((-0.22 - 0.2 * down, 0.04 - 0.25 * down, -1), (-0.05, -0.12 - 0.35 * down, -1)))
        hands(p)

    def scream(p, t, u):
        a = keys(u, [(0, 0), (0.14, -0.35), (0.3, 1), (0.82, 1), (1, 0)])
        s = max(a, 0)
        sh = s * math.sin(t * 61)
        plant(p, drop=0.05 + 0.18 * s - 0.1 * min(a, 0), shift=(0, -0.12 * s, 0), width=1.15)
        hunch(p, 1.0 - min(s * 1.0, 1))
        p.r("spine_01", x=8 * s - 16 * min(a, 0))
        p.r("spine_02", x=-12 * s)
        p.r("spine_03", x=-18 * s + sh * 1.2)
        p.r("neck_01", x=18 * s)
        p.r("head", x=-20 * s + sh * 3.5, y=10 * s + sh * 5, z=wob(t, 23, 2) * 8 * s)
        arms(p, ((0.22 + 0.85 * s, 0.04 + 0.15 * s, -1 + 0.55 * s), (0.05 + 0.65 * s, -0.12 - 0.5 * s, -1 + 0.6 * s)),
             ((-0.22 - 0.85 * s, 0.04 + 0.15 * s, -1 + 0.55 * s), (-0.05 - 0.65 * s, -0.12 - 0.5 * s, -1 + 0.6 * s)))
        c = 14 - 18 * s
        hands(p, (c + 6 * s * wob(t, 17, 1), c + 6, c + 14, c + 20), (c, c + 8, c + 16, c + 22), th=-6 * s + 10)

    def grab(p, t, u):
        pre = keys(u, [(0, 0), (0.18, 1), (0.34, 0), (1, 0)])
        g = keys(u, [(0, 0), (0.18, 0), (0.42, 1), (1, 1)])
        near = keys(u, [(0, 0), (0.4, 0), (0.72, 1), (1, 1)])
        sh = near * math.sin(t * 47)
        hunch(p, 1.0 - g * 0.8)
        p.r("pelvis", x=10 * g)
        p.r("spine_01", x=10 * g + 3 * near)
        p.r("spine_02", x=8 * g + 3 * near)
        p.r("spine_03", x=5 * g + 2 * near)
        p.r("neck_01", x=6 * g)
        # the face is steered onto the camera: eyes end at FACE, looking along -Y
        natural = p.world("head")[0].to_quaternion()
        want = R(x=3, y=20 * near + sh * 1.5, z=sh * 1.2).to_quaternion()
        p.set_abs("head", natural.slerp(want, g).to_matrix())
        eye_rest = V((0, EYE_Y, EYE_Z))
        eye0 = p.point("head", eye_rest)
        start = V((0, eye0.y, eye0.z - 0.08 - 0.12 * pre))
        goal = start.lerp(V(FACE) + V((0, 0.14 * (1 - near), 0.05 * (1 - near))), g)
        shift = goal - eye0 + V((0, 0.1 * pre, 0))
        plant(p, drop=-shift.z, shift=(0, shift.y, 0), stance={"l": (0, -0.55 * g, 0), "r": (0, 0.05 * g, 0)}, width=1.1)
        arms(p, ((0.22 + 0.25 * g - 0.05 * near, 0.04 + 0.35 * pre - 1.0 * g, -1 + 1.15 * g - 0.15 * near),
                 (0.05 - 0.3 * g - 0.1 * near, -0.12 - 0.9 * g, -1 + 1.2 * g + 0.2 * near)),
             ((-0.22 - 0.25 * g + 0.05 * near, 0.04 + 0.35 * pre - 1.0 * g, -1 + 1.05 * g - 0.15 * near),
              (-0.05 + 0.3 * g + 0.1 * near, -0.12 - 0.9 * g, -1 + 1.1 * g + 0.2 * near)))
        c = 14 - 26 * g + 46 * near
        hands(p, (c, c + 5, c + 8, c + 12), (c + 4, c + 8, c + 10, c + 14), th=10 + 14 * near - 14 * g)

    def freeze(p, t, u):
        # frozen mid-motion, then straightens very slowly to full height
        s = keys(u, [(0, 0), (0.28, 0), (0.92, 1), (1, 1)])
        jit = (1 - s) * (0.0 if u > 0.1 else (0.1 - u) * 10)
        plant(p, drop=0.2 * (1 - s) + 0.004, width=1.05 - 0.15 * s,
              stance={"l": (0, -0.28 * (1 - s), 0), "r": (0, 0.14 * (1 - s), 0)})
        hunch(p, 1.6 * (1 - s))
        p.r("spine_02", y=-9 * (1 - s))
        p.r("head", y=22 * (1 - s) + jit * math.sin(t * 50) * 4 + 9 * keys(u, [(0.9, 0), (0.94, 1), (1, 1)]), x=4 * s)
        arms(p, ((0.22 + 0.2 * (1 - s), -0.45 * (1 - s), -1), (0.05, -0.12 - 0.7 * (1 - s), -1)),
             ((-0.22 + 0.04 * s, 0.25 * (1 - s), -1), (-0.05, -0.12, -1)))
        c = 6 + 20 * (1 - s)
        hands(p, (c - 8, c, c + 10, c + 18))

    def knock(p, t, u):
        # two slow knocks per loop with the right hand against a door 0.6 m ahead
        hit = keys(u, [(0, 0), (0.18, -0.8), (0.27, 1), (0.34, 0), (0.46, -0.6), (0.55, 1), (0.64, 0), (1, 0)])
        plant(p, drop=0.07, width=1.05, stance={"r": (0, 0.12, 0)})
        hunch(p, 0.9)
        p.r("spine_03", x=3 * max(hit, 0), z=8)
        p.r("head", y=17 + 2 * math.sin(2 * math.pi * u), z=-10, x=6)
        arms(p, r=((-0.28, -0.6 - 0.1 * hit, -0.45), (0.12, -0.45 - 0.42 * hit, 0.95 - 0.35 * max(hit, 0))))
        curl(p, "r", [50, 58, 66, 72], 30)
        curl(p, "l", [14, 20, 28, 36], 10, 4)

    def peek(p, t, u):
        d = keys(u, [(0, 0), (0.34, 1), (0.82, 1), (1, 0)])
        look = keys(u, [(0, 0), (0.42, 0), (0.52, 1), (0.62, 1), (0.66, -0.6), (0.78, -0.6), (0.86, 0), (1, 0)])
        plant(p, drop=0.05 + hip * 0.3 * d, shift=(0, 0.3 * d, 0), width=1.05 + 0.3 * d)
        hunch(p, 1.0 - 0.2 * d)
        p.r("pelvis", x=14 * d)
        p.r("spine_01", x=16 * d)
        p.r("spine_02", x=14 * d, y=6 * d)
        p.r("spine_03", x=10 * d, z=5 * look * d)
        p.r("neck_01", x=-10 * d)
        p.r("head", x=-42 * d, y=38 * d + 10 * look * d, z=13 * look * d)
        arms(p, ((0.22 + 0.2 * d, -0.3 * d, -1), (-0.2 * d, -0.15 - 0.25 * d, -1)),
             ((-0.22 - 0.42 * d, -0.75 * d, -1 + 0.55 * d), (-0.05 + 0.1 * d, -0.12 - 0.5 * d, -1 + 1.0 * d)))
        hands(p, (14 + 20 * d, 24 + 20 * d, 34 + 20 * d, 44 + 20 * d), (14, 22, 30, 38))

    clips = [("bekle-loop", 6.0, idle), ("yuru-loop", 1.9, walk), ("kos-loop", 0.72, run), ("ara-loop", 9.0, search),
             ("ciglik", 2.6, scream), ("yakala", 1.6, grab), ("don", 3.2, freeze), ("kapi_vur-loop", 2.4, knock),
             ("egil_bak", 4.2, peek)]
    for n, s, f in clips:
        make_anim(rig, P, n, s, f)
    print("SPEED yuru", hip * 0.82 / (0.66 * 1.9), "kos", hip * 1.02 / (0.34 * 0.72))
    bpy.ops.wm.save_as_mainfile(filepath=BLEND)
    export_glb(OUT + "/yaratik.glb", [rig, bpy.data.objects["yaratik_govde"], bpy.data.objects["yaratik_sac"]])


def preview(which):
    bpy.ops.wm.open_mainfile(filepath=BLEND)
    rig = bpy.data.objects["Iskelet"]
    d = ONIZ + "/yaratik"
    os.makedirs(d, exist_ok=True)
    head = rig.data.bones["head"].head_local
    if which == "turn":
        files = []
        for i, (name, ang) in enumerate([("on", 0), ("yan", 90), ("arka", 180), ("34", 40)]):
            a = math.radians(ang)
            f = f"{d}/turn_{name}.png"
            render(f, (4.6 * math.sin(a), -4.6 * math.cos(a), 1.2), (0, 0, 1.15), "studio", 60, (520, 960), 24)
            files.append(f)
        sheet(f"{d}/turn.png", files, 4)
        files = []
        for i, (pos, tg) in enumerate([((0.0, -0.95, head.z + 0.04), (0, head.y, head.z + 0.04)), ((0.5, -0.8, head.z), (0, head.y, head.z + 0.03))]):
            f = f"{d}/yuz_studio_{i}.png"
            render(f, pos, tg, "studio", 60, (720, 800), 32)
            files.append(f)
        f = f"{d}/yuz_torch.png"
        render(f, (0.05, -1.05, head.z - 0.12), (0, head.y, head.z - 0.02), "torch", 55, (720, 800), 32)
        files.append(f)
        sheet(f"{d}/yuz.png", files, 3)
    else:
        files = []
        for spec in which.split(","):
            name, frac = spec.split(":")
            set_frame_of(rig, name, float(frac))
            for view, ang in (("f", 25), ("s", 90)):
                a = math.radians(ang)
                f = f"{d}/a_{name}_{frac}_{view}.png"
                render(f, (5.2 * math.sin(a), -5.2 * math.cos(a), 1.3), (0, -0.2, 1.1), "studio", 58, (480, 640), 10)
                files.append(f)
        sheet(f"{d}/anim.png", files, 6)


def mood():
    bpy.ops.wm.open_mainfile(filepath=BLEND)
    rig = bpy.data.objects["Iskelet"]
    d = ONIZ + "/yaratik"
    set_frame_of(rig, "bekle-loop", 0.45)
    render(f"{d}/siluet.png", (0, -5.0, 1.55), (0, 0, 1.15), "silhouette", 55, (720, 960), 32)
    set_frame_of(rig, "yakala", 1.0)
    render(f"{d}/yakala_torch.png", (0.0, -1.42, 1.62), (0, -0.85, 1.56), "torch", 24, (960, 720), 48)
    sheet(f"{d}/mood.png", [f"{d}/siluet.png"], 1)


args = sys.argv[sys.argv.index("--") + 1:]
if "model" in args:
    build()
if "anim" in args:
    animate()
for a in args:
    if a.startswith("render="):
        preview(a[7:])
    if a == "mood":
        mood()
