# Find the spine, neck, arms and legs of a SkinTokens human rig by its shape (bone numbers differ per model) and
# write the CMU map retarget.py needs. 2026-12-13, Build PC.
#   blender -b --factory-startup --python automap_human.py -- <rigged.glb> <out map.json>
import bpy, sys, json
from mathutils import Vector

args = sys.argv[sys.argv.index("--") + 1:]
GLB, OUT = args[0], args[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
mw = arm.matrix_world
B = arm.data.bones


def P(b):
    return mw @ b.head_local


def size(b):
    return 1 + sum(size(c) for c in b.children)


def chain(b, n):
    """b and then, n-1 times, its biggest child."""
    out = [b]
    while len(out) < n and out[-1].children:
        out.append(max(out[-1].children, key=size))
    return out


root = max((b for b in B if b.parent is None), key=size)
kids = sorted(root.children, key=size, reverse=True)
low = [c for c in kids if min(P(x).z for x in chain(c, 4)) < P(root).z - 0.2]
up = [c for c in kids if c not in low]
legs = sorted(low, key=size, reverse=True)[:2]
spine0 = max(up, key=size)
# walk up the spine to the bone where the arms branch (two big side children)
spine = [spine0]
while True:
    cur = spine[-1]
    big = [c for c in cur.children if size(c) >= 4]
    if len(big) >= 2 or not cur.children:        # two big side children: the arms
        break
    spine.append(max(cur.children, key=size))
branch = spine[-1]
side = list(branch.children)
rise = lambda c: P(chain(c, 3)[-1]).z - P(c).z
up_kid = max(side, key=rise)                                       # the child going up most: the neck
arms = sorted([c for c in side if c is not up_kid], key=size, reverse=True)[:2]
neck = chain(up_kid, 3)
# left and right: forward from the feet (ankle -> toe), right = forward x up
fwd = Vector()
for lg in legs:
    c = chain(lg, 4)
    if len(c) >= 4:
        d = P(c[3]) - P(c[2]); d.z = 0; fwd += d
fwd.normalize(); right = fwd.cross(Vector((0, 0, 1))).normalized()


def is_left(b):
    return (P(b) - P(root)).dot(right) < 0


legs.sort(key=lambda b: 0 if is_left(b) else 1)
arms.sort(key=lambda b: 0 if is_left(b) else 1)
L_leg, R_leg = chain(legs[0], 4), chain(legs[1], 4)
L_arm, R_arm = chain(arms[0], 4), chain(arms[1], 4)
bones = {}
# the spine from the root's spine child up to the arm branch, spread over CMU's LowerBack -> Spine -> Spine1 -> Neck
segs = [("LowerBack", "Spine"), ("Spine", "Spine1"), ("Spine1", "Neck")]
for i, b in enumerate(spine):
    child = spine[i + 1].name if i + 1 < len(spine) else up_kid.name
    s = segs[min(len(segs) - 1, int(i * len(segs) / len(spine)))]
    bones[b.name] = [child, s[0], s[1], "delta"]
if len(neck) >= 2:
    bones[neck[0].name] = [neck[1].name, "Neck", "Head", "delta"]
for (ch, side_name) in ((L_arm, "Left"), (R_arm, "Right")):
    src = [side_name + "Shoulder", side_name + "Arm", side_name + "ForeArm", side_name + "Hand"]
    for i in range(min(3, len(ch) - 1)):
        bones[ch[i].name] = [ch[i + 1].name, src[i], src[i + 1]]
for (ch, side_name) in ((L_leg, "Left"), (R_leg, "Right")):
    src = [side_name + "UpLeg", side_name + "Leg", side_name + "Foot", side_name + "ToeBase"]
    for i in range(min(3, len(ch) - 1)):
        bones[ch[i].name] = [ch[i + 1].name, src[i], src[i + 1]]
out = {"note": "made by automap_human.py from " + GLB.replace("\\", "/").split("/")[-1],
       "root": root.name, "legs": [L_leg[0].name, R_leg[0].name], "src_root": "Hips",
       "src_legs": ["LeftUpLeg", "RightUpLeg"], "src_up": "Spine1", "bones": bones}
json.dump(out, open(OUT, "w"), indent=1)
print("root", root.name, "spine", [b.name for b in spine], "neck", [b.name for b in neck])
print("left arm", [b.name for b in L_arm], "right arm", [b.name for b in R_arm])
print("left leg", [b.name for b in L_leg], "right leg", [b.name for b in R_leg])
