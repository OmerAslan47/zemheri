"""blender -b --factory-startup -P agac.py : snowy conifers, bare winter trees and shrubs, each with a _lod1."""
import bpy, bmesh, math, random, json, os
from mathutils import Vector, Matrix
PROJE = os.path.expanduser("~/Desktop/Oyun/proje").replace("\\", "/")
TMP = os.path.expanduser("~/zemheri_gecici/doku_ve_hazir_model").replace("\\", "/")
TEX = TMP + "/raw/tree"
Z = Vector((0, 0, 1))

def material(name, color, normal=None, alpha=False, rough=0.85, cull=False):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    def tex(p, data=False):
        n = nt.nodes.new("ShaderNodeTexImage")
        n.image = bpy.data.images.load(p, check_existing=True)
        if data: n.image.colorspace_settings.name = "Non-Color"
        return n
    c = tex(color); nt.links.new(c.outputs["Color"], b.inputs["Base Color"])
    if alpha:           # Math(Greater Than) is what the glTF exporter reads as alphaMode MASK
        g = nt.nodes.new("ShaderNodeMath"); g.operation = "GREATER_THAN"; g.inputs[1].default_value = 0.4
        nt.links.new(c.outputs["Alpha"], g.inputs[0]); nt.links.new(g.outputs[0], b.inputs["Alpha"])
    if normal:
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nt.links.new(tex(normal, True).outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], b.inputs["Normal"])
    b.inputs["Roughness"].default_value = rough
    b.inputs["Specular IOR Level"].default_value = 0.25
    m.use_backface_culling = cull
    return m

class Mesh:
    def __init__(s): s.v = []; s.f = []; s.uv = []; s.mat = []; s.n = []
    def vert(s, p, n): s.v.append(p); s.n.append(n.normalized()); return len(s.v) - 1
    def face(s, idx, uvs, mat): s.f.append(idx); s.uv.append(uvs); s.mat.append(mat)
    def build(s, name, mats):
        me = bpy.data.meshes.new(name); me.from_pydata(s.v, [], s.f)
        for m in mats: me.materials.append(m)
        lay = me.uv_layers.new(name="UVMap")
        for p, uvs, mi in zip(me.polygons, s.uv, s.mat):
            p.material_index = mi; p.use_smooth = True
            for li, uv in zip(p.loop_indices, uvs): lay.data[li].uv = uv
        me.normals_split_custom_set_from_vertices(s.n)
        o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
        return o

def tube(M, pts, radii, sides, mat, v_scale=1.0, cap=False, up_only=False):
    rings = []; dist = 0.0
    side = None
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        ref = Z if abs(d.z) < 0.95 else Vector((1, 0, 0))
        a = d.cross(ref).normalized() if side is None else (side - d * side.dot(d)).normalized()
        side = a; b = d.cross(a).normalized()
        if i: dist += (p - pts[i - 1]).length
        ring = []
        for k in range(sides + 1):
            t = 2 * math.pi * k / sides
            nrm = a * math.cos(t) + b * math.sin(t)
            ring.append((M.vert(p + nrm * radii[i], nrm), k / sides, dist * v_scale))
        rings.append(ring)
    for r0, r1 in zip(rings, rings[1:]):
        for k in range(sides):
            q = [r0[k], r0[k + 1], r1[k + 1], r1[k]]
            M.face([x[0] for x in q], [(x[1], x[2]) for x in q], mat)
    if cap:
        c = M.vert(pts[-1], (pts[-1] - pts[-2]))
        for k in range(sides):
            M.face([rings[-1][k][0], rings[-1][k + 1][0], c], [(0, 0), (0.1, 0), (0.05, 0.1)], mat)

# ------------------------------------------------------------ conifers (materials: 0 bark, 1 needles, 2 snow)
def card(M, base, dirv, length, width, droop, lift, nx, ny, u0, mat, zoff=0.0, roll=0.0):
    """curved branch card; atlas column u0..u0+0.5, stem at v=0"""
    d = dirv.normalized()
    side = d.cross(Z).normalized() if abs(d.z) < 0.97 else Vector((1, 0, 0))
    up = side.cross(d).normalized()
    R = Matrix.Rotation(roll, 3, d); side = R @ side; up = R @ up
    grid = []
    for j in range(ny + 1):
        t = j / ny
        zc = -droop * math.sin(t * math.pi * 0.75) * length + lift * t * t * length
        c = base + d * (length * t) + Z * (zc + zoff)
        row = []
        for i in range(nx + 1):
            s = i / nx - 0.5
            p = c + side * (s * width) - Z * (abs(s) ** 1.6 * width * 0.32)
            if p.z < 0.07: p.z = 0.07 + 0.03 * s + zoff      # low boughs rest on the snow, not under it
            n = up * 0.75 + Z * 0.5 + side * (s * 0.9) + d * 0.25
            row.append((M.vert(p, n), (u0 + (i / nx) * 0.5, t)))
        grid.append(row)
    for j in range(ny):
        for i in range(nx):
            q = [grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]]
            M.face([x[0] for x in q], [x[1] for x in q], mat)

