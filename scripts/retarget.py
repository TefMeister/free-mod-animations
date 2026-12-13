# Put a recorded movement (a CMU .bvh) onto a rig SkinTokens made, by bone DIRECTIONS (works across T-pose and
# A-pose rests; twist is not copied, which is fine for game enemies). 2026-12-13, Build PC.
#   blender -b --factory-startup --python retarget.py -- <rigged.glb> <move.bvh> <map.json> <out folder>
#       [--start 2]  (frame 1 of every CMU file is a T-pose) [--frames 120] [--every 4] [--in-place] [--span 2.6] [--name walk]
# --every 4: CMU is 120 frames a second; every 4th frame gives 30 a second.
# Out: <name>.blend (the rig with the move baked, to fine-tune by hand), <name>.glb (rig + move),
#      frames/side and frames/threequarter pictures.
# map.json: {"root": "bone_0", "legs": ["bone_38", "bone_42"],            # left first, for facing
#            "src_root": "Hips", "src_legs": ["LeftUpLeg", "RightUpLeg"], "src_up": "Spine1",
#            "bones": {"<target bone>": ["<target child bone or 'tail'>", "<src from>", "<src to or 'tail'>"], ...}}
import bpy, sys, os, json, math
from mathutils import Vector, Matrix, Quaternion

args = sys.argv[sys.argv.index("--") + 1:]
GLB, BVH, MAP, OUT = args[0], args[1], json.load(open(args[2])), os.path.abspath(args[3])


def opt(name, default=None, cast=float):
    return cast(args[args.index(name) + 1]) if name in args else default


