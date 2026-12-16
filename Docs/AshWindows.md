# Ash Stairs for Windows

[Run the visit](../Builds/AshStairs/Windows/Play%20Ash%20Stairs.cmd) · [Open the local field guide](../Builds/AshStairs/Windows/Five%20Readings.html) · [Windows ZIP](../Builds/Torrid-Ash-Stairs-Windows.zip) · [SHA-256](../Builds/Torrid-Ash-Stairs-Windows.sha256)

December 15, 2026 · Unreal Engine 5.9 · Win64 Development · Keyboard and mouse

[Compare all twelve props](SurfaceReview.html) · [Blender and Unreal import checks](SurfacePipeline.md)

## Service rounds

[Review concepts beside captures](Automata.html) · [Watch four exchanges](../Previews/City/Service.mp4) · [Machines, controls and testing](ServiceRounds.md) · [City production plan](CityProduction.md)

Press **K** on foot to locate the rain heron, brass gleaner or parcel owl. Press **G** near a machine to request priority. The inspection mole serves the four underground levels.

## Storm cicadas

[Read the field guide](StormFlight.html) · [Watch the flight](../Previews/City/Flight.mp4) · [Rig, sources and encounters](StormFlight.md)

Press **U** outdoors at Kettle Mile, press **T** for the loupe and wait about six seconds. Hold right mouse to see the gears. The same machines fly over Crane Orchard, Westing Yard and Tern Gardens. The two wardens lead ten scouts and return. The program uses timed circuits near the tram halls. The warning system described in the guide belongs to the story.

## The dry season

[Material library](Sirocco.html) · [Four street meetings](../Previews/City/Meetings.mp4) · [Source and build notes](Sirocco.md)

The project gallery compares 38 views with the Water Line release. The extracted installation includes the current 28 city views, two silent street clips, a Blender study and two in-game recordings with sound. An older save inside a remodeled commercial floor can return you to the room entrance if the stored position is blocked.

## Along the water line

[Browse the district guide and comparisons](Districts.html) · [Watch five walks in the game](../Previews/City/Walk.mp4)

Press **U** outdoors on foot to face the nearest tram hall. Press **J**, choose a district with the arrow keys and confirm with **E**. Use **U** again after arriving. Try the copper bells in The Rushes, the pipe trestles in Cold Foundry and the cloth roofs at The Nine Courts. The Salt Apron is outside the built-up area. The extracted folder includes a version of **Districts.html** with just the 28 current city views, the 20-second walk and 16 seconds of street meetings.

![The Rushes](../Previews/City/Hall02.png)

