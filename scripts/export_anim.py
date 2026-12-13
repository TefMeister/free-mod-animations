# Export the move in a .blend made by beast_walk.py / retarget.py as BVH and as a skeleton-only .glb (no body mesh).
#   blender -b <move.blend> --python export_anim.py -- <out folder> <name>
import bpy, sys, os

args = sys.argv[sys.argv.index("--") + 1:]
OUT, NAME = os.path.abspath(args[0]), args[1]
os.makedirs(OUT, exist_ok=True)
arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
for o in bpy.context.view_layer.objects:
    o.select_set(False)
bpy.context.view_layer.objects.active = arm
arm.select_set(True)
sc = bpy.context.scene
bpy.ops.export_anim.bvh(filepath=os.path.join(OUT, NAME + ".bvh"), frame_start=sc.frame_start, frame_end=sc.frame_end,
                        root_transform_only=False)
for o in list(bpy.data.objects):
    if o.type != 'ARMATURE':
        bpy.data.objects.remove(o)
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, NAME + "_skeleton.glb"), export_format='GLB',
                          export_animations=True)
print("exported", NAME, sc.frame_start, sc.frame_end)