def conifer(seed, H, Rmax, step, per, first, lod, dense=1.0):
    r = random.Random(seed)
    M = Mesh()
    tr = 0.018 * H + 0.02
    lean = Vector((r.uniform(-1, 1), r.uniform(-1, 1), 0)) * 0.012 * H
    tp = [Vector((0, 0, -0.08))] + [lean * (t * t) + Z * (H * t) for t in (0.02, 0.1, 0.3, 0.55, 0.8, 0.97)]
    rad = [tr * 1.45, tr * 1.15, tr, tr * 0.8, tr * 0.55, tr * 0.3, 0.008]
    tube(M, tp, rad, 9 if lod == 0 else 5, 0, v_scale=0.9)
    def axis(z): return lean * (z / H) ** 2
    z = first
    nx, ny = (2, 4) if lod == 0 else (1, 2)
    st = step if lod == 0 else step * 2.1
    az = 0.0
    while z < H * 0.93:
        k = 1 - (z - first) / (H - first)
        R = 0.22 + Rmax * k ** 0.82
        n = per if lod == 0 else max(3, per - 2)
        az += r.uniform(0.6, 1.4)
        for b in range(n):
            a = az + 2 * math.pi * b / n + r.uniform(-0.3, 0.3)
            zb = z + r.uniform(-0.45, 0.45) * st
            L = R * r.uniform(0.78, 1.12) * (1.0 if lod == 0 else 1.05)
            pitch = -0.28 + 0.75 * (1 - k) ** 2 + r.uniform(-0.1, 0.1)   # low branches hang, top ones rise
            d = Vector((math.cos(a) * math.cos(pitch), math.sin(a) * math.cos(pitch), math.sin(pitch)))
            base = axis(zb) + Z * zb
            w = L * r.uniform(0.66, 0.82) * dense * (1.0 if lod == 0 else 1.25)
            droop = 0.10 + 0.14 * k; lift = 0.10 + 0.08 * k
            roll = r.uniform(-0.18, 0.18)
            card(M, base, d, L, w, droop, lift, nx, ny, 0.0, 1, roll=roll)
            if r.random() < 0.92:
                card(M, base, d, L * 0.96, w * 0.96, droop, lift, nx, ny, 0.5, 2, zoff=0.022 + 0.018 * L, roll=roll)
            if lod == 0 and r.random() < 0.55:                # hanging side spray for volume from below
                card(M, base + d * (L * 0.25) - Z * 0.04, d, L * 0.6, w * 0.6, droop + 0.22, 0.0, 1, 2, 0.0, 1, roll=r.uniform(-0.9, 0.9))
        z += st * r.uniform(0.85, 1.15) * (0.75 + 0.35 * k)
    top = axis(H) + Z * (H * 0.88)
    for i in range(4 if lod == 0 else 2):                 # spire
        a = i * math.pi / (4 if lod == 0 else 2)
        d = Vector((math.cos(a) * 0.07, math.sin(a) * 0.07, 1))
        L = H * 0.14 + 0.1
        card(M, top - Z * 0.1, d, L, L * 0.55, 0, 0, 1, 2, 0.0, 1, roll=a)
    for i in range(5):
        a = i * 1.26
        d = Vector((math.cos(a), math.sin(a), 0.35))
        card(M, top, d, 0.12 + H * 0.028, 0.1 + H * 0.022, 0.05, 0.1, 1, 2, 0.5, 2)
    return M

# ------------------------------------------------------------ bare trees (materials: 0 bark, 1 snow)
def grow(M, r, p, d, length, radius, level, maxlevel, sides_scale, lod):
    seg = 4 if level == 0 else 3
    pts = [p]; rads = [radius]; dv = d.normalized()
    for i in range(1, seg + 1):
        jit = Vector((r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(-1, 1))) * (0.12 if level == 0 else 0.26)
        dv = (dv + jit + Z * (0.10 if level else 0.0)).normalized()
        pts.append(pts[-1] + dv * (length / seg))
        rads.append(max(0.004, radius * (1 - 0.45 * i / seg)))
    sides = max(3, [10, 7, 5, 3, 3, 3][level] - sides_scale)
    tube(M, pts, rads, sides, 0, v_scale=0.9, cap=level >= maxlevel - 1)
    # snow lying on the upper side of thick, flattish limbs
    if level >= 1 and level <= (3 if lod == 0 else 2) and abs((pts[-1] - pts[0]).normalized().z) < 0.82:
        sp = [q + Z * (ra * 0.78) for q, ra in zip(pts, rads)]
        sr = [ra * (0.45 if i in (0, seg) else 0.82 + r.uniform(-0.1, 0.22)) for i, ra in enumerate(rads)]
        tube(M, sp, sr, 5 if lod == 0 else 3, 1, v_scale=1.0, cap=True)
    if level >= maxlevel: return
    kids = [5, 4, 4, 3, 3][level]
    for k in range(kids):
        t = 0.3 + 0.7 * (k + r.uniform(0.2, 0.8)) / kids
        i = min(int(t * seg), seg - 1); f = t * seg - i
        bp = pts[i].lerp(pts[i + 1], f); br = rads[i] + (rads[i + 1] - rads[i]) * f
        a = k * 2.4 + r.uniform(-0.5, 0.5)
        ref = dv.orthogonal().normalized()
        side = Matrix.Rotation(a, 3, dv) @ ref
        ang = r.uniform(0.6, 1.15)
        cd = (dv * math.cos(ang) + side * math.sin(ang) + Z * 0.22).normalized()
        grow(M, r, bp, cd, length * r.uniform(0.5, 0.72) * (1.15 - 0.4 * t), br * r.uniform(0.55, 0.7), level + 1, maxlevel, sides_scale, lod)
    grow(M, r, pts[-1], dv, length * 0.6, rads[-1], level + 1, maxlevel, sides_scale, lod)

