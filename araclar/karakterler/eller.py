"""First person arms -> eller.glb. Origin = camera, view direction Blender +Y (Godot -Z).
Args after --: model anim render=anim:frac,..."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ortak import *

BLEND = SCRATCH + "/eller.blend"
V = Vector
KEEP = ("Root", "clavicle_", "upperarm_", "lowerarm_", "hand_", "thumb_") + tuple(f + "_" for f in FINGERS)


def build():
    clear()
    targets = [("hands/l-hand-fingers-diameter-incr", 0.3), ("hands/r-hand-fingers-diameter-incr", 0.3),
               ("armslegs/l-lowerarm-muscle-incr", 0.3), ("armslegs/r-lowerarm-muscle-incr", 0.3)]
    targets = [(t, w) for t, w in targets if os.path.isfile(f"{MPFB}/data/targets/{t}.target.gz")]
    o, rig = make_human(dict(gender=1.0, age=0.55, muscle=0.65, weight=0.55, height=0.55,
                             race=dict(caucasian=0.9, asian=0.1, african=0.0)), targets)
    delete_verts(o, group_weights(o, "body") > 0.5)
    # face +Y, shoulders just behind and below the camera
    sh = rig.data.bones["upperarm_l"].head_local.copy()
    M = Matrix.Translation((0, -0.07, -0.25)) @ Matrix.Rotation(math.pi, 4, 'Z') @ Matrix.Translation((0, -sh.y, -sh.z))
    o.data.transform(M)
    rig.data.transform(M)
    # after the half turn the "_l" side is on -X, which is the player's left
    W, names = all_weights(o, rig)
    bi = {n: i for i, n in enumerate(names)}
    handw = sum(W[:, i] for i, n in enumerate(names) if n.startswith(("hand_", "thumb_") + tuple(f + "_" for f in FINGERS)))
    lower = W[:, bi["lowerarm_l"]] + W[:, bi["lowerarm_r"]]
    co = coords(o)
    B = {b.name: (np.array(b.head_local), np.array(b.tail_local)) for b in rig.data.bones}
    keep = handw > 0.05
    for s in "lr":
        e, w = B[f"lowerarm_{s}"][0], B[f"hand_{s}"][0]
        a = (w - e) / np.linalg.norm(w - e)
        t = (co - e) @ a / np.linalg.norm(w - e)
        keep |= ((W[:, bi[f"lowerarm_{s}"]] + W[:, bi[f"hand_{s}"]]) > 0.4) & (t > 0.72)
    delete_verts(o, keep)
    select_only(o)
    sub = o.modifiers.new("s", 'SUBSURF')
    sub.levels = 1
    apply_mod(o, sub)
    # delete the unused bones
    select_only(rig)
    bpy.ops.object.mode_set(mode='EDIT')
    eb = rig.data.edit_bones
    root = eb["Root"]
    for s in "lr":
        eb[f"clavicle_{s}"].parent = root
    for b in list(eb):
        if not b.name.startswith(KEEP):
            eb.remove(b)
    # prop bones
    for nm, hand in (("fener_kemik", "hand_r"), ("telsiz_kemik", "hand_l")):
        b = eb.new(nm)
        b.head = eb[hand].head.copy()
        b.tail = b.head + V((0, 0, 0.05))
        b.parent = eb[hand]
    bpy.ops.object.mode_set(mode='OBJECT')

    B = {b.name: (np.array(b.head_local), np.array(b.tail_local)) for b in rig.data.bones}
    co = coords(o)
    W, names = all_weights(o, rig)
    bi = {n: i for i, n in enumerate(names)}
    nrm = normals(o)

    # ---------------- fingerless gloves: shell over hand and first phalanx
    glove = o.copy()
    glove.data = o.data.copy()
    glove.name = "eldiven"
    bpy.context.collection.objects.link(glove)
    def parmak_siniri(s):
        """per finger: bone head, bone vector, weight of the finger, where the glove ends on that bone"""
        for f in FINGERS + ("thumb",):
            k = "02" if f == "thumb" else "01"
            h, t = B[f"{f}_{k}_{s}"]
            yield h, t - h, sum(W[:, bi[f"{f}_0{j}_{s}"]] for j in (1, 2, 3)), 0.42 if f == "thumb" else 0.68

    keep = np.zeros(len(co), bool)
    for s in "lr":
        e, w = B[f"lowerarm_{s}"][0], B[f"hand_{s}"][0]
        a = (w - e) / np.linalg.norm(w - e)
        side = co[:, 0] * (1 if w[0] > 0 else -1) > 0
        sel = side & ((co - w) @ a > -0.05)
        for h, d, wf, lim in parmak_siniri(s):
            sel &= ~(side & (wf > 0.35) & ((co - h) @ d / (d @ d) > lim + 0.16))
        keep |= sel
    delete_verts(glove, keep)
    # the rim: slide the vertices past the limit back onto one plane, so the cut edge is straight
    gc = coords(glove)
    for s in "lr":
        side = gc[:, 0] * (1 if B[f"hand_{s}"][0][0] > 0 else -1) > 0
        for h, d, wf, lim in parmak_siniri(s):
            u = (gc - h) @ d / (d @ d)
            m = side & (wf[keep] > 0.35) & (u > lim)
            gc[m] -= np.outer(u[m] - lim, d)
    set_coords(glove, gc + normals(glove) * 0.0022)
    sol = glove.modifiers.new("t", 'SOLIDIFY')
    sol.thickness = 0.0022
    sol.offset = 0.3
    apply_mod(glove, sol)

    # ---------------- jacket sleeves with folds
    rng = np.random.default_rng(4)
    sleeves, cuffs = [], []
    for s in "lr":
        a, e, w = (V(B[f"{n}_{s}"][0]) for n in ("upperarm", "lowerarm", "hand"))
        end = w + (e - w).normalized() * 0.028
        P, rad = [], []
        for i in range(70):
            t = i / 69
            total = (e - a).length + (end - e).length
            dist = t * total
            up = (e - a).length
            p = a.lerp(e, min(dist / up, 1)) if dist < up else e.lerp(end, (dist - up) / (end - e).length)
            base = 0.072 - 0.02 * smoothstep(0, up, np.array(dist)) if dist < up else 0.055 - 0.013 * smoothstep(up, total, np.array(dist))
            fold = math.sin(dist * 190 + 2 * math.sin(dist * 47)) * 0.0028 * math.exp(-((dist - up) / 0.09) ** 2) \
                + math.sin(dist * 120) * 0.0018 * smoothstep(total - 0.13, total - 0.04, np.array(dist))
            P.append(p)
            rad.append(float(base + fold))
        tb = tube("kol", P, rad, sides=40, cap=False)
        c = coords(tb)
        set_coords(tb, c + normals(tb) * ((fbm(c, 28, 3, 7 if s == "l" else 8) - 0.5) * 0.009)[:, None])
        sleeves.append((s, tb))
        d = (w - e).normalized()
        cu = tube("manset", [end - d * 0.045, end - d * 0.035, end - d * 0.006, end + d * 0.004],
                  [0.0445, 0.0475, 0.0465, 0.040], sides=40, cap=False)
        cuffs.append((s, cu))

    # ---------------- textures
    skin_bones = []
    for s in "lr":
        for f in FINGERS + ("thumb",):
            for j in (2, 3):
                skin_bones.append((B[f"{f}_0{j}_{s}"][0], (B[f"{f}_0{j}_{s}"][1] - B[f"{f}_0{j}_{s}"][0])))
    nail = group_weights(o, "fingernails")

    def skin(P, N, m):
        col = np.broadcast_to(np.array([0.56, 0.36, 0.27]), P.shape).copy()
        col = lerp(col, np.array([0.66, 0.44, 0.34]), smoothstep(0.4, 0.65, fbm(P, 55, 4, 1)))
        col = lerp(col, np.array([0.55, 0.24, 0.20]), smoothstep(0.5, 0.72, fbm(P, 38, 3, 2)) * 0.45)
        col = lerp(col, np.array([0.30, 0.34, 0.34]), smoothstep(0.08, 0.0, voronoi_edge(P, 34, 5)) * smoothstep(0.55, 0.7, fbm(P, 20, 2, 3)) * 0.25)
        crease = np.zeros(len(P))
        tipred = np.zeros(len(P))
        for head, d in skin_bones:
            L = np.linalg.norm(d)
            a = d / L
            rel = P - head
            u = rel @ a
            rad = np.linalg.norm(rel - u[:, None] * a, axis=1)
            near = (rad < 0.016) & (np.abs(u) < 0.012)
            crease = np.maximum(crease, near * (np.abs(np.sin((u + 0.0035 * fbm(P, 170, 3, 9)) * 900)) ** 10) * smoothstep(0.0065, 0.001, np.abs(u)) * smoothstep(0.3, 0.6, fbm(P, 260, 2, 19)))
            tipred = np.maximum(tipred, (rad < 0.016) * smoothstep(0.012, 0.0, np.abs(u - L)))
        col = lerp(col, np.array([0.38, 0.20, 0.15]), crease * 0.35 + tipred * 0.1)
        nl = np.clip(m["nail"], 0, 1)
        col = lerp(col, np.array([0.62, 0.40, 0.35]), smoothstep(0.3, 0.7, nl) * 0.8)
        dirt = smoothstep(0.55, 0.75, fbm(P, 70, 4, 11)) * 0.5 + smoothstep(0.1, 0.4, nl) * smoothstep(0.7, 0.35, nl) * 0.7
        col = lerp(col, np.array([0.16, 0.10, 0.07]), np.clip(dirt, 0, 1) * 0.55)
        pores = voronoi_edge(P, 900, 13)
        wr = np.abs(vnoise(P * np.array([1.0, 1.0, 1.0]), 420, 15) - 0.5)
        h = smoothstep(0.0, 0.25, pores) * 0.00012 + wr * 0.00035 - crease * 0.00022 + nl * 0.0003
        rough = 0.55 + 0.15 * (fbm(P, 90, 2, 16) - 0.5) - 0.3 * nl
        hair = smoothstep(0.82, 0.9, vnoise(P * np.array([2400, 700, 2400]), 1.0, 17)) * smoothstep(0.45, 0.65, fbm(P, 25, 2, 18))
        col = lerp(col, np.array([0.2, 0.12, 0.08]), hair * 0.35)
        return np.clip(col, 0, 1), h, np.clip(rough, 0.1, 1)

    scale_uv_where(o, handw_of(o, rig) > 0.3, 1.6)
    pack_uv(o)
    alb, nor, rou = bake(o, "eller_ten", 2048, skin, {"nail": group_weights(o, "fingernails")})
    set_mat(o, material("eller_ten", alb, nor, rou, spec=0.35))

    def wool(P, N, m):
        base = np.array([0.09, 0.082, 0.072])
        col = np.broadcast_to(base, P.shape).copy() * (0.7 + 0.7 * fbm(P, 60, 4, 21))[:, None]
        rib = np.abs(np.sin((P[:, 0] + P[:, 1] * 0.4) * 1150))
        st = np.abs(np.sin((P[:, 2] + P[:, 1]) * 1600 + rib * 2.5))
        col = col * (0.75 + 0.3 * rib * st + 0.2 * vnoise(P, 1400, 3))[:, None]
        col = lerp(col, np.array([0.27, 0.25, 0.22]), smoothstep(0.78, 0.9, vnoise(P, 900, 5)) * 0.5)
        h = rib * 0.0006 + st * 0.0003 + vnoise(P, 1100, 6) * 0.0003
        return np.clip(col, 0, 1), h, np.full(len(P), 0.96)

    def canvas(P, N, m):
        base = np.array([0.085, 0.078, 0.062])
        col = np.broadcast_to(base, P.shape).copy() * (0.75 + 0.55 * fbm(P, 14, 5, 31))[:, None]
        tw = np.sin((P[:, 0] + P[:, 1] + P[:, 2]) * 2300) * np.sin((P[:, 0] - P[:, 1] - P[:, 2]) * 2300)
        col = col * (1 + 0.16 * tw + 0.3 * (vnoise(P, 800, 33) - 0.5))[:, None]
        worn = smoothstep(0.54, 0.72, fbm(P, 30, 4, 34))
        col = lerp(col, np.array([0.19, 0.17, 0.13]), worn * 0.45)
        stain = smoothstep(0.55, 0.68, fbm(P, 18, 4, 35))
        col = lerp(col, np.array([0.025, 0.022, 0.018]), stain * 0.65)
        snow = smoothstep(0.78, 0.88, vnoise(P, 320, 36)) * smoothstep(0.5, 0.65, fbm(P, 9, 3, 37)) * smoothstep(0.2, 0.9, N[:, 2])
        col = lerp(col, np.array([0.6, 0.66, 0.74]), snow * 0.35)
        h = tw * 0.00018 + (fbm(P, 45, 4, 38) - 0.5) * 0.004 + vnoise(P, 500, 39) * 0.0002
        rough = 0.85 - 0.25 * stain
        return np.clip(col, 0, 1), h, rough

    smart_uv(glove)
    a, n, r = bake(glove, "eller_yun", 1024, wool)
    set_mat(glove, material("eller_yun", a, n, r, spec=0.15))
    for s, tb in sleeves:
        smart_uv(tb)
    jacket_obs = []
    for (s, tb), (_, cu) in zip(sleeves, cuffs):
        smart_uv(cu)
        j = join([tb, cu])
        pack_uv(j)
        a, n, r = bake(j, f"eller_mont_{s}", 1024, canvas)
        set_mat(j, material(f"eller_mont_{s}", a, n, r, spec=0.2, double=True))
        jacket_obs.append((s, j))

    # ---------------- weights
    W, names = all_weights(o, rig)
    bi = {n: i for i, n in enumerate(names)}
    Wg = transfer_weights(coords(o), W, coords(glove), 3)
    assign_weights(glove, rig, Wg, names)
    for s, j in jacket_obs:
        c = coords(j)
        a, e, w = (B[f"{n}_{s}"][0] for n in ("upperarm", "lowerarm", "hand"))
        axis = (w - e) / np.linalg.norm(w - e)
        axu = (e - a) / np.linalg.norm(e - a)
        t = (c - e) @ ((axis + axu) / np.linalg.norm(axis + axu))
        lw = smoothstep(-0.075, 0.075, t)
        Wj = np.zeros((len(c), len(names)))
        Wj[:, bi[f"lowerarm_{s}"]] = lw
        Wj[:, bi[f"upperarm_{s}"]] = 1 - lw
        assign_weights(j, rig, Wj, names)
    body = join([o, glove] + [j for _, j in jacket_obs])
    body.name = "eller_govde"
    body.data.name = "eller_govde"
    bind(body, rig)
    rig.name = "Iskelet"
    rig.data.name = "Iskelet"

    make_props(rig)
    print("TRIS arms", tri_count(body))
    bpy.ops.wm.save_as_mainfile(filepath=BLEND)


def handw_of(o, rig):
    W, names = all_weights(o, rig)
    return sum(W[:, i] for i, n in enumerate(names) if n.startswith(("hand_", "thumb_") + tuple(f + "_" for f in FINGERS)))


def grip_frame(rig, s):
    """Rest-pose hand axes: along fingers, out of palm, toward index side."""
    h = rig.data.bones[f"hand_{s}"].head_local
    k = [rig.data.bones[f"{f}_01_{s}"].head_local for f in FINGERS]
    H = (k[1] - h).normalized()
    across = (k[0] - k[3])
    across = (across - H * across.dot(H)).normalized()
    N = H.cross(across).normalized()
    if N.x * h.x > 0:  # rest palm looks toward the body
        N = -N
    return h, H, N, across


def place(ob, rig, bone, M):
    """Parent ob to a bone so that its rest-space transform is M."""
    ob.parent = rig
    ob.parent_type = 'BONE'
    ob.parent_bone = bone
    b = rig.data.bones[bone]
    tail = b.matrix_local @ Matrix.Translation((0, b.length, 0))
    ob.matrix_parent_inverse = tail.inverted()
    ob.matrix_basis = M


def metal(name, base, rough, metallic, scratch=0.5, seed=0):
    def f(P, N, m):
        col = np.broadcast_to(np.array(base), P.shape).copy() * (0.85 + 0.3 * fbm(P, 40, 4, seed))[:, None]
        sc = smoothstep(0.045, 0.0, voronoi_edge(P * np.array([1.0, 1.0, 1.0]), 110, seed + 1)) * smoothstep(0.5, 0.65, fbm(P, 45, 3, seed + 2))
        wear = smoothstep(0.6, 0.72, fbm(P, 60, 4, seed + 3))
        col = lerp(col, np.array(base) * 2.4 + 0.12, (sc * 0.8 + wear * 0.45) * scratch)
        grime = smoothstep(0.52, 0.7, fbm(P, 28, 4, seed + 4))
        col = lerp(col, np.array([0.035, 0.028, 0.02]), grime * 0.5)
        h = -sc * 0.0001 + vnoise(P, 900, seed + 5) * 0.00006
        r = rough + 0.25 * grime - 0.12 * wear
        return np.clip(col, 0, 1), h, np.clip(r, 0.1, 1)
    return f


def textured(obs, name, size, shader, metallic):
    ob = join(obs)
    smart_uv(ob)
    a, n, r = bake(ob, name, size, shader)
    m = material(name, a, n, r, metallic=metallic)
    set_mat(ob, m)
    return ob


def make_props(rig):
    # ---- flashlight, built along +Y with the grip centre at the origin
    def cyl(name, y0, y1, r0, r1=None, sides=40):
        r1 = r0 if r1 is None else r1
        t = tube(name, [(0, y0, 0), (0, y0 + 0.0015, 0), (0, y1 - 0.0015, 0), (0, y1, 0)],
                 [r0 - 0.0012, r0, r1, r1 - 0.0012], sides=sides)
        return t

    body = [cyl("b", -0.098, 0.062, 0.0162), cyl("tail", -0.116, -0.094, 0.0185), cyl("neck", 0.056, 0.082, 0.0185, 0.027),
            cyl("headc", 0.078, 0.112, 0.0285), cyl("bez", 0.108, 0.122, 0.0305), ]
    for i in range(17):
        y = -0.066 + i * 0.0058
        body.append(cyl("rib", y, y + 0.0034, 0.0172))
    for y in (-0.090, 0.030, 0.050):
        body.append(cyl("ring", y, y + 0.005, 0.0178))
    switch = [box("swb", (0, 0.040, 0.0178), (0.011, 0.024, 0.006), 0.0012), box("sw", (0, 0.043, 0.0215), (0.0075, 0.010, 0.005), 0.0012)]
    fener = textured(body, "fener_metal", 1024, metal("fener", (0.16, 0.165, 0.17), 0.33, 0.9, 0.6, 3), 0.85)
    sw = join(switch)
    set_mat(sw, material("fener_dugme", color=(0.18, 0.02, 0.015), roughness=0.4))
    lens = tube("lens", [(0, 0.1222, 0), (0, 0.1232, 0)], [0.0262, 0.0262], sides=40)
    set_mat(lens, material("fener_cam", color=(0.8, 0.8, 0.75), roughness=0.05, emission=((1.0, 0.9, 0.68), 2.5)))
    fener = join([fener, sw, lens])
    fener.name = "fener"
    fener.data.name = "fener"

    h, H, N, I = grip_frame(rig, "r")
    axis = (I * 0.82 + H * 0.52 + N * 0.02).normalized()
    centre = h + H * 0.072 + N * 0.034
    up = -N
    up = (up - axis * up.dot(axis)).normalized()
    right = axis.cross(up)
    Mf = Matrix((right, axis, up)).transposed().to_4x4()
    Mf.translation = centre
    place(fener, rig, "fener_kemik", Mf)
    lamp = bpy.data.objects.new("fener_isik", None)
    bpy.context.collection.objects.link(lamp)
    lamp.parent = fener
    lamp.location = (0, 0.126, 0)

    # ---- walkie-talkie: built upright (+Z), front face toward -Y
    parts = [box("tb", (0, 0, 0), (0.062, 0.036, 0.150), 0.006, 3), box("top", (0, 0, 0.078), (0.054, 0.031, 0.008), 0.002)]
    for i in range(9):
        parts.append(box("slat", (0, -0.0185, -0.050 + i * 0.0062), (0.044, 0.003, 0.0027), 0.0008))
    parts += [box("frame", (0, -0.0182, 0.038), (0.046, 0.002, 0.030), 0.0008), box("clip", (0, 0.0205, 0.012), (0.026, 0.005, 0.085), 0.0015)]
    shell = textured(parts, "telsiz_govde_doku", 1024, metal("telsiz", (0.035, 0.038, 0.035), 0.55, 0.0, 0.7, 41), 0.1)
    knobs = [tube("k1", [(0.017, 0, 0.078), (0.017, 0, 0.098)], [0.0085, 0.0078], sides=20),
             tube("k2", [(0.002, 0, 0.078), (0.002, 0, 0.091)], [0.006, 0.0055], sides=16),
             tube("abase", [(-0.018, 0, 0.078), (-0.018, 0, 0.102)], [0.0075, 0.006], sides=16),
             tube("ant", [(-0.018, 0, 0.10), (-0.018, 0, 0.215)], [0.0038, 0.0032], sides=12),
             ellipsoid("antt", (-0.018, 0, 0.216), (0.0048, 0.0048, 0.006), 12, 8),
             box("ptt", (-0.0335, 0, 0.018), (0.007, 0.018, 0.042), 0.002)]
    knobs = join(knobs)
    set_mat(knobs, material("telsiz_kaucuk", color=(0.012, 0.012, 0.012), roughness=0.55))
    label = box("label", (0, -0.0196, 0.038), (0.038, 0.0008, 0.022), 0.0)
    set_mat(label, material("telsiz_ekran", color=(0.11, 0.14, 0.09), roughness=0.12))
    led = ellipsoid("led", (0.020, -0.0185, 0.062), (0.0028, 0.0022, 0.0028), 10, 8)
    set_mat(led, material("telsiz_led", color=(0.4, 0.02, 0.01), roughness=0.2, emission=((1.0, 0.06, 0.02), 2.0)))
    telsiz = join([shell, knobs, label, led])
    telsiz.name = "telsiz"
    telsiz.data.name = "telsiz"
    h, H, N, I = grip_frame(rig, "l")
    up = (I * 0.96 + H * 0.25).normalized()     # antenna comes out on the thumb side
    out = (N - up * N.dot(up)).normalized()     # front face looks out of the palm
    back = -out
    right = back.cross(up)
    Mt = Matrix((right, back, up)).transposed().to_4x4()
    Mt.translation = h + H * 0.072 + N * 0.036 + up * 0.012
    place(telsiz, rig, "telsiz_kemik", Mt)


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
    frames = {s: grip_frame(rig, s) for s in "lr"}
    curlax = {}

    def hand(p, s, pos, fingers, palm, elbow, ref=None):
        """Place wrist at pos with fingers along `fingers` and palm facing `palm` (camera space: x right, y ahead, z up)."""
        h, H, N, I = frames[s]
        p.ik(f"upperarm_{s}", f"lowerarm_{s}", f"hand_{s}", V(pos), V(elbow), V((0, -1, 0)))
        D = aim(H if ref is None else ref, N, V(fingers), V(palm))
        p.set_abs(f"hand_{s}", D)
        # spread the wrist twist along the forearm
        lo = f"lowerarm_{s}"
        Dl = p.world(lo)[0]
        axis = (Dl @ (p.head[f"hand_{s}"] - p.head[lo])).normalized()
        q = (D @ Dl.inverted()).to_quaternion()
        ang = 2 * math.atan2(V((q.x, q.y, q.z)).dot(axis), q.w)
        ang = (ang + math.pi) % (2 * math.pi) - math.pi
        p.set_abs(lo, Matrix.Rotation(ang * 0.6, 3, axis) @ Dl)

    def fingers_(p, s, c, thumb=10, spread=0.0):
        n = frames[s][2]
        if not isinstance(c, (list, tuple)):
            c = [c] * 4
        for k, f in enumerate(FINGERS):
            for j in (1, 2, 3):
                b = f"{f}_0{j}_{s}"
                d = (p.tail[b] - p.head[b]).normalized()
                M = Matrix.Rotation(math.radians(c[k] * (0.85 if j == 1 else 1.0 if j == 2 else 0.8)), 3, d.cross(n).normalized())
                if j == 1 and spread:
                    M = Matrix.Rotation(math.radians(spread * (k - 1.5)), 3, n) @ M
                p.rot[b] = M
        for j in (1, 2, 3):
            b = f"thumb_0{j}_{s}"
            d = (p.tail[b] - p.head[b]).normalized()
            p.rot[b] = Matrix.Rotation(math.radians(thumb * (0.4 if j == 1 else 1.0)), 3, d.cross(n).normalized())
        p._c = {}

    ELB_R, ELB_L = (0.8, -0.2, -0.8), (-0.8, -0.2, -0.8)

    def torch(p, off=(0, 0, 0), roll=0.0, tilt=0.0, aimx=0.0):
        pos = V((0.19, 0.36, -0.19)) + V(off)
        M = R(x=tilt, z=aimx) @ Matrix.Rotation(math.radians(roll), 3, 'Y')
        # `fingers` is the flashlight axis here, so the beam really points forward
        h_, H, N, I = frames["r"]
        hand(p, "r", pos, M @ V((-0.07, 1.0, 0.07)), M @ V((-0.95, -0.08, -0.22)), ELB_R, ref=(I * 0.82 + H * 0.52 + N * 0.02).normalized())
        fingers_(p, "r", [56, 64, 70, 74], 22)

    def low_left(p, off=(0, 0, 0)):
        hand(p, "l", V((-0.30, 0.16, -0.62)) + V(off), (0.1, 0.9, -0.4), (0.95, 0.0, -0.2), ELB_L)
        fingers_(p, "l", [28, 36, 44, 50], 14)

    def hide(p, *names):
        for n in names:
            p.scale[n] = 0.001

    def idle(p, t, u):
        b = math.sin(2 * math.pi * u * 2)
        s = math.sin(2 * math.pi * u)
        torch(p, (0.003 * s, 0, 0.005 * b), roll=1.2 * s, tilt=0.8 * b, aimx=0.6 * s)
        low_left(p, (0, 0, 0.005 * b))
        hide(p, "telsiz_kemik")

    def walk(p, t, u):
        w = 2 * math.pi * u
        torch(p, (0.011 * math.sin(w), 0.006 * math.sin(2 * w), 0.010 * math.cos(2 * w)), roll=3 * math.sin(w), tilt=1.6 * math.cos(2 * w), aimx=1.4 * math.sin(w))
        low_left(p, (0, 0.07 * math.sin(w), 0.02 * abs(math.sin(w))))
        hide(p, "telsiz_kemik")

    def run(p, t, u):
        w = 2 * math.pi * u
        torch(p, (0.02 * math.sin(w), 0.065 * math.sin(w), -0.01 + 0.035 * math.cos(2 * w)), roll=8 * math.sin(w), tilt=10 * math.sin(w) - 8, aimx=6 * math.sin(w))
        a = -math.sin(w)
        hand(p, "l", V((-0.25, 0.30 + 0.16 * a, -0.34 + 0.10 * a + 0.02 * math.cos(2 * w))), (0.2, 0.75, 0.65 * a + 0.1), (0.98, 0, -0.1), ELB_L)
        fingers_(p, "l", [60, 68, 74, 78], 30)
        hide(p, "telsiz_kemik")

    def radio_pose(p, k, t):
        """k: 0 = hanging out of view, 1 = at the mouth."""
        k_s = k
        pos = V((-0.30, 0.16, -0.60)).lerp(V((-0.115, 0.285, -0.175)), k_s) + V((0, 0.05, 0.02)) * math.sin(math.pi * k_s)
        fg = V((0.1, 0.9, -0.4)).lerp(V((0.78, 0.55, 0.12)), k_s)
        pl = V((0.95, 0.0, -0.2)).lerp(V((0.55, -0.82, 0.05)), k_s)
        hand(p, "l", pos, fg, pl, ELB_L)
        g = smoothstep(0.0, 0.35, k)
        fingers_(p, "l", [28 + 30 * g, 36 + 30 * g, 44 + 28 * g, 50 + 26 * g], 14 + 14 * g)

    def raise_(p, t, u):
        k = keys(u, [(0, 0), (1, 1)])
        torch(p, (0.012 * k, 0, -0.015 * k))
        radio_pose(p, k, t)

    def talk(p, t, u):
        b = math.sin(2 * math.pi * u * 2)
        torch(p, (0.012, 0, -0.015 + 0.004 * b), tilt=0.7 * b)
        radio_pose(p, 1.0, t)

    def lower_(p, t, u):
        k = keys(u, [(0, 1), (1, 0)])
        torch(p, (0.012 * k, 0, -0.015 * k))
        radio_pose(p, k, t)

    def reach(p, t, u):
        k = keys(u, [(0, 0), (0.38, 1), (0.58, 1), (1, 0)])
        grab_ = keys(u, [(0, 0), (0.36, 0), (0.52, 1), (0.75, 1), (1, 0)])
        torch(p, (0.015 * k, -0.01 * k, -0.02 * k))
        pos = V((-0.30, 0.16, -0.60)).lerp(V((-0.075, 0.50, -0.145)), k) + V((-0.04, -0.02, 0.05)) * math.sin(math.pi * k)
        hand(p, "l", pos, V((0.1, 0.9, -0.4)).lerp(V((0.25, 0.93, 0.25)), k), V((0.95, 0, -0.2)).lerp(V((0.55, 0.1, -0.83)), k), ELB_L)
        base = 28 - 22 * smoothstep(0.0, 0.8, np.array(k))
        c = float(base + 40 * grab_)
        fingers_(p, "l", [c, c + 6, c + 12, c + 16], 4 + 26 * grab_, spread=6 * k * (1 - grab_))
        hide(p, "telsiz_kemik")

    def throw(p, t, u):
        a = keys(u, [(0, 0), (0.34, 1), (0.52, 0), (1, 0)])       # wind up
        f = keys(u, [(0, 0), (0.34, 0), (0.54, 1), (0.66, 1), (1, 0)])  # release
        torch(p, (0.02 * a + 0.02 * f, -0.02 * a, -0.02 * a - 0.04 * f), roll=-6 * a + 8 * f)
        rest = V((-0.30, 0.16, -0.60))
        back = V((-0.29, 0.27, -0.03))
        fwd = V((-0.04, 0.55, -0.12))
        pos = rest + (back - rest) * a + (fwd - rest) * f
        fg = V((0.1, 0.9, -0.4)) * (1 - a - f) + V((-0.05, 0.25, 1.0)) * a + V((0.2, 0.9, -0.35)) * f
        pl = V((0.95, 0, -0.2)) * (1 - a - f) + V((0.6, 0.8, -0.1)) * a + V((0.2, -0.3, -0.93)) * f
        hand(p, "l", pos, fg, pl, ELB_L)
        closed = keys(u, [(0, 0.3), (0.2, 1), (0.47, 1), (0.55, 0.05), (0.75, 0.1), (1, 0.3)])
        fingers_(p, "l", [10 + 55 * closed, 14 + 58 * closed, 18 + 60 * closed, 22 + 62 * closed], 5 + 25 * closed, spread=7 * (1 - closed))
        hide(p, "telsiz_kemik")

    for n, s, f in [("bekle-loop", 4.0, idle), ("yuru-loop", 1.1, walk), ("kos-loop", 0.68, run), ("telsiz_kaldir", 0.6, raise_),
                    ("telsiz_konus-loop", 3.0, talk), ("telsiz_indir", 0.55, lower_), ("uzan", 1.1, reach), ("firlat", 0.9, throw)]:
        make_anim(rig, P, n, s, f)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND)
    export_glb(OUT + "/eller.glb", [rig] + [bpy.data.objects[n] for n in ("eller_govde", "fener", "fener_isik", "telsiz")])


def preview(which):
    bpy.ops.wm.open_mainfile(filepath=BLEND)
    rig = bpy.data.objects["Iskelet"]
    d = ONIZ + "/eller"
    os.makedirs(d, exist_ok=True)
    files, extra = [], []
    for spec in which.split(","):
        name, frac = spec.split(":")
        set_frame_of(rig, name, float(frac))
        # Godot default vertical fov 75 deg
        for mode in ("studio", "torch"):
            f = f"{d}/{mode}_{name}_{frac}.png"
            render(f, (0, 0, 0), (0, 1, 0), mode, 36 / (2 * math.tan(math.radians(75 / 2)) * 16 / 9), (960, 540), 16)
            (files if mode == "studio" else extra).append(f)
    sheet(f"{d}/pov.png", files, 2)
    sheet(f"{d}/pov_torch.png", extra, 2)


args = sys.argv[sys.argv.index("--") + 1:]
if "model" in args:
    build()
if "anim" in args:
    animate()
for a in args:
    if a.startswith("render="):
        preview(a[7:])
