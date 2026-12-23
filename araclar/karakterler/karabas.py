"""KARABAS (black Anatolian shepherd) -> karabas.glb. Args after --: model anim render=turn|anim:frac,..."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ortak import *

BLEND = SCRATCH + "/karabas.blend"
V = Vector

# name, head, tail, parent   (metres, dog faces -Y)
BONES = [("root", (0, 0, 0), (0, 0.1, 0), None),
         ("pelvis", (0, 0.30, 0.625), (0, 0.45, 0.645), "root"),
         ("spine1", (0, 0.30, 0.625), (0, 0.02, 0.615), "pelvis"),
         ("spine2", (0, 0.02, 0.615), (0, -0.30, 0.635), "spine1"),
         ("neck1", (0, -0.30, 0.66), (0, -0.43, 0.765), "spine2"),
         ("neck2", (0, -0.43, 0.765), (0, -0.53, 0.855), "neck1"),
         ("head", (0, -0.53, 0.855), (0, -0.66, 0.875), "neck2"),
         ("jaw", (0, -0.585, 0.825), (0, -0.735, 0.795), "head"),
         ("tail1", (0, 0.45, 0.645), (0, 0.58, 0.585), "pelvis"),
         ("tail2", (0, 0.58, 0.585), (0, 0.66, 0.47), "tail1"),
         ("tail3", (0, 0.66, 0.47), (0, 0.70, 0.34), "tail2"),
         ("tail4", (0, 0.70, 0.34), (0, 0.675, 0.22), "tail3")]
for s, x in (("l", 1), ("r", -1)):
    BONES += [(f"ear_{s}", (0.078 * x, -0.575, 0.945), (0.125 * x, -0.585, 0.835), "head"),
              (f"scapula_{s}", (0.08 * x, -0.20, 0.72), (0.118 * x, -0.33, 0.575), "spine2"),
              (f"upperarm_{s}", (0.118 * x, -0.33, 0.575), (0.118 * x, -0.23, 0.415), f"scapula_{s}"),
              (f"forearm_{s}", (0.118 * x, -0.23, 0.415), (0.112 * x, -0.285, 0.15), f"upperarm_{s}"),
              (f"pastern_{s}", (0.112 * x, -0.285, 0.15), (0.112 * x, -0.31, 0.048), f"forearm_{s}"),
              (f"paw_{s}", (0.112 * x, -0.31, 0.048), (0.112 * x, -0.385, 0.028), f"pastern_{s}"),
              (f"thigh_{s}", (0.105 * x, 0.33, 0.595), (0.13 * x, 0.23, 0.405), "pelvis"),
              (f"shin_{s}", (0.13 * x, 0.23, 0.405), (0.12 * x, 0.405, 0.215), f"thigh_{s}"),
              (f"hock_{s}", (0.12 * x, 0.405, 0.215), (0.12 * x, 0.38, 0.048), f"shin_{s}"),
              (f"hpaw_{s}", (0.12 * x, 0.38, 0.048), (0.12 * x, 0.31, 0.028), f"hock_{s}")]
B = {n: (np.array(h, float), np.array(t, float)) for n, h, t, p in BONES}


def chain(name, spec, sides=20, steps=5):
    """spec: list of (point, rx, rz) -> smooth lofted tube."""
    P, Rr = [], []
    for (a, ax, az), (b, bx, bz) in zip(spec, spec[1:]):
        for k in range(steps):
            t = k / steps
            P.append(V(a).lerp(V(b), t))
            Rr.append((ax + (bx - ax) * t, az + (bz - az) * t))
    P.append(V(spec[-1][0]))
    Rr.append((spec[-1][1], spec[-1][2]))
    return tube(name, P, Rr, sides)


def build():
    clear()
    parts = [  # torso: deep chest, tucked belly, strong rump
        chain("torso", [((0, 0.47, 0.60), 0.075, 0.085), ((0, 0.36, 0.585), 0.14, 0.135), ((0, 0.14, 0.57), 0.125, 0.135),
                        ((0, -0.08, 0.545), 0.15, 0.180), ((0, -0.24, 0.545), 0.165, 0.195), ((0, -0.36, 0.60), 0.125, 0.14),
                        ((0, -0.41, 0.66), 0.08, 0.09)], 28),
        chain("neck", [((0, -0.28, 0.65), 0.125, 0.14), ((0, -0.43, 0.76), 0.098, 0.12), ((0, -0.53, 0.86), 0.09, 0.098)], 24),
        ellipsoid("skull", (0, -0.585, 0.885), (0.116, 0.118, 0.098), 32, 20),
        ellipsoid("cheekl", (0.055, -0.60, 0.85), (0.06, 0.075, 0.05)), ellipsoid("cheekr", (-0.055, -0.60, 0.85), (0.06, 0.075, 0.05)),
        chain("muzzle", [((0, -0.61, 0.866), 0.08, 0.062), ((0, -0.685, 0.857), 0.063, 0.051), ((0, -0.742, 0.855), 0.051, 0.043),
                         ((0, -0.764, 0.853), 0.030, 0.027)], 24)]
    for x in (1, -1):
        parts += [ellipsoid("brow", (0.048 * x, -0.652, 0.927), (0.042, 0.036, 0.024)),
                  ellipsoid("shoulder", (0.092 * x, -0.27, 0.62), (0.072, 0.11, 0.14)),
                  ellipsoid("haunch", (0.088 * x, 0.31, 0.56), (0.072, 0.135, 0.135))]
        for s in ("l",) if x == 1 else ("r",):
            h = lambda n: B[n][0]
            parts.append(chain("fleg", [(h(f"upperarm_{s}"), 0.068, 0.085), (h(f"forearm_{s}"), 0.056, 0.066),
                                        ((h(f"forearm_{s}") + h(f"pastern_{s}")) / 2, 0.045, 0.049),
                                        (h(f"pastern_{s}"), 0.037, 0.040), (h(f"paw_{s}"), 0.040, 0.040)], 16))
            parts.append(chain("hleg", [(h(f"thigh_{s}"), 0.078, 0.112), (h(f"shin_{s}"), 0.06, 0.08),
                                        ((h(f"shin_{s}") + h(f"hock_{s}")) / 2, 0.041, 0.054),
                                        (h(f"hock_{s}"), 0.035, 0.041), (h(f"hpaw_{s}"), 0.037, 0.038)], 16))
            for paw in (f"paw_{s}", f"hpaw_{s}"):
                p = B[paw][0]
                parts.append(ellipsoid("pawm", (p[0], p[1] - 0.025, 0.036), (0.052, 0.065, 0.036)))
                for i, dx in enumerate((-0.032, -0.011, 0.011, 0.032)):
                    fwd = 0.012 if i in (1, 2) else 0.0
                    parts.append(ellipsoid("toe", (p[0] + dx, p[1] - 0.068 - fwd, 0.022), (0.0135, 0.027, 0.022), 12, 10))
    parts.append(chain("tail", [(B["tail1"][0] - (0, 0.04, 0), 0.055, 0.055), (B["tail2"][0], 0.043, 0.043),
                                (B["tail3"][0], 0.038, 0.038), (B["tail4"][0], 0.034, 0.034), (B["tail4"][1], 0.014, 0.014)], 14))
    body = remesh(join(parts), 0.0075, 5)
    # carve: eye sockets and mouth line
    co = coords(body)
    nr = normals(body)
    eyes = [np.array((0.050 * x, -0.678, 0.905)) for x in (1, -1)]
    for e in eyes:
        d = np.linalg.norm(co - e, axis=1)
        co -= nr * (smoothstep(0.028, 0.012, d) * 0.008)[:, None]
    mouth = (co[:, 1] < -0.61) & (co[:, 2] < 0.838) & (np.abs(co[:, 0]) < 0.075)
    co[mouth, 2] = 0.838
    co[:, 2] = np.maximum(co[:, 2], 0.0)
    set_coords(body, co)
    m = body.modifiers.new("d", 'DECIMATE')
    m.ratio = min(1.0, 14000 / tri_count(body))
    apply_mod(body, m)

    jaw = remesh(join([chain("jw", [((0, -0.595, 0.815), 0.058, 0.024), ((0, -0.67, 0.816), 0.047, 0.021),
                                    ((0, -0.73, 0.822), 0.035, 0.017), ((0, -0.745, 0.825), 0.015, 0.009)], 16)]), 0.0055, 3, 900)

    # mouth interior, teeth, tongue
    tongue = chain("tongue", [((0, -0.62, 0.830), 0.028, 0.005), ((0, -0.68, 0.832), 0.025, 0.005), ((0, -0.725, 0.832), 0.014, 0.004)], 12)
    set_mat(tongue, material("kb_dil", color=(0.16, 0.035, 0.045), roughness=0.3))
    tm = material("kb_dis", color=(0.62, 0.55, 0.40), roughness=0.3)
    teeth_up, teeth_lo = [], []
    for x in (1, -1):
        for y, L, r in ((-0.734, 0.010, 0.004), (-0.712, 0.005, 0.003), (-0.69, 0.006, 0.003), (-0.668, 0.006, 0.0032), (-0.646, 0.006, 0.0035)):
            wx = 0.040 * (0.6 + 0.4 * smoothstep(-0.75, -0.64, np.array(y)))
            teeth_up.append(tube("tu", [(wx * x * 0.85, y, 0.842), (wx * x * 0.86, y - 0.002, 0.842 - L)], [r, 0.0006], sides=6))
            teeth_lo.append(tube("tl", [(wx * x * 0.68, y + 0.012, 0.826), (wx * x * 0.70, y + 0.010, 0.826 + L * 0.75)], [r * 0.85, 0.0005], sides=6))
    for t in teeth_up + teeth_lo:
        set_mat(t, tm)

    nose = ellipsoid("nose", (0, -0.764, 0.868), (0.030, 0.018, 0.021), 24, 16)
    nc = coords(nose)
    for sx in (1, -1):
        d = np.linalg.norm(nc - np.array((0.014 * sx, -0.781, 0.867)), axis=1)
        nc[:, 1] += smoothstep(0.013, 0.003, d) * 0.012
    set_coords(nose, nc + normals(nose) * ((vnoise(nc, 420, 3) - 0.5) * 0.0018)[:, None])
    set_mat(nose, material("kb_burun", color=(0.012, 0.01, 0.01), roughness=0.48))
    eye_obs, lids = [], []
    em = material("kb_goz", color=(0.028, 0.012, 0.004), roughness=0.03)
    pm = material("kb_bebek", color=(0.003, 0.003, 0.003), roughness=0.02)
    for x, e in zip((1, -1), eyes):
        fwd = V((0.28 * x, -1, 0.05)).normalized()
        c = V(e) + V((0, 0.006, 0))
        eb = ellipsoid("eye", c, (0.0148,) * 3, 20, 14)
        set_mat(eb, em)
        pu = ellipsoid("pupil", c + fwd * 0.0136, (0.0062, 0.0028, 0.0062), 12, 8)
        set_mat(pu, pm)
        eye_obs += [eb, pu]
        side = fwd.cross(V((0, 0, 1))).normalized()
        for up in (1, -1):
            pts = [c + fwd * (0.0122 - 0.004 * abs(t)) + side * t * 0.017 + V((0, 0, up * 0.0095 * (1 - t * t))) for t in np.linspace(-1, 1, 9)]
            lids.append(tube("lid", pts, [0.0044] * 9, sides=8))
    lid_m = material("kb_kapak", color=(0.006, 0.005, 0.005), roughness=0.5)
    for l in lids:
        set_mat(l, lid_m)

    ears = []
    for x, s in ((1, "l"), (-1, "r")):
        base = V((0.076 * x, -0.575, 0.948))
        rows = [(0.0, 0.046), (0.25, 0.058), (0.55, 0.048), (0.8, 0.032), (1.0, 0.006)]
        verts, faces = [], []
        for t, w in rows:
            c = base + V((x * (0.052 * min(t * 2.2, 1) + 0.006 * t), -0.012 * t, -0.125 * t * t - 0.012 * t))
            for k in range(7):
                u = k / 6 - 0.5
                verts.append(c + V((-x * 0.022 * (abs(u) * 2) ** 2, u * 2 * w, 0)))
        for r in range(len(rows) - 1):
            for k in range(6):
                q = (r * 7 + k, r * 7 + k + 1, (r + 1) * 7 + k + 1, (r + 1) * 7 + k)
                faces.append(q if x > 0 else q[::-1])
        ear = new_object(f"ear_{s}", verts, faces)
        sol = ear.modifiers.new("s", 'SOLIDIFY')
        sol.thickness = 0.011
        sol.offset = 0
        apply_mod(ear, sol)
        ears.append((s, ear))

    # ---------------- skin texture (short black fur underneath the cards)
    def fur_skin(P, N, m):
        flow = P * np.array([520.0, 130.0, 160.0])
        st = vnoise(flow, 1.0, 3)
        st2 = vnoise(P * np.array([900.0, 260.0, 300.0]), 1.0, 4)
        base = np.array([0.028, 0.025, 0.024])
        col = base * (0.6 + 1.1 * st[:, None]) + 0.012 * st2[:, None]
        col = lerp(col, np.array([0.075, 0.06, 0.05]), smoothstep(0.5, 0.7, fbm(P, 7, 3, 9)) * 0.45)
        # greying muzzle and frost dust on the back
        muzzle = smoothstep(-0.70, -0.77, P[:, 1]) * smoothstep(0.55, 0.75, vnoise(P, 260, 8))
        col = lerp(col, np.array([0.1, 0.09, 0.085]), muzzle * 0.35)
        frost = smoothstep(0.74, 0.84, vnoise(P, 300, 12)) * smoothstep(0.5, 0.9, N[:, 2])
        col = lerp(col, np.array([0.55, 0.6, 0.66]), frost * 0.5)
        h = st * 0.0011 + st2 * 0.0006
        rough = 0.8 + 0.15 * st
        return np.clip(col, 0, 1), h, rough

    skin = join([body, jaw] + [e for _, e in ears])
    smart_uv(skin, 70)
    n_body = None
    alb, nor, rou = bake(skin, "karabas_post", 2048, fur_skin)
    skin_m = material("karabas_post", alb, nor, rou, spec=0.08)
    set_mat(skin, skin_m)

    # ---------------- armature
    arm = bpy.data.armatures.new("Iskelet")
    rig = bpy.data.objects.new("Iskelet", arm)
    bpy.context.collection.objects.link(rig)
    select_only(rig)
    bpy.ops.object.mode_set(mode='EDIT')
    for n, h, t, p in BONES:
        eb = arm.edit_bones.new(n)
        eb.head, eb.tail = h, t
        if p:
            eb.parent = arm.edit_bones[p]
    bpy.ops.object.mode_set(mode='OBJECT')
    names = [b.name for b in arm.bones]
    bi = {n: i for i, n in enumerate(names)}

    # ---------------- weights
    radii = dict(pelvis=0.15, spine1=0.16, spine2=0.19, neck1=0.11, neck2=0.095, head=0.11, tail1=0.05, tail2=0.045, tail3=0.04, tail4=0.04)
    for s in "lr":
        radii.update({f"scapula_{s}": 0.08, f"upperarm_{s}": 0.065, f"forearm_{s}": 0.045, f"pastern_{s}": 0.033, f"paw_{s}": 0.05,
                      f"thigh_{s}": 0.085, f"shin_{s}": 0.05, f"hock_{s}": 0.033, f"hpaw_{s}": 0.05})
    segs = [(bi[n], B[n][0], B[n][1], radii[n]) for n in radii]
    co = coords(skin)
    W = segment_weights(co, segs, 5.0)
    W = np.pad(W, ((0, 0), (0, len(names) - W.shape[1])))
    W = smooth_weights(skin, W, 6)
    # no cross-talk between left and right legs
    for n, i in bi.items():
        if n[-2:] in ("_l", "_r") and not n.startswith("ear"):
            sx = 1 if n.endswith("_l") else -1
            W[co[:, 0] * sx < -0.015, i] = 0
    W /= W.sum(1, keepdims=True)
    # separate shells: jaw and ears follow their own bones (vertex order survives the join)
    start = 0
    bm = bmesh.new()
    bm.from_mesh(skin.data)
    bm.verts.ensure_lookup_table()
    seen = np.zeros(len(bm.verts), bool)
    islands = []
    for v in bm.verts:
        if not seen[v.index]:
            stack, isl = [v], []
            seen[v.index] = True
            while stack:
                a = stack.pop()
                isl.append(a.index)
                for e in a.link_edges:
                    o2 = e.other_vert(a)
                    if not seen[o2.index]:
                        seen[o2.index] = True
                        stack.append(o2)
            islands.append(np.array(isl))
    bm.free()
    islands.sort(key=len, reverse=True)
    for isl in islands[1:]:
        c = co[isl].mean(0)
        W[isl] = 0
        if c[2] < 0.84 and c[1] < -0.6:
            W[isl, bi["jaw"]] = 1
        elif abs(c[0]) > 0.07 and c[2] > 0.8 and c[1] < -0.5:
            s = "l" if c[0] > 0 else "r"
            t = smoothstep(0.955, 0.915, co[isl][:, 2])
            W[isl, bi[f"ear_{s}"]] = t
            W[isl, bi["head"]] = 1 - t
        else:
            W[isl, bi["head"]] = 1
    assign_weights(skin, rig, W, names)

    def rigid(ob, bone):
        ob.vertex_groups.clear()
        g = ob.vertex_groups.new(name=bone)
        g.add(range(len(ob.data.vertices)), 1.0, 'REPLACE')
    for ob in teeth_up + eye_obs + lids + [nose]:
        rigid(ob, "head")
    for ob in teeth_lo + [tongue]:
        rigid(ob, "jaw")

    # ---------------- fur cards
    rng = np.random.default_rng(21)
    tree = bvh_of(skin)
    me = skin.data
    co = coords(skin)
    areas = np.array([p.area for p in me.polygons])
    cen = np.array([p.center for p in me.polygons])
    fn = np.array([p.normal for p in me.polygons])

    def density(c):
        d = np.ones(len(c))
        d[c[:, 2] < 0.3] = 0.3
        d[c[:, 2] < 0.09] = 0.0
        d[(c[:, 1] < -0.55) & (c[:, 2] > 0.7)] = 1.8
        d[(c[:, 1] < -0.66) & (c[:, 2] > 0.7)] = 1.0
        d[(c[:, 1] < -0.3) & (c[:, 1] > -0.56)] = 1.6
        d[c[:, 1] > 0.47] = 3.0
        for e in eyes:
            d[np.linalg.norm(c - e, axis=1) < 0.05] = 0
        return d
    prob = areas * density(cen)
    prob /= prob.sum()
    strips, src = [], []
    tail_axis = [B[f"tail{i}"] for i in range(1, 5)]
    for fi in rng.choice(len(prob), 4200, p=prob):
        poly = me.polygons[fi]
        vids = list(poly.vertices)
        w = rng.dirichlet(np.ones(len(vids)))
        p = V((co[vids] * w[:, None]).sum(0))
        n = V(fn[fi])
        y, z = p.y, p.z
        if y > 0.47:
            L, wd = rng.uniform(0.07, 0.14), rng.uniform(0.022, 0.04)
            flow = V((0, 0.5, -0.8))
        elif -0.56 < y < -0.28 and z > 0.5:
            L, wd = rng.uniform(0.055, 0.11), rng.uniform(0.022, 0.038)
            flow = V((0, 0.8, -0.55))
        elif y < -0.66 and z > 0.7:
            L, wd = rng.uniform(0.008, 0.015), rng.uniform(0.008, 0.012)
            flow = V((0, 1, -0.1))
        elif y < -0.56 and z > 0.7:
            L, wd = rng.uniform(0.015, 0.035), rng.uniform(0.01, 0.018)
            flow = V((0, 1, -0.2))
        elif z < 0.3:
            L, wd = rng.uniform(0.02, 0.04), rng.uniform(0.012, 0.02)
            flow = V((0, 0.3, -1))
        else:
            L, wd = rng.uniform(0.035, 0.07), rng.uniform(0.018, 0.032)
            flow = V((0, 1, -0.45 if z > 0.5 else -1.0))
        tang = flow - n * flow.dot(n)
        if tang.length < 0.15:
            tang = V((0, 0, -1)) - n * -n.z
        tang.normalize()
        d0 = (tang + n * rng.uniform(0.18, 0.5) + V(rng.normal(0, 0.12, 3))).normalized()
        pts = grow(tree, p + n * 0.001, d0, L, 2, gravity=0.6, stiff=0.85, lift=0.004, down=(tang * 0.8 + V((0, 0, -0.4))).normalized())
        strips.append(lock_strip(tree, pts, wd, 0.3))
        src.append(vids[int(np.argmax(w))])
    ftex = strand_texture("karabas_kurk_doku", (0.022, 0.019, 0.018), (0.085, 0.072, 0.062), size=1024, strands=80, seed=31, frost=0.06)
    fur = cards("kurk", strips, seed=12)
    set_mat(fur, material("karabas_kurk", ftex, alpha_clip=True, roughness=0.66, spec=0.12))
    Ws, _ = all_weights(skin, rig)
    Wf = np.zeros((len(fur.data.vertices), len(names)))
    vi = 0
    for (pts, ws, sd), v in zip(strips, src):
        for _ in range(len(pts) * 2):
            Wf[vi] = Ws[v]
            vi += 1
    assign_weights(fur, rig, Wf, names)

    mesh = join([skin] + teeth_up + teeth_lo + [tongue, nose] + eye_obs + lids)
    mesh.name = "karabas_govde"
    mesh.data.name = "karabas_govde"
    fur.name = "karabas_kurk"
    bind(mesh, rig)
    bind(fur, rig)
    print("TRIS body", tri_count(mesh), "fur", tri_count(fur), "height", coords(mesh)[:, 2].max())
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

    def front(p, s, carpus, paw_pitch=0.0, pastern=0.0):
        p.ik(f"upperarm_{s}", f"forearm_{s}", f"pastern_{s}", carpus, V((0, 1, 0)), V((0, 1, 0)))
        p.set_abs(f"pastern_{s}", R(x=pastern))
        p.set_abs(f"paw_{s}", R(x=paw_pitch))

    def hind(p, s, hock, paw_pitch=0.0, hk=0.0):
        p.ik(f"thigh_{s}", f"shin_{s}", f"hock_{s}", hock, V((0, -1, 0)), V((0, -1, 0)))
        p.set_abs(f"hock_{s}", R(x=hk))
        p.set_abs(f"hpaw_{s}", R(x=paw_pitch))

    def stand(p, drop=0.0, shift=0.0):
        p.move("pelvis", (0, shift, -drop))
        for s in "lr":
            front(p, s, P.head[f"pastern_{s}"].copy())
            hind(p, s, P.head[f"hock_{s}"].copy())

    def tail(p, a, b, lift=0.0):
        for i in range(1, 5):
            p.r(f"tail{i}", z=a * math.sin(b - i * 0.6), x=lift / i)

    def ears(p, a):
        p.r("ear_l", y=-a)
        p.r("ear_r", y=a)

    def idle(p, t, u):
        br = math.sin(2 * math.pi * u * 8)
        stand(p, 0.008 + 0.003 * math.sin(2 * math.pi * u * 2))
        p.r("spine2", x=0.8 * br)
        look = keys(u, [(0, 0), (0.2, 0), (0.3, 24), (0.45, 22), (0.58, -18), (0.72, -16), (0.85, 0), (1, 0)])
        p.r("neck1", z=look * 0.35, x=2 * math.sin(2 * math.pi * u))
        p.r("neck2", z=look * 0.3)
        p.r("head", z=look * 0.4, x=br * 1.2, y=look * 0.2)
        p.r("jaw", x=12 + 4 * br)
        tail(p, 9, 2 * math.pi * u * 4)
        ears(p, keys(u, [(0, 0), (0.28, 0), (0.31, 16), (0.45, 12), (0.5, 0), (1, 0)]))

    def paw_path(f, duty, stride, lift):
        if f < duty:
            return -stride / 2 + stride * f / duty, 0.0
        k = (f - duty) / (1 - duty)
        m = stride / duty * (1 - duty)
        y = ((2 * k**3 - 3 * k**2 + 1) * stride / 2 + (k**3 - 2 * k**2 + k) * m + (-2 * k**3 + 3 * k**2) * -stride / 2 + (k**3 - k**2) * m)
        return y, lift * math.sin(math.pi * k)

    def run(p, t, u):
        # transverse gallop
        duty, stride = 0.26, 0.40
        w = 2 * math.pi * u
        pitch = 7 * math.sin(w + 0.4)
        p.move("pelvis", (0, 0, 0.02 + 0.045 * math.sin(w - 1.9) - 0.05))
        p.r("pelvis", x=pitch)
        flex = math.sin(w - 0.2)
        p.r("spine1", x=-pitch - 9 * flex)
        p.r("spine2", x=9 * flex)
        p.r("neck1", x=14 - 7 * math.sin(w + 0.9))
        p.r("neck2", x=6)
        p.r("head", x=-14 + 7 * math.sin(w + 0.9))
        p.r("jaw", x=16 + 6 * math.sin(2 * w))
        for i in range(1, 5):
            p.r(f"tail{i}", x=24 / (1 + 0.3 * i) + 9 * math.sin(w - i * 0.7))
        ears(p, 22 + 8 * math.sin(2 * w))
        for s, off, offh in (("l", 0.62, 0.02), ("r", 0.50, 0.14)):
            y, z = paw_path((u + off) % 1.0, duty, stride, 0.17)
            c = P.head[f"pastern_{s}"].copy()
            up = z / 0.17
            front(p, s, V((c.x, c.y - 0.03 + y, c.z + z)), paw_pitch=55 * up, pastern=60 * up)
            y, z = paw_path((u + offh) % 1.0, duty, stride, 0.15)
            h = P.head[f"hock_{s}"].copy()
            up = z / 0.15
            k = ((u + offh) % 1.0) / duty
            push = 22 * smoothstep(0.5, 1.0, k) if k < 1 else 22 * (1 - up)
            hind(p, s, V((h.x, h.y - 0.06 + y, h.z + z + 0.012 * push / 22)), paw_pitch=45 * up, hk=push - 30 * up)

    def bark(p, t, u):
        b1 = keys(u, [(0, 0), (0.1, -0.5), (0.18, 1), (0.34, 0), (0.44, -0.4), (0.52, 1), (0.7, 0), (1, 0)])
        s = max(b1, 0)
        stand(p, 0.03 + 0.03 * s, -0.03 * s + 0.02)
        p.r("spine2", x=-3 * b1)
        p.r("neck1", x=8 - 9 * b1)
        p.r("neck2", x=-7 * b1)
        p.r("head", x=2 - 13 * b1)
        p.r("jaw", x=6 + 34 * s)
        tail(p, 5, t * 20, 14)
        ears(p, 14 * s)

    def lie(p, t, u):
        br = math.sin(2 * math.pi * u * 3)
        # sphinx: chest and belly on the floor, forelegs stretched out, hocks flat
        p.move("pelvis", (0, 0, -0.415))
        p.r("spine2", x=0.7 * br - 1)
        p.r("neck1", x=-12 + 1.5 * math.sin(2 * math.pi * u))
        p.r("neck2", x=-4)
        p.r("head", x=14 + br, z=6 * keys(u, [(0, 0), (0.3, 0), (0.45, 1), (0.7, 1), (0.85, 0), (1, 0)]))
        p.r("jaw", x=7 + 3 * br)
        for s, x in (("l", 1), ("r", -1)):
            p.r(f"scapula_{s}", x=18)
            c = P.head[f"pastern_{s}"]
            p.ik(f"upperarm_{s}", f"forearm_{s}", f"pastern_{s}", V((c.x + 0.012 * x, -0.56, 0.05)), V((0.35 * x, 1, -0.2)), V((0, 1, 0)))
            p.set_abs(f"pastern_{s}", R(x=-84))
            p.set_abs(f"paw_{s}", R(x=-6))
            h = P.head[f"hock_{s}"]
            p.ik(f"thigh_{s}", f"shin_{s}", f"hock_{s}", V((h.x + 0.085 * x, 0.30, 0.055)), V((0.55 * x, -1, 0.1)), V((0, -1, 0)))
            p.set_abs(f"hock_{s}", R(x=-84))
            p.set_abs(f"hpaw_{s}", R(x=-6))
        p.r("tail1", x=-28, z=14)
        p.r("tail2", x=8, z=28)
        p.r("tail3", z=30, x=25)
        p.r("tail4", z=25, x=18)

    for n, s, f in [("bekle-loop", 6.0, idle), ("kos-loop", 0.5, run), ("havla", 1.3, bark), ("yat-loop", 6.0, lie)]:
        make_anim(rig, P, n, s, f)
    print("SPEED kos", 0.40 / (0.26 * 0.5))
    bpy.ops.wm.save_as_mainfile(filepath=BLEND)
    export_glb(OUT + "/karabas.glb", [rig, bpy.data.objects["karabas_govde"], bpy.data.objects["karabas_kurk"]])


def preview(which):
    bpy.ops.wm.open_mainfile(filepath=BLEND)
    rig = bpy.data.objects["Iskelet"]
    d = ONIZ + "/karabas"
    os.makedirs(d, exist_ok=True)
    if which == "turn":
        files = []
        for name, ang in [("on", 15), ("yan", 90), ("34", 45), ("arka", 150)]:
            a = math.radians(ang)
            f = f"{d}/turn_{name}.png"
            render(f, (2.6 * math.sin(a), -2.6 * math.cos(a), 0.9), (0, -0.05, 0.5), "studio", 60, (900, 700), 24)
            files.append(f)
        sheet(f"{d}/turn.png", files, 2)
        render(f"{d}/yuz.png", (0.45, -1.45, 0.98), (0, -0.65, 0.85), "studio", 70, (800, 700), 32)
    else:
        files = []
        for spec in which.split(","):
            name, frac = spec.split(":")
            set_frame_of(rig, name, float(frac))
            a = math.radians(80)
            f = f"{d}/a_{name}_{frac}.png"
            render(f, (2.7 * math.sin(a), -2.7 * math.cos(a), 0.85), (0, -0.05, 0.45), "studio", 60, (640, 480), 10)
            files.append(f)
        sheet(f"{d}/anim.png", files, 4)


args = sys.argv[sys.argv.index("--") + 1:]
if "model" in args:
    build()
if "anim" in args:
    animate()
for a in args:
    if a.startswith("render="):
        preview(a[7:])