[See the return tank before and after](Districts.html#tank) · [Compare the assay room](Districts.html#assay) · [Watch the shop workers](../Previews/Reeds/Keepers.mp4)

The street generator now fits compact houses, shops and hotels into vacant roadside plots after placing the original addresses. Each of the 15 urban stops has a covered exchange, with shorter spans on selected streets. All eight building uses have new entrance treatments. Interiors use separate rooms and glazed relief windows. The ground-floor test samples one entrance of each kind. Individual addresses still need a full survey. Fittings, hanging cloth, rails and the goods in the windows are scenery. The rails mark each hall and stop at its ends. Travel still uses the map.

### District sample

At each stop the camera test records all blocks the game currently holds, including the simplified buildings in the distance. Neighboring stops can share blocks. Counting the extra addresses in these samples gives 18 to 62 infill lots per load. The undeveloped salt shelf has no buildings on the test route itself.

| Arrival | Loaded blocks | Total building lots | Of which infill | Close blocks |
| --- | ---: | ---: | ---: | ---: |
| Kettle Mile | 113 | 1,477 | 50 | 5 |
| The Rushes | 113 | 1,534 | 46 | 7 |
| Cold Foundry | 116 | 1,429 | 59 | 7 |
| The Nine Courts | 118 | 1,675 | 46 | 8 |
| Kiln Bank | 111 | 1,625 | 62 | 8 |

[Full camera log summary](../Previews/City/City.json) lists stop index, name, loaded blocks, lots, infill, close blocks and triangle count. Each pedestrian entry gives the stop index, assigned routes and visibility flag of the first resident. The test verifies route assignment and checks one mesh. It cannot guarantee that a particular walker is in view.

## One litre short

Press **6** outdoors to reach Orr & Finch. Enter with **E**. Move toward the scale and press **E** again to take the claim. Go outside with **C**. The next door to the right is Nine Reeds, also on **Y** outdoors. Exchange the token for a pressure phial at the test bench and return it to Nib. Both shops have lifts. This encounter lasts for the current visit.

[Review the workers and shop interiors](Reeds.html)

## First visit

Extract the whole ZIP to a writable location. Inside **Torrid**, double-click **Play Ash Stairs.cmd** to start in Kettle Mile. Use **WASD** and the mouse. Look for the white inspector in front of Mira Lockley's windows and hold **Q** to listen. The other four places are on the outdoor number keys **2** to **5**. Press **1** to return. Inspect the pear pip with **H**. Hold the right mouse button on foot to zoom in on a display. Enter a shop with **E**, press **E** at the lift, choose a level with the arrow keys and confirm with **E**. Return to the street with **C**.

The five readings last until you leave the visit. The original twelve exhibits are fixed scenery. To play the main story, open **Torrid.exe** directly. It retains the original presentation and save system. This build keeps the study arms and Ash Stairs route in the separate visit. The short film in the guide uses the earlier materials, a scripted editor camera and a separate soundtrack.

![Inspecting the pip in the Windows build](../Builds/AshStairs/Windows/Gallery/AshView_seed.jpg)

## Package

The 2,722,577,382-byte archive expands to 3,018,378,936 bytes in 132 files. Allow 7 GB for both copies plus working space. The packaged game has no editor, Blender or fal login requirement. The Windows prerequisites and graphics driver were already installed on the test PC. We have not tested a clean Windows installation.

The hand player samples the cooked skeleton tracks at 60 Hz because the editor's source tracks are stripped. The build includes the Workshop assets and basic shapes, plus three loose-format payloads in the archive for the street, inspector and its sound. The twelve commissioned objects are native static meshes. Their older per-vertex files are absent from the Windows build. The release script includes only runtime files and player materials. The archive passed CRC validation. The previous Greater Vey archive and its existing save matched their pre-build SHA-256 hashes.

## Reproduce the checks

Run these commands from the repository with UE 5.9, the project build tools and art inputs installed. Packaging recreates the separate Ash Stairs stage. The packaging script stops if the stage holds a player save. Keep player installations outside that stage.

```powershell
& 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe' -b --factory-startup --disable-autoexec --python-exit-code 1 -P Tools/exhibit_native.py
.\Tools\BuildWorkshop.ps1
.\Tools\ImportNative.ps1
.\Tools\ImportNative.ps1 -Verify
& 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe' -b --factory-startup --disable-autoexec --python-exit-code 1 -P Tools/reed_finishes.py
.\Tools\ImportReeds.ps1
.\Tools\ImportReeds.ps1 -Verify
python -B Tools/bake_sirocco.py
.\Tools\ImportSirocco.ps1
.\Tools\ImportSirocco.ps1 -Verify
& 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe' -b --factory-startup --disable-autoexec --python-exit-code 1 -P Tools/exhibit_native.py -- --cicada
.\Tools\ImportNative.ps1 -Cicada
.\Tools\ImportNative.ps1 -Cicada -Verify
& 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe' -b --factory-startup --disable-autoexec --python-exit-code 1 -P Tools/exhibit_native.py -- --flight
.\Tools\ImportNative.ps1 -Flight
.\Tools\ImportNative.ps1 -Flight -Verify
& 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe' -b --factory-startup --disable-autoexec --python-exit-code 1 -P Tools/storm_rig.py
python -B Tools/storm_audio.py
.\Tools\Build.ps1 -Target Torrid
.\Tools\PackageAsh.ps1 -SkipBuild
python -B Tools/test_ash_camera.py --reference
python -B Tools/test_ash_camera.py --details
python -B Tools/test_ash_camera.py --standalone Builds/AshStairs/Windows --audio --details
python -B Tools/test_reeds.py --standalone Builds/AshStairs/Windows
python -B Tools/reed_motion.py
python -B Tools/test_halls.py --standalone Builds/AshStairs/Windows
python -B Tools/street_motion.py
python -B Tools/street_motion.py --trades
python -B Tools/test_storm.py
python -B Tools/test_storm.py --film
python -B Tools/test_storm_guide.py --pictures
python -B Tools/test_sirocco.py
python -B Tools/test_sirocco_gallery.py --pictures
python -B Tools/districts.py
python -B Tools/test_districts.py --pictures
& 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe' -b --factory-startup --disable-autoexec --python-exit-code 1 -P Tools/source_cameras.py
python -B Tools/surface_proof.py *> Saved/Logs/StageDustSurfaces.log
python -B Tools/test_ash_guide.py --surfaces --pictures
python -B Tools/ash_release.py --smoke
python -B Tools/test_ash_guide.py --standalone Builds/AshStairs/Windows --pictures
python -B Tools/test_districts.py --standalone Builds/AshStairs/Windows --pictures
python -B Tools/test_storm_guide.py --standalone Builds/AshStairs/Windows
python -B Tools/profile_ash_windows.py
python -B Tools/surface_proof.py *> Saved/Logs/DustExtractProof.log
python -B Tools/test_sirocco_release.py
```

Run `python -B Tools/ash_release.py --test-only` to exercise an existing ZIP without replacing it. The camera pass writes test captures to Saved/AshStandaloneQA. The extracted story tests use a temporary installation. These checks exercise the audio mixer without a listening test. The engine logged a Windows WASAPI device despite the null-output flag. The earlier Ash Stairs film and its shop exterior stills come from the editor. The walking tour and street meetings come from the packaged game. The five location views, three room close-ups and in-game hand views in the portable guide come from the Windows build.

## Verified on this PC

The packaged program loaded the 15 regional material slots and the 50,000-triangle storm cicada. The earlier Court uses its own surface set. Both the stage and a freshly extracted ZIP passed the Ash Stairs camera and interaction checks. Eight further tests passed in the extracted copy. The local guide passed image loading, tab navigation and layout checks at 390 and 1440 pixels.

| Check | Observed coverage |
| --- | --- |
| Service rounds | Three assignments at each of 15 tram halls and one on each underground level. All 49 passed checks for moving parts, approach, named worker where present, and priority completion. |
| Storm cicadas | Two departures at each of four roosts, 12 automata per flight, return to dock, entry and exit during a patrol, wing audio and a 360-frame film at Kettle Mile |
| Along the water line | 16 stop arrivals, 8 ground floors and 4 side streets at 1600 × 900. All 15 urban stops assigned 22 pedestrian routes. The salt shelf assigned none. |
| One litre short | Two more entrances, eight floors, three playing character rigs, six static meshes, item exchange and return. Captured 16 views from the extracted build and checked seven for missing colour. |
| Ash Stairs | Three entrances and nine levels, five readings, 12 display assets and 11 clips with 51 tracks each. Captured 11 poses, eight scenes and 12 detail views at 1600 × 900. Verified the right-button zoom press and release. |
| Regional travel | Street, lift, save and restore, tram circuit, four caches and 24 material maps |
| Vehicles | Six cars and three boats, braking, steering, reverse, collision and resume |
| Shops | 24 returns, six cases, two crew benefits, two purchases and three charts |
| Waterways | Six bridges, six islands, six speakers, five signatures and two rulings |
| Upstairs | 19 rooms, 14 lifts, 12 verdicts and three trials |
| Copper | Scripted Copper scenario reached its completion marker |
| Street map | 361 path pairs and 18 houses |
| Resident routines | 95 stops across 18 interiors, 41,038 samples |

The checks exercise scripted routes on one PC. They leave open manual playtesting, audible balance, full game progression and performance in dense moving crowds.

## Service rounds timing and image checks

The [stationary starting view](../Saved/Logs/ServicePerf.log) at 1600 × 900 on this PC measured 4.08 ms median, 5.24 ms at the 95th percentile and 6.90 ms maximum over the last 450 of 600 frames. The prior [Storm Flight sample](../Saved/Logs/StormPerf.log) measured 3.05 ms median and 3.77 ms at the 95th percentile. The increase warrants a controlled comparison with and without the service rigs. Neither sample establishes performance in flight. The Kettle Mile load counted 1,577,106 triangles including the roost and docked wardens. The moving sections are separate components.

The [staged Windows check](../Saved/Logs/StageDustSurfaces.log) found a maximum mean absolute difference of 0.107 on the ferry pilot. The [extracted game](../Saved/Logs/DustExtractProof.log) reached 0.107 on the ferry pilot. Both compare twelve full editor frames on a scale of 0–255. [All eight story suites](../Saved/Logs/ServiceRelease.log) and the four-station test passed from a clean extraction.

## Prior dry season timing and image checks

The [Windows profile](../Saved/Logs/DustTiming.log) measured 600 frames after loading Kettle Mile at 1600 × 900 offscreen. The final 450 frames had a median of **3.53 ms**, a 95th percentile of **4.28 ms** and a maximum of **4.91 ms** on this PC. The camera was stationary. This single sample does not measure streaming during travel, driving or crowd movement. Kettle Mile had the largest triangle count reported by the generator among the 16 stop loads at 1,527,106. This includes static exhibits. The separate moving flight components are absent from the generator count.

[All eight scripted story tests](../Saved/Logs/ReleaseDust.log) passed from a fresh extraction. In that earlier build the editor and stage differed by at most 0.060 per image in mean absolute RGB units. The editor and extraction differed by at most 0.056. The comparison uses all pixels in twelve matching views on a 0–255 scale. The test clock runs at a fixed 60 steps per second so passers-by follow the same schedule. The regular game uses normal time.

## Previous district build timing

The post-load profile ran on the starting street at 1600 × 900 offscreen with the regular Ash Stairs launcher options. Of 600 frames, the last 450 measured 3.62 ms median, 4.48 ms at the 95th percentile and 5.31 ms maximum on this PC. The process exited successfully. This is a stationary view. Moving between blocks and turning quickly down a crowded street still need separate profiling. The new median is higher than the earlier sample below.

## Earlier native mesh timing before One litre short

The post-load test on this PC exited with code zero after 600 frames. On the same stationary street view at 1600 × 900, the last 450 frames had a median time of 2.52 ms, a 95th percentile of 3.24 ms and a maximum of 3.80 ms. The difference from the previous single run is small. This test omits movement, streaming and crowded scenes.

## Earlier frame timing before the native prop conversion

The normal launch flags ran with the automatic route and pose tests disabled. The launch without profiling returned zero. Unreal's boot-time CSV capture returned 777003 at shutdown in three attempts, even after writing the data. This is Unreal's crash-reporter failure code. The underlying fault remains undiagnosed. The repeatable test above starts the CSV capture after the map has loaded with `CsvProfile frames=600`. It collected all 600 frames and exited with code zero. The player launcher uses neither profiler.

On this Ryzen 5 9600X and GeForce RTX 5070, a stationary camera at the starting street rendered offscreen at 1600 × 900. Across the last 450 frames, Unreal reported 2.46 ms median frame time, 3.30 ms at the 95th percentile and 6.18 ms maximum. This short sample excludes loading and travel. It gives no guarantee of interactive frame rate during streaming. The salt flats and distant buildings still have visibly simpler geometry than the shop row. Additional profiling should cover driving, travel transitions and crowded interiors before increasing asset density.
