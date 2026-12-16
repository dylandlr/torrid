# Umber | Eyes and speech

Open the [interactive study](../Previews/Umber/index.html#compare) to inspect Brine or Marl. Choose **Original concept** for a comparison with the painting or **Flax** for the previous Windows build. Move the divider with the mouse or keyboard. The portrait and close-up views all use the same pupil registration. Only uniform scale and translation are applied. Moving the divider exposes the actual differences in eyelid shape, gaze and lip contour.

[Play Brine](../Builds/Umber/Windows/Play%20Brine.cmd) or [play Marl](../Builds/Umber/Windows/Play%20Marl.cmd) from the Windows development build. The launchers select the optional Umber heads at Ash Stairs. Press **O** for portrait, hold **[** or **]** to orbit, and hold the right mouse button to inspect the eyes. **N**, **X** and **Z** trigger the three mine calls. Let the previous line finish before triggering another. [Controls](Umber.txt)

## What changed

- The upper and lower eye margins share a change in tilt. The 15 rings on each side taper back into the original face. Each of 755 lashes follows its attachment to an interpolated segment of the lid. Its tip relaxes during closure. The brow treatment lowers and softens the inner roots, adds direction changes to the individual hairs and pulls the temporal edge inward. Umber also reduces the inward gaze when looking away from the near inspection pose.
- The two existing 4096-square eye textures feed new iris and sclera materials. Each character has a separate iris tint. Pigment controls roughness and specular response. A one-sided cornea uses per-pixel translucency lighting and a Fresnel falloff. The earlier camera-relative emissive term is removed. The portrait lights remain the same as Flax. The Blender studio materials are a separate reference and cannot establish Unreal shader appearance.
- The mouth adjustment carries the upper and lower lip surfaces through the same deformation, including the returns inside the mouth. It adds fullness to Brine’s upper lip and lifts the free ends of his 654 moustache strips. Marl’s mouth narrows and the center of her lower lip is reshaped. Neither adjustment changes tooth geometry or replaces the 38 facial controls.
- [Flax](Flax.md) describes the underlying scalp, beard and clothing. Individual lash tubes and strand strips are modeled. The larger hair masses remain sculpted. Hair and jewelry follow the rig. Individual strands have no independent physics.

## Reviewing the output

[Art and both builds](../Previews/Umber/Study.png) compares native Windows pixels to uniformly scaled artwork. [Mouth poses](../Previews/Umber/Mouths.png) pairs neutral and speaking crops. [Profiles](../Previews/Umber/Profiles.png) shows ±42° in game. [Surface samples](../Previews/Umber/Surfaces.png) show actual maps before shader tint, compression and lighting. The source paintings and face atlases are 2048-square. The hero maps combine that artwork with registered and procedurally baked relief at 4096-square. The extra resolution cannot supply missing side views.

[Comparison film](../Previews/Umber/Comparison.mp4) puts Flax on the left and Umber on the right. [Brine](../Previews/Umber/Brine/Umber.mp4) and [Marl](../Previews/Umber/Marl/Umber.mp4) include the full 558-frame run with movement, reach and wardrobe changes. The clips use 1080p and 24 fixed simulation steps per second. Existing Fish Audio takes are mixed at the logged cues. Stills use separate 3840 × 2160 game captures. The films do not measure interactive frame rate or playback-device latency.

[Brine studio](../Previews/Umber/Brine/Studio.blend) and [Marl studio](../Previews/Umber/Marl/Studio.blend) contain the editable performance and use relative paths into this project. Keep the directory tree intact.

## Reproduction

1. Run Tools/umber.py in background Blender on the preserved Flax sources. Run Tools/sable_bind.py with `-- --umber` and Tools/kohl_validate.py with `-- Umber`. The former checks all 64 bone transforms against each body. The latter casts rays through the eye assembly, checks both angled blinks and verifies lash contact under isolated and combined poses.
2. Run Tools/kohl_stage.py with `-- Brine --umber --render` and `-- Marl --umber --render`. Run Tools/enamel_angles.py with `-- --umber` for oblique studio poses.
3. Use Tools/Build.ps1 Torrid and Tools/BuildWorkshop.ps1. Tools/ImportUmber.ps1 reads the Flax slots, adds the new eye graphs and imports both heads. Choose a new revision for changed geometry to keep import hashes valid. Tools/PackageUmber.ps1 -SkipBuild stages Windows.
4. Tools/CheckUmber.ps1 runs both characters through Portrait, Port, Starboard, Loupe, Collar and Film. Add -ReuseCaptures to regenerate the reports and review page assets from matching captures. The scripts use the project FFmpeg, Python, Node and Blender. Set BLENDER_EXE to override the local Blender executable.
5. [Audit](../Previews/Umber/Audit.json) checks texture dimensions, mip residency at four samples, pixel format, color space, import records, skeletal meshes, launchers, material slots, package hashes and voice files. [Material tests](../Previews/Umber/Surfaces.json) check normal lengths, roughness ranges and nonmetallic cloth and leather. [Frame checks](../Previews/Umber/Continuity.json) decode the recordings. [Facial replay](../Previews/Umber/Replay.json) applies the 38 logged curves to Blender geometry over 558 frames per character and ray-tests six combined poses. This reconstruction checks source deformation. The game captures show the rendered result.

