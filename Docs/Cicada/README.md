# The storm cicada, redesigned

Status: all four stages are made, and the model flies in a small Unreal test project. It is not in the game yet. dyl approved up to $12 on fal on 24 December 2026; $10.76 is spent.

This is the flying cicada of `Source/Torrid/StormRig.inl`: the municipal leak listener that is also the target in the gun test.

## What is wrong with the one in the game

`Concepts/current_cicada.jpg` shows it from four sides. It began as a wall ornament.

- It is 7 mm thick on a 38 mm body, and its back repeats its front.
- It has no legs, so it cannot land or grip.
- Forewing and hindwing are one piece. Head and abdomen do not move.

## What it does

It lands on a water main, lowers a hollow needle to the metal and fills its tank. It listens with its eardrums, then hums a steady note that a leak pulls off pitch. The clerks write the tune down. The lore is in `Docs/StormFlight.md`.

## No wind-up parts

dyl's rule, 24 December 2026: no key, no mainspring. It drinks hot water and steam from the main through its needle and flies on that (a proposal, explained in the [lore study](Lore.md)). The first proposal, charged brine, was dropped because it is too scarce in the story. The key and spring in the first four sketches are out.

`Concepts/stage1b` holds four eye designs (Honeycomb, Shutter, Tide, Lantern Lens) and three ways to flap the wings:

- **Yoke**: one piston lifts a crossbar that moves both wing levers.
- **Drum Back**: a copper bellows flexes the springy back plate, as muscles do in real insects.
- **Twin Crank**: two meshed wheels with a rod to each wing.

## The chosen design

Pictures: `Concepts/stage2`. Brass body, coloured glass wings, water tank abdomen, hollow needle, wings driven by braided steam muscles under a springy back, and a throat with working vocal folds ([voice study](Voice.md)).

The eye is dyl's mix: Lantern Lens rings of stepped glass outside, Shutter blades around a honey-coloured lens behind them, and a little of Tide's amber water in the bottom fifth.

Corrected in the blueprint: the needle must sit on the centre line, the singing drums must lie flush with the sides, and the folded wings must be full length.

## Moving pieces

fal makes 16 meshes that become 29 pieces. See the [blueprint and anatomy notes](Anatomy.md) for the list, the sizes and the wing drive.

## The finished model

Everything is in `Model`. `cicada_wing_beat.mp4` is the Blender film and `cicada_unreal_flight.mp4` is the flight in Unreal.

- `SK_Cicada.fbx`: 276,076 triangles, 56 bones, 6 materials, one 4096 texture set. It is 200 cm long, which is 50 times life size, as the game expects.
- `SK_Cicada_LOD1` to `LOD3`: 39,700, 11,832 and 3,166 triangles on the same skeleton, for the street and the swarm.
- `A_Cicada_Spread.fbx`: unfolds the wings between singing and flying.
- `A_Cicada_Fly.fbx`: one wing beat, 24 frames. Play it faster for a real beat.
- `A_Cicada_Sing.fbx`: standing, drinking and singing, 96 frames.
- `Tools/BuildCicada.ps1` makes all of these again from the fal pieces, and `Tools/ImportCicada.ps1` puts them in the game.
- `Tools/cicada/build.py` assembles the pieces, `rig.py` adds bones and clips, and `unreal_stage.py` imports it and builds the test flight.
- The 16 originals from fal are 180 MB, too heavy for git. They are in `Saved/CicadaSource` of the main torrid folder on DylPC.

Not checked: whether the wings would really lift it. The flight follows a drawn path, and only the movement of the wing drive was checked (`Tools/cicada/flap.py`). It has not been tested for speed with 12 of them in the game.

## Size and flight

- Body 40 mm and wingspan 80 mm. The current body is 37.6 mm. A measured *Tibicen linnei* has a 30 mm body and an 85 mm span.
- The hindwing hooks to the forewing in flight, as in the real insect.
- The gun test draws it at five times its size, so the pivots must hold at any scale.
- `StormRig.inl` finds three parts per cicada today. The swap in the gun test is agreed with the thread that owns PR 24 first.
