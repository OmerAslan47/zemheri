"""blender -b --factory-startup -P prop_yap.py : chopping stump, firewood, woodpile, sacks, rope coil, pitchfork."""
import bpy, bmesh, math, random, json, os, sys
from mathutils import Vector, Matrix, noise
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
PROJE = os.path.expanduser("~/Desktop/Oyun/proje").replace("\\", "/")
TMP = os.path.expanduser("~/zemheri_gecici/doku_ve_hazir_model").replace("\\", "/")
T = TMP + "/raw/prop"

def material(name, key, rough=0.85, metal=0.0):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    def tex(p, data=False):
        n = nt.nodes.new("ShaderNodeTexImage"); n.image = bpy.data.images.load(p, check_existing=True)
        if data: n.image.colorspace_settings.name = "Non-Color"
        return n
    nt.links.new(tex(f"{T}/{key}_renk.jpg").outputs["Color"], b.inputs["Base Color"])
    nm = nt.nodes.new("ShaderNodeNormalMap")
    nt.links.new(tex(f"{T}/{key}_normal.jpg", True).outputs["Color"], nm.inputs["Color"])
    nt.links.new(nm.outputs["Normal"], b.inputs["Normal"])
    b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    return m

def obj(name, verts, faces, uvs, mats, matidx, smooth_angle=45):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces)
    for m in mats: me.materials.append(m)
    lay = me.uv_layers.new(name="UVMap")
    for p, uv, mi in zip(me.polygons, uvs, matidx):
        p.material_index = mi; p.use_smooth = True
        for li, t in zip(p.loop_indices, uv): lay.data[li].uv = t
    me.set_sharp_from_angle(angle=math.radians(smooth_angle))
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
    return o

def prism(name, ring, length, mats, side_mats, seg=4, seed=0, rough=0.006, uvs=1.6):
    """extrude a 2D outline (x,z) along y; side_mats[i] = material of side i; caps use mats[2] (end grain)"""
    r = random.Random(seed); n = len(ring)
    V, F, U, MI = [], [], [], []
    for j in range(seg + 1):
        y = length * (j / seg - 0.5)
        for x, z in ring:
            k = 1 + noise.noise(Vector((x * 14, y * 9 + seed, z * 14))) * 0.09
            V.append(Vector((x * k, y + r.uniform(-rough, rough), z * k)))
    per = [0]
    for i in range(n):
        a, b = ring[i], ring[(i + 1) % n]
        per.append(per[-1] + math.dist(a, b))
    for j in range(seg):
        for i in range(n):
            a = j * n + i; b = j * n + (i + 1) % n
            F.append([a, a + n, b + n, b])
            v0, v1 = length * j / seg * uvs, length * (j + 1) / seg * uvs
            u0, u1 = per[i] * uvs, per[i + 1] * uvs
            U.append([(u0, v0), (u0, v1), (u1, v1), (u1, v0)]); MI.append(side_mats[i])
    R = max(math.hypot(x, z) for x, z in ring)
    cap_uv = lambda x, z: (0.5 + x / (2.15 * R), 0.5 + z / (2.15 * R))
    for j, order in ((0, range(n)), (seg, range(n - 1, -1, -1))):
        idx = [j * n + i for i in order]
        F.append(idx); U.append([cap_uv(*ring[i]) for i in order]); MI.append(2)
    o = obj(name, V, F, U, mats, MI, 38)
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free()
    return o

def wood_mats():
    return [material("kabuk", "kabuk", 0.93), material("odun", "odun", 0.8), material("kesit", "kesit", 0.82)]

