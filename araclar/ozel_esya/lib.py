"""Shared Blender helpers: geometry, procedural materials, atlas baking, GLB export.
Blender is Z-up; model fronts face -Y so that they face +Z in the exported glTF."""
import bpy, bmesh, math, os, json, random
import numpy as np
from mathutils import Vector, Matrix, noise as mnoise

ROOT = os.path.expanduser("~/Desktop/Oyun").replace("\\", "/")
OUT = ROOT + "/proje/modeller/ozel"
SC = os.path.expanduser("~/zemheri_gecici/ozel_esya").replace("\\", "/")
TEX = SC + "/tex"
rad = math.radians


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    MATS.clear()
    random.seed(7)


# ------------------------------------------------------------------ materials
MATS = {}          # key -> material (procedural, to be baked)
SPECIAL = set()    # material names that are NOT baked


class NT:
    def __init__(s, mat):
        s.t = mat.node_tree
        s.t.nodes.clear()

    def n(s, typ, props=None, **inp):
        nd = s.t.nodes.new(typ)
        for k, v in (props or {}).items():
            setattr(nd, k, v)
        for k, v in inp.items():
            s.set(nd.inputs[k.replace("_", " ")], v)
        return nd

    def set(s, sock, v):
        if isinstance(v, bpy.types.NodeSocket):
            s.t.links.new(v, sock)
        else:
            if isinstance(v, (tuple, list)) and len(v) == 3 and sock.type == "RGBA":
                v = (*v, 1.0)
            sock.default_value = v

    def math(s, op, a, b=0.0, clamp=False):
        nd = s.t.nodes.new("ShaderNodeMath")
        nd.operation = op
        nd.use_clamp = clamp
        s.set(nd.inputs[0], a)
        s.set(nd.inputs[1], b)
        return nd.outputs[0]

    def vmath(s, op, a, b=None):
        nd = s.t.nodes.new("ShaderNodeVectorMath")
        nd.operation = op
        s.set(nd.inputs[0], a)
        if b is not None:
            s.set(nd.inputs[1], b)
        return nd.outputs["Value"] if op in ("DOT_PRODUCT", "LENGTH") else nd.outputs[0]

    def mix(s, f, a, b, mode="MIX"):
        nd = s.t.nodes.new("ShaderNodeMix")
        nd.data_type = "RGBA"
        nd.blend_type = mode
        s.set(nd.inputs[0], f)
        for i, v in ((6, a), (7, b)):
            s.set(nd.inputs[i], v)
        return nd.outputs[2]

    def ramp(s, f, stops):
        nd = s.t.nodes.new("ShaderNodeValToRGB")
        el = nd.color_ramp.elements
        while len(el) < len(stops):
            el.new(0.5)
        for e, (p, c) in zip(el, stops):
            e.position = p
            e.color = (*c, 1) if isinstance(c, (tuple, list)) else (c, c, c, 1)
        s.set(nd.inputs[0], f)
        return nd.outputs[0]

    def step(s, v, lo, hi):
        """smooth 0..1 between lo and hi"""
        nd = s.t.nodes.new("ShaderNodeMapRange")
        nd.interpolation_type = "SMOOTHSTEP"
        s.set(nd.inputs[0], v)
        nd.inputs[1].default_value = lo
        nd.inputs[2].default_value = hi
        return nd.outputs[0]

    def noise(s, scale, detail=6.0, vec=None, stretch=(1, 1, 1), dist=0.0, seed=0, rough=0.6):
        if vec is None:
            vec = s.pos
        v = s.vmath("MULTIPLY", vec, tuple(scale * c for c in stretch))
        v = s.vmath("ADD", v, (seed * 7.13, seed * 3.71, seed * 5.37))
        nd = s.n("ShaderNodeTexNoise", Scale=1.0, Detail=detail, Distortion=dist, Roughness=rough)
        s.set(nd.inputs["Vector"], v)
        return nd.outputs[0]

    @property
    def pos(s):
        if not hasattr(s, "_pos"):
            s._geo = s.t.nodes.new("ShaderNodeNewGeometry")
            s._pos = s._geo.outputs["Position"]
        return s._pos

    def edge(s, radius=0.006):
        """1 on sharp/bevelled edges, 0 on flats"""
        s.pos
        bv = s.n("ShaderNodeBevel", {"samples": 6}, Radius=radius)
        d = s.vmath("DOT_PRODUCT", bv.outputs[0], s._geo.outputs["True Normal"])
        return s.step(s.math("SUBTRACT", 1.0, d), 0.004, 0.08)

    def cavity(s, dist=0.08):
        nd = s.n("ShaderNodeAmbientOcclusion", {"samples": 8}, Distance=dist)
        return s.math("SUBTRACT", 1.0, s.step(nd.outputs["AO"], 0.35, 0.95))

    def imgbox(s, path, scale, noncolor=False):
        img = bpy.data.images.load(path, check_existing=True)
        if noncolor:
            img.colorspace_settings.name = "Non-Color"
        nd = s.n("ShaderNodeTexImage", {"image": img, "projection": "BOX", "projection_blend": 0.2})
        s.set(nd.inputs["Vector"], s.vmath("MULTIPLY", s.pos, (scale, scale, scale)))
        return nd.outputs[0]


def srgb(r, g, b):
    f = lambda c: (c / 255 / 12.92) if c / 255 <= 0.04045 else (((c / 255) + 0.055) / 1.055) ** 2.4
    return (f(r), f(g), f(b))


def scl(c, k):
    return tuple(x * k for x in c)


