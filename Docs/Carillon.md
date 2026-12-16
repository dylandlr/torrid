# Carillon · The crossing hoopoe

[Compare the crossings](../Previews/Studio/Carillon.html) · [Watch the Windows film](Carillon/Crossings.mp4) · [Street measurements](Carillon/Street.json) · [Mesh transfer](Carillon/Transfer.json)

![A crossing bird at Kettle Mile](Carillon/Live24.webp)

## Where to find one

In the development Windows package, **Visit Carillon.cmd** starts a fresh visitor beside the nearest accessible signal at Kettle Mile. It uses its own local save directory. In the city, look for the tall, curved lamps with a pressure gauge below the perch. Walk close and face the bird. Press **G** or the controller's **X** button to wind it. The bird dips and rings the bronze casting. Wait for the crest and legs to reset before winding again.

Three needle positions mean low, steady and high pressure. These readings come from the existing street signal. Each street retains its assigned position. The display does not simulate a changing hydraulic network. The cab trigger arms within 6.5 metres and resets outside 11 metres. The footage exercises winding on foot. Cab drive-by timing and distant visibility transitions still need a moving road test.

## The mechanism

In Vey, a water main can run under a street for a generation without seeing the sun. The pressure keeper used to walk the line with a long key. The crossing hoopoes inherited the job. A cab driver sees the needle, a porter hears the bell, and anyone who knows the district can ask for the reading.

The bird is a new Blender rig. Seventeen bones drive the two legs, neck, crest, hammer, wings, meshed wheel pairs and balancing tail. The bones rotate through a three-second keyed cycle. The gears have 20 and 12 teeth with counter-rotation at the corresponding ratio. The crank geometry keeps both hips at the ends of their links. Each leg endpoint is checked at 181 keys. Motion is kinematic. Wind, torque, backlash and contact forces are not physically simulated.

The original fal S07 bell was already in the project. The crossing assembly uses it at 1.35 scale with its original 2K normal, color and metal-roughness maps and a second layer of 4K rolled-metal wear. The bird shares the 4K alloy finish with the canal rigger. Street hardware uses the district finish table. The unmodified shop casting, cicadas, pressure courier and service machines remain available.

The public fixtures use the existing crossing rule on streets with a walk at least 1.99 metres wide. Signals on minor roads stay separate. The bird and bell are mounted within 38 metres and retired beyond 47 metres at street streaming updates. The bracket and telegraph stay on the street. A bare perch may be visible farther away. There is no new obstacle in the pedestrian lane.

## What changed in review

| Check | Observation and decision |
| --- | --- |
| Wing motion | Feathers passed through exposed gears in the first study. Put the wheel pairs on the wing pivots, retime the drive and check the rising profile. |
| Unreal round trip | Blender initially treated the weighted FBX root as an object. The file contained a linked cluster with 3,140 weights. Reading that model as a joint recovered every weight. Both meshes have 34,332 triangles. No winding, bone parent or material assignment changes were detected. UV0 deviation stayed below 0.00025 texel. |
| Blender render | Under identical lights, the returned mesh differed by 1.67 levels per channel on a 0 to 255 scale across 110,562 foreground pixels. The mask selects pixels differing from the top-left background by more than six levels in any channel. The two masks differed at 170 pixels. This tests mesh transfer under shared shading. |
| First street view | The old bracket was angular and the bell appeared pale. Turn the posts and add collars, make a round pressure dial and layer the alloy wear into the separate bronze finish. Pull the camera back to keep the entire crest in view. |
| First use | The first loading test recorded 11 of 12 levels on all three bell maps at Kettle Mile. A short renewed request within 15 metres gave all six textures their full mip chains at the three sampled crossings. |
| Interaction | The first camera retained coordinates from before a city rebase. Move the review point with the blocks. Reject repeat calls during a stroke and verify it can be wound again after reset. Refresh the strike pose on the cue frame. |

The Windows film uses 234 frames from the staged game at 1920 × 1080 and 24 fps. The matched control uses the old bell, post and signal at the same stops and cameras. The automatic check calls the winding handler directly and verifies the input range, material names, texture levels and hammer socket. The soundtrack is a separate mix of the existing ElevenLabs detent and chime with StreetSong. The test runs offscreen with the audio device disabled.

## Rebuild

Restore the [project files](../README.md). Set `$blender` and `$editor` to Blender 5.3 and UnrealEditor-Cmd 5.9. The release includes the finished Unreal assets. For the editable scene, supply the three Alloy PNGs in `Art/Player/Patina` or export them from `/Game/Workshop/Player/Patina/Shared` following the [map instructions](../.agents/skills/unreal-import-fidelity/references/roundtrip.md). Run in a clean project with the Python comparison dependencies. Existing assets are reused. Use a separate destination for new revisions.

```powershell
$skill = (Resolve-Path .agents/skills/unreal-import-fidelity).Path
$flags = @('-b','--factory-startup','--disable-autoexec','--python-exit-code','5','--python')
& $blender @flags Tools/carillon.py -- --export
./Tools/BuildWorkshop.ps1
./Tools/ImportCarillon.ps1 -Verify
./Tools/ImportCrossing.ps1 -Verify
$env:IMPORT_REVIEW_ASSETS='/Game/Workshop/Carillon/SK_Carillon'
& $editor "$PWD/Torrid.uproject" -run=pythonscript "-script=$skill/scripts/export_review.py" -nullrhi -unattended -NoP4 -NoSplash
$d='Saved/ImportReview'
& $blender @flags Tools/carillon.py -- --return
& $blender @flags "$skill/scripts/corners.py" -- Art/Carillon/SK_Carillon.fbx "$d/Ring.npy"
& $blender @flags "$skill/scripts/corners.py" -- --weighted-root "$d/Workshop__Carillon__SK_Carillon.fbx" "$d/RingFixed.npy"
python -B "$skill/scripts/compare.py" "$d/Ring.npy" "$d/RingFixed.npy" --size 4096 4096 --materials --skin --report "$d/CarillonVerified.json"
./Tools/PackageInlay.ps1 -Edition Carillon
python -B Tools/carillon_capture.py Control --plain
python -B Tools/carillon_capture.py Live --film
python -B Tools/carillon_review.py
```

Use the two import scripts without `-Verify` to create missing assets after the Blender export. The separate release archive contains the four new runtime packages. Existing packages and saves are preserved.
