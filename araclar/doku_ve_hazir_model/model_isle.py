"""blender -b --factory-startup -P model_isle.py -- [ad ...]
Import each Poly Haven glTF, decimate to budget, pivot at base centre, export one GLB with JPG textures."""
import bpy, bmesh, sys, os, json, math
from mathutils import Matrix, Vector, noise
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from model_liste import M
from model_snow import snow_material, snow_cap
PROJE = os.path.expanduser("~/Desktop/Oyun/proje").replace("\\", "/")
TMP = os.path.expanduser("~/zemheri_gecici/doku_ve_hazir_model").replace("\\", "/")

def tris(obs): 
    n = 0
    for o in obs:
        o.data.calc_loop_triangles(); n += len(o.data.loop_triangles)
    return n

def bounds(obs):
    pts = [o.matrix_world @ v.co for o in obs for v in o.data.vertices]
    lo = Vector(map(min, zip(*pts))); hi = Vector(map(max, zip(*pts)))
    return lo, hi

def import_gltf(i):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=f"{TMP}/raw/models/{i}/model.gltf", merge_vertices=True)
    bpy.context.view_layer.update()
    obs = [o for o in bpy.data.objects if o.type == "MESH" and len(o.data.polygons)]
    # bake rotation/scale into the meshes, drop the hierarchy
    mats = {o: o.matrix_world.copy() for o in obs}
    for o in obs:
        if o.data.users > 1: o.data = o.data.copy()
        if o.data.shape_keys: o.shape_key_clear()
        o.animation_data_clear()
        for md in list(o.modifiers): o.modifiers.remove(md)
        o.parent = None
    for o in obs:
        m = mats[o]; loc = m.translation.copy()
        o.data.transform(Matrix.Translation(-loc) @ m)
        if m.determinant() < 0: o.data.flip_normals()
        o.matrix_world = Matrix.Translation(loc)
    for o in list(bpy.data.objects):
        if o not in obs: bpy.data.objects.remove(o)
    bpy.context.view_layer.update()
    return obs

BOTTLE = {"glass_green": ((0.015, 0.05, 0.02), 0.86), "glass_orange": ((0.09, 0.03, 0.006), 0.86),
          "glass_yellow": ((0.11, 0.10, 0.015), 0.72), "glass_clear": ((0.045, 0.006, 0.008), 0.95)}

def fix_glass():
    """Poly Haven's jpg glTF drops glass alpha: give glass a thin blended material, strip transmission/emission."""
    for m in bpy.data.materials:
        if not m.use_nodes: continue
        nt = m.node_tree
        for b in [n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"]:
            def cut(name, val):
                s = b.inputs[name]
                for l in list(s.links): nt.links.remove(l)
                s.default_value = val
            cut("Transmission Weight", 0.0)
            cut("Emission Strength", 0.0)
            if "glass" in m.name.lower():
                cut("Alpha", 0.14); cut("Roughness", 0.06); cut("Metallic", 0.0)
                cut("Base Color", (0.55, 0.6, 0.62, 1.0))
                m.surface_render_method = "BLENDED"
                for key, (rgb, alpha) in BOTTLE.items():
                    if m.name.endswith(key):
                        cut("Base Color", (*rgb, 1.0)); cut("Alpha", alpha)

def drop_liquid(obs):
    """bottle liquid is a second transparent shell inside the glass: remove it (sorting artefacts, cost)"""
    for o in obs:
        bad = {i for i, m in enumerate(o.data.materials) if m and m.name.startswith("wine_bottles_01_wine_")}
        if not bad: continue
        bm = bmesh.new(); bm.from_mesh(o.data)
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index in bad], context="FACES")
        bm.to_mesh(o.data); bm.free()

def decimate(obs, budget):
    for o in obs:
        if tris(obs) > budget * 1.5:
            bm = bmesh.new(); bm.from_mesh(o.data)
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
            bm.to_mesh(o.data); bm.free()
    total = tris(obs)
    if total <= budget: return
    ratio = budget / total
    for o in obs:
        if tris([o]) < 120: continue
        bpy.context.view_layer.objects.active = o
        md = o.modifiers.new("d", "DECIMATE"); md.ratio = ratio; md.use_collapse_triangulate = True
        bpy.ops.object.modifier_apply(modifier=md.name)
        try: bpy.ops.mesh.customdata_custom_splitnormals_clear()
        except RuntimeError: pass
        o.data.polygons.foreach_set("use_smooth", [True] * len(o.data.polygons))
        o.data.set_sharp_from_angle(angle=math.radians(42))
    if tris(obs) > budget * 1.3:        # collapse stalls on fragmented scans: weld harder and retry
        for o in obs:
            bm = bmesh.new(); bm.from_mesh(o.data)
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=max(o.dimensions) * 0.006)
            bm.to_mesh(o.data); bm.free()
            bpy.context.view_layer.objects.active = o
            md = o.modifiers.new("d2", "DECIMATE"); md.ratio = min(1.0, budget / max(tris(obs), 1)); md.use_collapse_triangulate = True
            bpy.ops.object.modifier_apply(modifier=md.name)