START, NFR, EVERY = opt("--start", 2, int), opt("--frames", 120, int), opt("--every", 4, int)
NAME = opt("--name", "move", str)
os.makedirs(OUT, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
tgt = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
body = max((o for o in bpy.data.objects if o.type == 'MESH'), key=lambda o: len(o.data.polygons))
for o in list(bpy.data.objects):
    if o.type == 'MESH' and o is not body:
        bpy.data.objects.remove(o)
bpy.ops.import_anim.bvh(filepath=BVH, axis_forward='-Z', axis_up='Y', rotate_mode='NATIVE')
src = next(o for o in bpy.data.objects if o.type == 'ARMATURE' and o is not tgt)
sc = bpy.context.scene
act = src.animation_data.action
f0, f1 = (int(v) for v in act.frame_range)
frames = list(range(max(f0, START), min(f1, START + NFR * EVERY), EVERY))


def s_pos(name, tail=False):
    pb = src.pose.bones[name]
    return src.matrix_world @ (pb.tail if tail else pb.head)


def t_rest(name, tail=False):
    b = tgt.data.bones[name]
    return tgt.matrix_world @ (b.tail_local if tail else b.head_local)


def frame_of(right, up):
    right = right.normalized(); fwd = up.cross(right).normalized(); up2 = right.cross(fwd).normalized()
    return Matrix((right, fwd, up2)).transposed()          # columns: right, forward, up


# rest frames: the source at its first frame's rest pose (pose cleared), the target at rest
for pb in src.pose.bones:
    pb.matrix_basis = Matrix()
sc.frame_set(frames[0]); src.animation_data.action = None; bpy.context.view_layer.update()
s_right0 = s_pos(MAP["src_legs"][1]) - s_pos(MAP["src_legs"][0])
s_frame0 = frame_of(s_right0, Vector((0, 0, 1)))
s_hip_h = s_pos(MAP["src_root"]).z - min(s_pos(n, True).z for n in src.pose.bones.keys())
# rest directions of every mapped source segment (BVH rest = CMU's T-pose), for the bones copied by "delta"
s_rest_dir = {}
for n, e in MAP["bones"].items():
    sa, sb = e[1], e[2]
    s_rest_dir[n] = (s_pos(sa, True) - s_pos(sa)) if sb == "tail" else (s_pos(sb) - s_pos(sa))
src.animation_data.action = act
t_right0 = t_rest(MAP["legs"][1]) - t_rest(MAP["legs"][0])
t_frame0 = frame_of(t_right0, Vector((0, 0, 1)))
ALIGN = t_frame0 @ s_frame0.transposed()                     # source world -> target world (turn only)
for n in s_rest_dir:
    s_rest_dir[n] = ALIGN @ s_rest_dir[n]
t_ground = min((tgt.matrix_world @ b.head_local).z for b in tgt.data.bones)
t_hip_h = t_rest(MAP["root"]).z - t_ground
K = t_hip_h / max(1e-6, s_hip_h)
print("frames", len(frames), "scale", round(K, 4))

to_arm = tgt.matrix_world.inverted()
to_arm3 = to_arm.to_3x3()
order = [b.name for b in tgt.data.bones]                       # parents come before children in this list
for pb in tgt.pose.bones:
    pb.rotation_mode = 'QUATERNION'
sc.frame_set(frames[0] + 1); sc.frame_set(frames[0]); bpy.context.view_layer.update()   # twice: the first set after the action came back is not evaluated
hip0 = s_pos(MAP["src_root"])
for i, f in enumerate(frames):
    sc.frame_set(f); bpy.context.view_layer.update()
    for pb in tgt.pose.bones:
        pb.matrix_basis = Matrix()
    bpy.context.view_layer.update()
    # root: the hips' turn and travel
    s_right = s_pos(MAP["src_legs"][1]) - s_pos(MAP["src_legs"][0])
    s_up = s_pos(MAP["src_up"]) - s_pos(MAP["src_root"])
    Fs = ALIGN @ frame_of(s_right, s_up.normalized())        # the source hips now, in target directions
    D = Fs @ s_frame0.transposed() @ ALIGN.transposed()
    move = ALIGN @ (s_pos(MAP["src_root"]) - hip0) * K
    if "--in-place" in args:
        move.x = move.y = 0.0
    rb = tgt.pose.bones[MAP["root"]]
    M = rb.matrix.copy()
    rot = (to_arm3 @ D @ tgt.matrix_world.to_3x3()).to_4x4()
    newM = Matrix.Translation(M.translation + to_arm3 @ move) @ rot @ M.to_3x3().to_4x4()
    rb.matrix = newM
    bpy.context.view_layer.update()
    # every mapped bone: aim it along the source's segment
    for n in order:
        if n not in MAP["bones"] or n == MAP["root"]:
            continue
        child, sa, sb = MAP["bones"][n][:3]
        mode = MAP["bones"][n][3] if len(MAP["bones"][n]) > 3 else "aim"
        d_src = (s_pos(sa, True) - s_pos(sa)) if sb == "tail" else (s_pos(sb) - s_pos(sa))
        if d_src.length < 1e-6:
            continue
        b = tgt.data.bones[n]
        seg_rest = (b.tail_local if child == "tail" else tgt.data.bones[child].head_local) - b.head_local
        if mode == "delta":
            # keep the target's own posture (a hunch stays a hunch): turn its rest direction, seen from the hips,
            # by as much as the source segment turned from its T-pose, seen from its hips
            a0 = (t_frame0.transposed() @ s_rest_dir[n]).normalized()
            at = (Fs.transposed() @ (ALIGN @ d_src)).normalized()
            b0 = t_frame0.transposed() @ (tgt.matrix_world.to_3x3() @ seg_rest)
            want = (to_arm3 @ (Fs @ (a0.rotation_difference(at) @ b0))).normalized()
        else:
            want = (to_arm3 @ (ALIGN @ d_src)).normalized()
        seg_local = b.matrix_local.to_3x3().inverted() @ seg_rest
        pb = tgt.pose.bones[n]
        M = pb.matrix.copy()
        cur = (M.to_3x3() @ seg_local).normalized()
        q = cur.rotation_difference(want)
        pb.matrix = Matrix.Translation(M.translation) @ q.to_matrix().to_4x4() @ M.to_3x3().to_4x4()
        bpy.context.view_layer.update()
    for pb in tgt.pose.bones:
        pb.keyframe_insert("rotation_quaternion", frame=i + 1)
        pb.keyframe_insert("location", frame=i + 1)

bpy.data.objects.remove(src)
sc.frame_start, sc.frame_end = 1, len(frames)
sc.render.fps = max(1, round(120 / EVERY))

# pictures, as beast_walk.py
try:
    sc.render.engine = 'BLENDER_WORKBENCH'
except TypeError:
    pass
sc.display.shading.light = 'STUDIO'; sc.display.shading.color_type = 'TEXTURE'
sc.render.resolution_x = sc.render.resolution_y = 600
pts = [body.matrix_world @ v.co for v in body.data.vertices]
lo = Vector([min(p[i] for p in pts) for i in range(3)]); hi = Vector([max(p[i] for p in pts) for i in range(3)])
span = opt("--span", max(hi - lo) * 1.3)
mid = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z + span * 0.4))
gm = bpy.data.meshes.new("ground"); s = span * 3
gm.from_pydata([(mid.x - s, mid.y - s, lo.z), (mid.x + s, mid.y - s, lo.z), (mid.x + s, mid.y + s, lo.z),
                (mid.x - s, mid.y + s, lo.z)], [], [(0, 1, 2, 3)])
ground = bpy.data.objects.new("ground", gm); sc.collection.objects.link(ground)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
cam.data.type = 'ORTHO'; cam.data.ortho_scale = span
fwd = Vector((t_frame0.col[1])); right = Vector((t_frame0.col[0])); up = Vector((0, 0, 1))
for tag, d in {"side": right + up * 0.08, "threequarter": fwd + right * 0.9 + up * 0.45}.items():
    for f in range(1, len(frames) + 1):
        sc.frame_set(f)
        c = mid
        if "--in-place" not in args:                     # follow the walker
            c = mid + (tgt.matrix_world @ tgt.pose.bones[MAP["root"]].head - t_rest(MAP["root"])) * Vector((1, 1, 0))
        cam.location = c + d.normalized() * span * 4
        cam.rotation_euler = (c - cam.location).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = os.path.join(OUT, "frames", tag, f"{f:03d}.png")
        bpy.ops.render.render(write_still=True)
bpy.data.objects.remove(cam); bpy.data.objects.remove(ground)
sc.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, NAME + ".blend"))
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, NAME + ".glb"), export_format='GLB', export_animations=True)
print("done", NAME, len(frames), "frames")
