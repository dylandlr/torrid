# An editor walk on Kettle Mile

This is the original camera study and film. The current [Ash Stairs visit](AshStairs.html) includes an updated 4K atlas, three shops and an optional trail. Both local editor launchers share the updated skin material.

[Launch the study](../Play%20Hands%20Workshop.cmd) · [Watch the recorded pass](../Previews/HandCamera.mp4) · [Compare the Blender hands](../Previews/HandsRig.mp4) · [Compare Crick in Blender](../Previews/Crick.mp4)

This opt-in build runs the UE 5.9 game from the project. It uses the real Kettle Mile street, walking controls and current residents. The new paired hands follow the camera, and Crick is stationed at a pipe near the starting pavement. The three new storefronts remain a [separate Blender study](CityKits.md). The portable Windows game still uses the earlier art.

## How to visit

Run **Play Hands Workshop.cmd** from the project folder. The first startup can take several minutes while the editor prepares materials. Walk straight for about seven metres. Look down and slightly to the right for the white kettle and its service post. The shortcut uses the direct city visit, with a separate local user folder. Start a regular story file in [Play Torrid](../Play%20Torrid.cmd) for persistent case progress.

| Control | What to watch |
| --- | --- |
| WASD and Shift | The arms switch from rest to walk and run by measured camera speed. Stop and watch the wrists settle. |
| Hold Q, then release | The left palm opens. Look for a bead, then release to close the hand. |
| H | Bring up the pear pip and point at it. This is a repeatable gesture. It does not grant an item. |
| 7, 8 and 9 | Preview Still, Toll and Slip. The gestures have no effect on nearby residents or the case. |
| 0 | Preview the resting pose from the bell trial. |
| F8 | Toggle the arms for comparison. |
| M | Leave the city visit for the title. |

## What the test proves

The [automated capture](../Tools/hand_camera_film.py) sends movement, camera and gesture input events to the controller. It captures 276 consecutive frames at a fixed 24 Hz, checks the action mask against all 11 takes, then decodes the recording. The [input record](../Saved/Logs/HandMotionResult.log) shows the order and distance. The 11.5-second movie uses 1280 × 720 game frames and a separately mixed soundtrack made from existing city sounds and Crick's original loop. Fixed-step capture is useful for reviewing a transition. It does not establish a real-time frame rate or prove the in-game sound mix.

A second [camera test](../Tools/test_hand_camera.py) holds each take at a known time, checks texture fallback messages and reads 11 screenshots at 1600 × 900. [Seed inspection](../Previews/InGame_seed.jpg), [Listen](../Previews/InGame_listen_wait.jpg) and [walking](../Previews/InGame_walk.jpg) are examples. [The FBX and material readback](../Saved/Logs/ArmsCheck.log) independently checks saved slots, skeleton, clip durations and two 27 cm forearms.

## How it is built

The editor module registers [the preview](../Source/Torrid/HandStudy.inl) only with `-HandsStudy`. The [Blender rig](../Art/HandsRig.blend) has 71 authoring bones. One 51-bone deformation skeleton, ten material slots, a mesh and eleven animation sequences are stored under `/Game/Workshop/FirstPerson`. The editor reads the local animation track data at 60 Hz, blends between sampled bone poses, and shows the visible seed and bead from [287 sampled marker frames](../Source/Torrid/HandProps.inl). The seed is approximated by a flattened ellipsoid. The editor version has two 2048² detail maps for pore relief, cavity, roughness and warmth over vertex colour. The unique 4K palm and nail atlas, final retopology, full trade outfits and remaining 45 actions are part of [the hand plan](FirstPerson.md).

[Crick's assembly](../Source/Torrid/ClockworkStudy.inl) reads a [local study file](../Art/Crick.study) made by [the Blender exporter](../Tools/crick_exchange.py). Its 29 rigid groups include the stationary receiver and use 144 transform samples each. It uses the live court metal shader with projected grain and the artist colours, metalness and roughness. The [portable GLB](../Previews/Crick.glb) has its own embedded texture maps and excludes the pipe. The mechanical studio sound was decoded into an editor-only six-second loop. The art study has no collision or quest write path. A player can pass through the rig. It demonstrates the pose and timing at one stop. The route, testimony, supply logic and knock investigation remain proposed work in [Clockworks](Clockworks.md).

This review mode is confined to the editor build and expects a Windows installation of Unreal Engine 5.9 at the default path or `UE_ROOT`. It loads the uncooked study assets. Normal launch skips the preview hook. Test photos and the cache go under Saved, outside the game archive.

## Rebuild

Use [BuildWorkshop.ps1](../Tools/BuildWorkshop.ps1) to compile the project editor module without a large precompiled header. With a clean checkout and no imported workshop materials, import [Drought](../Tools/Workshop.ps1) first, then [the hands](../Tools/ArmsWorkshop.ps1). Both importers have a `-Verify` mode. They are intended to seed clean art folders. Reimport updated sources deliberately under a new version before replacing an edited asset.

```powershell
.\Tools\BuildWorkshop.ps1
python -B Tools/test_firstperson_plan.py
python -B Tools/crick_exchange.py
python -B Tools/test_hand_camera.py
python -B Tools/hand_camera_film.py
python -B Tools/workshop_sound.py
```

The last two commands replace the local review movie. Run only one camera test at a time and leave room for temporary frames and the editor cache.
