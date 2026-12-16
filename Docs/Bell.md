# The Bell Below

[Open the character review](../Previews/Bell/index.html) · [Watch the reel](../Previews/Bell/TheBellBelow.mp4) · [Measurements](../Previews/Bell/Audit.json)

A lift arrives at Ash Stairs without a passenger. Brine hears its signal, and Marl recognizes the three bells of a flooded mine. This is a performance study for the two playable development characters. The exchange has no quest or save consequences.

[Play as Brine](../Builds/Bell/Windows/Play%20Brine.cmd) or [play as Marl](../Builds/Bell/Windows/Play%20Marl.cmd). Move with WASD and hold Shift to sprint. Look down at the boots in first person. The older Weave build is separate.

| Input | Action |
|---|---|
| O | Open the unhooded close-up or return to the front camera |
| N | Play this character’s line. Repeat presses are ignored until the line ends |
| F6 | Switch between first person, rear and front. From a close-up, return to first person |
| F4 | Cycle the hood, open face and fitted thermal layer in a body view. The close-up keeps the face visible |
| F7 | Inspect the left palm |
| F3 | Rehearse a reach with the right hand |
| E | Reach for the active interaction |
| F8 | Toggle the development character preview |

## Voice and expression

Use Fish Audio for every new voice, including auditions and temporary dialogue. The project uses the authenticated fish-audio MCP connection in the Codex CLI. The [project rules](../AGENTS.md) and [batch utility](../Tools/fish_batch.py) cover the provider and the current credit limit. The two unused fal speech tests have been removed from the content tree. Neither is used to drive the rig. The [fal painting](../Art/Player/Weave/Acting.png) is an expression reference for artists. The review uses Unreal captures.

| Performer | Fish Audio preset | Model | Credits | Source | Editable rig |
|---|---|---|---:|---|---|
| Brine | Detective | s2.1-pro | 71 | [WAV](../Art/Player/Brine/Bell_Brine.wav) | [Blender](../Previews/Brine/Expression.blend) |
| Marl | Female | s2.1-pro | 82 | [WAV](../Art/Player/Marl/Bell_Marl.wav) | [Blender](../Previews/Marl/Expression.blend) |

The prior Sef takes used 251. This brings project reservations to 404 of 1,000 Fish credits. The voice briefs contain the exact preset IDs. Check the voice terms before public distribution. These choices are working casting decisions.

[Blender](../Tools/player_expression.py) subdivides around the eyes and mouth, cuts the rest lip seam and fits a recessed oral surface and upper teeth. It preserves the head texture coordinates and neck weights. Each face has thirteen editable shape keys. In the Blender file select the face, open Object Data Properties and move the shape key sliders. The individual heads retain the original body armature. The face can be opened independently of the costume.

The [Brine session](../Previews/Bell/Brine/Dialogue.blend) and [Marl session](../Previews/Bell/Marl/Dialogue.blend) include a camera, studio lighting, shape keys and the packed Fish Audio WAV. Play from frame one or scrub the marked vowels, closure and blink. The rig remains in its rest pose to isolate the face. The game layers neck and body motion separately. To regenerate both sessions, run Blender in background mode with [player_dialogue.py](../Tools/player_dialogue.py). The script reopens each file and checks every speech key against the runtime data.

[Unreal](../Source/Torrid/PlayerExpression.inl) drives the expressions after updating the body pose. Blinks, gaze shifts, brow tension, breath and neck turns layer over the recorded performance. The four speech curves use the Fish recording’s amplitude and hand-timed vowel and closure marks at 60 Hz. On the existing textured heads, gaze and blinking deform the surface. Eye globes, a tongue, a complete dental rig and facial capture remain future work. The thermal layer retains its original fixed head. The hood conceals the face.

## Body and garments

- [Joint correctives](../Source/Torrid/PlayerJoints.inl) share axial rotation, preserve elbow and knee volume and adjust kneepads. The [offline joint report](../Previews/JointQA.json) measures vertex rings on the actual skinned assets.
- [Foot placement](../Source/Torrid/PlayerGround.inl) samples each boot from heel to articulated toe against the borough’s road grade and pavement height. A two-bone solve preserves leg length, tilts the foot to local grade, moves the pelvis and releases stance through toe-off. Indoor contact uses the current flat floor. Loose props and arbitrary stair geometry require additional collision sources.
- [Live apron](../Source/Torrid/PlayerDrape.inl) adds a separate 5 × 4 particle grid per panel to the earlier Blender bake. The constraints cover edge lengths, shear, bending and contact with the moving thighs. The result drives the two existing flap bones. During a curb step the solver allows more rotation and up to 2.25 cm of local movement at the free end. Skin weights keep the belt anchored. The [numerical fixture](../Saved/ClothQA/LiveDrape.json) covers six frame rates per character. Residual penetration measures a sampled thigh proxy. It does not guarantee all rendered triangles remain clear. Coat sleeves still use skinning. Cloth self-contact and independent wrinkles are pending.

## Add another performance

Start with the [Weave character pipeline](Weave.md) and an imported edition with a textured head. Use a new edition for changed geometry. Set the six landmark coordinates in Cut.json to the eye center X, eye center Z, eye half-width, eye half-height, lip seam Z and mouth half-width in Blender centimetres. The key is `landmarks`. Place Speech.json beside Cut.json using the [Brine brief](../Art/Player/Brine/Speech.json) as a template. Name the new cue Bell_ followed by the edition name. The example below uses Sounder.

```powershell
.\Tools\BuildPerformance.ps1 -Edition Sounder -Stage Build
.\Tools\BuildPerformance.ps1 -Edition Sounder -Stage Import
python -B Tools/fish_batch.py Art/Player/Sounder/Speech.json
```

The last command only quotes. For an approved take, pass the approved batch cap in credits with `--spend`. Place Articulation.json beside the brief. Copy the markers object from [Brine’s performance](../Art/Player/Brine/BellPerformance.json) and retime each pair in seconds to the new audio. Use empty arrays for absent cues. The voice stage checks the Fish ledger against the original WAV and brief before converting to stereo PCM and packing the four animation channels.

```powershell
.\Tools\BuildPerformance.ps1 -Edition Sounder -Stage Voice
.\Tools\Build.ps1 Torrid
.\Tools\BuildWorkshop.ps1
.\Tools\PackageBell.ps1 -SkipBuild
```

The supplied shortcuts target Brine and Marl. Set the RiggerEdition argument to the new edition for another character. This is a development build. The performance layer is part of the opt-in city visit.

## Repeat the tests

```powershell
python -B Tools/test_player_joints.py
python -B Tools/test_player_drape.py
python -B Tools/test_player_bell.py --edition Brine
python -B Tools/test_player_bell.py --edition Marl
python -B Tools/test_player_bell.py --edition Brine --editor
python -B Tools/test_player_ground.py Saved/Logs/BellBrinePlay.log Saved/Logs/BellMarlPlay.log
python -B Tools/test_bell_release.py
```

The scripted runs use isolated profiles at a fixed 24 fps. Each records 348 frames. Editor parity covers Brine. The reel places the two original game-ready Fish recordings on their logged trigger frames because the offscreen captures run with sound disabled. No environmental mix is included. The numerical tests, not the fixed-step captures, cover different frame rates. No GPU performance claim is implied.
