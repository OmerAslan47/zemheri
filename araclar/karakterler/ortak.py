"""Shared helpers for ZEMHERI character generation (run through calistir.sh)."""
import bpy, bmesh, addon_utils, math, os, sys
import numpy as np
from concurrent.futures import ThreadPoolExecutor
from mathutils import Vector, Matrix, Quaternion, noise as mnoise
from mathutils.bvhtree import BVHTree

SCRATCH = os.path.expanduser(r"~/zemheri_gecici/karakterler").replace("\\", "/")
OUT = os.path.expanduser(r"~/Desktop/Oyun/proje/modeller/karakter").replace("\\", "/")
ONIZ = SCRATCH + "/onizleme"
TEX = SCRATCH + "/tex"
os.makedirs(TEX, exist_ok=True)
FPS = 30
MPFB = SCRATCH + "/blender_user/extensions/user_default/mpfb"


def clear():
    bpy.ops.wm.read_homefile(use_empty=True)
    addon_utils.enable("bl_ext.user_default.mpfb", default_set=True)
    bpy.context.scene.render.fps = FPS


def services():
    from bl_ext.user_default.mpfb.services.humanservice import HumanService
    from bl_ext.user_default.mpfb.services.targetservice import TargetService
    return HumanService, TargetService


# ---------------------------------------------------------------- MPFB human
def make_human(macro, targets):
    """Returns (basemesh, rig) with all targets baked in; helper geometry still present."""
    H, T = services()
    d = T.get_default_macro_info_dict()
    for k, v in macro.items():
        d[k] = v
    o = H.create_human(macro_detail_dict=d, feet_on_ground=True)
    for rel, w in targets:
        p = f"{MPFB}/data/targets/{rel}.target.gz"
        if not os.path.isfile(p):
            raise FileNotFoundError(p)
        T.load_target(o, p, weight=w, name=rel.replace("/", "_"))
    H.add_builtin_rig(o, "game_engine")
    rig = o.parent
    # bake shape keys into the mesh
    bpy.context.view_layer.objects.active = o
    for ob in bpy.context.selected_objects:
        ob.select_set(False)
    o.select_set(True)
    bpy.ops.object.shape_key_add(from_mix=True)
    co = np.empty(len(o.data.vertices) * 3, np.float32)
    o.data.shape_keys.key_blocks[-1].data.foreach_get("co", co)
    o.shape_key_clear()
    o.data.vertices.foreach_set("co", co)
    o.data.update()
    for m in list(o.modifiers):
        o.modifiers.remove(m)
    o.parent = None
    bpy.context.view_layer.update()
    return o, rig


def coords(o):
    a = np.empty(len(o.data.vertices) * 3, np.float64)
    o.data.vertices.foreach_get("co", a)
    return a.reshape(-1, 3)


def set_coords(o, a):
    o.data.vertices.foreach_set("co", a.astype(np.float32).ravel())
    o.data.update()


def normals(o):
    o.data.update()
    a = np.empty(len(o.data.vertices) * 3, np.float32)
    o.data.vertex_normals.foreach_get("vector", a)
    return a.reshape(-1, 3).astype(np.float64)


def group_weights(o, name):
    n = len(o.data.vertices)
    w = np.zeros(n)
    g = o.vertex_groups.get(name)
    if g is None:
        return w
    gi = g.index
    for v in o.data.vertices:
        for e in v.groups:
            if e.group == gi:
                w[v.index] = e.weight
    return w


def joint(o, name, co=None):
    """Centre of an MPFB joint cube vertex group."""
    co = coords(o) if co is None else co
    w = group_weights(o, name)
    return co[w > 0.5].mean(axis=0)


def all_weights(o, rig):
    """(n_verts, n_bones) normalised weight matrix in rig bone order."""
    names = [b.name for b in rig.data.bones]
    gmap = {g.index: names.index(g.name) for g in o.vertex_groups if g.name in names}
    W = np.zeros((len(o.data.vertices), len(names)))
    for v in o.data.vertices:
        for e in v.groups:
            if e.group in gmap:
                W[v.index, gmap[e.group]] = e.weight
    s = W.sum(1)
    W[s > 0] /= s[s > 0, None]
    return W, names


def assign_weights(o, rig, W, names, limit=4):
    o.vertex_groups.clear()
    groups = [o.vertex_groups.new(name=n) for n in names]
    for i in range(W.shape[0]):
        row = W[i]
        idx = np.argsort(row)[::-1][:limit]
        s = row[idx].sum()
        if s <= 0:
            continue
        for j in idx:
            if row[j] > 0:
                groups[j].add([i], float(row[j] / s), 'REPLACE')


def bind(o, rig):
    o.parent = rig
    o.matrix_parent_inverse = Matrix.Identity(4)
    for m in list(o.modifiers):
        if m.type == 'ARMATURE':
            o.modifiers.remove(m)
    mod = o.modifiers.new("Armature", 'ARMATURE')
    mod.object = rig


def delete_verts(o, keep_mask):
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not keep_mask[v.index]], context='VERTS')
    bm.to_mesh(o.data)
    bm.free()
    o.data.update()


def new_object(name, verts, faces, uvs=None, smooth=True):
    """uvs: per face list of per corner (u,v)."""
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(map(float, v)) for v in verts], [], [tuple(f) for f in faces])
    if uvs is not None:
        layer = me.uv_layers.new(name="UVMap")
        li = 0
        for f in uvs:
            for c in f:
                layer.data[li].uv = c
                li += 1
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    me.update()
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    return o


def select_only(*obs):
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]


def join(obs):
    select_only(*obs)
    bpy.ops.object.join()
    return obs[0]


def apply_mod(o, mod):
    select_only(o)
    bpy.ops.object.modifier_apply(modifier=mod.name)


def tri_count(o):
    return sum(len(p.vertices) - 2 for p in o.data.polygons)


def smart_uv(o, angle=66, margin=0.004):
    if not o.data.uv_layers:
        o.data.uv_layers.new(name="UVMap")
    select_only(o)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(angle), island_margin=margin)
    bpy.ops.object.mode_set(mode='OBJECT')


