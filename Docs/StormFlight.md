# The storm cicadas

[Illustrated field guide](StormFlight.html) · [Watch the flight](../Previews/City/Flight.mp4) · [Play on Windows](../Builds/AshStairs/Windows/Play%20Ash%20Stairs.cmd) · [Previous dry season release](../Builds/Archive/DrySeason/Torrid-Ash-Stairs-Windows.zip)

## Encounter

Press **U** on foot outdoors at Kettle Mile and press **T** to use the loupe. Hold right mouse or left trigger to magnify the gears. Press **T** again to release the camera. On a controller, click the right stick. The first patrol begins after about 5½ seconds near the roost. Two wardens fly in opposite directions along the tram line and ten smaller scouts follow in staggered pairs. The full circuit takes ten seconds. During the next quiet interval the wardens return to their brackets and the smaller bodies are hidden inside the roost.

Travel with **J**, the arrow keys and **E**. Press **U** again after arrival. The first wait varies by station from 5.5 to 7.06 seconds. The time between one landing and the next departure is 51–98 seconds spent within 24 metres of the roost. Leaving the area pauses the countdown while the block stays loaded. Entering an interior silences the flight. Returning outside restores the docked assembly. A newly streamed roost starts its own cycle.

| Station | First wait | Height above the centre of the hall floor |
| --- | ---: | ---: |
| Kettle Mile | 5.50 s | 6.81 m |
| Crane Orchard | 5.50 s | 11.39 m |
| Westing Yard | 6.67 s | 5.30 m |
| Tern Gardens | 7.06 s | 6.36 m |

These are ambient inspections. The story in the field guide explains the fitters’ practice of listening for steam leaks. There is no simulated leak, player alarm, weather trigger or combat response. The deterministic routes use the hall dimensions and vary wing rates, departure times, bank and altitude. The animation does not steer around moving vehicles, pedestrians or other automata. Occasional overlaps remain possible.

![The Kettle Mile wardens leaving their brackets](../Previews/Flight/Launch.png)

## Art and motion

* [Working clockwork rig](../Art/Service/Clockwork.blend) · [Slow motion in Blender](../Previews/City/Clockwork.mp4) · [Rebuild the study](../Tools/cicada_drive.py). [Unreal detail view](../Previews/Flight/Drive.png). The two wardens measure 80 mm across in the reference pose, with a 37.6 mm body. Scouts measure 66.4 to 76.7 mm across. Both types remain at insect scale throughout the flight. The loupe changes the camera.
* [Earlier wing-only GLB](../Art/Flight/StormCicada.glb) and [editable Blender file](../Art/Flight/StormCicada.blend). The two-second inspection cycle contains six wing beats. The GLB has a single animation containing both hinge tracks, three mesh sections and all three original 2048 × 2048 texture files. The Blender scene runs at 60 Hz. [Build and round-trip the source](../Tools/storm_rig.py).
* [Pressure roost GLB](../Art/Flight/Roost.glb) and [original reference](../Art/Flight/Roost.png). The 50,000-triangle mesh is 1.57 metres tall. [Unreal readback](../Saved/Logs/FlightVerify.log) recorded 80 position, normal and UV matches per section across four imported meshes and zero suspect tangents. The pressure gauge and iris are static fittings.
* [Clockwork sound](../Content/AudioSource/StormWings.wav). The [audio bake](../Tools/storm_audio.py) produces 10 seconds of 44.1 kHz stereo PCM. The in-game cue uses distance at launch and respects the game mute and dialogue checks. The review film uses 360 frames from the Windows executable at 30 fps, with the same isolated cue synchronized separately because the offscreen clock runs at a different speed.
* [Original illustration](../Art/Flight/Plate.png). The municipal field plate is an interpretation of the two game prop designs. The [film](../Previews/City/Flight.mp4) shows their in-engine appearance.

The original static meshes mark the two brackets and remain hidden. At rest and in flight [the runtime rig](../Source/Torrid/StormRig.inl) drives three rigid meshes per automaton. The common material stays attached to the original UVs. Each flying copy contains 50,627 triangles, including an overlap at each shoulder to hide the join. The fully deployed flock has 607,524 shell and wing triangles plus 26,832 for the twelve moving mechanisms before culling. At distances past 2.45 m the tiny additional parts are culled.

[The motor](../Source/Torrid/ClockDrive.inl) integrates angular velocity and spring charge with substeps no longer than 1/480 s. Docking winds the spring. A 24-tooth gear turns a 16-tooth pinion at −1.5 times its speed. A 1 mm eccentric and 4 mm rod set the 2 mm stroke of the crosshead. This drives both opposing wing angles and the two pushrods. [The visible mechanism](../Source/Torrid/ClockGeometry.inl) uses seven moving or fixed sections in addition to the body and wings. This is a constrained mechanical animation. Gear teeth, lift and airflow do not use contact or fluid simulation. The Blender study uses finer tooth profiles than the game. Only the two wardens cast dynamic shadows. Their existing light components move with the wing assemblies. The [region controller](../Source/Torrid/StormRun.inl) handles the timer and the test camera.

## Sources and cost

The [fal job records](../Art/Flight/Receipts.json) include generation settings and original IDs. The pressure roost concept was estimated at $0.0635, the Rodin v2.5 reconstruction at $0.38 and the field plate at $0.0672. The sound endpoint listed $0.002 per second. Ten seconds at that rate brings the batch to approximately $0.53. Actual billing may differ. The earlier cicada was reused. The rebuild scripts run on local originals.

## Repeating the checks

The [test](../Tools/test_storm.py) checks both launches, the return to the bracket, wing and shell visibility, crank geometry and scale during the flight, indoor transitions and audio loading at four stations. Its accelerated clock checks game states. It does not measure real-time performance. The filmed inspection covers Kettle Mile. The archive smoke test runs the same station checks again from the newly extracted game.

Use the [Windows build recipe](AshWindows.md) to import the native assets and run the full suite. [The package log](../Saved/Logs/ServiceRelease.log) and [the latest station log](../Saved/Logs/StormCheck.log) contain the results.
