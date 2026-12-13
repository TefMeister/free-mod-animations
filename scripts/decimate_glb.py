# Make a lighter copy of a big Meshy .glb for rigging: weld, decimate to a face target, keep the texture.
#   blender -b --factory-startup --python decimate_glb.py -- <in.glb> <out.glb> [faces=60000]
import bpy, sys

args = sys.argv[sys.argv.index("--") + 1:]
SRC, DST = args[0], args[1]
TARGET = int(args[2]) if len(args) > 2 else 60000

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
ob = max((o for o in bpy.data.objects if o.type == 'MESH'), key=lambda o: len(o.data.polygons))
for o in list(bpy.data.objects):
    if o is not ob and o.type == 'MESH':
        bpy.data.objects.remove(o)
bpy.context.view_layer.objects.active = ob
ob.select_set(True)
before = len(ob.data.polygons)
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.mesh.remove_doubles(threshold=0.0001)
bpy.ops.object.mode_set(mode='OBJECT')
mod = ob.modifiers.new("dec", 'DECIMATE')
mod.ratio = min(1.0, TARGET / max(1, len(ob.data.polygons)))
bpy.ops.object.modifier_apply(modifier=mod.name)
print("faces", before, "->", len(ob.data.polygons))
bpy.ops.export_scene.gltf(filepath=DST, export_format='GLB', use_selection=True)
print("saved", DST)