def pack_uv(o, margin=0.004):
    select_only(o)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.pack_islands(margin=margin, rotate=True)
    bpy.ops.object.mode_set(mode='OBJECT')


def scale_uv_where(o, vert_mask, factor):
    """Scale whole UV islands (selected by vertex mask) for more texel density before packing."""
    uv = o.data.uv_layers.active.data
    loops = [li for p in o.data.polygons if all(vert_mask[v] for v in p.vertices) for li in p.loop_indices]
    if not loops:
        return
    c = sum((Vector(uv[l].uv) for l in loops), Vector((0, 0))) / len(loops)
    for l in loops:
        uv[l].uv = c + (Vector(uv[l].uv) - c) * factor


# ---------------------------------------------------------------- primitives
def frame_from(d, up=Vector((0, 0, 1))):
    d = Vector(d).normalized()
    a = d.cross(up)
    if a.length < 1e-4:
        a = d.cross(Vector((0, 1, 0)))
    a.normalize()
    return a, d.cross(a).normalized()


def tube(name, points, radii, sides=16, cap=True, uv_scale=(1.0, 1.0), ellipse=None):
    """Lofted tube along a polyline. radii: per point float or (rx, ry)."""
    pts = [Vector(p) for p in points]
    n = len(pts)
    verts, faces, uvs = [], [], []
    prev_a = None
    length = 0.0
    ls = [0.0]
    for i in range(1, n):
        length += (pts[i] - pts[i - 1]).length
        ls.append(length)
    for i in range(n):
        d = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
        if prev_a is None:
            a, b = frame_from(d)
        else:
            a = (prev_a - d * prev_a.dot(d)).normalized()
            b = d.cross(a).normalized()
        prev_a = a
        r = radii[i]
        rx, ry = (r, r) if not isinstance(r, (tuple, list)) else r
        for s in range(sides):
            t = 2 * math.pi * s / sides
            verts.append(pts[i] + a * (math.cos(t) * rx) + b * (math.sin(t) * ry))
    for i in range(n - 1):
        for s in range(sides):
            s2 = (s + 1) % sides
            faces.append((i * sides + s, i * sides + s2, (i + 1) * sides + s2, (i + 1) * sides + s))
            u0, u1 = s / sides * uv_scale[0], (s + 1) / sides * uv_scale[0]
            v0, v1 = ls[i] * uv_scale[1], ls[i + 1] * uv_scale[1]
            uvs.append([(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
    if cap:
        for end, idx in ((0, 0), (n - 1, n - 1)):
            ring = [idx * sides + s for s in range(sides)]
            if end == 0:
                ring = ring[::-1]
            faces.append(tuple(ring))
            uvs.append([(0.5 + 0.02 * math.cos(k), 0.02 * math.sin(k)) for k in range(sides)])
    return new_object(name, verts, faces, uvs)


def ellipsoid(name, c, r, seg=24, rings=16):
    bm = bmesh.new()
    bm.loops.layers.uv.new("UVMap")
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=rings, radius=1.0, calc_uvs=True)
    for v in bm.verts:
        v.co = Vector((v.co.x * r[0], v.co.y * r[1], v.co.z * r[2])) + Vector(c)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    return o


def box(name, c, s, bevel=0.003, seg=2):
    bm = bmesh.new()
    bm.loops.layers.uv.new("UVMap")
    bmesh.ops.create_cube(bm, size=1.0, calc_uvs=True)
    for v in bm.verts:
        v.co = Vector((v.co.x * s[0], v.co.y * s[1], v.co.z * s[2])) + Vector(c)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    if bevel:
        m = o.modifiers.new("b", 'BEVEL')
        m.width = bevel
        m.segments = seg
        m.limit_method = 'ANGLE'
        apply_mod(o, m)
    for p in o.data.polygons:
        p.use_smooth = True
    return o


def remesh(o, voxel, smooth_iter=4, target_tris=None):
    m = o.modifiers.new("r", 'REMESH')
    m.mode = 'VOXEL'
    m.voxel_size = voxel
    apply_mod(o, m)
    if smooth_iter:
        m = o.modifiers.new("s", 'SMOOTH')
        m.factor = 0.6
        m.iterations = smooth_iter
        apply_mod(o, m)
    if target_tris and tri_count(o) > target_tris:
        m = o.modifiers.new("d", 'DECIMATE')
        m.ratio = target_tris / tri_count(o)
        apply_mod(o, m)
    for p in o.data.polygons:
        p.use_smooth = True
    return o


def bvh_of(o):
    bm = bmesh.new()
    bm.from_mesh(o.data)
    t = BVHTree.FromBMesh(bm)
    bm.free()
    return t


def transfer_weights(src_co, src_W, dst_co, k=4):
    """Inverse distance weighted copy of skin weights."""
    out = np.zeros((len(dst_co), src_W.shape[1]))
    for s in range(0, len(dst_co), 500):
        d = ((dst_co[s:s + 500, None, :] - src_co[None, :, :]) ** 2).sum(2)
        idx = np.argpartition(d, k, axis=1)[:, :k]
        w = 1.0 / (np.take_along_axis(d, idx, 1) + 1e-6)
        w /= w.sum(1, keepdims=True)
        out[s:s + 500] = (src_W[idx] * w[..., None]).sum(1)
    return out


def segment_weights(co, segs, power=6.0):
    """segs: list of (bone_index, head, tail, radius). Smooth distance based weights."""
    n = max(s[0] for s in segs) + 1
    D = np.full((len(co), n), 1e9)
    for bi, h, t, r in segs:
        h = np.array(h)
        t = np.array(t)
        ab = t - h
        u = np.clip(((co - h) @ ab) / max(ab @ ab, 1e-9), 0, 1)
        d = np.linalg.norm(co - (h + u[:, None] * ab), axis=1) / r
        D[:, bi] = np.minimum(D[:, bi], d)
    m = D.min(1, keepdims=True)
    W = np.where(D < 1e8, ((m + 0.05) / (D + 0.05)) ** power, 0)
    W[W < 0.02] = 0
    W /= W.sum(1, keepdims=True)
    return W


def smooth_weights(o, W, iters=3):
    e = np.array([list(ed.vertices) for ed in o.data.edges])
    deg = np.zeros(len(o.data.vertices))
    np.add.at(deg, e[:, 0], 1)
    np.add.at(deg, e[:, 1], 1)
    for _ in range(iters):
        acc = np.zeros_like(W)
        np.add.at(acc, e[:, 0], W[e[:, 1]])
        np.add.at(acc, e[:, 1], W[e[:, 0]])
        W = 0.5 * W + 0.5 * acc / np.maximum(deg, 1)[:, None]
    return W


# ---------------------------------------------------------------- noise
def _hash(ix, iy, iz, seed):
    h = (ix * 374761393 + iy * 668265263 + iz * 1442695041 + seed * 1274126177) & 0xffffffff
    h = ((h ^ (h >> 13)) * 1103515245) & 0xffffffff
    return ((h ^ (h >> 16)) & 0xffffff) / float(0xffffff)


def vnoise(p, scale, seed=0):
    q = p * scale
    i = np.floor(q).astype(np.int64)
    f = q - i
    f = f * f * (3 - 2 * f)
    out = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (f[..., 0] if dx else 1 - f[..., 0]) * (f[..., 1] if dy else 1 - f[..., 1]) * (f[..., 2] if dz else 1 - f[..., 2])
                out = out + w * _hash(i[..., 0] + dx, i[..., 1] + dy, i[..., 2] + dz, seed)
    return out


def fbm(p, scale, octaves=4, seed=0):
    s, a, t = 0, 0.5, 0
    for k in range(octaves):
        s = s + a * vnoise(p, scale * 2 ** k, seed + k * 17)
        t += a
        a *= 0.5
    return s / t


def voronoi_edge(p, scale, seed=0):
    """F2 - F1 cell distance: ~0 on cracks."""
    q = p * scale
    i = np.floor(q).astype(np.int64)
    f = q - i
    d1 = np.full(p.shape[:-1], 9.0)
    d2 = d1.copy()
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for dz in (-1, 0, 1):
                ix, iy, iz = i[..., 0] + dx, i[..., 1] + dy, i[..., 2] + dz
                px = dx + _hash(ix, iy, iz, seed + 1) - f[..., 0]
                py = dy + _hash(ix, iy, iz, seed + 2) - f[..., 1]
                pz = dz + _hash(ix, iy, iz, seed + 3) - f[..., 2]
                d = np.sqrt(px * px + py * py + pz * pz)
                m = d < d1
                d2 = np.where(m, d1, np.minimum(d2, d))
                d1 = np.where(m, d, d1)
    return d2 - d1


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def lerp(a, b, t):
    return a + (np.asarray(b) - a) * t[..., None]


# ---------------------------------------------------------------- texture baking
def rasterize(o, size, attrs=None):
    """Texel maps of object-space position / normal / tangent / bitangent (+ extra per-vertex attrs)."""
    me = o.data
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
    bm.to_mesh(me)
    bm.free()
    me.update()
    me.calc_tangents()
    nl = len(me.loops)
    uv = np.empty(nl * 2, np.float32)
    me.uv_layers.active.data.foreach_get("uv", uv)
    uv = uv.reshape(-1, 2) * size
    tan = np.empty(nl * 3, np.float32)
    me.loops.foreach_get("tangent", tan)
    tan = tan.reshape(-1, 3)
    sign = np.empty(nl, np.float32)
    me.loops.foreach_get("bitangent_sign", sign)
    nrm = np.empty(nl * 3, np.float32)
    me.corner_normals.foreach_get("vector", nrm)
    nrm = nrm.reshape(-1, 3)
    bit = np.cross(nrm, tan) * sign[:, None]
    lv = np.empty(nl, np.int32)
    me.loops.foreach_get("vertex_index", lv)
    co = coords(o)[lv]
    attrs = attrs or {}
    cols = [co, nrm, tan, bit] + [a[lv][:, None] if a.ndim == 1 else a[lv] for a in attrs.values()]
    data = np.concatenate(cols, axis=1).astype(np.float32)
    img = np.zeros((size, size, data.shape[1]), np.float32)
    mask = np.zeros((size, size), bool)
    for p in me.polygons:
        li = list(p.loop_indices)
        a, b, c = uv[li[0]], uv[li[1]], uv[li[2]]
        x0 = max(int(min(a[0], b[0], c[0]) - 1), 0)
        x1 = min(int(max(a[0], b[0], c[0]) + 2), size)
        y0 = max(int(min(a[1], b[1], c[1]) - 1), 0)
        y1 = min(int(max(a[1], b[1], c[1]) + 2), size)
        if x1 <= x0 or y1 <= y0:
            continue
        den = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        if abs(den) < 1e-9:
            continue
        X, Y = np.meshgrid(np.arange(x0, x1) + 0.5, np.arange(y0, y1) + 0.5)
        l0 = ((b[1] - c[1]) * (X - c[0]) + (c[0] - b[0]) * (Y - c[1])) / den
        l1 = ((c[1] - a[1]) * (X - c[0]) + (a[0] - c[0]) * (Y - c[1])) / den
        l2 = 1 - l0 - l1
        ins = (l0 >= -0.02) & (l1 >= -0.02) & (l2 >= -0.02)
        if not ins.any():
            continue
        yy, xx = np.nonzero(ins)
        val = l0[yy, xx, None] * data[li[0]] + l1[yy, xx, None] * data[li[1]] + l2[yy, xx, None] * data[li[2]]
        img[yy + y0, xx + x0] = val
        mask[yy + y0, xx + x0] = True
    me.free_tangents()
    res = {"mask": mask, "size": size}
    k = 0
    for name, w in [("pos", 3), ("nrm", 3), ("tan", 3), ("bit", 3)] + [(n, 1 if a.ndim == 1 else a.shape[1]) for n, a in attrs.items()]:
        arr = img[..., k:k + w][mask].astype(np.float64)
        res[name] = arr[:, 0] if w == 1 else arr
        k += w
    for n in ("nrm", "tan", "bit"):
        res[n] = res[n] / (np.linalg.norm(res[n], axis=1, keepdims=True) + 1e-9)
    return res


def _dilate(img, mask, n=12):
    m = mask.copy()
    img = img.copy()
    for _ in range(n):
        for ax, s in ((0, 1), (0, -1), (1, 1), (1, -1)):
            sm = np.roll(m, s, ax)
            fill = sm & ~m
            img[fill] = np.roll(img, s, ax)[fill]
            m |= fill
    img[~m] = img[mask].mean(0)
    return img


def save_png(name, rgba, noncolor=False):
    """rgba: (h,w,3|4) float 0..1, row 0 = bottom."""
    h, w = rgba.shape[:2]
    if rgba.shape[2] == 3:
        rgba = np.concatenate([rgba, np.ones((h, w, 1))], 2)
    img = bpy.data.images.new(name, w, h, alpha=True)
    if noncolor:
        img.colorspace_settings.name = 'Non-Color'
    img.pixels.foreach_set(np.clip(rgba, 0, 1).astype(np.float32).ravel())
    img.filepath_raw = f"{TEX}/{name}.png"
    img.file_format = 'PNG'
    img.save()
    img.pack()
    return img


def bake(o, name, size, shader, attrs=None, strength=1.0, eps=0.0006):
    """shader(pos, nrm, extra) -> (albedo Nx3 sRGB, height N metres, roughness N).
    Writes albedo/normal/roughness PNGs and returns the images."""
    if os.environ.get("SKIPBAKE") and os.path.isfile(f"{TEX}/{name}_albedo.png"):
        o.data.update()
        out = []
        for suffix, nc in (("albedo", False), ("normal", True), ("rough", True)):
            img = bpy.data.images.load(f"{TEX}/{name}_{suffix}.png")
            if nc:
                img.colorspace_settings.name = 'Non-Color'
            img.pack()
            out.append(img)
        return out
    r = rasterize(o, size, attrs)
    P, N = r["pos"], r["nrm"]
    extra = {k: r[k] for k in (attrs or {})}
    whole = shader

    def shader(P_, N_, m_):
        cuts = np.array_split(np.arange(len(P_)), max(1, len(P_) // 120000))
        with ThreadPoolExecutor(6) as ex:
            res = list(ex.map(lambda c: whole(P_[c], N_[c], {k: v[c] for k, v in m_.items()}), cuts))
        return [np.concatenate([x[i] for x in res]) for i in range(3)]
    alb, h, rough = shader(P, N, extra)
    hT = (shader(P + r["tan"] * eps, N, extra)[1] - shader(P - r["tan"] * eps, N, extra)[1]) / (2 * eps)
    hB = (shader(P + r["bit"] * eps, N, extra)[1] - shader(P - r["bit"] * eps, N, extra)[1]) / (2 * eps)
    nt = np.stack([-hT * strength, -hB * strength, np.ones_like(hT)], 1)
    nt /= np.linalg.norm(nt, axis=1, keepdims=True)
    mask = r["mask"]
    out = []
    for suffix, vals, nc in (("albedo", alb, False), ("normal", nt * 0.5 + 0.5, True), ("rough", np.repeat(rough[:, None], 3, 1), True)):
        img = np.zeros((size, size, 3))
        img[mask] = vals
        out.append(save_png(f"{name}_{suffix}", _dilate(img, mask), nc))
    return out


def material(name, albedo=None, normal=None, rough=None, color=(0.5, 0.5, 0.5), roughness=0.6,
             metallic=0.0, alpha_clip=False, emission=None, spec=0.5, double=False):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = roughness
    b.inputs["Metallic"].default_value = metallic
    b.inputs["Specular IOR Level"].default_value = spec

    def tex(img):
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = img
        return t
    if albedo:
        t = tex(albedo)
        nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
        if alpha_clip:
            r = nt.nodes.new("ShaderNodeMath")
            r.operation = 'ROUND'
            nt.links.new(t.outputs["Alpha"], r.inputs[0])
            nt.links.new(r.outputs[0], b.inputs["Alpha"])
    if normal:
        n = nt.nodes.new("ShaderNodeNormalMap")
        nt.links.new(tex(normal).outputs["Color"], n.inputs["Color"])
        nt.links.new(n.outputs[0], b.inputs["Normal"])
    if rough:
        nt.links.new(tex(rough).outputs["Color"], b.inputs["Roughness"])
    if emission:
        b.inputs["Emission Color"].default_value = (*emission[0], 1)
        b.inputs["Emission Strength"].default_value = emission[1]
    m.use_backface_culling = not (double or alpha_clip)
    return m


def set_mat(o, m):
    o.data.materials.clear()
    o.data.materials.append(m)


# ---------------------------------------------------------------- hair textures / cards
def strand_texture(name, color, tip_color, size=1024, columns=4, strands=130, seed=1, wet=0.0, frost=0.0):
    """Alpha texture: `columns` different locks side by side; root at top (v=1)."""
    rng = np.random.default_rng(seed)
    rgba = np.zeros((size, size, 4))
    rgba[..., :3] = color
    cw = size // columns
    ys = np.arange(size)
    t = 1 - ys / (size - 1)          # 0 at root (top row = last index)
    for c in range(columns):
        for _ in range(strands):
            x0 = rng.normal(0.5, 0.17)
            x1 = 0.5 + (x0 - 0.5) * rng.uniform(0.3, 1.1) + rng.normal(0, 0.05)
            amp, ph, fr = rng.uniform(0, 0.03), rng.uniform(0, 6.28), rng.uniform(1, 4)
            length = rng.uniform(0.55, 1.0)
            x = (x0 + (x1 - x0) * t + amp * np.sin(ph + fr * 6.28 * t) * t) * cw
            width = rng.uniform(1.2, 2.6) * (1 - 0.75 * np.clip(t / length, 0, 1))
            shade = rng.uniform(0.5, 1.5)
            col = np.asarray(color)[None] * (1 - t[:, None]) + np.asarray(tip_color)[None] * t[:, None]
            col = col * shade
            if frost and rng.random() < frost:
                col = col * 0.3 + np.array([0.55, 0.62, 0.7]) * 0.7 * smoothstep(0.35, 0.9, t)[:, None] + col * 0.7 * (1 - smoothstep(0.35, 0.9, t))[:, None]
            for dx in range(-2, 3):
                xi = np.round(x).astype(int) + dx
                a = np.clip(width - abs(dx) + 0.3, 0, 1)
                ok = (t <= length) & (xi >= 1) & (xi < cw - 1) & (a > 0)
                px = c * cw + xi[ok]
                m = a[ok] > rgba[ys[ok], px, 3]
                rgba[ys[ok][m], px[m], 3] = a[ok][m]
                rgba[ys[ok][m], px[m], :3] = col[ok][m]
    return save_png(name, rgba)


def cards(name, strips, columns=4, seed=3, segments_uv_flip=False):
    """strips: list of (points[list of Vector], widths[list], side_vectors[list]). One ribbon each."""
    rng = np.random.default_rng(seed)
    verts, faces, uvs = [], [], []
    for pts, widths, sides in strips:
        col = int(rng.integers(columns))
        base = len(verts)
        n = len(pts)
        for i in range(n):
            s = Vector(sides[i]).normalized() * widths[i] * 0.5
            verts.append(Vector(pts[i]) - s)
            verts.append(Vector(pts[i]) + s)
        for i in range(n - 1):
            faces.append((base + 2 * i, base + 2 * i + 2, base + 2 * i + 3, base + 2 * i + 1))
            v0, v1 = 1 - i / (n - 1), 1 - (i + 1) / (n - 1)
            u0, u1 = col / columns + 0.004, (col + 1) / columns - 0.004
            uvs.append([(u0, v0), (u0, v1), (u1, v1), (u1, v0)])
    return new_object(name, verts, faces, uvs)


def grow(tree, root, out_dir, length, segs, gravity=1.0, lift=0.012, stiff=0.6, jitter=0.0, rng=None, down=Vector((0, 0, -1))):
    """Path of one lock: starts along out_dir, bends to gravity, stays outside the body BVH."""
    p = Vector(root)
    d = Vector(out_dir).normalized()
    pts = [p.copy()]
    step = length / segs
    for i in range(segs):
        d = (d * stiff + down * gravity * (1 - stiff)).normalized()
        if jitter and rng is not None:
            d = (d + Vector(rng.normal(0, jitter, 3))).normalized()
        p = p + d * step
        hit = tree.find_nearest(p)
        if hit[0] is not None:
            co, n = hit[0], hit[1]
            depth = (p - co).dot(n)
            if depth < lift and (p - co).length < 0.12:
                p = co + n * lift
                d = (d - n * min(d.dot(n), 0)).normalized()
        pts.append(p.copy())
    return pts


def lock_strip(tree, pts, width, taper=0.45):
    sides, ws = [], []
    n = len(pts)
    for i in range(n):
        d = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
        hit = tree.find_nearest(pts[i])
        nrm = (pts[i] - hit[0]).normalized() if hit[0] is not None and (pts[i] - hit[0]).length > 1e-5 else (hit[1] if hit[0] is not None else Vector((0, -1, 0)))
        s = d.cross(nrm)
        if s.length < 1e-4:
            s = d.cross(Vector((1, 0, 0)))
        s.normalize()
        if sides and s.dot(sides[-1]) < 0:
            s = -s
        sides.append(s)
        ws.append(width * (1 - (1 - taper) * i / (n - 1)))
    return (pts, ws, sides)


# ---------------------------------------------------------------- posing / animation
def aim(d_rest, p_rest, d_new, p_new):
    """Rotation mapping rest (direction, pole) frame on the new one."""
    def fr(d, p):
        d = d.normalized()
        p = (p - d * p.dot(d))
        if p.length < 1e-6:
            p = d.orthogonal()
        p.normalize()
        return Matrix((d, p, d.cross(p))).transposed()
    return fr(d_new, p_new) @ fr(d_rest, p_rest).transposed()


def R(x=0, y=0, z=0):
    """Rotation in armature axes, degrees. Character faces -Y: +x pitches forward/down, +z turns to its left."""
    return (Matrix.Rotation(math.radians(z), 3, 'Z') @ Matrix.Rotation(math.radians(y), 3, 'Y')
            @ Matrix.Rotation(math.radians(x), 3, 'X'))


class Pose:
    def __init__(self, rig):
        self.rig = rig
        self.bones = list(rig.data.bones)
        self.rest = {b.name: b.matrix_local.to_3x3() for b in self.bones}
        self.head = {b.name: b.head_local.copy() for b in self.bones}
        self.tail = {b.name: b.tail_local.copy() for b in self.bones}
        self.par = {b.name: (b.parent.name if b.parent else None) for b in self.bones}
        self.reset()

    def reset(self):
        self.rot, self.abs, self.off, self._c = {}, {}, {}, {}
        self.scale = {}

    def r(self, name, x=0, y=0, z=0):
        self.rot[name] = R(x, y, z) @ self.rot.get(name, Matrix.Identity(3))
        self._c = {}

    def move(self, name, v):
        self.off[name] = self.off.get(name, Vector()) + Vector(v)
        self._c = {}

    def set_abs(self, name, D):
        self.abs[name] = D
        self._c = {}

    def world(self, name):
        """(delta rotation from rest, posed head position)."""
        if name in self._c:
            return self._c[name]
        p = self.par[name]
        if p is None:
            Dp, H = Matrix.Identity(3), self.head[name] + self.off.get(name, Vector())
        else:
            Dp, Hp = self.world(p)
            H = Hp + Dp @ (self.head[name] - self.head[p]) + self.off.get(name, Vector())
        D = self.abs.get(name)
        if D is None:
            D = Dp @ self.rot.get(name, Matrix.Identity(3))
        self._c[name] = (D, H)
        return D, H

    def point(self, bone, rest_point):
        D, H = self.world(bone)
        return H + D @ (Vector(rest_point) - self.head[bone])

    def ik(self, upper, lower, end, target, pole, rest_pole, twist_lower=0.0):
        """Two bone IK: place head of `end` on target, bend toward pole (armature direction)."""
        _, S = self.world(upper)
        h0, h1, h2 = self.head[upper], self.head[lower], self.head[end]
        a, c = (h1 - h0).length, (h2 - h1).length
        v = Vector(target) - S
        d = max(min(v.length, (a + c) * 0.9995), abs(a - c) * 1.001 + 1e-4)
        u = v.normalized()
        pole = Vector(pole)
        p = (pole - u * pole.dot(u)).normalized()
        cosa = max(-1.0, min(1.0, (a * a + d * d - c * c) / (2 * a * d)))
        E = S + u * (a * cosa) + p * (a * math.sqrt(1 - cosa * cosa))
        T = S + u * d
        rp = Vector(rest_pole)
        D1 = aim(h1 - h0, rp, E - S, p)
        D2 = aim(h2 - h1, rp, T - E, p)
        if twist_lower:
            D2 = Matrix.Rotation(math.radians(twist_lower), 3, (T - E).normalized()) @ D2
        self.abs[upper] = D1
        self.abs[lower] = D2
        self._c = {}

    def apply(self, frame, prev):
        for b in self.bones:
            n = b.name
            D, _ = self.world(n)
            p = self.par[n]
            Dp = self.world(p)[0] if p else Matrix.Identity(3)
            basis = self.rest[n].inverted() @ Dp.inverted() @ D @ self.rest[n]
            q = basis.to_quaternion()
            if n in prev and q.dot(prev[n]) < 0:
                q.negate()
            prev[n] = q.copy()
            pb = self.rig.pose.bones[n]
            pb.rotation_mode = 'QUATERNION'
            pb.rotation_quaternion = q
            pb.keyframe_insert('rotation_quaternion', frame=frame)
            if n.endswith("_kemik"):
                pb.scale = (self.scale.get(n, 1.0),) * 3
                pb.keyframe_insert('scale', frame=frame)
            if p is None or n in self.off or n in ("pelvis", "Root", "root"):
                pb.location = self.rest[n].inverted() @ Dp.inverted() @ self.off.get(n, Vector())
                pb.keyframe_insert('location', frame=frame)


def make_anim(rig, pose, name, seconds, fn):
    """fn(pose, t, u): t seconds, u = 0..1 phase. Loop clips repeat the first frame at the end."""
    n = max(2, int(round(seconds * FPS)))
    rig.animation_data_create()
    act = bpy.data.actions.new(name)
    rig.animation_data.action = act
    prev = {}
    for f in range(n + 1):
        u = f / n
        pose.reset()
        fn(pose, f / FPS, u)
        pose.apply(f, prev)
    slot = rig.animation_data.action_slot
    rig.animation_data.action = None
    for pb in rig.pose.bones:
        pb.location = (0, 0, 0)
        pb.rotation_quaternion = (1, 0, 0, 0)
        pb.scale = (1, 1, 1)
    tr = rig.animation_data.nla_tracks.new()
    tr.name = name
    st = tr.strips.new(name, 0, act)
    st.name = name
    if slot is not None and hasattr(st, "action_slot"):
        st.action_slot = slot
    tr.mute = True
    return act


def keys(u, table):
    """Smooth keyframe interpolation: table [(u, value), ...] value float or Vector."""
    if u <= table[0][0]:
        return table[0][1]
    for (a, va), (b, vb) in zip(table, table[1:]):
        if u <= b:
            t = (u - a) / (b - a)
            t = t * t * (3 - 2 * t)
            return va + (vb - va) * t
    return table[-1][1]


def wob(t, speed, seed):
    return mnoise.noise(Vector((t * speed, seed * 7.13, seed * 3.7)))


# ---------------------------------------------------------------- export / preview
def export_glb(path, objects):
    bpy.ops.object.mode_set(mode='OBJECT') if bpy.context.object and bpy.context.object.mode != 'OBJECT' else None
    bpy.ops.object.select_all(action='DESELECT')
    for o in objects:
        o.hide_set(False)
        o.select_set(True)
    for o in objects:
        if o.type == 'ARMATURE' and o.animation_data:
            for tr in o.animation_data.nla_tracks:
                tr.mute = False
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_yup=True,
                              export_animations=True, export_animation_mode='NLA_TRACKS',
                              export_tangents=True, export_skins=True, export_def_bones=False,
                              export_optimize_animation_size=True, export_image_format='AUTO')
    for o in objects:
        if o.type == 'ARMATURE' and o.animation_data:
            for tr in o.animation_data.nla_tracks:
                tr.mute = True


def set_frame_of(rig, name, frac):
    ad = rig.animation_data
    ad.use_nla = True
    for tr in ad.nla_tracks:
        tr.mute = tr.name != name
        if tr.name == name:
            s = tr.strips[0]
            f = s.frame_start + (s.frame_end - s.frame_start) * frac
    bpy.context.scene.frame_set(int(round(f)))


def _look(cam, pos, tgt):
    cam.location = pos
    cam.rotation_euler = (Vector(tgt) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler()


def render(path, cam_pos, target, mode="studio", lens=50, res=(720, 960), samples=24):
    sc = bpy.context.scene
    for o in [o for o in sc.objects if o.name.startswith("_pv")]:
        bpy.data.objects.remove(o)
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.cycles.transparent_max_bounces = 24
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = 6
    sc.render.resolution_x, sc.render.resolution_y = res
    cam = bpy.data.objects.new("_pvcam", bpy.data.cameras.new("_pvcam"))
    sc.collection.objects.link(cam)
    cam.data.lens = lens
    cam.data.clip_start = 0.01
    _look(cam, cam_pos, target)
    sc.camera = cam
    w = sc.world or bpy.data.worlds.new("w")
    sc.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]

    def light(kind, pos, energy, color, size=1.0, spot=None):
        l = bpy.data.lights.new("_pvl", kind)
        l.energy = energy
        l.color = color
        if kind == 'AREA':
            l.size = size
        if spot:
            l.spot_size = math.radians(spot)
            l.spot_blend = 0.5
            l.shadow_soft_size = 0.03
        ob = bpy.data.objects.new("_pvl", l)
        sc.collection.objects.link(ob)
        _look(ob, pos, target)
    cp, tg = Vector(cam_pos), Vector(target)
    dist = (cp - tg).length
    if mode == "studio":
        bg.inputs[0].default_value = (0.18, 0.19, 0.2, 1)
        light('AREA', tg + Vector((-1.8, -2.2, 1.6)), 110, (1, 0.96, 0.9), 1.5)
        light('AREA', tg + Vector((2.4, -0.8, 0.4)), 45, (0.8, 0.86, 1), 1.5)
        light('AREA', tg + Vector((0.8, 2.2, 1.4)), 120, (0.75, 0.85, 1), 1.0)
    elif mode == "torch":
        bg.inputs[0].default_value = (0.002, 0.003, 0.005, 1)
        light('SPOT', cp + Vector((0.18, 0, -0.12)), 22 * dist * dist, (1, 0.93, 0.8), spot=52)
        light('AREA', tg + Vector((1.0, 1.8, 1.2)), 6, (0.4, 0.55, 1), 0.6)
    elif mode == "silhouette":
        bg.inputs[0].default_value = (0.006, 0.008, 0.012, 1)
        light('AREA', tg + Vector((0, 2.5, 0.8)), 8, (0.5, 0.62, 1), 1.0)
        bpy.ops.mesh.primitive_plane_add(size=9, location=(0, tg.y + 2.6, tg.z), rotation=(math.pi / 2, 0, 0))
        pl = bpy.context.object
        pl.name = "_pvwall"
        m = bpy.data.materials.new("_pvw")
        m.use_nodes = True
        m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.35, 0.38, 0.42, 1)
        set_mat(pl, m)
        light('AREA', Vector((0.6, tg.y + 1.2, tg.z + 1.2)), 45, (0.55, 0.65, 0.95), 1.2)
        bpy.context.scene.objects[[o for o in sc.objects if o.name.startswith("_pvl")][-1].name].rotation_euler = (math.radians(100), 0, 0)
    sc.view_settings.view_transform = 'AgX'
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


def sheet(out, files, cols):
    """Contact sheet with ffmpeg."""
    import subprocess
    rows = math.ceil(len(files) / cols)
    args = ["ffmpeg", "-y", "-loglevel", "error"]
    for f in files:
        args += ["-i", f]
    if len(files) == 1:
        return
    layout = []
    for i in range(len(files)):
        x = "+".join(["w0"] * (i % cols)) or "0"
        y = "+".join(["h0"] * (i // cols)) or "0"
        layout.append(f"{x}_{y}")
    args += ["-filter_complex", f"xstack=inputs={len(files)}:layout={'|'.join(layout)}:fill=black", "-frames:v", "1", out]
    subprocess.run(args, check=True)


# ---------------------------------------------------------------- humanoid helpers
SIDE = {"l": 1, "r": -1}


def aim_bone(p, bone, direction, twist=0.0):
    """Point a bone along `direction` given in the body (armature) frame, after torso motion is applied
    by the caller (use p.world(parent)[0] @ v to make it torso relative)."""
    Dp = p.world(p.par[bone])[0]
    d_rest = p.tail[bone] - p.head[bone]
    want = Dp.inverted() @ Vector(direction).normalized()
    M = d_rest.rotation_difference(want).to_matrix()
    if twist:
        M = Matrix.Rotation(math.radians(twist), 3, want) @ M
    p.rot[bone] = M
    p._c = {}


def limb_dir(p, upper, lower, hand, d_up, d_low, torso="spine_03", twist=0.0):
    """Arm FK: directions given relative to the torso's orientation."""
    T = p.world(torso)[0]
    s = p.head[lower] - p.head[upper]
    want = T @ Vector(d_up).normalized()
    Dp = p.world(p.par[upper])[0]
    p.rot[upper] = s.rotation_difference(Dp.inverted() @ want).to_matrix()
    p._c = {}
    s = p.head[hand] - p.head[lower]
    want = T @ Vector(d_low).normalized()
    Dp = p.world(upper)[0]
    M = s.rotation_difference(Dp.inverted() @ want).to_matrix()
    if twist:
        M = Matrix.Rotation(math.radians(twist), 3, Dp.inverted() @ want) @ M
    p.rot[lower] = M
    p._c = {}


FINGERS = ("index", "middle", "ring", "pinky")


def palm_normal(p, s):
    h = p.head[f"hand_{s}"]
    n = (p.head[f"index_01_{s}"] - h).cross(p.head[f"pinky_01_{s}"] - h).normalized()
    if n.x * SIDE[s] > 0:
        n = -n
    return n


def curl(p, s, amounts, thumb=10.0, spread=0.0):
    """amounts: degrees per joint, one value or 4 (index..pinky)."""
    n = palm_normal(p, s)
    if not isinstance(amounts, (list, tuple)):
        amounts = [amounts] * 4
    for k, f in enumerate(FINGERS):
        for j in (1, 2, 3):
            b = f"{f}_0{j}_{s}"
            d = (p.tail[b] - p.head[b]).normalized()
            ax = d.cross(n).normalized()
            M = Matrix.Rotation(math.radians(amounts[k] * (0.8 if j == 1 else 1.0)), 3, ax)
            if j == 1 and spread:
                M = Matrix.Rotation(math.radians(spread * (k - 1.5) * SIDE[s]), 3, n) @ M
            p.rot[b] = M
    for j in (1, 2, 3):
        b = f"thumb_0{j}_{s}"
        d = (p.tail[b] - p.head[b]).normalized()
        ax = d.cross(n).normalized()
        p.rot[b] = Matrix.Rotation(math.radians(thumb * (0.5 if j == 1 else 1.0)), 3, ax)
    p._c = {}


def leg_ik(p, s, ankle, foot_pitch=0.0, yaw=0.0, knee_out=0.05):
    """Ankle on target; foot keeps its rest orientation + pitch (positive = toes down)."""
    fw = R(z=yaw) @ Vector((knee_out * SIDE[s], -1, 0))
    p.ik(f"thigh_{s}", f"calf_{s}", f"foot_{s}", ankle, fw, Vector((0, -1, 0)))
    p.set_abs(f"foot_{s}", R(z=yaw) @ R(x=foot_pitch))


def gait(p, u, stride, duty, lift, hip_drop, offsets=(0.0, 0.5), lift_r=None, width=1.0,
         heel=28.0, bob=0.0, back=0.0):
    """In-place locomotion whose planted feet travel at exactly stride/(duty*period). Returns contact phases."""
    ph = {}
    for s, off in zip("lr", offsets):
        f = (u + off) % 1.0
        ankle0 = p.head[f"foot_{s}"]
        ball0 = p.head[f"ball_{s}"]
        x = ankle0.x * width
        lf = lift if (s == "l" or lift_r is None) else lift_r
        if f < duty:
            k = f / duty
            y = ankle0.y + back - stride / 2 + stride * k
            pitch = heel * smoothstep(0.62, 1.0, k)
            z = ankle0.z
        else:
            k = (f - duty) / (1 - duty)
            # hermite swing with matched end velocities
            m = stride / duty * (1 - duty)
            p0, p1 = stride / 2, -stride / 2
            y = ankle0.y + back + ((2 * k**3 - 3 * k**2 + 1) * p0 + (k**3 - 2 * k**2 + k) * m
                                   + (-2 * k**3 + 3 * k**2) * p1 + (k**3 - k**2) * m)
            pitch = heel * (1 - smoothstep(0.0, 0.55, k)) - 10 * math.sin(math.pi * smoothstep(0.4, 1.0, k))
            z = ankle0.z + lf * math.sin(math.pi * k) ** 1.2
        # pivot about the ball of the foot so the toes stay planted while the heel rises
        ball = Vector((x, y + (ball0.y - ankle0.y), z - ankle0.z + ball0.z))
        ankle = ball + R(x=pitch) @ Vector((0, ankle0.y - ball0.y, ankle0.z - ball0.z))
        ph[s] = (f, ankle, pitch)
    # lower the hips so both targets stay reachable
    drop = hip_drop + bob
    for s, (f, ankle, pitch) in ph.items():
        hip = p.head[f"thigh_{s}"]
        leg = (p.head[f"calf_{s}"] - hip).length + (p.head[f"foot_{s}"] - p.head[f"calf_{s}"]).length
        dx = math.hypot(ankle.x - hip.x, ankle.y - hip.y - p.off.get("pelvis", Vector()).y)
        maxz = ankle.z + math.sqrt(max((0.997 * leg) ** 2 - dx * dx, 0))
        drop = max(drop, hip.z - maxz)
    p.move("pelvis", (0, 0, -drop))
    for s, (f, ankle, pitch) in ph.items():
        leg_ik(p, s, ankle, pitch)
        p.set_abs(f"ball_{s}", Matrix.Identity(3))
    return ph


def plant(p, drop=0.0, shift=(0, 0, 0), stance=None, width=1.0):
    """Move hips but keep both feet where they are (or at stance offsets {'l':(x,y,z)})."""
    p.move("pelvis", Vector(shift) + Vector((0, 0, -drop)))
    for s in "lr":
        a = p.head[f"foot_{s}"].copy()
        a.x *= width
        if stance:
            a += Vector(stance.get(s, (0, 0, 0)))
        leg_ik(p, s, a)


def reshape(o, rig, factors):
    """Stretch limbs: factors {bone: (length, radial)}; moves vertices through skin weights and re-rests the rig."""
    W, names = all_weights(o, rig)
    co = coords(o)
    bones = {b.name: (np.array(b.head_local), np.array(b.tail_local), b.parent.name if b.parent else None)
             for b in rig.data.bones}
    S, NH = {}, {}
    for n in names:
        h, t, par = bones[n]
        L, Rr = factors.get(n, (1.0, 1.0))
        a = t - h
        a /= np.linalg.norm(a) + 1e-12
        S[n] = np.eye(3) * Rr + (L - Rr) * np.outer(a, a)
        NH[n] = h.copy() if par is None else NH[par] + S[par] @ (h - bones[par][0])
    out = np.zeros_like(co)
    ws = W.sum(1)
    for i, n in enumerate(names):
        idx = np.nonzero(W[:, i])[0]
        if len(idx):
            out[idx] += W[idx, i, None] * (NH[n] + (co[idx] - bones[n][0]) @ S[n].T)
    out[ws <= 0] = co[ws <= 0]
    set_coords(o, out)
    select_only(rig)
    bpy.ops.object.mode_set(mode='EDIT')
    for eb in rig.data.edit_bones:
        eb.use_connect = False
    rolls = {eb.name: eb.z_axis.copy() for eb in rig.data.edit_bones}
    for eb in rig.data.edit_bones:
        h, t, _ = bones[eb.name]
        eb.head = Vector(NH[eb.name])
        eb.tail = Vector(NH[eb.name] + S[eb.name] @ (t - h))
        eb.align_roll(rolls[eb.name])
    bpy.ops.object.mode_set(mode='OBJECT')


def transform_all(obs, rig, M):
    """Apply a 4x4 to meshes and armature rest."""
    for o in obs:
        o.data.transform(M)
        o.data.update()
    rig.data.transform(M)
