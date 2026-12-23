"""Re-imports exported GLBs (validation) and renders 2 views of each.
blender -b --factory-startup --python preview.py -- [--views a,b] names..."""
import bpy, sys, math, os, glob
from mathutils import Vector

OUT = os.path.expanduser("~/Desktop/Oyun/proje/modeller/ozel").replace("\\", "/")
SC = os.path.expanduser("~/zemheri_gecici/ozel_esya/onizleme").replace("\\", "/")
args = sys.argv[sys.argv.index("--") + 1:]
views = [(-35, 22), (145, 30)]
if args and args[0] == "--views":
    views = [tuple(map(float, v.split("/"))) for v in args[1].split(",")]
    args = args[2:]

for name in args:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=f"{OUT}/{name}.glb")
    sc = bpy.context.scene
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in sc.objects if o.type == "MESH" for c in o.bound_box]
    lo = Vector([min(p[i] for p in pts) for i in range(3)])
    hi = Vector([max(p[i] for p in pts) for i in range(3)])
    c, r = (lo + hi) / 2, (hi - lo).length / 2
    w = bpy.data.worlds.new("w")
    sc.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.20, 0.22, 0.25, 1)
    bg.inputs[1].default_value = 1.0
    for az, el, e, col in ((-50, 45, 3.2, (1, 0.92, 0.8)), (60, 25, 1.2, (0.7, 0.8, 1)), (170, 50, 1.8, (1, 1, 1))):
        l = bpy.data.lights.new("s", "SUN")
        l.energy, l.color, l.angle = e, col, 0.3
        o = bpy.data.objects.new("s", l)
        sc.collection.objects.link(o)
        o.rotation_euler = (math.radians(90 - el), 0, math.radians(az))
    bpy.ops.mesh.primitive_plane_add(size=r * 40, location=(c.x, c.y, lo.z - 0.001))
    fm = bpy.data.materials.new("floor")
    fm.use_nodes = True
    fm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.12, 0.11, 0.10, 1)
    bpy.context.object.data.materials.append(fm)
    cam = bpy.data.cameras.new("c")
    cam.lens = 70
    co = bpy.data.objects.new("c", cam)
    sc.collection.objects.link(co)
    sc.camera = co
    sc.render.engine = "BLENDER_EEVEE"
    sc.eevee.taa_render_samples = 24
    sc.eevee.use_raytracing = True
    sc.render.resolution_x = sc.render.resolution_y = 640
    for i, (az, el) in enumerate(views):
        a, e = math.radians(az), math.radians(el)
        d = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
        dist = r / math.tan(cam.angle / 2) * 1.08
        co.location = c + d * dist
        co.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = f"{SC}/{name}_{i}.png"
        bpy.ops.render.render(write_still=True)
    print("PREVIEW", name, flush=True)
