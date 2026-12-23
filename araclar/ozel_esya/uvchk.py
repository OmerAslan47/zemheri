import os
import bpy,sys
bpy.ops.wm.read_factory_settings(use_empty=True)
a=sys.argv[sys.argv.index("--")+1:]
bpy.ops.import_scene.gltf(filepath=os.path.expanduser(f"~/Desktop/Oyun/proje/modeller/ozel/{a[0]}.glb").replace("\\", "/"))
for o in bpy.context.scene.objects:
    if o.type!="MESH": continue
    me=o.data
    for i,m in enumerate(me.materials):
        if m.name.endswith("_ana"): continue
        u=[me.uv_layers[0].data[l].uv for p in me.polygons if p.material_index==i for l in p.loop_indices]
        if u: print(o.name,m.name,"u",round(min(x[0] for x in u),3),round(max(x[0] for x in u),3),"v",round(min(x[1] for x in u),3),round(max(x[1] for x in u),3))
