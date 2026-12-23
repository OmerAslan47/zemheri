"""Snow blanket helpers shared by model_isle.py and prop_yap.py."""
import bpy, bmesh, math, os
from mathutils import Vector, noise
PROJE = os.path.expanduser("~/Desktop/Oyun/proje").replace("\\", "/")
TMP = os.path.expanduser("~/zemheri_gecici/doku_ve_hazir_model").replace("\\", "/")

def tris(obs):
    n = 0
    for o in obs:
        o.data.calc_loop_triangles(); n += len(o.data.loop_triangles)
    return n

def snow_material():
    mat = bpy.data.materials.new("kar_ortu"); mat.use_nodes = True
    nt = mat.node_tree; b = nt.nodes["Principled BSDF"]
    def tex(path, noncolor):
        n = nt.nodes.new("ShaderNodeTexImage"); n.image = bpy.data.images.load(path)
        if noncolor: n.image.colorspace_settings.name = "Non-Color"
        return n
    small = f"{TMP}/raw/kar_1k"; os.makedirs(small, exist_ok=True)
    for nm in ("renk", "normal"):
        if not os.path.exists(f"{small}/{nm}.jpg"):
            im = bpy.data.images.load(f"{PROJE}/dokular/kar/{nm}.jpg"); im.scale(512, 512)
            im.filepath_raw = f"{small}/kar_{nm}.jpg"; im.file_format = "JPEG"; im.save()
            os.replace(f"{small}/kar_{nm}.jpg", f"{small}/{nm}.jpg")
    nt.links.new(tex(f"{small}/renk.jpg", False).outputs["Color"], b.inputs["Base Color"])
    nm = nt.nodes.new("ShaderNodeNormalMap")
    nt.links.new(tex(f"{small}/normal.jpg", True).outputs["Color"], nm.inputs["Color"])
    nt.links.new(nm.outputs["Normal"], b.inputs["Normal"])
    b.inputs["Roughness"].default_value = 0.62
    return mat

def snow_cap(o, mat, thick):
    """snow shell: watertight voxel remesh of the object, inflated where it faces up and pulled
    inside elsewhere, so the visible snow line is a soft intersection instead of torn triangles"""
    size = max(o.dimensions)
    c = o.copy(); c.data = o.data.copy(); c.name = o.name + "_kar"
    bpy.context.collection.objects.link(c)
    bpy.ops.object.select_all(action="DESELECT"); c.select_set(True); bpy.context.view_layer.objects.active = c
    bm = bmesh.new(); bm.from_mesh(c.data)
    is_open = sum(e.is_boundary for e in bm.edges) > 0.03 * len(bm.edges); bm.free()
    if is_open:         # ground scans (stumps) are open shells: give them volume first
        md = c.modifiers.new("s", "SOLIDIFY"); md.thickness = size / 30; md.offset = -1
        bpy.ops.object.modifier_apply(modifier=md.name)
    md = c.modifiers.new("r", "REMESH"); md.mode = "VOXEL"; md.voxel_size = size / 70
    bpy.ops.object.modifier_apply(modifier=md.name)
    if not len(c.data.polygons):
        bpy.data.objects.remove(c); return None
    bm = bmesh.new(); bm.from_mesh(c.data)
    for _ in range(3):
        bmesh.ops.smooth_vert(bm, verts=bm.verts, factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    bm.normal_update()
    nz = {v: v.normal.z + 0.16 * noise.noise(v.co * (14.0 / size)) for v in bm.verts}
    for _ in range(3):
        nz = {v: (nz[v] + sum(nz[e.other_vert(v)] for e in v.link_edges)) / (1 + len(v.link_edges)) for v in bm.verts}
    nrm = {v: v.normal.copy() for v in bm.verts}
    off = {}
    for v in bm.verts:
        t = min(max((nz[v] - 0.35) / 0.45, 0.0), 1.0); t = t * t * (3 - 2 * t)
        off[v] = -0.025 * size + t * (0.025 * size + 0.012 * size + thick * 0.8)
    for v in bm.verts:
        d = off[v]
        v.co += nrm[v] * min(d, 0.012 * size) + Vector((0, 0, max(d - 0.012 * size, 0)))
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if all(off[v] < -0.012 * size for v in f.verts)], context="FACES")
    bm.to_mesh(c.data); bm.free()
    n = tris([c])
    if n > 4000:
        md = c.modifiers.new("d", "DECIMATE"); md.ratio = 4000 / n
        bpy.ops.object.modifier_apply(modifier=md.name)
    bm = bmesh.new(); bm.from_mesh(c.data); bm.normal_update()
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        f.smooth = True; f.material_index = 0
        for l in f.loops: l[uv].uv = (l.vert.co.x * 0.7, l.vert.co.y * 0.7)
    bm.to_mesh(c.data); bm.free()
    c.data.materials.clear(); c.data.materials.append(mat)
    c.data.set_sharp_from_angle(angle=math.radians(70))
    return c
