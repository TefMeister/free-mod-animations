# Print a rigged .glb's skeleton (tree, head/tail positions) and render pictures with the bones showing.
#   blender -b --factory-startup --python inspect_rig.py -- <rigged.glb> <picture prefix>
import bpy, sys, math
from mathutils import Vector

args = sys.argv[sys.argv.index("--") + 1:]
GLB, PRE = args[0], args[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
meshes = [o for o in bpy.data.objects if o.type == 'MESH']
mw = arm.matrix_world


def tree(b, d=0):
    h, t = mw @ b.head_local, mw @ b.tail_local
    print("  " * d + f"{b.name}  head ({h.x:.2f},{h.y:.2f},{h.z:.2f})  tail ({t.x:.2f},{t.y:.2f},{t.z:.2f})")
    for c in b.children:
        tree(c, d + 1)


for b in arm.data.bones:
    if b.parent is None:
        tree(b)
print("bones", len(arm.data.bones), "meshes", [(m.name, len(m.data.polygons), len(m.vertex_groups)) for m in meshes])
pts = [m.matrix_world @ v.co for m in meshes for v in m.data.vertices]
lo = Vector([min(p[i] for p in pts) for i in range(3)]); hi = Vector([max(p[i] for p in pts) for i in range(3)])
print("bounds", tuple(round(v, 2) for v in lo), tuple(round(v, 2) for v in hi))

sc = bpy.context.scene
try:
    sc.render.engine = 'BLENDER_WORKBENCH'
except TypeError:
    pass
sc.display.shading.light = 'FLAT'
sc.display.shading.color_type = 'TEXTURE'
sc.render.resolution_x = sc.render.resolution_y = 800
sc.render.film_transparent = False
arm.show_in_front = True
arm.data.display_type = 'STICK'
for m in meshes:
    m.show_wire = False
# bones as thin red sticks: make a mesh copy of the bones so the render shows them
import bmesh
bm = bmesh.new()
r = (hi - lo).length * 0.006
for b in arm.data.bones:
    h, t = mw @ b.head_local, mw @ b.tail_local
    d = t - h
    if d.length < 1e-6:
        continue
    res = bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=r * 1.6, radius2=r * 0.5, depth=d.length)
    q = d.to_track_quat('Z', 'Y')
    for v in res['verts']:
        v.co = h + q @ (v.co + Vector((0, 0, d.length / 2)))
me = bpy.data.meshes.new("bones"); bm.to_mesh(me)
bo = bpy.data.objects.new("bones", me); sc.collection.objects.link(bo)
mat = bpy.data.materials.new("red"); mat.diffuse_color = (1, 0.05, 0.05, 1); me.materials.append(mat)
bo.show_in_front = True
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
cam.data.type = 'ORTHO'
mid = (lo + hi) / 2; span = max(hi - lo)
sc.display.shading.show_xray = True
sc.display.shading.xray_alpha = 0.55
for tag, d in (("side", Vector((1, 0, 0.05))), ("front", Vector((0, -1, 0.05))), ("top", Vector((0.01, 0, 1))),
               ("other_side", Vector((-1, 0, 0.05)))):
    cam.data.ortho_scale = span * 1.15
    cam.location = mid + d.normalized() * span * 4
    cam.rotation_euler = (mid - cam.location).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = f"{PRE}_{tag}.png"
    bpy.ops.render.render(write_still=True)
