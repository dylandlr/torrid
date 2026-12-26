# The armoury

Steam weapons and field technology for Torrid. [Roster.md](Roster.md) lists all 22 designs and what each one moves. [Armoury.json](Armoury.json) holds the same data for tools. [Ballistics.md](Ballistics.md) is the reading on shots, leaks and sloshing, with an order of work.

![Black Lacquer, rendered from its baked game maps](Black_Lacquer.jpg)

![Black Lacquer, working drawing](Lacquer_Blueprint.jpg)

Black Lacquer is the player's steam pistol. The first look, Starling, was dropped. Its files stay because Black Lacquer reuses its solver numbers and tools.

## How an item is made

| Step | Tool | Rule |
| --- | --- | --- |
| 0. Idea | [torrid-gun-design](../../.agents/skills/torrid-gun-design/SKILL.md) | For a new gun: a card with its whole firing cycle, eleven pass or fail tests against gimmicks, grey blockouts, then blind judging on mechanism and play. No modelling or spending before that. |
| 1. Numbers | `Tools/armoury/steam.py`, `roster.py` | Bore, pressure and masses give speed, recoil travel and water per shot. Those set the sizes and the timing. |
| 2. Pictures | `paint.py`, briefs in `Concepts/round*.json` | Nano Banana 3 on fal: concepts to choose from, then a master view, each side and end, the working parts and the drawing. Hard spending cap, and a local ledger so nothing is paid for twice. |
| 3. Drawing | `lacquer_plate.py` | Lettered from the solver over the generated plate. |
| 4. Body mesh | `paint.py`, then `lacquer_body.py` | Tripo H3.5 on fal makes one mesh from the four views. The script warps it onto the approved side view, fills stray grooves and cuts seats for the working parts. |
| 4b. Working parts | `lacquer.py` | Built to solved sizes. Every moving part is a separate solid tied to one bone. |
| 5. Maps and export | `bake.py` | 4K colour, normal, ORM and emission. FBX for Unreal, GLB for viewers. |
| 6. Pictures and film | `plume.py`, `film.py` | Rendered from the baked model. The muzzle steam in the slow-motion clip is a 3D air flow solved from the steam the shot leaves in the barrel. |
| 7. Hands | `grip.py`, `view.py` | Fits the game's own hands to the gun by distance to its surface, solves the arms and renders the first-person view. Writes `SteamGrip.inl`. |
| 8. Sound | `sound.py` | The shot starts from the solved barrel blowdown. The mix between its layers is chosen by eye on level and spectrum. |
| 9. Checks | `Tools/test_armoury.py` | Physics, documents, the clock trial's own rules compiled without Unreal (`trial.py`) and, with `--model DIR`, the exported files. |

```
pip install bpy pillow numpy                              # leave out --item lacquer to build Starling
python Tools/armoury/roster.py
python Tools/armoury/lacquer_body.py                      # also needs scipy opencv-python DracoPy trimesh
python Tools/armoury/bake.py --item lacquer --out OUT
python Tools/armoury/bake.py --item lacquer --out OUT --export-only
python Tools/armoury/film.py --item lacquer --dir OUT stills
python Tools/armoury/plume.py --item lacquer --out OUT/plume      # about 15 minutes on four cores
python Tools/armoury/film.py --item lacquer --dir OUT frames
python Tools/armoury/grip.py pull --dir OUT/grip --gun OUT/BlackLacquer_Baked.blend --hands Art/Rill/Ember/Hands.blend
python Tools/armoury/grip.py fit --dir OUT/grip                   # then press, then pinch
python Tools/armoury/view.py table --dir OUT/grip
python Tools/armoury/sound.py --out OUT/audio
python Tools/test_armoury.py --model OUT
```

## What is real and what is Torrid

The gun solver tracks steam from boiler to chamber to muzzle and conserves energy. Steam is treated as an ideal gas with one correction, which suits a game and not a real pressure vessel. The recoil spring is solved as two masses and a hand.

One term is invented. While the reed rings, heat crosses from the charged brine ampoule into the steam, up to a set power and until the glass is spent. This follows [Vespers](../Rainbook/Vespers.md): the ampoules carry their own finite store, and a damped reed breaks the link.

The solver shows where that term matters. It adds under 1 m/s to one Starling shot. Over ten fast shots, a ringing reed holds 172 m/s and a damped one falls to 63.

## Black Lacquer

