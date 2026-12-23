# The armoury

Steam weapons and field technology for Torrid. [Roster.md](Roster.md) lists all 22 designs and what each one moves. [Armoury.json](Armoury.json) holds the same data for tools.

![Starling, rendered from its baked game maps](Starling.jpg)

![Starling, working drawing](Starling_Blueprint.png)

## How an item is made

| Step | Tool | Rule |
| --- | --- | --- |
| 1. Numbers | `Tools/armoury/steam.py`, `roster.py` | Bore, pressure and masses give speed, recoil travel and water per shot. Those set the sizes and the timing. |
| 2. Model | `Tools/armoury/starling.py` | Every moving part is a separate solid tied to one bone. |
| 3. Drawing | `blueprint.py` | Drawn from the model, so the sheet and the model always agree. |
| 4. Picture and mesh pass | fal | Paints over exact views of the Blender model. Not run yet, see below. |
| 5. Maps and export | `bake.py` | 4K colour, normal, ORM and emission. FBX for Unreal, GLB for viewers. |
| 6. Pictures and film | `film.py` | Rendered from the baked model, not from the source materials. |
| 7. Checks | `Tools/test_armoury.py` | Physics, documents and, with `--model DIR`, the exported files. |

```
pip install bpy pillow numpy
python Tools/armoury/roster.py
python Tools/armoury/blueprint.py --out Docs/Armoury
python Tools/armoury/bake.py --out OUT
python Tools/armoury/bake.py --out OUT --export-only
python Tools/armoury/film.py --dir OUT stills
python Tools/test_armoury.py --model OUT
```

## What is real and what is Torrid

The gun solver tracks steam from boiler to chamber to muzzle and conserves energy. Steam is treated as an ideal gas with one correction, which suits a game and not a real pressure vessel. The recoil spring is solved as two masses and a hand.

One term is invented. While the reed rings, heat crosses from the charged brine ampoule into the steam, up to a set power and until the glass is spent. This follows [Vespers](../Rainbook/Vespers.md): the ampoules carry their own finite store, and a damped reed breaks the link.

The solver shows where that term matters. It adds under 1 m/s to one Starling shot. Over ten fast shots, a ringing reed holds 172 m/s and a damped one falls to 63.

## Starling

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