def _surface(nt, kind, p):
    """returns (color, rough, metal, height, bump_distance)"""
    col = p.get("color", (0.5, 0.5, 0.5))
    sd = p.get("seed", 1)
    edge = nt.edge(p.get("er", 0.006))
    cav = nt.cavity(p.get("cd", 0.07))
    big = nt.noise(3.0, seed=sd)
    mid = nt.noise(14.0, seed=sd + 1)
    fine = nt.noise(90.0, 3, seed=sd + 2)
    wear = nt.step(nt.math("MULTIPLY", edge, nt.math("ADD", nt.noise(25, seed=sd + 3), 0.25)), 0.32, 0.75)
    metal = 0.0

    if kind == "wood":
        ax = p.get("axis", "x")
        stretch = {"x": (0.09, 1, 1), "y": (1, 0.09, 1), "z": (1, 1, 0.09)}[ax]
        g1 = nt.noise(22, 8, stretch=stretch, dist=1.6, seed=sd)
        g2 = nt.noise(140, 4, stretch=stretch, seed=sd + 4)
        ring = nt.math("FRACT", nt.math("MULTIPLY", g1, 7.0))
        c = nt.ramp(g1, [(0.32, scl(col, 0.55)), (0.5, col), (0.7, scl(col, 1.45))])
        c = nt.mix(nt.math("MULTIPLY", nt.step(ring, 0.6, 1.0), 0.45), c, scl(col, 0.4))
        c = nt.mix(nt.math("MULTIPLY", nt.step(g2, 0.55, 0.72), 0.5), c, scl(col, 0.3))
        c = nt.mix(nt.step(big, 0.45, 0.75), c, scl(col, 0.7))
        bare = p.get("bare", tuple(min(1, x * 2.4 + 0.02) for x in col))
        c = nt.mix(nt.math("MULTIPLY", wear, p.get("wear", 0.75)), c, bare)
        rough = nt.ramp(mid, [(0.3, p.get("rough", 0.42)), (0.75, p.get("rough", 0.42) + 0.22)])
        rough = nt.mix(wear, rough, (0.7, 0.7, 0.7))
        height = nt.math("ADD", nt.math("MULTIPLY", g2, -0.6), nt.math("MULTIPLY", ring, -0.4))
        bd = 0.0012
    elif kind in ("paint", "enamel"):
        under = p.get("under", (0.02, 0.016, 0.013))
        c = nt.mix(nt.step(big, 0.4, 0.75), col, scl(col, 0.72))
        c = nt.mix(nt.math("MULTIPLY", nt.step(mid, 0.55, 0.8), 0.3), c, scl(col, 1.2))
        chips = nt.step(nt.math("ADD", nt.noise(30, 8, seed=sd + 5), nt.math("MULTIPLY", edge, 0.22)),
                        p.get("chip", 0.70), p.get("chip", 0.70) + 0.015)
        chips = nt.math("MAXIMUM", chips, wear, True)
        c = nt.mix(chips, c, under)
        halo = nt.step(nt.noise(30, 8, seed=sd + 5), p.get("chip", 0.70) - 0.05, p.get("chip", 0.70))
        c = nt.mix(nt.math("MULTIPLY", halo, 0.3), c, (0.10, 0.045, 0.015))
        base = p.get("rough", 0.18 if kind == "enamel" else 0.45)
        rough = nt.ramp(mid, [(0.3, base), (0.8, base + 0.18)])
        rough = nt.mix(chips, rough, (0.6, 0.6, 0.6))
        metal = nt.math("MULTIPLY", chips, p.get("undermetal", 0.7))
        height = nt.math("ADD", nt.math("MULTIPLY", chips, -1.0), nt.math("MULTIPLY", fine, 0.08))
        bd = 0.001
    elif kind == "iron":
        rust = nt.step(nt.math("ADD", nt.noise(9, 10, seed=sd + 6, rough=0.7), nt.math("MULTIPLY", cav, 0.15)),
                       p.get("rust", 0.58), p.get("rust", 0.58) + 0.1)
        rc = nt.ramp(nt.noise(60, 6, seed=sd + 8), [(0.35, (0.045, 0.016, 0.007)), (0.65, (0.19, 0.072, 0.022))])
        c = nt.mix(nt.step(big, 0.4, 0.7), col, scl(col, 1.5))
        c = nt.mix(rust, c, rc)
        c = nt.mix(wear, c, (0.32, 0.30, 0.28))
        rough = nt.mix(rust, nt.ramp(mid, [(0.3, 0.34), (0.8, 0.55)]), (0.82, 0.82, 0.82))
        rough = nt.mix(wear, rough, (0.3, 0.3, 0.3))
        metal = nt.math("SUBTRACT", p.get("metal", 0.85), nt.math("MULTIPLY", rust, 0.75), True)
        height = nt.math("ADD", nt.math("MULTIPLY", fine, 0.5), nt.math("MULTIPLY", rust, 0.5))
        bd = 0.0012
    elif kind == "metal":   # brass, steel, chrome
        tarn = nt.step(nt.math("ADD", nt.noise(12, 9, seed=sd), nt.math("MULTIPLY", cav, 0.35)), 0.5, 0.72)
        tc = p.get("tarnish", scl(col, 0.25))
        c = nt.mix(tarn, col, tc)
        c = nt.mix(wear, c, tuple(min(1, x * 1.25) for x in col))
        scr = nt.step(nt.noise(300, 2, stretch=(0.05, 1, 1), seed=sd + 1), 0.62, 0.72)
        rough = nt.mix(tarn, (p.get("rough", 0.25),) * 3, (p.get("rough", 0.25) + 0.3,) * 3)
        rough = nt.mix(nt.math("MULTIPLY", scr, 0.5), rough, (0.55, 0.55, 0.55))
        metal = nt.math("SUBTRACT", 1.0, nt.math("MULTIPLY", tarn, 0.3))
        height = nt.math("MULTIPLY", scr, -0.3)
        bd = 0.0004
    elif kind == "fabric":
        w = p.get("weave", 260.0)
        wx = nt.noise(w, 1, stretch=(1, 0.12, 0.12), seed=sd)
        wy = nt.noise(w, 1, stretch=(0.12, 1, 0.12), seed=sd + 1)
        wz = nt.noise(w, 1, stretch=(0.12, 0.12, 1), seed=sd + 2)
        weave = nt.math("MULTIPLY", nt.math("ADD", nt.math("ADD", wx, wy), wz), 0.333)
        if "img" in p:
            c = nt.imgbox(p["img"], p.get("iscale", 1.0))
        else:
            c = col
        c = nt.mix(nt.step(weave, 0.40, 0.62), nt.mix(1.0, c, (0.62, 0.62, 0.62), "MULTIPLY"), c)
        c = nt.mix(nt.math("MULTIPLY", nt.step(big, 0.45, 0.7), 0.5), c,
                   nt.mix(1.0, c, (0.6, 0.55, 0.48), "MULTIPLY"))
        c = nt.mix(nt.math("MULTIPLY", wear, 0.12), c, (0.45, 0.4, 0.33))
        rough = 0.93
        height = nt.math("ADD", weave, nt.math("MULTIPLY", nt.noise(9, 3, seed=sd + 7), p.get("folds", 2.5)))
        bd = 0.0022
    elif kind == "leather":
        vor = nt.n("ShaderNodeTexVoronoi", {"feature": "DISTANCE_TO_EDGE"}, Scale=p.get("grain", 260.0))
        nt.set(vor.inputs["Vector"], nt.pos)
        cr = nt.step(vor.outputs[0], 0.0, 0.12)
        c = nt.mix(nt.step(big, 0.38, 0.7), col, scl(col, 0.55))
        c = nt.mix(nt.math("SUBTRACT", 1.0, cr), c, scl(col, 0.45))
        c = nt.mix(wear, c, scl(col, 2.6))
        crack = nt.step(nt.noise(45, 8, stretch=(1, 0.3, 1), seed=sd + 2), 0.6, 0.64)
        c = nt.mix(nt.math("MULTIPLY", crack, 0.7), c, scl(col, 2.2))
        rough = nt.ramp(mid, [(0.3, 0.38), (0.75, 0.7)])
        height = nt.math("ADD", cr, nt.math("MULTIPLY", crack, -1.0))
        bd = 0.0006
    elif kind == "stone":
        c = nt.ramp(nt.noise(8, 10, seed=sd, rough=0.72), [(0.3, scl(col, 0.45)), (0.52, col), (0.72, scl(col, 1.55))])
        speck = nt.step(nt.noise(120, 3, seed=sd + 2), 0.6, 0.68)
        c = nt.mix(nt.math("MULTIPLY", speck, 0.7), c, scl(col, 2.0))
        lich = nt.step(nt.noise(6, 12, seed=sd + 9, rough=0.75), 0.58, 0.63)
        c = nt.mix(nt.math("MULTIPLY", lich, 0.85), c, p.get("lichen", (0.16, 0.17, 0.09)))
        c = nt.mix(wear, c, scl(col, 1.6))
        rough = 0.9
        height = nt.math("ADD", nt.noise(30, 8, seed=sd + 3, rough=0.7), nt.math("MULTIPLY", speck, 0.15))
        bd = 0.006
    elif kind == "snow":
        c = nt.mix(nt.step(big, 0.35, 0.7), (0.80, 0.83, 0.87), (0.70, 0.76, 0.85))
        rough = nt.ramp(nt.noise(400, 2, seed=sd), [(0.55, 0.62), (0.7, 0.2)])
        height = nt.math("ADD", nt.noise(18, 6, seed=sd + 1), nt.math("MULTIPLY", nt.noise(220, 2, seed=sd + 2), 0.25))
        bd = 0.006
        edge = cav = 0.0
    elif kind == "straw":
        s1 = nt.noise(110, 3, stretch=(0.08, 1, 1), dist=2.5, seed=sd)
        s2 = nt.noise(110, 3, stretch=(1, 0.08, 1), dist=2.5, seed=sd + 1)
        s3 = nt.noise(110, 3, stretch=(1, 1, 0.08), dist=2.5, seed=sd + 2)
        st = nt.math("MAXIMUM", nt.math("MAXIMUM", s1, s2), s3)
        c = nt.ramp(st, [(0.48, (0.05, 0.03, 0.008)), (0.62, (0.34, 0.22, 0.055)), (0.78, (0.62, 0.47, 0.17))])
        c = nt.mix(nt.step(big, 0.45, 0.72), c, nt.mix(1.0, c, (0.55, 0.5, 0.4), "MULTIPLY"))
        rough = 0.82
        height = st
        bd = 0.012
    elif kind == "rope":
        st = nt.noise(260, 2, stretch=(1, 1, 0.3), dist=1.0, seed=sd)
        c = nt.ramp(st, [(0.35, scl(col, 0.4)), (0.55, col), (0.75, scl(col, 1.6))])
        rough = 0.95
        height = st
        bd = 0.003
    elif kind == "porcelain":
        craze = nt.n("ShaderNodeTexVoronoi", {"feature": "DISTANCE_TO_EDGE"}, Scale=p.get("craze", 90.0))
        nt.set(craze.inputs["Vector"], nt.pos)
        line = nt.math("SUBTRACT", 1.0, nt.step(craze.outputs[0], 0.0, 0.02))
        c = nt.mix(nt.math("MULTIPLY", line, 0.35), col, scl(col, 0.4))
        c = nt.mix(nt.math("MULTIPLY", nt.step(big, 0.4, 0.75), 0.5), c, nt.mix(1.0, c, (0.8, 0.7, 0.5), "MULTIPLY"))
        rough = nt.ramp(mid, [(0.3, 0.12), (0.8, 0.3)])
        height = nt.math("MULTIPLY", line, -0.3)
        bd = 0.0004
    elif kind == "paper":
        c = nt.mix(nt.step(big, 0.4, 0.72), col, nt.mix(1.0, col, (0.82, 0.72, 0.52), "MULTIPLY"))
        c = nt.mix(nt.math("MULTIPLY", edge, 0.5), c, (0.3, 0.2, 0.1))
        rough = 0.88
        height = nt.math("ADD", fine, mid)
        bd = 0.0008
    else:  # plastic / rubber
        c = nt.mix(nt.step(big, 0.4, 0.75), col, scl(col, 0.8))
        c = nt.mix(wear, c, tuple(min(1, x * 1.6 + 0.03) for x in col))
        base = p.get("rough", 0.38)
        scr = nt.step(nt.noise(220, 2, stretch=(0.04, 1, 0.5), seed=sd + 1), 0.66, 0.74)
        rough = nt.ramp(mid, [(0.3, base), (0.8, base + 0.2)])
        rough = nt.mix(scr, rough, (0.7, 0.7, 0.7))
        metal = p.get("metal", 0.0)
        height = nt.math("ADD", nt.math("MULTIPLY", fine, p.get("grain", 0.25)), nt.math("MULTIPLY", scr, -0.2))
        bd = 0.0004

    # grime in cavities, dust on top faces
    if kind not in ("snow",):
        g = p.get("grime", 0.55)
        c = nt.mix(nt.math("MULTIPLY", cav, g), c, (0.012, 0.009, 0.006))
        nt.pos
        sep = nt.n("ShaderNodeSeparateXYZ")
        nt.set(sep.inputs[0], nt._geo.outputs["True Normal"])
        dust = nt.math("MULTIPLY", nt.step(sep.outputs[2], 0.6, 0.95), nt.step(nt.noise(11, 8, seed=sd + 11), 0.42, 0.8))
        dust = nt.math("MULTIPLY", dust, p.get("dust", 0.18))
        c = nt.mix(dust, c, (0.23, 0.20, 0.16))
        rough = nt.mix(dust, rough if isinstance(rough, bpy.types.NodeSocket) else (rough,) * 3, (0.9, 0.9, 0.9))
    if p.get("snowtop"):
        nt.pos
        sep = nt.n("ShaderNodeSeparateXYZ")
        nt.set(sep.inputs[0], nt._geo.outputs["True Normal"])
        sn = nt.step(nt.math("ADD", sep.outputs[2], nt.math("MULTIPLY", nt.noise(16, 8, seed=sd + 12), 0.9)), 1.05, 1.2)
        c = nt.mix(sn, c, (0.78, 0.81, 0.86))
        rough = nt.mix(sn, rough if isinstance(rough, bpy.types.NodeSocket) else (rough,) * 3, (0.6, 0.6, 0.6))
        metal = nt.math("MULTIPLY", metal, nt.math("SUBTRACT", 1.0, sn))
    return c, rough, metal, height, bd


