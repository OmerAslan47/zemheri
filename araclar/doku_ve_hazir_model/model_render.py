"""blender -b --factory-startup -P model_render.py -- out_dir glb... : small Cycles CPU previews, front-right view (front = glTF +Z)."""
import bpy, sys, os, math
from mathutils import Vector
args = sys.argv[sys.argv.index("--") + 1:]
out, files = args[0], args[1:]
os.makedirs(out, exist_ok=True)
for f in files:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=f)
    sc = bpy.context.scene
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in sc.objects if o.type == "MESH" for c in o.bound_box]
    lo = Vector(map(min, zip(*pts))); hi = Vector(map(max, zip(*pts)))
    c = (lo + hi) / 2; r = max((hi - lo).length / 2, 0.02)
    cam = bpy.data.cameras.new("c"); cam.lens = 70
    co = bpy.data.objects.new("c", cam); sc.collection.objects.link(co)
    d = Vector((0.55, -1.0, 0.42)).normalized()
    co.location = c + d * r / math.sin(cam.angle / 2) * 1.02
    co.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    sc.camera = co
    for rot, e in (((50, 0, 30), 3.0), ((65, 0, -70), 1.2), ((30, 0, 170), 1.5)):
        l = bpy.data.lights.new("s", "SUN"); l.energy = e
        o = bpy.data.objects.new("s", l); sc.collection.objects.link(o); o.rotation_euler = [math.radians(a) for a in rot]
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
    bg = w.node_tree.nodes["Background"]; bg.inputs["Color"].default_value = (0.18, 0.19, 0.21, 1); bg.inputs["Strength"].default_value = 1.0
    sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = 16; sc.cycles.use_denoising = True
    sc.render.threads_mode = "FIXED"; sc.render.threads = 6
    sc.view_settings.view_transform = "Standard"
    sc.render.resolution_x = sc.render.resolution_y = int(os.environ.get("RES", "300"))
    sc.render.filepath = f"{out}/{os.path.basename(f)[:-4]}.png"
    bpy.ops.render.render(write_still=True)
