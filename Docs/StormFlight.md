# The storm cicadas

[Illustrated field guide](StormFlight.html) · [Watch the flight](../Previews/City/Flight.mp4) · [Play on Windows](../Builds/AshStairs/Windows/Play%20Ash%20Stairs.cmd) · [Previous dry season release](../Builds/Archive/DrySeason/Torrid-Ash-Stairs-Windows.zip)

## Encounter

Press **U** on foot outdoors at Kettle Mile and press **T** to use the loupe. Hold right mouse or left trigger to magnify the head and eyes. Press **T** again to release the camera. On a controller, click the right stick. The first patrol begins after about 5½ seconds near the roost. Two wardens fly in opposite directions along the tram line and ten smaller scouts follow in staggered pairs. The full circuit takes ten seconds. During the next quiet interval the wardens return to their brackets and the smaller bodies are hidden inside the roost.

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

* [The rigged cicada](Cicada/README.md): 56 bones, with clips for singing, unfolding and flying. It has no key and no spring. It drinks hot water and steam from the main. The body is 37.6 mm long, as before. Both the wardens and the scouts use the same model at different sizes. The loupe changes the camera.
* The earlier wind-up version stays in [Art/Flight](../Art/Flight/StormCicada.blend) for reference. The game no longer draws it.
* [Pressure roost GLB](../Art/Flight/Roost.glb) and [original reference](../Art/Flight/Roost.png). The 50,000-triangle mesh is 1.57 metres tall. [Unreal readback](../Saved/Logs/FlightVerify.log) recorded 80 position, normal and UV matches per section across four imported meshes and zero suspect tangents. The pressure gauge and iris are static fittings.
* [Clockwork sound](../Content/AudioSource/StormWings.wav). The [audio bake](../Tools/storm_audio.py) produces 10 seconds of 44.1 kHz stereo PCM. The in-game cue uses distance at launch and respects the game mute and dialogue checks. The review film uses 360 frames from the Windows executable at 30 fps, with the same isolated cue synchronized separately because the offscreen clock runs at a different speed.
* [Original illustration](../Art/Flight/Plate.png). The municipal field plate is an interpretation of the two game prop designs. The [film](../Previews/City/Flight.mp4) shows their in-engine appearance.

The original castings mark the two brackets and remain hidden. [The runtime rig](../Source/Torrid/StormRig.inl) draws one skinned mesh per automaton. One resting warden clings to the copper of the roost and sings. The other sits on the glass of its pressure gauge. It unfolds its wings as it leaves, beats them about ten times a second and folds them again when it lands. The mesh has four levels: 276,076 triangles for the loupe, then 39,700, 11,832 and 3,166. Targets in the gun test never use the first. Their wings are fuller and lit from inside there, because clear glass could not be seen at that distance. A shot one settles on its claws or its back and lets its wings sink. `-LacquerShots -DownShots` films each one on the ground and logs its height. Hidden cicadas do not animate. Only the two wardens cast shadows.

The flight follows a drawn path. Lift and airflow are not simulated. The [region controller](../Source/Torrid/StormRun.inl) handles the timer and the test camera.

## Sources and cost

The [fal job records](../Art/Flight/Receipts.json) include generation settings and original IDs. The pressure roost concept was estimated at $0.0635, the Rodin v2.5 reconstruction at $0.38 and the field plate at $0.0672. The sound endpoint listed $0.002 per second. Ten seconds at that rate brings the batch to approximately $0.53. Actual billing may differ. The earlier cicada was reused. The rebuild scripts run on local originals.

## Repeating the checks

The [test](../Tools/test_storm.py) checks both launches, the return to the bracket, visibility, the flying clip and scale during the flight, indoor transitions and audio loading at four stations. Its accelerated clock checks game states. It does not measure real-time performance. The filmed inspection covers Kettle Mile. The archive smoke test runs the same station checks again from the newly extracted game.

Use the [Windows build recipe](AshWindows.md) to import the native assets and run the full suite. [The package log](../Saved/Logs/ServiceRelease.log) and [the latest station log](../Saved/Logs/StormCheck.log) contain the results.