def mat(kind, color=(0.5, 0.5, 0.5), **p):
    key = f"{kind}|{color}|{sorted(p.items())}"
    if key in MATS:
        return MATS[key]
    m = bpy.data.materials.new(f"p{len(MATS)}_{kind}")
    m.use_nodes = True
    nt = NT(m)
    p["color"] = color
    p.setdefault("seed", len(MATS) * 3 + 1)
    c, r, mt, h, bd = _surface(nt, kind, p)
    out = nt.n("ShaderNodeOutputMaterial")
    emit = nt.n("ShaderNodeEmission")
    bsdf = nt.n("ShaderNodeBsdfPrincipled")
    bump = nt.n("ShaderNodeBump", Strength=p.get("bstr", 0.8), Distance=bd)
    nt.set(bump.inputs["Height"], h)
    nt.set(bsdf.inputs["Normal"], bump.outputs[0])
    tgt = nt.n("ShaderNodeTexImage")

    def channel(v):
        rgb = nt.n("ShaderNodeCombineColor")
        for i in range(3):
            nt.set(rgb.inputs[i], v)
        return rgb.outputs[0]

    def as_col(v):
        if isinstance(v, bpy.types.NodeSocket):
            return v if v.type == "RGBA" else channel(v)
        if isinstance(v, (int, float)):
            return channel(float(v))
        return v

    MATS[key] = m
    m["_keys"] = 1
    BAKE[m.name] = dict(nt=nt, out=out, emit=emit, bsdf=bsdf, tgt=tgt,
                        color=as_col(c), rough=as_col(r), metal=as_col(mt))
    return m