A 10 mm steam pistol, 288 mm long as modelled and 317 mm as Oakum holds it (see Size). It fires a 4.2 g shot at 166 m/s from 60 bar steam, and the barrel slides back 9.0 mm. Six brine ampoules stand beside the barrel, one for each shot. The reeds ring at 180 Hz.

- The clips are Idle, Dry, Fire_1 to Fire_6 and Reload_1 to Reload_6, one FBX each. Fire_n drains ampoule n. Reload_n starts with n of them spent. The ampoule clip springs out 14 mm by itself before the left hand takes it, and the latch draws the new one home as the hand lets go. The barrel travel comes from the solver. The visible reed beat is slowed so that a 60 frame clip can show it.
- Bones: `slide` carries the barrel and reeds, `clip` carries the ampoules, `fill_0` to `fill_5` are the brine levels. `spring`, `striker`, `trigger` and `muzzle` are as named.
- Material slots are `M_BlackLacquer` (baked maps) and `M_ArmouryGlass` (translucent). The normal map is OpenGL, so the import flips its green channel.
- The `Fit` test moves every sliding part through recoil and reload and fails if one touches the body.

### In the game

The pistol takes the Starling's place as weapon 1 of the clock trial.

- **Rules** are in `BellStep` (`NinthBell.cpp`): one ampoule a shot, six to a clip, then a 2.15 s reload. R or the right shoulder button reloads early, and a part-used clip is changed by itself between flights. Changing weapon or drinking stops a reload. Damage went from 32 to 56 a shot to pay for the reload.
- **Balance**, from `trial.py`, a simple player that always hits and never dodges: a win took 12.1 s with the old weapon and takes 15.2 s now, with 25 shots and 4 reloads. It also loses 26 life where the old one lost none. The Sunbell takes 18.1 s and loses the same 26.
- **Drawing** is in `SteamPistol.cpp`, with the arithmetic in `SteamPistol.h`. The kick back is solved. The muzzle's rise is chosen: 15 degrees for the pistol and 3.2 for the Capstan, on a slower spring than the shove, so quick shots add up and the gun still comes back to its aim. The arms are a second pair that copies the skin and sleeves the player wears, and they are drawn only if the skeleton binds exactly where the grip was fitted.
- **Steam** leaves the muzzle through `UTidePhysics`, profile `SK_BlackLacquer` in `Config/TidePhysics.json`.
- Without the assets, or with `-OldStarling`, the old floating shape is drawn and the rules stay the same.
- To install: put `bake.py`'s FBX, PNG and JSON files in `Art/Armoury/BlackLacquer` and the sounds in `audio` below it, then run `Tools/ImportLacquer.ps1` and again with `-Verify`.
- Seen in Unreal on 22 December 2026: the game compiles, the import and its check pass, and the clock trial passes with the pistol in hand at the right size. The first import drew the gun at 1/100 size, so `bake.py` now exports in centimetres and the import checks bone scale.
- Fixed and seen in Unreal on 23 December 2026: both hands stay outside the shell. The mottled barrel was screen-space reflections dragging the floor across the lacquer (`r.SSR.Quality 0` cleared it, the Lumen switches did not), so `SteamPistol.cpp` rests them while a steam gun is up.
- Seen in Unreal later that day: the shot is a fine streak that crosses the square, and the steam starts at the muzzle and thins out in about a quarter of a second.
- **Size.** dyl asked for slightly larger guns on 26 December 2026. The model files stay as they are: `FGun::Size` in `SteamPistol.h` draws both 1.10 times as large, in both views, and moves the muzzle, the clip and the hopper with them. Bore, shot and speed do not change. `SIZE` in `grip.py` must be the same number, and the hands must be fitted again when it changes: `fit`, `press`, `pinch`, then `view.py table`, then the third person's `Eased` and `Magazine` in `ThirdPerson.h`.
- Both guns' holds are fitted to the game's thicker hand (SK_ThenarFlex, mesh new_t1) with `grip.py --warm`, its corrective shapes included. The deepest contact is 2.1 mm on this pistol and 3.1 mm on the Capstan, at the trigger. The holds before the change were made on a thinner hand, and this one sank 5.7 and 4.3 mm into them. The hands drawn with `-PlainHands` are thinner and now leave a small gap. `SteamPistol.cpp` draws the rebuilt hand through `FFlexWear` when `FlexHand.inl` and its mesh are there. Both guns were filmed with it on 24 December 2026.
- **Arms** (`SteamGun::Arm`, the same sums as `view.py`): both start at the player's shoulder joints from `ViewTorso.h`, which the bare hands share. Before, the shoulders floated up to 26 cm away. The guns hold the hands, so the picture of either gun at the aim is the same to the pixel. Each elbow is lifted out to the side by a set angle, 80 degrees on the pistol's right arm in the reload. Where the wrist would still bend by more than .5 of its limit (40 degrees to the palm or its back, 25 to the thumb or the little finger), the shoulder gives, 7 cm at the most. While the left hand is on the gun the wrists stay under .95. Aiming takes all 7, because the hold puts the wrist 17 cm from the eye, and at the top of its kick the pistol's wrist reaches 1.5 for an instant; both are below the edge of the picture. The pistol's left hold was fitted with the arm counted (`reach` in `grip.py`). Seen in Unreal at .65 (54b5e24): the aim did not change, and no elbow or shoulder end shows. The Capstan's left wrist looked sharply bent for ten frames of its reach, so the share went down to .5, which also moves the elbow more smoothly.
- Still open: nobody has listened to the sounds.

