"""3D staging for the 1961 photograph (rendered clean; gen_story.py ages it).
blender -b --factory-startup --python foto_sahne.py"""
import bpy, sys, os, math, random, json
from mathutils import Vector, noise as mnoise
from bpy_extras.object_utils import world_to_camera_view
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *

reset()
random.seed(61)


def m(name, col, rough=0.9):
    return flat_mat(name, col, rough)


wood = [m(f"w{i}", (0.09 + i * 0.03, 0.06 + i * 0.02, 0.04 + i * 0.012)) for i in range(4)]
dark = m("dark", (0.008, 0.007, 0.006))
stone = m("stone", (0.22, 0.2, 0.18))
# log house
for i in range(17):
    z = 0.55 + i * 0.165
    cyl(0.088, 6.2 + random.uniform(-0.05, 0.1), (0, 3.0 + random.uniform(-0.015, 0.015), z), random.choice(wood), "x", 12, 0.02)
    for x in (-3.0, 3.0):
        cyl(0.088, 3.0, (x + random.uniform(-0.02, 0.02), 4.35, z + 0.08), random.choice(wood), "y", 10, 0.02)
for i in range(70):
    box((random.uniform(0.2, 0.5), 0.35, random.uniform(0.13, 0.24)), (random.uniform(-3.0, 3.0), 3.0, random.uniform(0.05, 0.45)), stone, 0.04)
for x, z in ((-1.9, 1.75), (1.75, 1.75), (-0.6, 2.95), (0.9, 2.95)):
    box((0.66, 0.1, 0.78), (x, 2.90, z), dark, 0.01)
    for dx in (-0.36, 0, 0.36):
        box((0.06, 0.12, 0.84), (x + dx, 2.87, z), wood[3], 0.008)
    for dz in (-0.42, 0, 0.42):
        box((0.80, 0.12, 0.05), (x, 2.87, z + dz), wood[3], 0.008)
box((1.05, 0.1, 1.95), (0.15, 2.90, 1.5), dark, 0.01)
for k in range(5):
    box((0.185, 0.05, 1.86), (-0.23 + k * 0.19, 2.87, 1.47), wood[2], 0.01)
box((1.3, 0.14, 0.12), (0.15, 2.86, 2.52), wood[0], 0.02)
box((1.5, 0.6, 0.16), (0.15, 2.62, 0.45), stone, 0.04)
prism([(-3.25, 3.3), (3.25, 3.3), (0, 4.75)], 0.1, wood[1], "y", (0, 3.02, 0))
for s in (-1, 1):
    for row in range(9):
        t = row / 9
        x, z = s * 3.6 * (1 - t), 3.2 + 1.75 * t
        for k in range(14):
            box((0.50, 0.24, 0.035), (x - s * 0.2, 2.55 + k * 0.25 + random.uniform(-0.02, 0.02), z + 0.1), random.choice(wood), 0.006,
                (0, s * 26 + random.uniform(-3, 3), 0))
    tube([(s * 3.7, 2.45, 3.22), (0, 2.45, 5.02)], 0.07, wood[0])
box((0.4, 0.4, 0.9), (-1.6, 3.9, 4.6), stone, 0.03)
# woodpile
for r in range(5):
    for k in range(9 - r):
        cyl(0.09, 0.5, (2.0 + k * 0.19 + r * 0.095, 2.55, 0.09 + r * 0.155), wood[random.randrange(4)], "y", 9, 0.015)
# ground, grass tufts, pines, mountain
grass = m("grass", (0.11, 0.11, 0.06))
dirt = m("dirt", (0.19, 0.15, 0.10))
grid(120, 90, lambda u, v: (-30 + 60 * u, -14 + 44 * v, 0.05 * mnoise.noise(Vector((u * 70, v * 50, 0))) - 0.02), dirt)
for _ in range(2600):
    x, y = random.uniform(-8, 8), random.uniform(-8, 4)
    if abs(x) < 1.6 and y > -2.5 and random.random() < 0.85:
        continue
    for k in range(3):
        tube([(x, y, 0), (x + random.uniform(-0.06, 0.06), y + random.uniform(-0.06, 0.06), random.uniform(0.04, 0.14))], 0.004, grass, 3, caps=False, radii=[0.006, 0.001])
pine = [m("pine", (0.035, 0.055, 0.035)), m("pine2", (0.06, 0.085, 0.055))]
for _ in range(46):
    x, y = random.uniform(-16, 16), random.uniform(8, 20)
    h = random.uniform(3.5, 7.5)
    cyl(0.14, h * 0.4, (x, y, h * 0.2), wood[0], "z", 7)
    for k in range(7):
        lathe([(h * 0.2 * (1 - k / 8), 0), (0, h * 0.2)], random.choice(pine), 11, (x, y, h * (0.2 + k * 0.105)))
hill = m("hill", (0.17, 0.20, 0.23))
for off, yy, hh in ((0.0, 34, 11), (3.3, 46, 17)):
    grid(80, 12, lambda u, v: (-45 + 90 * u, yy + v * 7, v * (hh * (0.55 + 0.5 * mnoise.noise(Vector((u * 6 + off, 0, 0)))) + mnoise.noise(Vector((u * 30, v * 4, off))) * 1.2)), hill)

skin = m("skin", (0.42, 0.27, 0.18))


