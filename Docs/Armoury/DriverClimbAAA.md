# The Driver, climbed towards AAA shooters

dyl, 26 December: "hill climb on it until it meets the standard of triple A shooters".

## The bar

Three shipped first-person guns: the LeMat revolver from Hunt: Showdown, the .357 from Call of Duty (2019) and a shotgun from Wolfenstein II. Their pictures are reference only and are
in no repository, game file or generator. Fresh judges saw all four guns side by side, numbered, in a different order each time, and were not told where any came from. Each scored
eight things out of ten: silhouette, mechanics, edges, materials, close detail, wear, colour, and whether it would ship. The judges are language models looking at one still, not
players or weapon artists. Two of them can differ by five points on the same picture, so a gain of two or three in one round proves nothing.

Weapon artists' published numbers: 120 to 170 pixels per cm, roughness that varies, wear with a cause, and large shapes that read before small ones.

## The rounds

| Round | Change | Ours, of 80 |
| --- | --- | --- |
| 0 | The gun from the design study | 37 |
| 1 to 3 | Metals rebuilt in layers, baked edge and corner maps, sight glasses, screws, steam pipe through the hinge pin, darker bone | 45 |
| 4 | Taken away: lines all over the frame, white dashes, a pale line on every edge, staples in the grip, one screw that floated in the guard | 50 |
| 5 | Lighter blue steel, engraved rays as real cuts, a flanged cover on the steam cylinder, steel crown in the muzzle | 46, 50 |
| 6 | Deep flutes between the chambers, lettering on the barrel's flat, soot at the cylinder gap, dents in the brass | 48, 51 |
| 7 | Browner copper, one bright chain from piston to rod to wheel, long flutes in the barrel | 48, 51 |
| 8 | Holster rub in finer strokes, older brass, pictures without noise removal | 51, 52 |

Over the same rounds: Hunt 60 to 67, Wolfenstein 60 to 66, Call of Duty 44 to 54.

Final test, new parts fixed and full-size maps, three fresh judges:

| View | Ours | Hunt | Wolfenstein | Metro Exodus | Call of Duty |
| --- | --- | --- | --- | --- | --- |
| Side, judge 1 | 55 | 60 | 59 | | 45 |
| Side, judge 2 | 54 | 63 | 62 | | 48 |
| Player's view | 50 | 58 | | 68 | 46 |

