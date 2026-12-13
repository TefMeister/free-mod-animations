# Pitfiend walk A

A trot loop for a four-legged beast, 24 frames (one full stride), made 2026-12-13 for the Ashes 2063 3D Pitfiend.
Diagonal legs move together, each paw tucks up behind as it lifts, the head nods once per step and sways once per
loop, the jaw pants.

- `pitfiend_walk_a.bvh`: the skeleton and the move.
- `pitfiend_walk_a_skeleton.glb`: the same, as glTF, with no body mesh.
- `settings.json`: the bone names and sizes `scripts/beast_walk.py` used (swing 24, lift 30, nod 11, sway 7, jaw 6).
- `preview.mp4`, `preview_sheet.png`: on the Pitfiend model (the model is not included).

The bones come from SkinTokens; remake the walk on your own rig with `beast_walk.py` and your own bone names.
Licence: CC BY 4.0 (see `../LICENSE`).