BAKE = {}


def flat_mat(name, color=(0.5, 0.5, 0.5), rough=0.5, metal=0.0, image=None, alpha=None, emit=None,
             emit_strength=0.0, emit_image=None, normal=None, blend=False, double=False):
    """material that is exported as is (not baked)"""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    t = m.node_tree
    b = t.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if image:
        tx = t.nodes.new("ShaderNodeTexImage")
        tx.image = bpy.data.images.load(image, check_existing=True)
        t.links.new(tx.outputs["Color"], b.inputs["Base Color"])
        if blend:
            t.links.new(tx.outputs["Alpha"], b.inputs["Alpha"])
    if normal:
        tx = t.nodes.new("ShaderNodeTexImage")
        tx.image = bpy.data.images.load(normal, check_existing=True)
        tx.image.colorspace_settings.name = "Non-Color"
        nm = t.nodes.new("ShaderNodeNormalMap")
        t.links.new(tx.outputs["Color"], nm.inputs["Color"])
        t.links.new(nm.outputs[0], b.inputs["Normal"])
    if alpha is not None:
        b.inputs["Alpha"].default_value = alpha
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1)
        b.inputs["Emission Strength"].default_value = emit_strength
    if emit_image:
        tx = t.nodes.new("ShaderNodeTexImage")
        tx.image = bpy.data.images.load(emit_image, check_existing=True)
        t.links.new(tx.outputs["Color"], b.inputs["Emission Color"])
        b.inputs["Emission Strength"].default_value = emit_strength
    if blend or alpha is not None:
        m.surface_render_method = "BLENDED"
    m.use_backface_culling = not double
    SPECIAL.add(name)
    return m