def split_log(seed, L=0.36, R=0.085):
    r = random.Random(seed)
    span = r.choice([math.pi * 0.5, math.pi * 0.66, math.pi, math.pi * 0.5])
    k = max(3, int(span / 0.35))
    arc = [(R * math.cos(math.pi / 2 - span / 2 + span * i / k), R * math.sin(math.pi / 2 - span / 2 + span * i / k)) for i in range(k + 1)]
    ring = [(0.0, 0.0)] + arc
    cz = sum(p[1] for p in ring) / len(ring)
    ring = [(x, z - cz) for x, z in ring]
    side = [1] + [0] * k + [1]
    return prism("odun", ring, L * r.uniform(0.85, 1.15), wood_mats(), side, 3, seed)

def stump():
    R, H, n, seg = 0.24, 0.46, 24, 6
    r = random.Random(4); V, F, U, MI = [], [], [], []
    for j in range(seg + 1):
        t = j / seg
        for i in range(n):
            a = 2 * math.pi * i / n
            flare = 1 + max(0, 0.35 - t) ** 2 * (1.6 + 1.4 * math.sin(a * 5 + 1))
            k = flare * (1 + 0.09 * noise.noise(Vector((math.cos(a) * 3, math.sin(a) * 3, t * 4))))
            V.append(Vector((R * k * math.cos(a), R * k * math.sin(a), H * t + (0.018 * math.cos(a) if j == seg else 0))))
    for j in range(seg):
        for i in range(n):
            a = j * n + i; b = j * n + (i + 1) % n
            F.append([a, b, b + n, a + n])
            u0, u1, v0, v1 = i / n * 2, (i + 1) / n * 2, H * j / seg * 1.6, H * (j + 1) / seg * 1.6
            U.append([(u0, v0), (u1, v0), (u1, v1), (u0, v1)]); MI.append(0)
    top = [seg * n + i for i in range(n)]
    F.append(top); MI.append(2)
    U.append([(0.5 + V[i].x / (2.1 * R), 0.5 + V[i].y / (2.1 * R)) for i in top])
    return obj("kutuk", V, F, U, wood_mats(), MI, 40)

def woodpile():
    r = random.Random(8); parts = []
    y = 0
    for row in range(6):
        x = -0.75 + (0.07 if row % 2 else 0)
        while x < 0.72:
            o = split_log(int(r.random() * 1e6), 0.38, r.uniform(0.072, 0.095))
            o.rotation_euler = (0, r.uniform(0, 6.28), r.uniform(-0.05, 0.05))
            o.location = (x, r.uniform(-0.025, 0.025), 0.075 + row * 0.118 + r.uniform(-0.008, 0.008))
            parts.append(o); x += r.uniform(0.125, 0.145)
    return join(parts, "odun_yigini")

def join(parts, name):
    bpy.context.view_layer.update()
    bpy.ops.object.select_all(action="DESELECT")
    for o in parts: o.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    if len(parts) > 1: bpy.ops.object.join()
    o = parts[0]; o.data.transform(o.matrix_world); o.matrix_world = Matrix(); o.name = name
    return o

