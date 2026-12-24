# The storm cicada, redesigned

Status: four sketches are made and dyl is choosing one. dyl approved up to $12 on fal for all four stages on 24 December 2026; $0.45 is spent. dyl checks each stage before the next, as with the Dryhand (`Docs/Winders`, PR 45).

This is the flying cicada of `Source/Torrid/StormRig.inl`: the municipal leak listener that is also the target in the gun test.

## What is wrong with the one in the game

`Concepts/current_cicada.jpg` shows it from four sides. It began as a wall ornament.

- It is 7 mm thick on a 38 mm body, and its back repeats its front.
- It has no legs, so it cannot land or grip.
- Forewing and hindwing are one piece. Head and abdomen do not move.

## What it does

It lands on a water main, lowers a hollow needle to the metal and hears a leak as a change in the note of its reed. Then it sings that note, and the clerks write it down. The lore is in `Docs/StormFlight.md`.

## Moving pieces

Each piece is one mesh from fal. Left and right are mirrored from one mesh, so a pair always matches.

| Piece | In the model | Movement |
| --- | ---: | --- |
| Head with eyes | 1 | turns and nods on the neck collar |
| Thorax | 1 | carries every hinge |
| Abdomen, front rings | 1 | slides and bends |
| Abdomen, tail rings | 1 | slides into the front rings |
| Forewing | 2 | flaps, sweeps and twists |
| Hindwing | 2 | own hinge, follows the forewing's rear edge |
| Singing drum | 2 | buckles in and out with the song |
| Front leg, upper and lower | 4 | grips; folds back in flight |
| Middle and hind leg, upper and lower | 8 | grips; folds back in flight |
| Sounding needle | 1 | swings down to the pipe |
| Winding key | 1 | turns as the spring runs down |

That is 24 moving pieces from 13 meshes. The gears inside stay exact Blender geometry, because generated teeth do not mesh with each other.

## Size and flight

- Body 38 mm and wingspan 80 mm, as now. A measured *Tibicen linnei* has a 30 mm body and an 85 mm span.
- The hindwing hooks to the forewing in flight, as in the real insect.
- The gun test draws it at five times its size, so the pivots must hold at any scale.
- `StormRig.inl` finds three parts per cicada today. The swap in the gun test is agreed with the thread that owns PR 24 first.
