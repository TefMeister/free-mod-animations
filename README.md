# Free mod animations

Free animations and the scripts that make them, for game modders. Everything here runs on your own PC with free
tools: no paid services, no accounts.

Made by Tefa with Claude (Anthropic) while modding old games into VR, starting with the
[Ashes 2063](https://www.moddb.com/mods/ashes-2063) 3D enemies. Free animal moves are hard to find, so these are shared.

## Download

Everything in one zip, always the newest: [free-mod-animations-main.zip](https://github.com/TefMeister/free-mod-animations/archive/refs/heads/main.zip).
Unzip it anywhere; each animation's folder has its own README. With the [Lanes](https://github.com/TefMeister/lanes-plugin)
plugin for Claude Code, Claude can fetch it for you too.

## Animations

| Animation | What it is | Files |
| --- | --- | --- |
| [Pitfiend walk A](animations/pitfiend-walk-a/) | A four-legged beast's trot loop: diagonal legs together, paws tuck up behind as they lift, the head nods every step and sways, the jaw pants. 24 frames. | `.bvh`, skeleton-only `.glb`, preview video, the settings that made it |

![Pitfiend walk A](animations/pitfiend-walk-a/preview_sheet.png)

The skeleton is the one [SkinTokens](https://github.com/VAST-AI-Research/SkinTokens) made for our Pitfiend model, so the
`.bvh` fits that rig as it is. For your own beast, make the walk again on your own rig with `beast_walk.py` (below):
the walk is maths on the bones, not a recording, so it fits any four-legged rig.

## Scripts (Blender 4.2 or newer, run from the command line)

| Script | What it does |
| --- | --- |
| `decimate_glb.py` | Makes a lighter copy of a big model (a face count of your choice), texture kept, ready for rigging. |
| `inspect_rig.py` | Lists a rig's bones as a tree with their positions and draws them over the model. |
| `beast_walk.py` | A walk loop for any four-legged rig: trot, paw tuck, head nod and sway, panting jaw. You name the bones in a small settings file (see `animations/pitfiend-walk-a/settings.json`). Renders every frame and saves a `.blend` to fine-tune by hand. |
| `beast_variant.py` | New looks of a rigged model without rigging it again: thinner, bulkier, bigger, other skin colours, scars. The mesh and the bones change together, so every walk still fits. |
| `automap_human.py` | Finds the spine, neck, arms and legs of a SkinTokens human rig by its shape (bone numbers differ per model) and writes the map `retarget.py` needs. |
| `retarget.py` | Puts a recorded human move (a `.bvh` from the free CMU library) onto your rigged character. Arms and legs follow the recording's bone directions, so an A-pose model takes a T-pose recording; the spine and neck copy only how much the recording moved, so a hunched character stays hunched. |
| `export_anim.py` | Saves a move from a `.blend` as `.bvh` and as a skeleton-only `.glb`. |
| `sheet.py` | Tiles rendered frames into one numbered picture (Python with Pillow). |
| `skintokens_windows_patch.py` | Lets SkinTokens run on Windows with a GeForce 50-series card: swaps the flash-attn package (no Windows build) for PyTorch's own attention. Pin `diffusers==0.35.2` and `transformers==4.57.1`. |

Examples:

    blender -b --factory-startup --python decimate_glb.py -- monster.glb monster_low.glb 60000
    (rig monster_low.glb with SkinTokens)
    blender -b --factory-startup --python beast_walk.py -- monster_rigged.glb out_folder settings.json
    blender -b --factory-startup --python automap_human.py -- thug_rigged.glb thug_map.json
    blender -b --factory-startup --python retarget.py -- thug_rigged.glb 02_01.bvh thug_map.json out_folder --frames 60 --every 4 --in-place --name walk

Known limits: twist along a bone is not copied by `retarget.py`; a weapon that is part of a character's body mesh
bends with the arm, so cut weapons off as their own piece first.

## Licences

- Scripts: MIT (`LICENSE`).
- Animations in `animations/`: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) (`animations/LICENSE`): use
  them in anything, including paid games, with a credit line.
- Moves made from the CMU library keep CMU's terms (free for research and commercial projects); see `CREDITS.md`.

See `CREDITS.md` for everyone whose work this builds on. If you should be credited here and aren't, open an issue on
this repository and we'll fix it as soon as possible.
