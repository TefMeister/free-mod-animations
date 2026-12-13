# A new look of a rigged beast without re-rigging: the same mesh and bones, changed together.
#   blender -b --factory-startup --python beast_variant.py -- <rigged.glb> <out.glb> <rig.json> [options]
# options (any mix):
#   --thin 0.85        body width (across the spine) times this, head kept
#   --size 1.25        whole beast times this
#   --bulk 1.15        width and height of the body (not the legs' length) times this
#   --hue 0.0 --sat 1.0 --val 1.0   texture colour: hue turn (0-1), saturation and brightness times
#   --tint r,g,b,amount             blend the texture toward a colour
#   --scars 40 --seed 1             dark-red scar lines painted on the texture
# The same affine change goes to the mesh and to the bones in rest pose, so the skinning still fits.
import bpy, sys, json, math, random
import numpy as np
from mathutils import Vector, Matrix

args = sys.argv[sys.argv.index("--") + 1:]
SRC, DST, CFG = args[0], args[1], json.load(open(args[2]))


def opt(name, default=None, cast=float):
    return cast(args[args.index(name) + 1]) if name in args else default


bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
body = max((o for o in bpy.data.objects if o.type == 'MESH'), key=lambda o: len(o.data.polygons))
for o in list(bpy.data.objects):
    if o.type == 'MESH' and o is not body:
        bpy.data.objects.remove(o)
mw = arm.matrix_world
B = arm.data.bones
fwd = (mw @ B[CFG["neck"][-1]].head_local) - (mw @ B[CFG["spine"][0]].head_local); fwd.z = 0; fwd.normalize()
up = Vector((0, 0, 1)); left = up.cross(fwd).normalized()
pts = [body.matrix_world @ v.co for v in body.data.vertices]
ground = min(p.z for p in pts)
spine_pts = [mw @ B[n].head_local for n in CFG["spine"]]
centre = sum(spine_pts, Vector()) / len(spine_pts)
head_at = mw @ B[CFG["neck"][-1]].head_local


def world_change(p):
    """The look's change of one world point."""
    q = p.copy()
    rel = q - centre
    along, side, high = rel.dot(fwd), rel.dot(left), q.z - ground
    head_w = max(0.0, min(1.0, ((q - head_at).dot(fwd)) / 0.15 + 0.5))   # 1 at the head, 0 behind the neck
    thin = opt("--thin", 1.0); bulk = opt("--bulk", 1.0)
    k_side = 1.0 + (thin * bulk - 1.0) * (1.0 - head_w)
    torso_z = spine_pts[0].z - ground                      # above the legs: the body gets the bulk in height
    k_up = 1.0 + (bulk - 1.0) * max(0.0, min(1.0, (high - 0.55 * torso_z) / (0.3 * torso_z))) * (1.0 - head_w)
    mid_z = 0.55 * torso_z + ground
    q = centre + fwd * along + left * side * k_side
    q.z = p.z if q.z < mid_z and p.z < mid_z else mid_z + (p.z - mid_z) * k_up
    s = opt("--size", 1.0)
    base = Vector((centre.x, centre.y, ground))
    return base + (q - base) * s


# mesh (world space, then back)
inv = body.matrix_world.inverted()
for v in body.data.vertices:
    v.co = inv @ world_change(body.matrix_world @ v.co)
# bones in rest pose, the same change
bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode='EDIT')
ainv = mw.inverted()
for eb in arm.data.edit_bones:
    eb.head = ainv @ world_change(mw @ eb.head)
    eb.tail = ainv @ world_change(mw @ eb.tail)
bpy.ops.object.mode_set(mode='OBJECT')

# texture
img = None
for slot in body.material_slots:
    mt = slot.material
    b = next((n for n in mt.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None) if mt and mt.node_tree else None
    if b and b.inputs[0].links and getattr(b.inputs[0].links[0].from_node, 'image', None):
        img = b.inputs[0].links[0].from_node.image
        break
if img and any(n in args for n in ("--hue", "--sat", "--val", "--tint", "--scars")):
    w, h = img.size
    px = np.empty(w * h * 4, dtype=np.float32); img.pixels.foreach_get(px); px = px.reshape(h, w, 4)
    rgb = px[..., :3]
    mx, mn = rgb.max(-1), rgb.min(-1); d = mx - mn + 1e-6
    hh = np.where(mx == rgb[..., 0], ((rgb[..., 1] - rgb[..., 2]) / d) % 6,
                  np.where(mx == rgb[..., 1], (rgb[..., 2] - rgb[..., 0]) / d + 2, (rgb[..., 0] - rgb[..., 1]) / d + 4)) / 6
    ss = np.where(mx > 0, d / (mx + 1e-6), 0); vv = mx
    hh = (hh + opt("--hue", 0.0)) % 1.0; ss = np.clip(ss * opt("--sat", 1.0), 0, 1); vv = np.clip(vv * opt("--val", 1.0), 0, 1)
    i = np.floor(hh * 6).astype(int) % 6; f = hh * 6 - np.floor(hh * 6)
    p_, q_, t_ = vv * (1 - ss), vv * (1 - f * ss), vv * (1 - (1 - f) * ss)
    r = np.choose(i, [vv, q_, p_, p_, t_, vv]); g = np.choose(i, [t_, vv, vv, q_, p_, p_]); bb = np.choose(i, [p_, p_, t_, vv, vv, q_])
    rgb = np.stack([r, g, bb], -1)
    if "--tint" in args:
        tr, tg, tb, ta = (float(x) for x in args[args.index("--tint") + 1].split(","))
        rgb = rgb * (1 - ta) + np.array([tr, tg, tb]) * ta * (0.4 + 0.6 * rgb.mean(-1, keepdims=True) / max(1e-3, rgb.mean()))
    n_scars = opt("--scars", 0, int)
    if n_scars:
        rnd = random.Random(opt("--seed", 1, int))
        mask = np.zeros((h, w), dtype=np.float32)
        for _ in range(n_scars):
            x, y = rnd.uniform(0, w), rnd.uniform(0, h)
            ang = rnd.uniform(0, math.pi); L = rnd.uniform(0.04, 0.12) * w; seg = 12
            for k in range(seg):
                x2 = x + math.cos(ang) * L / seg + rnd.uniform(-2, 2) * w / 1024
                y2 = y + math.sin(ang) * L / seg + rnd.uniform(-2, 2) * w / 1024
                for tt in np.linspace(0, 1, 6):
                    cx, cy = int(x + (x2 - x) * tt), int(y + (y2 - y) * tt)
                    rr = max(3, int(w / opt("--scar-width", 300.0)))
                    mask[max(0, cy - rr):cy + rr, max(0, cx - rr):cx + rr] = 1.0
                x, y = x2, y2
        scar = np.array([0.70, 0.25, 0.22])
        rgb = rgb * (1 - mask[..., None] * 0.85) + scar * mask[..., None] * 0.85
    px[..., :3] = np.clip(rgb, 0, 1)
    img.pixels.foreach_set(px.ravel())
    img.pack()
bpy.ops.object.select_all(action='SELECT')
bpy.ops.export_scene.gltf(filepath=DST, export_format='GLB')
print("saved", DST)