def sack(seed, H, R, lean=0.0):
    r = random.Random(seed); n, seg = 28, 22
    prof = [(0, 0.80), (0.05, 0.98), (0.18, 1.06), (0.4, 1.0), (0.6, 0.92), (0.72, 0.76), (0.80, 0.42), (0.845, 0.22), (0.89, 0.34), (1.0, 0.46)]
    def pr(t):
        for (a, x), (b, y) in zip(prof, prof[1:]):
            if a <= t <= b: return x + (y - x) * (t - a) / (b - a)
        return 0.46
    V, F, U, MI = [], [], [], []
    for j in range(seg + 1):
        t = j / seg
        for i in range(n):
            a = 2 * math.pi * i / n
            fold = noise.noise(Vector((math.cos(a) * 2.2 + seed, math.sin(a) * 2.2, t * 3.5))) * 0.16
            fold += noise.noise(Vector((math.cos(a) * 6, math.sin(a) * 6, t * 9 + seed))) * 0.07
            pleat = math.sin(a * 9 + seed) * 0.16 * max(0, 1 - abs(t - 0.86) / 0.18)
            k = R * pr(t) * (1 + fold + pleat)
            V.append(Vector((k * math.cos(a) * 1.08 + lean * t * t, k * math.sin(a) * 0.88, H * t * (1 + 0.03 * fold))))
    for j in range(seg):
        for i in range(n):
            a = j * n + i; b = j * n + (i + 1) % n
            F.append([a, b, b + n, a + n])
            u0, u1, v0, v1 = i / n * 4, (i + 1) / n * 4, j / seg * 2 * H / 0.6, (j + 1) / seg * 2 * H / 0.6
            U.append([(u0, v0), (u1, v0), (u1, v1), (u0, v1)]); MI.append(0)
    F.append([i for i in range(n - 1, -1, -1)]); MI.append(0)
    U.append([(V[i].x, V[i].y) for i in range(n - 1, -1, -1)])
    top = [seg * n + i for i in range(n)]
    for i in top: V[i] = V[i] + Vector((0, 0, r.uniform(-0.02, 0.02)))
    F.append(top); MI.append(0); U.append([(V[i].x * 3, V[i].y * 3) for i in top])
    mats = [material("cuval", "cuval", 0.95), material("ip", "ip", 0.9)]
    o = obj("cuval", V, F, U, mats, MI, 60)
    z = H * 0.845
    ring = [Vector((R * 0.25 * math.cos(a) * 1.1 + lean * 0.71, R * 0.25 * math.sin(a) * 0.92, z + 0.006 * math.sin(3 * a)))
            for a in [2 * math.pi * k / 24 for k in range(25)]]
    tail = [ring[-1], ring[-1] + Vector((0.05, -0.02, -0.05)), ring[-1] + Vector((0.075, -0.03, -0.14))]
    return join([o, tube("bag", ring, 0.012, 6, mats[1]), tube("uc", tail, 0.009, 5, mats[1])], "cuval")

def tube(name, pts, rad, sides, mat, vscale=None, taper=1.0):
    V, F, U = [], [], []; side = None; dist = 0; rings = []
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        ref = Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((1, 0, 0))
        a = d.cross(ref).normalized() if side is None else (side - d * side.dot(d)).normalized()
        side = a; b = d.cross(a)
        if i: dist += (p - pts[i - 1]).length
        rr = rad * (1 + (taper - 1) * i / (len(pts) - 1))
        base = len(V)
        for k in range(sides):
            t = 2 * math.pi * k / sides
            V.append(p + (a * math.cos(t) + b * math.sin(t)) * rr)
        rings.append((base, dist * (vscale or 1 / (7 * rad))))
    for (b0, v0), (b1, v1) in zip(rings, rings[1:]):
        for k in range(sides):
            k2 = (k + 1) % sides
            F.append([b0 + k, b0 + k2, b1 + k2, b1 + k])
            U.append([(k / sides, v0), ((k + 1) / sides, v0), ((k + 1) / sides, v1), (k / sides, v1)])
    for base, rev in ((rings[0][0], True), (rings[-1][0], False)):
        idx = [base + k for k in range(sides)]
        if rev: idx.reverse()
        F.append(idx); U.append([(0.5 + 0.1 * math.cos(k), 0.5 + 0.1 * math.sin(k)) for k in range(sides)])
    return obj(name, V, F, U, [mat], [0] * len(F), 60)

def rope_coil():
    r = random.Random(3); mat = material("ip", "ip", 0.92)
    pts = []; loops = 7; steps = 36
    for i in range(loops * steps + 1):
        t = i / steps; a = 2 * math.pi * t
        R = 0.19 + 0.014 * math.sin(t * 2.7) + 0.011 * noise.noise(Vector((t * 1.7, 0, 0)))
        cx, cy = 0.012 * math.sin(t * 2.1), 0.012 * math.cos(t * 1.4)
        pts.append(Vector((cx + R * math.cos(a), cy + R * math.sin(a) * 0.93, 0.013 + 0.0105 * t + 0.004 * math.sin(a * 2 + t))))
    e = pts[-1]
    pts += [e + Vector((-0.04, 0.09, -0.01)), e + Vector((-0.1, 0.13, -0.045)), e + Vector((-0.2, 0.14, -0.07))]
    for p in pts[-3:]: p.z = max(p.z, 0.013)
    return tube("ip_kangal", pts, 0.012, 8, mat)