# ------------------------------------------------------------------ geometry
def link(o):
    bpy.context.scene.collection.objects.link(o)
    return o


def obj_from(name, verts, faces, m=None, uvs=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    me.update()
    uvl = me.uv_layers.new(name="UVMap")
    if uvs:
        li = 0
        for fi, poly in enumerate(me.polygons):
            for k in range(poly.loop_total):
                uvl.data[poly.loop_start + k].uv = uvs[fi][k]
    o = bpy.data.objects.new(name, me)
    if m:
        me.materials.append(m)
    return link(o)


def _finish(o, bevel, seg, smooth=38):
    if bevel:
        md = o.modifiers.new("b", "BEVEL")
        md.width = bevel
        md.segments = seg
        md.limit_method = "ANGLE"
        md.angle_limit = rad(35)
        md.harden_normals = False
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.modifier_apply(modifier=md.name)
    me = o.data
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.set_sharp_from_angle(angle=rad(smooth))
    return o


def place(o, loc=(0, 0, 0), rot=(0, 0, 0)):
    """bake the transform into the mesh"""
    M = Matrix.Translation(loc) @ (Matrix.Rotation(rad(rot[2]), 4, "Z") @ Matrix.Rotation(rad(rot[1]), 4, "Y")
                                   @ Matrix.Rotation(rad(rot[0]), 4, "X"))
    o.data.transform(M)
    return o


def box(size, loc=(0, 0, 0), m=None, bevel=0.004, rot=(0, 0, 0), seg=2, name="box"):
    x, y, z = (s / 2 for s in size)
    v = [(-x, -y, -z), (x, -y, -z), (x, y, -z), (-x, y, -z), (-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z)]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    o = obj_from(name, v, f, m)
    _finish(o, min(bevel, min(size) * 0.45), seg)
    return place(o, loc, rot)


def lathe(profile, m=None, seg=32, loc=(0, 0, 0), rot=(0, 0, 0), bevel=0.0, name="lathe", smooth=40):
    """profile: list of (radius, z), revolved around Z. radius 0 closes the end."""
    verts, faces, rings = [], [], []
    for r, z in profile:
        if r <= 1e-6:
            rings.append([len(verts)])
            verts.append((0, 0, z))
        else:
            start = len(verts)
            for i in range(seg):
                a = 2 * math.pi * i / seg
                verts.append((r * math.cos(a), r * math.sin(a), z))
            rings.append(list(range(start, start + seg)))
    for a, b in zip(rings, rings[1:]):
        for i in range(seg):
            j = (i + 1) % seg
            if len(a) == 1 and len(b) > 1:
                faces.append((a[0], b[j], b[i]))
            elif len(b) == 1 and len(a) > 1:
                faces.append((a[i], a[j], b[0]))
            elif len(a) > 1:
                faces.append((a[i], a[j], b[j], b[i]))
    o = obj_from(name, verts, faces, m)
    _finish(o, bevel, 2, smooth)
    return place(o, loc, rot)


def cyl(r, h, loc=(0, 0, 0), m=None, axis="z", seg=24, bevel=0.002, r2=None, rot=(0, 0, 0), name="cyl"):
    r2 = r if r2 is None else r2
    b = min(bevel, r * 0.4, h * 0.4)
    prof = [(0, -h / 2), (r - b, -h / 2), (r, -h / 2 + b), (r2, h / 2 - b), (r2 - b, h / 2), (0, h / 2)]
    o = lathe(prof, m, seg, name=name)
    if axis == "x":
        place(o, rot=(0, 90, 0))
    elif axis == "y":
        place(o, rot=(-90, 0, 0))
    return place(o, loc, rot)


def sphere(r, loc=(0, 0, 0), m=None, scale=(1, 1, 1), seg=20, rings=12, rot=(0, 0, 0), name="sph"):
    prof = [(r * math.sin(math.pi * i / rings), -r * math.cos(math.pi * i / rings)) for i in range(rings + 1)]
    prof[0] = (0, -r)
    prof[-1] = (0, r)
    o = lathe(prof, m, seg, name=name, smooth=80)
    o.data.transform(Matrix.Diagonal((*scale, 1)))
    return place(o, loc, rot)


def tube(points, r, m=None, seg=10, closed=False, name="tube", radii=None, caps=True, smooth=60):
    """sweep a circle along a polyline"""
    pts = [Vector(p) for p in points]
    n = len(pts)
    verts, faces = [], []
    up = None
    for i, p in enumerate(pts):
        a = pts[(i - 1) % n] if (closed or i > 0) else p
        b = pts[(i + 1) % n] if (closed or i < n - 1) else p
        t = (b - a).normalized()
        if up is None:
            up = t.orthogonal().normalized()
        up = (up - t * up.dot(t)).normalized()
        side = t.cross(up)
        rr = radii[i] if radii else r
        for k in range(seg):
            an = 2 * math.pi * k / seg
            verts.append(p + (up * math.cos(an) + side * math.sin(an)) * rr)
    for i in range(n if closed else n - 1):
        j = (i + 1) % n
        for k in range(seg):
            l = (k + 1) % seg
            faces.append((i * seg + k, i * seg + l, j * seg + l, j * seg + k))
    if not closed and caps:
        faces.append(tuple(reversed(range(seg))))
        faces.append(tuple((n - 1) * seg + k for k in range(seg)))
    o = obj_from(name, verts, faces, m)
    return _finish(o, 0, 0, smooth)


def arc(center, r, a0, a1, n=12, plane="xz"):
    out = []
    for i in range(n + 1):
        a = rad(a0 + (a1 - a0) * i / n)
        u, v = r * math.cos(a), r * math.sin(a)
        c = Vector(center)
        out.append(c + Vector({"xz": (u, 0, v), "xy": (u, v, 0), "yz": (0, u, v)}[plane]))
    return out


def prism(poly, depth, m=None, axis="y", loc=(0, 0, 0), bevel=0.004, rot=(0, 0, 0), name="prism", seg=2):
    """extrude a 2D polygon; axis y: poly in (x,z); axis x: poly in (y,z); axis z: (x,y)"""
    def P(u, v, d):
        return {"y": (u, d, v), "x": (d, u, v), "z": (u, v, d)}[axis]
    n = len(poly)
    verts = [P(u, v, -depth / 2) for u, v in poly] + [P(u, v, depth / 2) for u, v in poly]
    faces = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))]
    faces += [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)]
    o = obj_from(name, verts, faces, m)
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(o.data)
    bm.free()
    _finish(o, bevel, seg)
    return place(o, loc, rot)


