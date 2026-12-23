# The armoury

Steam weapons and field technology for Torrid. [Roster.md](Roster.md) lists all 22 designs and what each one moves. [Armoury.json](Armoury.json) holds the same data for tools.

![Black Lacquer, rendered from its baked game maps](Black_Lacquer.jpg)

![Black Lacquer, working drawing](Lacquer_Blueprint.jpg)

Black Lacquer is the player's steam pistol. The first look, Starling, was dropped. Its files stay because Black Lacquer reuses its solver numbers and tools.

## How an item is made

| Step | Tool | Rule |
| --- | --- | --- |
| 1. Numbers | `Tools/armoury/steam.py`, `roster.py` | Bore, pressure and masses give speed, recoil travel and water per shot. Those set the sizes and the timing. |
| 2. Pictures | `paint.py`, briefs in `Concepts/round*.json` | Nano Banana 3 on fal: concepts to choose from, then a master view, each side and end, the working parts and the drawing. Hard spending cap, and a local ledger so nothing is paid for twice. |
| 3. Drawing | `lacquer_plate.py` | Lettered from the solver over the generated plate. |
| 4. Body mesh | `paint.py`, then `lacquer_body.py` | Tripo H3.5 on fal makes one mesh from the four views. The script warps it onto the approved side view, fills stray grooves and cuts seats for the working parts. |
| 4b. Working parts | `lacquer.py` | Built to solved sizes. Every moving part is a separate solid tied to one bone. |
| 5. Maps and export | `bake.py` | 4K colour, normal, ORM and emission. FBX for Unreal, GLB for viewers. |
| 6. Pictures and film | `plume.py`, `film.py` | Rendered from the baked model. The muzzle steam in the slow-motion clip is a 3D air flow solved from the steam the shot leaves in the barrel. |
| 7. Checks | `Tools/test_armoury.py` | Physics, documents and, with `--model DIR`, the exported files. |

```
pip install bpy pillow numpy                              # leave out --item lacquer to build Starling
python Tools/armoury/roster.py
python Tools/armoury/lacquer_body.py                      # also needs scipy opencv-python DracoPy trimesh
python Tools/armoury/bake.py --item lacquer --out OUT
python Tools/armoury/bake.py --item lacquer --out OUT --export-only
python Tools/armoury/film.py --item lacquer --dir OUT stills
python Tools/armoury/plume.py --item lacquer --out OUT/plume      # about 15 minutes on four cores
python Tools/armoury/film.py --item lacquer --dir OUT frames
python Tools/test_armoury.py --model OUT
```

## What is real and what is Torrid

The gun solver tracks steam from boiler to chamber to muzzle and conserves energy. Steam is treated as an ideal gas with one correction, which suits a game and not a real pressure vessel. The recoil spring is solved as two masses and a hand.

One term is invented. While the reed rings, heat crosses from the charged brine ampoule into the steam, up to a set power and until the glass is spent. This follows [Vespers](../Rainbook/Vespers.md): the ampoules carry their own finite store, and a damped reed breaks the link.

The solver shows where that term matters. It adds under 1 m/s to one Starling shot. Over ten fast shots, a ringing reed holds 172 m/s and a damped one falls to 63.

## Black Lacquer

A 10 mm steam pistol, 288 mm long. It fires a 4.2 g shot at 166 m/s from 60 bar steam, and the barrel slides back 9.0 mm. Six brine ampoules stand beside the barrel, one for each shot. The reeds ring at 180 Hz.

- The clips are Idle, Fire_1 to Fire_6, Dry and Reload. Each Fire clip drains its own ampoule. The barrel travel comes from the solver. The visible reed beat is slowed so that a 60 frame clip can show it.
- Bones: `slide` carries the barrel and reeds, `clip` carries the ampoules, `fill_0` to `fill_5` are the brine levels. `spring`, `striker`, `trigger` and `muzzle` are as named.
- Material slots are `M_BlackLacquer` (baked maps) and `M_ArmouryGlass` (needs a translucent material in Unreal). The normal map is OpenGL, so tick Flip Green Channel.
- The `Fit` test moves every sliding part through recoil and reload and fails if one touches the body.
- Not done yet: Unreal import, hand poses, levels of detail, sound, and the hook into `NinthBell.cpp`.

## Starling (look dropped)

The clips are Idle, Fire, Step (the wing moves on one ampoule) and Reload. The barrel slide and the dial needle in Fire come straight from the solver. The fork’s real note is 172 Hz, too fast for a 60 frame clip, so the clip shows a slow beat with a decay chosen by eye.

- Root is `root`. Barrel, spring, fork tines, wing, striker, valve, trigger, needle and relief arm each have a bone. `muzzle` marks the flash and steam point.
- There are two material slots: `M_Starling` uses the baked maps, `M_ArmouryGlass` needs a translucent material in Unreal.
- The normal map is OpenGL (green up). Tick Flip Green Channel on import.
- X runs down the barrel and Z is up.

Not done yet: Unreal import, hand poses on the grip, levels of detail, sound, and the hook into `NinthBell.cpp`, which still draws the old floating Starling. Its steam should use `UTidePhysics` with a new profile.

## Rules for the rest of the set

- Test every moving part on the Blender model before paying for a generated mesh.
- Put lettering and markings on in Blender.
- Reference images are for studying function and construction. They stay out of this repository, and no silhouette, name or marking is taken from them.
