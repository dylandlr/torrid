# The golden quay heron

The archive guardian on the Dry Quay was a single fal TRELLIS-2 shell (Art/Figures/Heron.glb: 165,511 vertices,
162,584 triangles, 2048² colour and ORM, no normal map, no skeleton) whose wings moved by a vertex-shader shear.
It is now a rigged clockwork machine built locally in Blender from the concept plate (Art/Figures/Heron.png) and
imported as a skeletal mesh with clips. The shell stays as the fallback and behind `-HeronShell` for comparisons.

Open [the review page](../Previews/Studio/AAA.html) for the matched frames. Blender captures use the same four cameras
and lights for the fal shell and the rebuild (Previews/Heron/Source_* and Rebuilt_*/Perch_*). Unreal captures come from the
test shots `Heron`, `Market` and `Alarm` (Previews/Heron/Shell_* against Editor_*).

## What was built

| Part | Rebuild |
| --- | --- |
| Skeleton | 35 deform bones: root, body, chest, six neck segments, head, beak, two eye shutters, per wing shoulder / elbow / wrist with coverts, secondaries and primaries fans, per leg thigh / shin / foot / toes, tail, winding drive. |
| Body | Chased egg shell with plate ridges and an open breast window over an iron lattice. |
| Clockwork | Foundry tooth profile (`works_clock.tooth_profile`): 36-tooth great wheel on the winding arbor, 18 and 14-tooth pinions, a 20-tooth crown wheel, mainspring barrel and rocker bridge, all visible through the lattice. |
| Head | Skull loft, two-part beak (lower mandible on its own bone), sapphire eyes with a lit core and iron iris shutters on the eye bones, five sprung crest wires with pearl ends. |
| Wings | Ten primaries, eight secondaries and eight coverts per wing as shingled vanes with a raised rachis; three arm castings with hinge pins. |
| Tail and legs | Nine-vane fan; thigh castings, iron shins, four-toed feet that tuck in flight. |
| Mesh | 88,444 triangles, 49,486 vertices, five slots (Gold, Iron, Verdigris, Sapphire, Glow), one packed atlas. |
| Maps | 4096² T_Heron_Base / Normal (DirectX) / MR from a Cycles AO + pointiness bake, with chased scroll engraving, hammering, verdigris in recesses (42.6 % of texels past half coverage), sapphire glass and the lit core. Authored, not projected from the shell, whose form the rebuild does not share. |
| Clips (30 fps) | Perch 91 f, Scan 121, Alert 61, Takeoff 46 (root 38 cm up, 60 cm forward), Flap 37 (140 cm forward loop), Glide 61 (220 cm), Land 51, Settle 81. Flight clips carry root motion with the root locked for direct playback. |

## In the game

`Figures.cpp` loads `/Game/Workshop/Heron/SK_Heron` when present, hides the procedural shell and drives the skinned bird
along the same orbit. The clip follows the market state: `Settle` after `heronsleep`, `Alert` while the alarm runs,
otherwise `Flap` and `Glide` alternate on the orbit. The `Alert` material parameter on the sapphire and core fills the eye
with the player's attention and the alarm ("open the archive before the eye fills"). The heron block in `Market.cpp` is
unchanged; the eye reads the same `Attention` and `Alert` values.

## Rebuild

```powershell
$blender='C:\Program Files\Blender Foundation\Blender 5.3\blender.exe'
& $blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P Tools/heron_build.py
& $blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P Tools/heron_maps.py
python -B Tools/heron_maps.py
& $blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P Tools/heron_capture.py -- --turntable
.\Tools\ImportHeron.ps1
.\Tools\ImportHeron.ps1 -Verify
python -B Tools/heron_frames.py
```

Art/Heron is content (gitignored); the FBX, maps and Heron.blend need a release asset. The importer is receipt-guarded
(Art/Heron/Verified.json); changed sources need a fresh namespace.

## Still short of AAA

- The surface is procedural: no sculpted engraving pass, no hand-painted wear, and the concept's blue cloisonné inlays are absent.
- Feathers are rigid vanes on fan bones; there is no per-feather overlap solve during the stroke.
- The eye shutters animate with the clips only; they do not yet track the player.
- Flight clips are authored curves, not a flight solver; landing and takeoff do not read the perch geometry.