def grid(nu, nv, fn, m=None, name="grid", uvfn=None, solid=0.0, smooth=60):
    """fn(u,v)->point, u,v in 0..1"""
    verts = [fn(i / nu, j / nv) for j in range(nv + 1) for i in range(nu + 1)]
    faces, uvs = [], []
    for j in range(nv):
        for i in range(nu):
            a = j * (nu + 1) + i
            faces.append((a, a + 1, a + nu + 2, a + nu + 1))
            q = [(i / nu, j / nv), ((i + 1) / nu, j / nv), ((i + 1) / nu, (j + 1) / nv), (i / nu, (j + 1) / nv)]
            uvs.append([uvfn(*t) for t in q] if uvfn else q)
    o = obj_from(name, verts, faces, m, uvs)
    if solid:
        md = o.modifiers.new("s", "SOLIDIFY")
        md.thickness = solid
        md.offset = 0
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.modifier_apply(modifier=md.name)
    return _finish(o, 0, 0, smooth)


def quad(p0, p1, p2, p3, m, uv=((0, 0), (1, 0), (1, 1), (0, 1)), name="quad"):
    """p0 bottom-left, p1 bottom-right, p2 top-right, p3 top-left as seen from the front"""
    return obj_from(name, [p0, p1, p2, p3], [(0, 1, 2, 3)], m, [list(uv)])


def cushion(size, loc, m, puff=0.3, rot=(0, 0, 0), name="cushion", n=14, wr=0.006, seed=0):
    """soft pillow: two bulged sheets joined at a seam, with piping"""
    w, d, h = size

    def shape(u, v, s):
        x, y = u * 2 - 1, v * 2 - 1
        k = max(0.0, (1 - abs(x) ** 3.2) * (1 - abs(y) ** 3.2)) ** puff
        px = x * w / 2 * (1 - 0.035 * (1 - y * y))
        py = y * d / 2 * (1 - 0.035 * (1 - x * x))
        nz = mnoise.noise(Vector((x * 2.3 + seed, y * 2.3, s * 3))) * wr * min(1, k * 2)
        return (px, py, s * (h / 2 * k + 0.004) + nz)

    top = grid(n, n, lambda u, v: shape(u, v, 1), m, name=name)
    bot = grid(n, n, lambda u, v: shape(u, 1 - v, -1), m, name=name)
    rim = [shape(i / n, 0, 0) for i in range(n)] + [shape(1, i / n, 0) for i in range(n)] + \
          [shape(1 - i / n, 1, 0) for i in range(n)] + [shape(0, 1 - i / n, 0) for i in range(n)]
    pipe = tube(rim, 0.006, m, 6, closed=True)
    for o in (top, bot, pipe):
        place(o, loc, rot)
    return [top, bot, pipe]


def text_mesh(txt, size, m, loc=(0, 0, 0), rot=(90, 0, 0), extrude=0.0005, font=None, name="txt"):
    cu = bpy.data.curves.new(name, "FONT")
    cu.body = txt
    cu.size = size
    cu.align_x = cu.align_y = "CENTER"
    cu.extrude = extrude
    cu.resolution_u = 3
    if font:
        cu.font = bpy.data.fonts.load(font, check_existing=True)
    o = link(bpy.data.objects.new(name, cu))
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(o)
    o = link(bpy.data.objects.new(name, me))
    if not me.uv_layers:
        me.uv_layers.new(name="UVMap")
    else:
        me.uv_layers[0].name = "UVMap"
    me.materials.clear()
    me.materials.append(m)
    return place(o, loc, rot)


def flat(items):
    out = []
    for i in items:
        if isinstance(i, (list, tuple)):
            out += flat(i)
        elif i is not None:
            out.append(i)
    return out


def node(name, parts, pivot=(0, 0, 0), parent=None, rot=None):
    """join parts into one named object whose origin is at pivot.
    rot (degrees about local X) keeps a tilted local frame (for tilted axes)."""
    parts = flat([parts])
    bpy.ops.object.select_all(action="DESELECT")
    for o in parts:
        o.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    if len(parts) > 1:
        bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active
    o.name = name
    o.data.name = name
    R = Matrix.Translation(pivot)
    if rot:
        R = R @ Matrix.Rotation(rad(rot), 4, "X")
    o.data.transform(R.inverted())
    o.matrix_world = R
    if parent:
        bpy.context.view_layer.update()
        o.parent = parent
        o.matrix_parent_inverse = Matrix.Identity(4)
        o.matrix_basis = parent.matrix_world.inverted() @ R
    bpy.context.view_layer.update()
    return o


