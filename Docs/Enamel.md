# Enamel    /    Brine and Marl

[Review the characters](../Previews/Enamel/index.html) or launch Play Brine.cmd or Play Marl.cmd in Builds/Enamel/Windows. The two launchers open Ash Stairs in a development build of Torrid. Use O for the open-face portrait and hold the right mouse button to examine the eyes. N and X play separate calls. Let the first line end before the reply. Press O again, stand still and use Z for the full gesture. F6 changes the camera, F4 changes the outfit outside the close-up, F7 inspects a hand and F3 reaches.

## Reading the comparisons

- In **Compare**, drag the divider, or focus it and use the arrow keys. The left selector recalls Loom, Kohl or Sable. Each shot comes from a separate packaged Windows run with the same frame number. The shots have different lighting when the new portrait reflection is active.
- [Lip repair](../Previews/Enamel/Speech.png) compares Sable and Enamel with the same lighting. [Lighting](../Previews/Enamel/Light.png) compares the Enamel head against itself. The new secondary light only operates in portrait view. Use the -NoPortraitFill switch to disable it.
- [Surface details](../Previews/Enamel/Native.png) uses one source pixel for each output pixel. The 3840 × 2160 screenshots use the game renderer. The full frames remain in the Brine and Marl folders. Only the panels marked Blender show offline renders. The angled Blender views use a head held in bind space, with the second view testing a speech expression. The studio files link the production maps by relative path and contain 181 frames of editable performance at 60 Hz.
- [Comparison movie](../Previews/Enamel/Comparison.mp4) puts Loom on the left and Enamel on the right. The separate recordings include walking, sprinting, reaching and changing layers. The films use 24 fixed simulation steps per second, with the existing Fish Audio tracks mixed at the logged dialogue cues. They do not measure live frame rate, audio-device delay or streaming performance across the wider city.

## Surface and geometry changes

The source illustrations from fal are 2048 × 2048. The materials combine projected color with generated relief and geometry. The 4096² bakes add surface detail, but cannot recover unseen views of the original designs.

| Stage | Change | Check |
| --- | --- | --- |
| [Loom](Loom.md) | Skin pores, iris stroma, leather, strand masks, twill, separate weighted collar fibres | Keep the original rig and cloth solver |
| [Kohl](Kohl.md) | Shaped lid openings, 15 rings of 96 vertices per eye, tear lines, ducts and 755 individual lashes | Full blink from the front and ±35° in the sampled Blender poses |
| [Sable](Sable.md) | Adjusted gaze, sclera capillaries and 6,403 extra beard strands including 1,018 silver ones | No change to the body bind matrices |
| Enamel | Removed 171 triangles bridging Brine’s lips and 117 on Marl. Added shaped lip interiors, six rounded upper crowns for Brine and a recessed dental arch for Marl | Inspect speech, rest, rounded vowels and the angled studio renders |

The 16 maps used per character consist of skin, eyelid, wool and leather base color, normals and masks, two strand textures, iris color and sclera color. There are 19 distinct maps across the two players. The game uses BC7 sRGB color, BC5 tangent normals and linear mask compression. Skin uses subsurface shading, woven fabric uses Unreal cloth shading, and leather separates roughness and metal response. The collars have 3,096 and 3,106 modeled nap fibres, respectively. The smaller yarn relief is baked. Beard and lash geometry follows the moving mesh. These fibres do not have independent dynamics.

At these formats the full mip chains occupy about 288 MiB per equipped set before overhead. The close-up player materials keep all 13 levels resident. The renderer still selects a mip for each surface footprint. This setting would be expensive for a crowd. Earlier assets remain on hands, boots, hoods, underlayers and NPCs. The new materials apply to these two playable studies.

## Technical checks

[Audit](../Previews/Enamel/Audit.json) ties footage to the packaged executable, source hashes, Unreal imports and in-game texture samples. Each test drives 558 simulation frames and checks the rig, speech, facial channels, layer visibility, foot motion, drape, reach and camera changes. The residency records sample frames 1, 60 and 265. Each FBX was reimported independently into Blender and compared against the body’s 64 bind matrices. Unreal reported one incomplete bind pose for each head, followed by a valid bind pose with all 64 bones.

[Brine](../Previews/Kohl/Checks/EnamelBrine.png) and [Marl](../Previews/Kohl/Checks/EnamelMarl.png) show ray tests in the neutral rig. The eyelid margins deliberately overlap on full closure. Tiny gaps and opposing normals in the surrounding face scan remain visible in the diagnostic views. At close range the inner lip corners can look angular, and Marl has a small notch at the lower lip. The hair masses, ear detail, jaw silhouette and color response still differ from the paintings.

## Reproduction

1. Keep the prior stages, including their Unreal materials, and preserve the folder layout. Run Tools/enamel.py in background Blender on the Sable sources. Then run Tools/sable_bind.py with -- --enamel and Tools/kohl_validate.py with -- Enamel. These export checks use the local geometry. Use a fresh asset name when modifying a previously imported FBX because the import receipts pin the original hashes.
2. Run Tools/kohl_stage.py with -- Brine --enamel --render and -- Marl --enamel --render. Tools/enamel_angles.py creates the two extra angles for each character.
3. Build the game and editor with Tools/Build.ps1 Torrid and Tools/BuildWorkshop.ps1. Use Tools/ImportEnamel.ps1, then Tools/PackageEnamel.ps1 -SkipBuild on a fresh stage. Keep existing playthroughs separate.
4. Tools/CheckEnamel.ps1 runs the complete capture and review procedure. Add -ReuseCaptures to rebuild the sheets and comparison movie from completed runs. This requires the earlier captures, Blender scenes, Python, Node and the project FFmpeg binary. The viewer itself opens locally without a server.