def export(obs, ad):
    """base-centre pivot; root empty <ad> with the meshes as children"""
    bpy.context.view_layer.update()
    lo, hi = bounds(obs)
    off = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))
    for o in obs: o.location -= off
    if len(obs) == 1:
        o = obs[0]; o.data.transform(Matrix.Translation(o.location)); o.location = (0, 0, 0)
        o.name = ad; o.data.name = ad
    else:
        root = bpy.data.objects.new(ad, None); bpy.context.collection.objects.link(root)
        for k, o in enumerate(obs):
            o.parent = root
    bpy.context.view_layer.update()
    d = f"{PROJE}/modeller/hazir/{ad}"; os.makedirs(d, exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    for o in obs: o.select_set(True)
    if len(obs) > 1: root.select_set(True)
    bpy.ops.export_scene.gltf(filepath=f"{d}/{ad}.glb", export_format="GLB", use_selection=True,
                              export_image_format="AUTO", export_yup=True, export_animations=False)
    lo, hi = bounds(obs); s = hi - lo
    return {"yol": f"res://modeller/hazir/{ad}/{ad}.glb",
            "boyut_m": [round(s.x, 3), round(s.z, 3), round(s.y, 3)], "ucgen": tris(obs),
            "dugumler": [o.name for o in obs], "mb": round(os.path.getsize(f"{d}/{ad}.glb") / 1e6, 2)}

def main():
    want = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    out = f"{TMP}/raw/modeller_kisim.json"
    res = json.load(open(out, encoding="utf-8")) if os.path.exists(out) else {}
    for ad, i, tres, budget, desc, opt in M:
        if want and ad not in want: continue
        try:
            obs = import_gltf(i); fix_glass(); drop_liquid(obs)
            if opt.get("join") and len(obs) > 1:
                bpy.ops.object.select_all(action="DESELECT")
                for o in obs: o.select_set(True)
                bpy.context.view_layer.objects.active = obs[0]; bpy.ops.object.join(); obs = [obs[0]]
            if opt.get("keep_left"):          # asset holds two copies side by side: keep the left one
                bpy.context.view_layer.update()
                for o in list(obs):
                    lo, hi = bounds([o])
                    if (lo.x + hi.x) / 2 > 0: obs.remove(o); bpy.data.objects.remove(o)
            if opt.get("scale"):
                for o in obs: o.data.transform(Matrix.Scale(opt["scale"], 4)); o.location *= opt["scale"]
                bpy.context.view_layer.update()
            decimate(obs, budget)
            if opt.get("split"):
                obs.sort(key=lambda o: (round(o.location.x, 2), o.location.y))
                for k, o in enumerate(obs[:8], 1):
                    nm = f"{ad}_{k}"
                    loc = o.location.copy()
                    res[nm] = dict(export([o], nm), aciklama_tr=f"{desc} ({k})", kaynak=i)
                    if opt.get("snow"):
                        lo, hi = bounds([o])
                        cap = snow_cap(o, snow_material(), min(0.09, (hi.z - lo.z) * 0.18))
                        if cap:
                            res[nm + "_karli"] = dict(export([o, cap], nm + "_karli"), aciklama_tr=f"Karlı: {desc} ({k})", kaynak=i)
            else:
                res[ad] = dict(export(obs, ad), aciklama_tr=desc, kaynak=i)
                if opt.get("snow"):
                    objs = obs
                    # export() renamed/moved the originals; rebuild cleanly
                    obs = import_gltf(i); fix_glass(); decimate(obs, budget)
                    lo, hi = bounds(obs); th = min(0.11, max(0.04, (hi.z - lo.z) * 0.16))
                    mat = snow_material()
                    caps = [c for c in (snow_cap(o, mat, th) for o in obs) if c]
                    res[ad + "_karli"] = dict(export(obs + caps, ad + "_karli"), aciklama_tr="Karlı: " + desc, kaynak=i)
            print("OK", ad, flush=True)
        except Exception as e:
            import traceback; traceback.print_exc(); print("FAIL", ad, e, flush=True)
        json.dump(res, open(out, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
main()