def empty(name, loc, parent=None):
    o = link(bpy.data.objects.new(name, None))
    o.empty_display_size = 0.05
    o.location = loc
    bpy.context.view_layer.update()
    if parent:
        o.parent = parent
        o.location = parent.matrix_world.inverted() @ Vector(loc)
    bpy.context.view_layer.update()
    return o


# ------------------------------------------------------------------ baking + export
def _meshes():
    return [o for o in bpy.context.scene.collection.objects if o.type == "MESH"]


def _face_subset(o, names, keep):
    """copy of o with only faces whose material name is in `keep`; None if empty"""
    d = o.copy()
    d.data = o.data.copy()
    link(d)
    d.parent = None
    d.matrix_world = o.matrix_world.copy()
    slots = [s.material for s in o.material_slots]
    bm = bmesh.new()
    bm.from_mesh(d.data)
    drop = [f for f in bm.faces if slots[f.material_index].name not in keep]
    bmesh.ops.delete(bm, geom=drop, context="FACES")
    bm.to_mesh(d.data)
    bm.free()
    if not d.data.polygons:
        bpy.data.objects.remove(d)
        return None
    # keep only those slots, or Cycles clears the other materials' images while baking
    kept = [m for m in slots if m.name in keep]
    remap = {i: kept.index(m) for i, m in enumerate(slots) if m.name in keep}
    idx = [remap[i] for i in _face_materials(o) if i in remap]
    d.data.materials.clear()
    for m in kept:
        d.data.materials.append(m)
    d.data.polygons.foreach_set("material_index", idx)
    return d


def _face_materials(o):
    return [p.material_index for p in o.data.polygons]


