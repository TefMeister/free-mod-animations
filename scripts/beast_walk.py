# A walk loop for a four-legged rig made by SkinTokens: diagonal trot, nodding and swaying head, panting jaw.
# Smooth mesh only (no cubes yet): renders frames for a check and saves a .blend to fine-tune by hand.
#   blender -b --factory-startup --python beast_walk.py -- <rigged.glb> <out folder> <rig.json>
# rig.json names the bones (they differ per model) and the sizes:
#   {"spine": [...], "neck": [...], "jaw": "bone_7", "legs": {"FL": [...], "FR": [...], "BL": [...], "BR": [...]},
#    "frames": 24, "swing": 24, "lift": 30, "nod": 7, "sway": 5, "jaw_open": 6}
import bpy, sys, os, json, math
from mathutils import Vector, Quaternion

args = sys.argv[sys.argv.index("--") + 1:]
GLB, OUT, CFG = args[0], os.path.abspath(args[1]), json.load(open(args[2]))
os.makedirs(OUT, exist_ok=True)
N = CFG.get("frames", 24)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
body = max((o for o in bpy.data.objects if o.type == 'MESH'), key=lambda o: len(o.data.polygons))
for o in list(bpy.data.objects):          # SkinTokens leaves a small marker sphere
    if o.type == 'MESH' and o is not body:
        bpy.data.objects.remove(o)
mw = arm.matrix_world
bones = arm.data.bones


def wpos(name):
    return mw @ bones[name].head_local


# body axes in world space: forward = from the hips (first spine bone) to the head (last neck bone)
fwd = wpos(CFG["neck"][-1]) - wpos(CFG["spine"][0]); fwd.z = 0; fwd.normalize()
up = Vector((0, 0, 1))
left = up.cross(fwd).normalized()
to_arm = mw.inverted().to_3x3()


def rot(name, axis_world, deg):
    """A turn about a world axis, as a quaternion in the bone's own rest frame."""
    a = (to_arm @ axis_world).normalized()
    a = (bones[name].matrix_local.to_3x3().inverted() @ a).normalized()
    return Quaternion(a, math.radians(deg))


PHASE = {"FL": 0.0, "BR": 0.0, "FR": math.pi, "BL": math.pi}   # trot: diagonal pairs together
SW, LIFT = CFG.get("swing", 24), CFG.get("lift", 30)
NOD, SWAY, JAW = CFG.get("nod", 7), CFG.get("sway", 5), CFG.get("jaw_open", 6)

for pb in arm.pose.bones:
    pb.rotation_mode = 'QUATERNION'

sc = bpy.context.scene
sc.frame_start, sc.frame_end = 1, N
for f in range(N):
    t = 2 * math.pi * f / N
    for pb in arm.pose.bones:
        pb.rotation_quaternion = Quaternion()
    for leg, chain in CFG["legs"].items():
        ph = t + PHASE[leg]
        front = leg[0] == "F"
        swing = -SW * (CFG.get("front_swing", 0.7) if front else 1.0) * math.sin(ph)   # minus: forward
        lift = max(0.0, math.cos(ph)) ** 1.5          # the leg moving forward is lifted
        q = {chain[0]: rot(chain[0], left, swing)}
        # front: elbow and wrist both fold back (+) so the paw tucks up behind; back: hock folds the shin back (+),
        # the foot tips forward (-) to clear the ground
        if len(chain) > 1:
            q[chain[1]] = rot(chain[1], left, (LIFT if front else 0.8 * LIFT) * lift)
        if len(chain) > 2:
            q[chain[2]] = rot(chain[2], left, (0.9 * LIFT if front else -0.7 * LIFT) * lift)
        for n, qq in q.items():
            arm.pose.bones[n].rotation_quaternion = qq
    # spine: a small side-to-side wave with the steps
    for i, n in enumerate(CFG["spine"][1:]):
        arm.pose.bones[n].rotation_quaternion = rot(n, up, 2.0 * math.sin(t + i * 0.6))
    # head: nods twice per loop (each step), sways once, the nod shared over the neck bones
    nk = CFG["neck"]
    for n in nk:
        arm.pose.bones[n].rotation_quaternion = rot(n, left, NOD / len(nk) * math.sin(2 * t + 0.8)) @ \
            rot(n, up, SWAY / len(nk) * math.sin(t))
    if CFG.get("jaw"):
        arm.pose.bones[CFG["jaw"]].rotation_quaternion = rot(CFG["jaw"], left, JAW * (0.5 + 0.5 * math.sin(2 * t)))
    for pb in arm.pose.bones:
        pb.keyframe_insert("rotation_quaternion", frame=f + 1)

# ---- renders: side and three-quarter, every frame ----
try:
    sc.render.engine = 'BLENDER_WORKBENCH'
except TypeError:
    pass
sc.display.shading.light = 'STUDIO'
sc.display.shading.color_type = 'TEXTURE'
sc.render.resolution_x = sc.render.resolution_y = 600
pts = [body.matrix_world @ v.co for v in body.data.vertices]
lo = Vector([min(p[i] for p in pts) for i in range(3)]); hi = Vector([max(p[i] for p in pts) for i in range(3)])
mid = (lo + hi) / 2; span = max(hi - lo)
if len(args) > 3:                         # a fixed picture size, so looks of different sizes compare
    span = float(args[3]); mid = Vector((mid.x, mid.y, lo.z + span * 0.35))
ground = bpy.data.objects.new("ground", bpy.data.meshes.new("ground"))
gm = ground.data; s = span * 2
gm.from_pydata([(mid.x - s, mid.y - s, lo.z), (mid.x + s, mid.y - s, lo.z), (mid.x + s, mid.y + s, lo.z),
                (mid.x - s, mid.y + s, lo.z)], [], [(0, 1, 2, 3)])
sc.collection.objects.link(ground)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
cam.data.type = 'ORTHO'; cam.data.ortho_scale = span * 1.2
views = {"side": left * -1 + up * 0.08, "threequarter": (fwd + left * -0.9 + up * 0.45)}
for tag, d in views.items():
    cam.location = mid + d.normalized() * span * 4
    cam.rotation_euler = (mid - cam.location).to_track_quat('-Z', 'Y').to_euler()
    for f in range(1, N + 1):
        sc.frame_set(f)
        sc.render.filepath = os.path.join(OUT, "frames", tag, f"{f:03d}.png")
        bpy.ops.render.render(write_still=True)
sc.frame_set(1)
bpy.data.objects.remove(cam); bpy.data.objects.remove(ground)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "pitfiend_walk.blend"))
print("forward", tuple(round(v, 2) for v in fwd), "left", tuple(round(v, 2) for v in left))
print("done")
