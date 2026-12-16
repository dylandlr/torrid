# Eight floors of Vey

[Compare the rooms](../Previews/Studio/Inlay.html) · [Watch the Windows build](Inlay/EightFloors.mp4) · [Inspect the measurements](Inlay/Checks.json)

The common entrance used to carry the same surface language from one trade to the next. On a visit to the hotel, the guest now crosses a midnight field of moons and desert moths. A short walk away, the same space in the ward has a washable tiled surface. The differences are easiest to see as the player looks down while walking.

![Eight finishes under the same raking light in Blender](Inlay/Path.webp)

| Building | Design | Surface underneath |
| --- | --- | --- |
| Cooperative | Nine springs, a wheel of cups | Damask |
| Almanac shop | Coastal survey, a compass and tide lines | Damask |
| Ironmongery | Governor, chevrons and worn brass | Oxidized plate |
| Rain exchange | The rain seal, interlocking rings and a drop | Damask |
| Medical college | Recovery, crosses between octagons | Travertine |
| Theatre | Footlights, folding fans | Damask |
| Night bazaar | Salt road, hooked diamonds | Sailcloth |
| Hotel | The night guest, moth and moon | Damask |

## What changed during review

The first Blender trial kept the ink flat. An early blend let the existing damask pattern show through, and its detail competed with the symbols in Unreal. Heavy wear also faded the edges. The chosen finish tones down the damask and wears the middle of the path most. The grain stays at a physical scale while whole symbols repeat to fit the length of the hall. Narrow runners in the shop, ward and theatre retain full contrast. A final walking test caught a cut through the ward crosses. Moving the print by one sixteenth of a repeat puts the cut between rows.

Each 2048 × 2048 colour plate shares existing normal, occlusion and roughness maps. The ironmonger also uses the metal channel. One extra material section serves the inlaid surfaces of an occupied storey. The existing entry mat and aisle meshes keep their dimensions and triangle counts. These eight designs follow the room types across Vey. Special underground spaces and other floor geometry keep their own finishes.

## Reviewing the build

The Walk tab compares the same Windows executable with and without `-PlainRun`. The Hall tab compares eye-level views from Rill and Inlay. The Blender tab lets you compare three early finishes with the selected material. The movie combines eight two-second camera paths in real rooms, with a separate mix of StreetSong and 24 existing ElevenLabs sound cues. The render ran with game sound disabled. Dialogue was left alone.

The tour checks 16 street stops, eight rooms and four side streets. It compares room triangle counts, 399 wall records, sites and walker counts. The motion test uses `-HallCheck -InlayWalk` and checks the walkable area along a 1.24 m path inside each entrance. Each camera tilts for 48 frames. The review compares the editor and Windows images at frame 34 of each path. The reported pixel differences are mean absolute RGB channel differences on a scale of 0 to 255. Use these differences to check the transfer between builds. Judge the legibility of each design in motion. Coverage is limited to sampled rooms. The fixed-time captures cannot measure real-time frame rate.

The third editor tour logged two local HTTP client disconnects on port 8000. They are counted in the verification record. The Windows tests treat every logged error as a failure. At eye level the brass tread on the ironmonger’s existing raised strips still dominates the darker inlay. The theatre fans also soften toward the far wall. Both are clearer on the walk.

## Reproducing the checks

Restore the [project assets](../README.md) first. The Windows build scripts expect the local Unreal 5.9 toolchain. Use a fresh output directory. The capture tools require Python 3.11 or later and Pillow.

```powershell
./Tools/BuildWorkshop.ps1
./Tools/PackageInlay.ps1
python -B Tools/studio_inlay.py InlayLive --windows
python -B Tools/inlay_walk.py Plain --windows --plain
python -B Tools/inlay_walk.py Live --windows
```

`Tools/InlayBaseline.json` holds the room names, geometry counts, walker counts, wall hash and material hashes from the earlier runs. The first two scripts build the editor module and package the game. For normal play open `Builds/Inlay/Windows/Play Brine.cmd` or `Play Marl.cmd`. The camera scripts use isolated save directories and refuse to replace an existing run.

The print generator is `Tools/inlay_print.py`. To reproduce the studio comparison on the production machine, set `INLAY_TRIALS=1` and run `Tools/inlay_bench.py` in Blender. The Blender scene and the isolated preview importer depend on the local Sirocco source art. The archive contains the Unreal materials and textures needed for play. The complete historical comparison in `Tools/inlay_review.py` also uses retained preview captures, the local Rill build and the review mix from `Tools/inlay_sound.py`.
