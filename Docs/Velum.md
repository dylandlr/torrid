# Nine Reeds

[Compare both players](../Previews/Studio/Velum.html) · [1080p hands](Velum/Full.mp4) · [Windows courier](Velum/Relay.mp4) · [Blender walk](Velum/Listener.mp4)

## Where to play

In the local Relay Windows build use Play Brine or Play Marl. In first person, F7 raises and turns the hand. H holds a seed, Q listens and E reaches. The earlier local Velum package has the hand and voice changes. Relay adds the working pressure bench.

In the development city press 6 to approach Orr & Finch. Enter and collect a numbered claim from Nib. Y approaches Nine Reeds from the street. Inside, the blue courier travels toward Sedge when a claim is outstanding. Exchange the claim at the counter for the sealed phial. The mechanism reverses, and the phial travels back to Nib with the player. The courier is a visual indicator. It does not delay the interaction or change the saved claim.

## What the hand tests found

The imported Ember pair uses the supplied Hand R color, tangent normal and roughness textures. The earlier version also showed 13 of 13 resident levels on all three 4096-square maps in the editor. That rules out missing texture levels in those samples. A resident top level does not mean a shader samples it at every distance. On the old inspection, the back of the hand was almost edge-on. Disabling temporal antialiasing, depth of field and motion blur in a diagnostic run exposed more aliasing and left the pose unchanged. The city settings stay in place.

Velum lifts the inspection around the wrist in two stages. The fingers and independent cuff keep their authored relationship. A low-pass response eases out if another action interrupts the inspection. The same 51-bone pair fits both players. F7 changes the view of the hand. The seed is the more useful fixed-pose comparison for the cuff.

The old leather and brass used vertex color and scalar surface properties. The new slots use the selected character's Patina leather and brass with base color, normal, occlusion, roughness and metal data. Cloth trim, wood and enamel retain their original 1024-square surfaces. The first-person hands and cuffs renew their streaming requests while in view. The test runs check the full mip chain and gamma flags at frames 96, 126 and 464.

The game has warmer lighting than the studio. The fitted knuckles and nails still differ from the original undressed hand. Two steeper Blender turns at 79 and 87 degrees increased overlap without resolving the nail contrast. The comparison page preserves the selected 60-degree pitch and 27-degree yaw magnitude. The white Blender cuff is a fit reference. Its surface is evaluated in Unreal.

## Reproduce the checks

Restore the project assets as described in the [project instructions](../README.md). Build the editor module and use `Tools/PackageInlay.ps1 -Edition Relay` for a fresh Windows destination. Never stage over a prior package. These review commands use isolated directories under Saved/Studio/Velum. Each run needs a fresh name. Use the same executable for both sides on a new checkout.

```powershell
python -B Tools/velum_capture.py BrineControl --windows --relay --control
python -B Tools/velum_capture.py BrineLive --windows --relay
python -B Tools/velum_capture.py MarlControl --windows --relay --control --marl
python -B Tools/velum_capture.py MarlLive --windows --relay --marl
python -B Tools/velum_capture.py BrineHD --windows --relay --hd
python -B Tools/velum_capture.py MarlRelay --windows --relay --marl
python -B Tools/relay_shop.py Relay
python -B Tools/relay_review.py
python -B Tools/relay_review.py --hands
```

The archived 720p comparison uses separate Oriel and Velum Windows builds. The `--control` switch uses the previous placement and cuff slots via `-LegacyFocus`. The editor and packaged game have separate comparison baselines because cloth impulses differ slightly across targets. Each run checks all 480 frames and the 80 recorded input and clothing samples. [Velum results](Velum/Checks.json) · [Relay results](Velum/Relay.json).

## Building the Listener

The original reference and mesh used the project's Nano Banana 3 and Rodin 2.5 vehicle workflow. The optional [Listener archive](https://github.com/dylandlr/torrid/releases/download/velum-1/Torrid-Listener.zip) includes the concept, source GLB, animated GLB and contact reports. Check the [archive digest](https://github.com/dylandlr/torrid/releases/download/velum-1/Listener.json) and extract under the project root. The game loads seven native Unreal assets from the regular manifest. The GLBs are for editing.

Run the following Blender scripts in order with factory settings and automatic Python execution disabled. They are specific to the checked casting. For a different body, measure new pivot positions before reusing the solver.

1. `Tools/listener_probe.py` renders three elevations to inspect the feet and body.
2. `Tools/listener_rig.py` creates a 19-bone rig, solves alternating tripods and writes the authoring scene and GLB. Each stride lasts one second and advances 28 cm at source scale.
3. `Tools/listener_check.py` reimports the GLB at 30 Hz. It checks the sole vertices over 90 planted intervals, the lift of the swinging feet and the three embedded textures. Use `python -B Tools/velum_review.py --listener` to encode the loop.
4. `Tools/listener_export.py` converts metres to centimetres. It removes forward travel from the root, preserves vertical movement and extracts all three 2048-square PNGs from the casting.
5. `Tools/ImportListener.ps1` imports into a fresh destination. Use `-Verify` to recheck the installed material and skeleton. The character material uses BC7 color, a green-flipped normal and linear roughness and metal channels.
6. In game the rail drives the cycle from distance, so the animation stops with the mechanism and runs backward on return. The scale is 0.245. Seven revolutions cover 48.02 cm. [Packaged shoe check](Velum/Footfall.json) measures the middle right shoe during the interior of its stance. The packaged run measured 34 consecutive mid-stance frame pairs with less than 0.025 mm of movement per pair. Blender tests all six feet separately. The key and dial are fixed details on the moving chassis.

## Audio

Sef has three short Fish Audio queue calls. The current line yields to the claim dialogue. The shop test runs without an audio device and checks the first cue and subsequent quest dialogue in the log. It does not measure the mix. The takes are in the release as stereo PCM. The raw provider data stays local. These ambient calls do not have bespoke facial animation. Existing speech, music and ElevenLabs effects are unchanged.