def boy(x, y, h, shirt, pants, cap_c, seed):
    k = h / 1.35
    sh, pa, ca = m(f"sh{seed}", shirt), m(f"pa{seed}", pants), m(f"ca{seed}", cap_c)
    for s in (-1, 1):
        tube([(x + s * 0.085 * k, y, 0.05), (x + s * 0.075 * k, y, 0.36 * k), (x + s * 0.065 * k, y, 0.66 * k)], 0.065 * k, pa, 12, radii=[0.048 * k, 0.06 * k, 0.085 * k])
        sphere(0.065 * k, (x + s * 0.09 * k, y - 0.04, 0.045), dark, (1, 1.5, 0.75))
        sx = x + s * 0.17 * k
        tube([(sx, y, 1.02 * k), (sx + s * 0.055 * k, y, 0.82 * k), (sx + s * 0.05 * k, y - 0.03, 0.62 * k)], 0.045 * k, sh, 10, radii=[0.058 * k, 0.045 * k, 0.034 * k])
        sphere(0.038 * k, (sx + s * 0.05 * k, y - 0.03, 0.57 * k), skin, (0.8, 0.8, 1.2))
    lathe([(0, 0.62), (0.15, 0.63), (0.145, 0.75), (0.165, 0.95), (0.17, 1.04), (0.10, 1.10), (0, 1.11)], sh, 20, (x, y, 0), name="torso").data.transform(
        __import__("mathutils").Matrix.Translation((x, y, 0)) @ __import__("mathutils").Matrix.Diagonal((k, k * 0.7, k, 1)) @ __import__("mathutils").Matrix.Translation((-x, -y, 0)))
    cyl(0.038 * k, 0.07 * k, (x, y, 1.12 * k), skin, "z", 10)
    head = Vector((x, y, 1.23 * k))
    sphere(0.105 * k, head, skin, (0.92, 0.95, 1.08))
    sphere(0.112 * k, head + Vector((0, 0.01, 0.045 * k)), ca, (1, 1.02, 0.66))
    box((0.13 * k, 0.09 * k, 0.015), head + Vector((0, -0.09 * k, 0.05 * k)), ca, 0.006, (-12, 0, 0))
    for s in (-1, 1):
        sphere(0.016 * k, head + Vector((s * 0.036 * k, -0.097 * k, 0.0)), dark, (1.3, 0.5, 0.8))
    box((0.045 * k, 0.012, 0.012 * k), head + Vector((0, -0.098 * k, -0.048 * k)), dark, 0.002)
    return head


heads = [boy(-0.55, -0.1, 1.40, (0.55, 0.52, 0.45), (0.05, 0.045, 0.04), (0.04, 0.035, 0.03), 1),
         boy(0.18, -0.05, 1.24, (0.12, 0.11, 0.10), (0.10, 0.085, 0.07), (0.16, 0.14, 0.11), 2)]
# black dog sitting beside them, three quarters to camera
fur = m("fur", (0.006, 0.005, 0.005), 0.75)
D = Vector((0.85, -0.25, 0))
sphere(0.17, D + Vector((0.04, 0.10, 0.19)), fur, (1.05, 1.4, 1.0))
tube([D + Vector((0, 0.06, 0.22)), D + Vector((-0.02, -0.04, 0.38)), D + Vector((-0.03, -0.09, 0.50))], 0.1, fur, 14, radii=[0.16, 0.135, 0.08])
hd = D + Vector((-0.04, -0.12, 0.58))
sphere(0.095, hd, fur, (1, 1.05, 0.95))
tube([hd, hd + Vector((-0.05, -0.13, -0.035))], 0.05, fur, 12, radii=[0.062, 0.032])
for s in (-1, 1):
    prism([(s * 0.035, 0), (s * 0.095, 0.02), (s * 0.085, 0.12)], 0.025, fur, "y", tuple(hd + Vector((0, 0.01, 0.04))))
    tube([D + Vector((s * 0.085, -0.07, 0.34)), D + Vector((s * 0.09, -0.11, 0.02))], 0.04, fur, 10, radii=[0.05, 0.033])
tube([D + Vector((0.1, 0.24, 0.08)), D + Vector((0.3, 0.2, 0.05)), D + Vector((0.4, 0.05, 0.04))], 0.035, fur, 10, radii=[0.05, 0.035, 0.012])

sc = bpy.context.scene
w = bpy.data.worlds.new("w")
sc.world = w
w.use_nodes = True
bg = w.node_tree.nodes["Background"]
bg.inputs[0].default_value = (0.75, 0.78, 0.82, 1)
bg.inputs[1].default_value = 0.85
l = bpy.data.lights.new("s", "SUN")
l.energy, l.angle = 3.2, 0.02
o = link(bpy.data.objects.new("s", l))
o.rotation_euler = (rad(52), 0, rad(-28))
cam = bpy.data.cameras.new("c")
cam.lens = 41
co = link(bpy.data.objects.new("c", cam))
co.location = (0.9, -9.4, 1.75)
co.rotation_euler = (Vector((0.0, 3.0, 2.0)) - co.location).to_track_quat("-Z", "Y").to_euler()
sc.camera = co
sc.render.engine = "BLENDER_EEVEE"
sc.eevee.taa_render_samples = 32
sc.eevee.use_raytracing = True
sc.view_settings.view_transform = "Standard"
sc.render.resolution_x, sc.render.resolution_y = 1024, 724
sc.render.filepath = SC + "/tex/foto_ham.png"
bpy.context.view_layer.update()
pts = [world_to_camera_view(sc, co, h) for h in heads]
json.dump([[p.x * 1024, (1 - p.y) * 724] for p in pts], open(SC + "/tex/foto_yuz.json", "w"))
bpy.ops.render.render(write_still=True)