## Capstan

A rotary steam gun built from the owner's own model and sketch, 330 mm long and 285 mm tall as Oakum holds it (see Size). The name is a working one. Five barrels turn on a spindle, a brass hopper on top holds 20 shots, and a crank wheel with counterweights feeds them.

- **Solved** in `capstan_mech.py`: 168.5 m/s and 36.9 J a shot, 52 bar at the peak, 5.88 shots a second. The barrels need 36 ms to index, so the shot waits until they are still. The wheel turns against them and takes out 43.7% of the climb they would cause. The brine keeps all 20 shots at full speed.
- **Shell** (`capstan_body.py`): the model's own surface, cleaned and thinned to 120,000 triangles, with its paint read into material masks. The moving parts are built new in `capstan.py`: barrels, gears, wheel, pump, ram, lever, trigger and hopper.
- **Shot pile** (`capstan_pile.py`): each fill level of the hopper is a settled Bullet simulation, so the pile sinks as you fire.
- **Clips** are Idle, Dry, Fire_1 to Fire_20 and Reload_1 to Reload_20. The left hand lifts the hopper off and brings a full one.
- **In the game** it is the fifth weapon of the clock trial (key 5): hold fire, 20 shots, 30 damage a shot, 2.3 s reload. `trial.py` wins in 16.4 s with 41 shots and 3 reloads, against 15.2 s for the Black Lacquer.
- Build with `bake.py --item capstan`, `sound.py --item capstan`, then `Tools/ImportLacquer.ps1 -Gun Capstan` and again with `-Verify`.
- Seen in Unreal on 23 December 2026: 43 assets pass the check and the clock trial passes with it in hand. Still open: the turning barrels are hard to see because all five look alike.
- It was still far too dark in that film. Two causes. The scene: reflections are screen space only and the sky light is tinted blue (an untinted one made the helmet's brass 31 to 49 percent brighter in a test). The bake: the steel's colour averages .30 where real steel is near .55, and the baked shading averages .32.
- **Metal**: `GunMirror.ush` adds the reflection the scene leaves out to both guns' metal and glass: the sky, the warm floor, and a dark band of houses between them, without which steel looks like chalk. Chosen on stills: `Mirror` 1.2 on the Capstan and .8 on the pistol, `Lift` .6, `Glow` 4. The boiler steel is two to four times as bright as before, and the lamp that used to light it is gone, because it washed out the dials. The glass has a dark rim and a bright line inside it, so it shows against sky and floor.
- **Lid**: it went almost white because of the mirrored sky, not the sun or `Lift` (with `Mirror` 0 it is dark blue, with `Lift` 0 still white). Where the Capstan's metal faces up, the shader now darkens the sky overhead and eases it off at .5. The lid is under half as bright, and the boiler's side is unchanged. The pistol and the glass do not use this (`Calm` 0).
- **Knobs**: brass knobs were capsule green in the first frames because the small texture mips mix neighbouring parts of the atlas. `SteamPistol.cpp` waits for the sharp ones, .15 to .2 seconds once per gun.
- After an import, run the trial once before judging stills: until its shaders are built the gun is plain grey-green and the glass is missing.
- **Left hand**: it comes in open from the left and closes on the hopper. Each finger bone turns about its own joint (`Joints_L`, `SteamGun::LeftFinger`). Blending the whole moves pulled the fingers up to 5 cm apart on the way. The deepest contact is 3.9 mm, in the finished hold. It comes in 8 cm further ahead than it did, because on the taller hopper the old path took the arm past its reach and the elbow jumped 13 cm in one frame.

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