Verdict: **above the weakest shipped gun, not yet level with the best.** All of the last five judges rejected the Call of Duty revolver first. Judges kept naming the same main fault
in ours: nothing shows how the small wheel turns the cylinder, so the side engine looks stuck on. The link exists in the design (a hand lifted by the wheel's shaft) but is hidden in the frame.
From the player's view the hammer and the back of the frame are too bright and too clean.

## Rounds 9 and 10: a second version, the open link

`Tools/armoury/driver_link.py`, switched on with `--set '{"link": 1}'`. The version above is untouched in shape (its pictures were made at commit e9ab5a6).

- **How it works:** a return crank on the wheel's crank pin works a steel pawl. Its roller lifts one of seven pins on the back of the cylinder by one chamber, then drops behind the next pin. The lift takes .424 of the wheel's turn.
- **What had to change:** the recoil shield stands 3 mm back, with a pad left behind the firing chamber and a window low on the left. The gauge moved 11 mm (10 up, 5.5 back). The latch lever now points back beside the hammer. The cylinder turns the other way.
- **Checked:** no part passes through another in the turn (81 steps), shot, opening, ejecting or gauge movements.
- **Not checked:** the strength of the thinner shield, the spring that brings the pawl forward (not modelled), the steam numbers with the new crank, and the chamber numbers, which now count down.
- **Round 10, both versions:** darker hammer worn on its spur, browned and pitted back of the frame. The new player's view is also lit more softly from behind, so part of the change there is light.

| View | Ours, open link | Hunt | Wolfenstein | Metro Exodus | Call of Duty |
| --- | --- | --- | --- | --- | --- |
| Side, judge 1 | 61 | 53 | 62 | | 44 |
| Side, judge 2 | 53 | 61 | 61 | | 45 |
| Player's view | 52 | 64 | | 68 | 43 |

Mean from the side 57, against 54.5 before: inside the judges' spread, so **not a proven gain**. The score for mechanics did not move (6, 6 and 5, as before), and all three judges
still say that the linkage has no readable job. Showing the link did not answer the complaint in a still picture. The second complaint, too many bright accents round the cylinder, is now as common.

## Engines on both sides, and armor

dyl, 26 December: "needs pistions and wheels on both sides and armor but still sleek". `Tools/armoury/driver_armor.py`, switched on with `--set '{"armor": 1, "engrave": ""}'`. Built on the closed frame, not on the open link.

- **Engines:** the right side mirrors the left. One shaft carries both wheels, the right crank a quarter turn ahead, so the two pistons never stand at the end of their stroke together.
- **Armor:** three overlapping plates round each wheel, the inner one running forward under the piston to the hinge; three plates under the barrel; the recoil shield in the same three steps.
- **Sleek:** nothing stands further out than the cylinder. Cylinder bands, muzzle ring and butt cap changed from brass to dark blue steel. The sun rays, the side plate and seven screws are gone.
- **Checked:** no part passes through another in the turn (25 steps), shot, opening, ejecting or gauge movements.

| View | Ours, armored | Hunt | Wolfenstein | Metro Exodus | Call of Duty |
| --- | --- | --- | --- | --- | --- |
| Side, judge 1 | 59 | 63 | 55 | | 45 |
| Side, judge 2 | 57 | 60 | 66 | | 49 |
| Player's view | 53 | 61 | | 66 | 39 |

Mean from the side 58, against 54.5 without armor and 57 for the open link. The best two average 61 and 61. The judges still ask what the side engine does.

**The schematic** (`python Tools/armoury/driver_schematic.py OUTDIR`, eight figures) moved four hidden parts to make room for the right wheel. They are in the 3D model too (see The insides):

- **Heat bar:** at 5.2 mm right of the middle, bent round the front of the right wheel's well. 1.0 mm of metal to the well, 1.0 to the outside, 1.2 to the lock pocket.
- **Lock pocket:** 6.4 mm wide, so 1.2 mm of frame is left between it and each wheel's well. That web is thin, and the shaft runs in it.
- **The cylinder's hand:** its straight leg would have passed through the right well. It now rises inside the lock pocket and steps out to the star above the wheel.
- **Exhaust:** both cylinders open into one hole that comes out under the frame, ahead of the trigger guard.

**Steam for two pistons** (`driver_form_steam.py`): with two 9 mm bores even a .30 s shot turns the cylinder, and the rule that a hasty shot stalls is lost. With two 6.5 mm bores .35 s stalls at 50 degrees and .40 s
turns it in 29 ms (27 ms with one 9 mm piston). The wheels come home in 51 ms against 42. The barrel is assumed to empty no faster for the second piston.

**Oakum's hand** (`driver_hand.py`): the game's bare right hand fits the grip below the wheels, with the web of the thumb under the armor's lowest edge. Skin to moving metal through a whole turn: 3.4 mm at the right piston
rod (trigger finger), 5.9 mm at the left wheel (thumb), 28 mm at the hammer. The armor pushes the hand about 6 mm lower than the bare frame does, and the little finger hangs half off the grip. This is a first fit:
the palm still stands 8 mm off the back of the grip at its closest pad, and a glove was not tried.

**Longer grip** (`GRIP` in `driver_armor.py`, .97 against .88, 6.5 mm): the little finger now closes on the grip's cap instead of hanging in the air. With the thumb laid lower, skin to moving metal is 6.4 mm at the left wheel (thumb), 5.6 mm at the right crank
pin and 3.1 mm at the right rod (both the trigger finger). The rod is still the tightest place. The first armored version comes back with `--set '{"armor":1,"engrave":"","grip":0.88}'` and `DRIVER_GRIP=.88` for the schematic.

## The insides

`Tools/armoury/driver_works.py` cuts the pockets into the frame and builds what stands in them: lock, mainspring and strut, trigger arm, safety bar, striker, cranked shaft, hand and star, click, ejector, both pistons, steam way,
exhaust, heat bar, ampoule and reed. Nothing of it shows from outside, so it is off unless asked for: `"works":1` puts it in, `2` saws the gun down the middle, `3` saws it through the right engine. Each part moves with its group.

Building it found faults that the drawing had hidden:

- **Ejector.** A lever that swings with the barrel cannot push the star far enough. A fixed arm on the hinge pin now pushes the rod while the barrel tips past it, 16 mm of a 21 mm charge, then lets it spring home.
- **Ejector tab.** It would have spun with the cylinder and struck the lug. The arbor's slot now holds it, and the rod turns against it.
- **Safety bar.** Hung near the trigger's pivot it rose 2.7 mm and would have covered the striker at rest. It rides on a pin further out and rises 3.7 mm.
- **Shaft.** The hand's foot and the shaft wanted the same place. The shaft is now cranked, in two halves joined by the pin that lifts the hand.
- **Trigger arm.** Its outline crossed itself.
- **Ampoule.** 3 mm too long for its cap.
- **Bore.** The barrel's lug stood in the lower half of the bore. That was in the gun itself and is fixed there.

**Checked:** no part passes through another in the turn, shot, opening, ejecting or gauge movements, and no hidden part lies in solid metal. **Not modelled:** the gauge's tube, and the hollow inside the two short steam pipes at the hinge. **Not checked:** spring forces, stresses, and whether it could be put together in any order.

Left: the added weight, a deeper skirt under the right piston rod, and a pale worn patch on the back of the frame whose edge is too hard.

## What it taught

- **Take away first.** The biggest single gain with the clearest reason came from removing marks.
- **Check the picture before blaming the gun.** Blender's noise remover smears fine grain into brush strokes. For any picture that will be judged, use `"clean": 0` and more samples.
- **A cylinder needs flutes.** Without them the copper drum was read as a motor.
- **One bright chain.** A linkage reads when only its moving parts are bright.
- **Build the insides, don't only draw them.** Seven faults in the drawing came out as soon as the parts were solid and had to move.
- **Run the collision check after adding trim.** The first new window frames stood 0.65 mm too tall and struck the steam cylinder as the drum turned.

## Size in the hand

Asked for: guns a little larger. The whole revolver is scaled as one piece, `DRIVER_SIZE` in `driver_hand.py`, 1.1 by default; all other scripts and every measurement elsewhere in these notes stay at drawn size, so multiply by 1.1 (127 mm barrel becomes 140 mm).
Export the model at drawn size: the game applies the scale, through `Size` in `SteamGun::FGun` (PR 84, which sets the other two guns to 1.10 as well). The revolver's entry needs 1.10 there. Scaling the export too would apply it twice.

| size | length without the cord | tightest: right rod to trigger finger | right crank pin | left wheel to thumb |
|---|---|---|---|---|
| 1.00 | 239 mm | 3.1 mm | 5.6 mm | 6.4 mm |
| 1.08 | 258 mm | 4.2 mm | 6.0 mm | 6.4 mm |
| 1.10 | 263 mm | 4.5 mm | 5.7 mm | 6.3 mm |
| 1.15 | 274 mm | 4.7 mm | 5.8 mm | 6.3 mm |

At every size the fingertips and the thumb still reach the grip.

## Tools

- `Tools/armoury/driver_climb_aaa.py`: surfaces, light and pictures. `--check gauge,turn,shot,open,eject` looks for parts passing through each other.
- `Tools/armoury/driver_aaa_parts.py`: the new parts, the two texture sheets (117 and 122 pixels per cm at 4K) and the baked edge and corner maps.

## Not done

- Colour, roughness and metal are still computed in Blender. Only the edge, corner and rounded-normal maps are baked, at 2K.
- Not seen in Unreal's light, nor beside Oakum's hand.
- The three detail levels, rig and clips are still to come.
