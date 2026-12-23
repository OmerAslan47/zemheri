import os
import bpy,sys,math
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
a=sys.argv[sys.argv.index("--")+1:]
bpy.ops.import_scene.gltf(filepath=os.path.expanduser(f"~/Desktop/Oyun/proje/modeller/ozel/{a[0]}.glb").replace("\\", "/"))
sc=bpy.context.scene
eye=Vector(tuple(map(float,a[1].split(",")))); tgt=Vector(tuple(map(float,a[2].split(","))))
w=bpy.data.worlds.new("w"); sc.world=w; w.use_nodes=True
w.node_tree.nodes["Background"].inputs[0].default_value=(float(a[5]),)*3+(1,) if len(a)>5 else (0.22,0.23,0.25,1)
for az,el,e,col in ((-35,40,3.0,(1,0.92,0.8)),(60,25,1.0,(0.75,0.85,1))):
    l=bpy.data.lights.new("s","SUN"); l.energy,l.color,l.angle=e,col,0.3
    o=bpy.data.objects.new("s",l); sc.collection.objects.link(o); o.rotation_euler=(math.radians(90-el),0,math.radians(az))
cam=bpy.data.cameras.new("c"); cam.lens=float(a[3]); cam.clip_start=0.005
co=bpy.data.objects.new("c",cam); sc.collection.objects.link(co); sc.camera=co
co.location=eye; co.rotation_euler=(tgt-eye).to_track_quat("-Z","Y").to_euler()
sc.render.engine="BLENDER_EEVEE"; sc.eevee.taa_render_samples=32; sc.eevee.use_raytracing=True
sc.render.resolution_x=960; sc.render.resolution_y=640
sc.render.filepath=os.path.expanduser("~/zemheri_gecici/ozel_esya/onizleme/").replace("\\", "/")+a[4]
bpy.ops.render.render(write_still=True)