def bake(prop, res, group=None):
    group = set(BAKE) if group is None else set(group)
    objs = [o for o in _meshes() if any(s.material and s.material.name in group for s in o.material_slots)]
    if not objs:
        return
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.render.threads_mode = "FIXED"
    sc.render.threads = 8
    sc.render.bake.margin = max(4, res // 160)
    sc.cycles.use_denoising = False
    if not sc.world:
        sc.world = bpy.data.worlds.new("w")

    # one shared atlas for all baked faces
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
        if "UVMap" not in o.data.uv_layers:
            o.data.uv_layers.new(name="UVMap")
        o.data.uv_layers.active = o.data.uv_layers["UVMap"]
        special = [s.material.name not in group for s in o.material_slots]
        sel = [not special[p.material_index] for p in o.data.polygons]
        o.data.polygons.foreach_set("select", sel)
        ev = np.zeros(len(o.data.edges), bool)
        o.data.edges.foreach_set("select", ev)
        o.data.vertices.foreach_set("select", np.zeros(len(o.data.vertices), bool))
        vs = [False] * len(o.data.vertices)
        for p in o.data.polygons:
            if sel[p.index]:
                for v in p.vertices:
                    vs[v] = True
        o.data.vertices.foreach_set("select", vs)
    # the UV operators also move unselected islands, so remember the special faces' UVs
    keep_uv = []
    for o in objs:
        special = [s.material.name not in group for s in o.material_slots]
        keep_uv.append([(li, tuple(o.data.uv_layers["UVMap"].data[li].uv))
                        for p in o.data.polygons if special[p.material_index] for li in p.loop_indices])
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.context.tool_settings.mesh_select_mode = (False, False, True)
    bpy.ops.uv.smart_project(angle_limit=rad(60), island_margin=0.0, area_weight=0.0, scale_to_bounds=False)
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.average_islands_scale()
    bpy.ops.uv.pack_islands(rotate=True, margin_method="FRACTION", margin=2.5 / res, shape_method="AABB")
    bpy.ops.object.mode_set(mode="OBJECT")
    for o, saved in zip(objs, keep_uv):
        uvd = o.data.uv_layers["UVMap"].data
        for li, uv in saved:
            uvd[li].uv = uv

    # joined copy used as bake target; other opaque faces stay as AO occluders
    dups, occl = [], []
    for o in _meshes():
        names = [s.material.name for s in o.material_slots]
        d = _face_subset(o, names, group)
        if d:
            dups.append(d)
        other = {n for n in names if n not in group and n not in SPECIAL}
        if other:
            x = _face_subset(o, names, other)
            if x:
                occl.append(x)
    for o in _meshes():
        if o not in dups and o not in occl:
            o.hide_render = True
    bpy.ops.object.select_all(action="DESELECT")
    for d in dups:
        d.select_set(True)
    bpy.context.view_layer.objects.active = dups[0]
    if len(dups) > 1:
        bpy.ops.object.join()
    target = bpy.context.view_layer.objects.active

    imgs = {}
    mats = [s.material for s in target.material_slots if s.material and s.material.name in group]
    for ch in ("color", "rough", "metal", "ao", "normal"):
        img = bpy.data.images.new(f"{prop}_{ch}", res, res, alpha=False)
        if ch != "color":
            img.colorspace_settings.name = "Non-Color"
        imgs[ch] = img
        for m in mats:
            b = BAKE[m.name]
            nt = b["nt"]
            b["tgt"].image = img
            nt.t.nodes.active = b["tgt"]
            if ch in ("color", "rough", "metal"):
                v = b[ch]
                nt.set(b["emit"].inputs["Color"], v)
                nt.t.links.new(b["emit"].outputs[0], b["out"].inputs["Surface"])
            else:
                nt.t.links.new(b["bsdf"].outputs[0], b["out"].inputs["Surface"])
        sc.cycles.samples = {"color": 12, "rough": 6, "metal": 6, "ao": 24, "normal": 6}[ch]
        sc.world.light_settings.distance = 0.35
        bpy.ops.object.bake(type={"ao": "AO", "normal": "NORMAL"}.get(ch, "EMIT"), use_clear=True)
    bpy.data.objects.remove(target)
    for o in occl:
        bpy.data.objects.remove(o)
    for o in _meshes():
        o.hide_render = False

    def px(img):
        a = np.empty(res * res * 4, np.float32)
        img.pixels.foreach_get(a)
        return a.reshape(res, res, 4)

    color, rough, metal, ao, nrm = (px(imgs[k]) for k in ("color", "rough", "metal", "ao", "normal"))
    color[..., :3] *= (0.62 + 0.38 * ao[..., :1])
    orm = np.ones((res, res, 4), np.float32)
    orm[..., 0] = ao[..., 0]
    orm[..., 1] = np.clip(rough[..., 0], 0.04, 1)
    orm[..., 2] = metal[..., 0]

    def save(name, arr, ext, noncolor):
        img = bpy.data.images.new(name, res, res, alpha=False)
        if noncolor:
            img.colorspace_settings.name = "Non-Color"
        img.pixels.foreach_set(arr.astype(np.float32).ravel())
        path = f"{TEX}/{name}.{ext}"
        img.filepath_raw = path
        img.file_format = "JPEG" if ext == "jpg" else "PNG"
        img.save(quality=93)
        bpy.data.images.remove(img)
        out = bpy.data.images.load(path)
        if noncolor:
            out.colorspace_settings.name = "Non-Color"
        return out

    ic = save(f"{prop}_albedo", color, "jpg", False)
    io = save(f"{prop}_orm", orm, "jpg", True)
    inr = save(f"{prop}_normal", nrm, "png", True)

    fm = bpy.data.materials.new(f"{prop}_ana")
    fm.use_nodes = True
    t = fm.node_tree
    bsdf = t.nodes["Principled BSDF"]

    def tex(img):
        n = t.nodes.new("ShaderNodeTexImage")
        n.image = img
        return n

    t.links.new(tex(ic).outputs[0], bsdf.inputs["Base Color"])
    sep = t.nodes.new("ShaderNodeSeparateColor")
    orm_tex = tex(io)
    t.links.new(orm_tex.outputs[0], sep.inputs[0])
    t.links.new(sep.outputs[1], bsdf.inputs["Roughness"])
    t.links.new(sep.outputs[2], bsdf.inputs["Metallic"])
    nm = t.nodes.new("ShaderNodeNormalMap")
    t.links.new(tex(inr).outputs[0], nm.inputs["Color"])
    t.links.new(nm.outputs[0], bsdf.inputs["Normal"])
    grp = bpy.data.node_groups.get("glTF Material Output")
    if not grp:
        grp = bpy.data.node_groups.new("glTF Material Output", "ShaderNodeTree")
        grp.interface.new_socket("Occlusion", in_out="INPUT", socket_type="NodeSocketFloat")
    gn = t.nodes.new("ShaderNodeGroup")
    gn.node_tree = grp
    t.links.new(sep.outputs[0], gn.inputs["Occlusion"])
    fm.use_backface_culling = True

    for o in objs:
        me = o.data
        names = [s.material.name if s.material else "" for s in o.material_slots]
        newmats, remap = [], []
        for nmx in names:
            m2 = fm if nmx in group else bpy.data.materials[nmx]
            if m2 not in newmats:
                newmats.append(m2)
            remap.append(newmats.index(m2))
        idx = [remap[p.material_index] for p in me.polygons]
        me.materials.clear()
        for m2 in newmats:
            me.materials.append(m2)
        me.polygons.foreach_set("material_index", idx)


def export(prop, desc, res=1024, atlases=None):
    """atlases: optional {suffix: set of procedural material names}"""
    if atlases:
        for suffix, names in atlases.items():
            bake(f"{prop}_{suffix}", res, names)
    else:
        bake(prop, res)
    objs = list(bpy.context.scene.collection.objects)
    bpy.context.view_layer.update()
    lo, hi = Vector((1e9,) * 3), Vector((-1e9,) * 3)
    tris, mats, nodes = 0, [], []
    for o in objs:
        nodes.append(o.name)
        if o.type != "MESH":
            continue
        o.data.calc_loop_triangles()
        tris += len(o.data.loop_triangles)
        for v in o.data.vertices:
            w = o.matrix_world @ v.co
            lo = Vector(map(min, lo, w))
            hi = Vector(map(max, hi, w))
        for s in o.material_slots:
            if s.material and s.material.name not in mats:
                mats.append(s.material.name)
    path = f"{OUT}/{prop}.glb"
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", export_yup=True, export_apply=True,
                              export_image_format="AUTO", export_tangents=True, export_cameras=False,
                              export_lights=False, export_animations=False)
    d = hi - lo
    info = dict(yol=f"res://modeller/ozel/{prop}.glb",
                boyut_m=[round(d.x, 3), round(d.z, 3), round(d.y, 3)],
                min_m=[round(lo.x, 3), round(lo.z, 3), round(-hi.y, 3)],
                ucgen=tris, dugumler=nodes, malzemeler=mats, aciklama_tr=desc)
    os.makedirs(SC + "/info", exist_ok=True)
    with open(f"{SC}/info/{prop}.json", "w", encoding="utf-8") as f:
        json.dump(info, f, ensure_ascii=False, indent=1)
    print("EXPORTED", prop, info["boyut_m"], tris, flush=True)


PROPS = {}


def prop(fn):
    PROPS[fn.__name__] = fn
    return fn