def pitchfork():
    wood = material("sap", "sap", 0.6); iron = material("demir", "demir", 0.5, 0.75)
    V = Vector
    parts = [tube("sap", [V((0, 0, 0)), V((0.004, 0, 0.45)), V((-0.003, 0, 0.9)), V((0, 0, 1.22))], 0.019, 10, wood, 3, 0.93),
             tube("bas", [V((-0.155, 0, 1.235)), V((0, 0, 1.22)), V((0.155, 0, 1.235))], 0.024, 8, wood, 3)]
    for i, x in enumerate((-0.14, -0.07, 0.0, 0.07, 0.14)):
        pts = [V((x, 0, 1.22)), V((x * 1.1, -0.01, 1.34)), V((x * 1.22, -0.035, 1.46)), V((x * 1.3, -0.08, 1.57))]
        parts.append(tube(f"dis{i}", pts, 0.0135, 7, wood, 4, 0.35))
    for z, rad in ((1.16, 0.023), (1.19, 0.024)):
        parts.append(tube("bilezik", [V((0, 0, z)), V((0, 0, z + 0.018))], rad, 12, iron))
    return join(parts, "yaba")

res = {}
def export(maker, name, desc, snow=False):
    for karli in ([False, True] if snow else [False]):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        o = maker()
        nm = name + ("_karli" if karli else "")
        lo = Vector(map(min, zip(*[v.co for v in o.data.vertices]))); hi = Vector(map(max, zip(*[v.co for v in o.data.vertices])))
        o.data.transform(Matrix.Translation(-Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))))
        o.name = nm if not karli else nm + "_govde"; o.data.name = o.name
        obs = [o]
        if karli:
            import model_snow
            bpy.context.view_layer.update()
            c = model_snow.snow_cap(o, model_snow.snow_material(), 0.06)
            obs.append(c)
        d = f"{PROJE}/modeller/hazir/{nm}"; os.makedirs(d, exist_ok=True)
        bpy.ops.export_scene.gltf(filepath=f"{d}/{nm}.glb", export_format="GLB", export_yup=True, export_animations=False)
        n = 0
        for x in obs: x.data.calc_loop_triangles(); n += len(x.data.loop_triangles)
        res[nm] = {"yol": f"res://modeller/hazir/{nm}/{nm}.glb",
                   "boyut_m": [round(hi.x - lo.x, 3), round(hi.z - lo.z, 3), round(hi.y - lo.y, 3)], "ucgen": n,
                   "aciklama_tr": ("Karlı: " if karli else "") + desc, "dugumler": [x.name for x in obs],
                   "mb": round(os.path.getsize(f"{d}/{nm}.glb") / 1e6, 2), "kaynak": "kendi uretimimiz"}
        print(nm, n, res[nm]["boyut_m"], flush=True)

export(stump, "kutuk", "Odun kırma kütüğü", True)
export(lambda: split_log(5), "odun_1", "Yarılmış odun (alınabilir)")
export(lambda: split_log(12), "odun_2", "Yarılmış odun (alınabilir)")
export(woodpile, "odun_yigini", "İstiflenmiş odun yığını", True)
export(lambda: sack(2, 0.82, 0.25), "cuval_1", "Dolu çuval")
export(lambda: sack(7, 0.62, 0.23, 0.07), "cuval_2", "Yana yatkın küçük çuval")
export(rope_coil, "ip_kangal", "Kangal kendir ip (fırtınada ip hattı)")
export(pitchfork, "yaba", "Ahşap yaba (tırmık çatal)")
json.dump(res, open(TMP + "/raw/prop_kisim.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)