def bare(seed, H, radius, lod, levels=4):
    r = random.Random(seed); M = Mesh()
    grow(M, r, Vector((0, 0, -0.08)), Vector((r.uniform(-.1, .1), r.uniform(-.1, .1), 1)), H * 0.42, radius, 0,
         levels if lod == 0 else levels - 1, 0 if lod == 0 else 2, lod)
    return M

def shrub(seed, H, lod):
    r = random.Random(seed); M = Mesh()
    for s in range(7):
        a = s * 0.9 + r.uniform(-.3, .3)
        d = Vector((math.cos(a) * r.uniform(.3, .8), math.sin(a) * r.uniform(.3, .8), 1))
        grow(M, r, Vector((math.cos(a) * 0.08, math.sin(a) * 0.08, -0.03)), d, H * r.uniform(0.4, 0.6), 0.017, 2,
             4 if lod == 0 else 3, 1, lod)
    return M

def mats(kind):
    bark = material("kabuk", TEX + "/kabuk_renk.jpg", TEX + "/kabuk_normal.jpg", rough=0.92)
    if kind == "conifer":
        return [bark,
                material("igne", TEX + "/dal_atlas.png", None, alpha=True, rough=0.8),
                material("kar_dal", TEX + "/dal_atlas.png", TEX + "/dal_normal.jpg", alpha=True, rough=0.6, cull=True)]
    return [bark, material("kar", TMP + "/raw/kar_1k/renk.jpg", TMP + "/raw/kar_1k/normal.jpg", rough=0.6)]

res = {}
def emit(name, kind, maker, desc):
    for lod in (0, 1):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        nm = name + ("_lod1" if lod else "")
        o = maker(lod).build(nm, mats(kind))
        d = f"{PROJE}/modeller/hazir/{name}"; os.makedirs(d, exist_ok=True)
        bpy.ops.export_scene.gltf(filepath=f"{d}/{nm}.glb", export_format="GLB", export_yup=True, export_animations=False)
        o.data.calc_loop_triangles()
        xs = [v.co for v in o.data.vertices]
        size = [max(v[i] for v in xs) - min(v[i] for v in xs) for i in (0, 2, 1)]
        res[nm] = {"yol": f"res://modeller/hazir/{name}/{nm}.glb", "boyut_m": [round(s, 2) for s in size],
                   "ucgen": len(o.data.loop_triangles), "aciklama_tr": desc + (" (uzak LOD)" if lod else ""),
                   "dugumler": [nm], "mb": round(os.path.getsize(f"{d}/{nm}.glb") / 1e6, 2),
                   "kaynak": "kendi uretimimiz; doku: fir_tree_01 / pine_bark (Poly Haven CC0)"}
        print(nm, res[nm]["ucgen"], res[nm]["boyut_m"], flush=True)

#          seed  H    Rmax step  per first
CON = [("cam_karli_1", 11, 11.0, 2.3, 0.27, 7, 1.7, "Uzun karlı köknar"),
       ("cam_karli_2", 23, 8.5, 1.55, 0.23, 7, 0.9, "Dar, sivri karlı ladin"),
       ("cam_karli_3", 37, 6.5, 2.1, 0.25, 7, 0.55, "Geniş etekli karlı çam"),
       ("cam_karli_4", 41, 3.6, 1.15, 0.19, 6, 0.3, "Genç karlı köknar"),
       ("cam_karli_5", 53, 1.7, 0.62, 0.13, 6, 0.12, "Karlı küçük fidan")]
for name, seed, H, R, step, per, first, desc in CON:
    emit(name, "conifer", lambda lod: conifer(seed, H, R, step, per, first, lod), desc)
emit("agac_ciplak_1", "bare", lambda lod: bare(5, 7.5, 0.19, lod), "Yapraksız karlı ağaç")
emit("agac_ciplak_2", "bare", lambda lod: bare(17, 5.5, 0.13, lod), "Yapraksız karlı genç ağaç")
emit("agac_ciplak_3", "bare", lambda lod: bare(29, 9.0, 0.27, lod), "Yaşlı yapraksız karlı ağaç")
emit("cali_karli_1", "bare", lambda lod: shrub(3, 1.2, lod), "Karlı kuru çalı")
emit("cali_karli_2", "bare", lambda lod: shrub(9, 0.8, lod), "Karlı alçak çalı")
json.dump(res, open(TMP + "/raw/agac_kisim.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)
