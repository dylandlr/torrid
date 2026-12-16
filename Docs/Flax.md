# Flax | Character fitting for Ash Stairs

[Open the comparison](../Previews/Flax/index.html#compare) or launch [Brine](../Builds/Flax/Windows/Play%20Brine.cmd) or [Marl](../Builds/Flax/Windows/Play%20Marl.cmd). These are optional player studies in the Windows development build. Keep the project tree intact to use the viewer and the Blender scenes.

## Inspect the characters

Press **O** for portrait. Hold **[** or **]** to swing the camera toward a profile and release to center it. The orbit is limited to 52 degrees and can shorten near walls. Hold the right mouse button to examine the eyes. **N** and **X** play the two mine calls. Wait for each to finish. Press **O** again and use **Z** while stationary to test the standing gesture. **F4** changes layers outside portrait mode and **F6** changes perspective. [Controls](Flax.txt)

The viewer opens the original fal artwork beside the Windows portrait. In Compare, drag the divider or use the arrow keys. The art view aligns pupil centers by translation and uniform scale. It leaves differences in head width, hairline, gaze and expression visible. Choose Silk to check the last adjustments, Enamel to see the full change in the groom and face, or Loom for an earlier fitting. Only the game comparisons have matching pose frames. Select images to open their originals.

- [Concepts and in-game portraits](../Previews/Flax/Concepts.png) show both original illustrations and the game silhouettes.
- [Silk and Flax](../Previews/Flax/Refinements.png) show native pixels of the beard, both brow treatments and pendant. [Profiles](../Previews/Flax/Profiles.png) use ±42 degrees in Unreal.
- [Surface study](../Previews/Flax/Surfaces.png) shows source texels before material tinting, lighting, compression or mip selection. [Native pixels](../Previews/Flax/Native.png) shows the actual in-game result. The article on [Loom](Loom.md) describes the garment and material construction.
- [Two-build performance](../Previews/Flax/Comparison.mp4) compares Enamel on the left with Flax on the right. The [Brine](../Previews/Flax/Brine/Flax.mp4) and [Marl](../Previews/Flax/Marl/Flax.mp4) recordings extend into locomotion, reaching and changing outfits. The 1080p films use 24 fixed simulation steps per second. The existing Fish Audio performances are mixed at the logged cues. These captures cannot establish real-time frame rate or audio latency.
- [Brine studio](../Previews/Flax/Brine/Studio.blend) and [Marl studio](../Previews/Flax/Marl/Studio.blend) contain separate editable 60 Hz performances. They link the production maps by relative path. The labeled Blender views use studio lighting.

## Geometry and material boundaries

| Geometry | Brine | Marl |
| --- | ---: | ---: |
| Head triangles in source export | 385,022 | 290,088 |
| Scalp strips added in Silk | 6,491 | 6,539 |
| Brow strands fitted | 1,325 | 2,145 |
| Upper and lower lashes | 381 | 374 |
| Closed scan gaps in Silk | 22 | 16 |
| Separate collar nap strands | 3,096 | 3,106 |
| Frayed ends | 274 | 264 |

[Silk](Silk.md) adjusted cheek, jaw, ear and lip planes, rebuilt missing skin and added swept strands, brow roots and jewelry. Flax draws the high brow surfaces into the forehead profile, reshapes Brine’s scar edge and varies the density of Marl’s brow. Brine’s beard keeps 6,403 strips. The 1,785 silver strips narrow from a median 0.250 mm to 0.128 mm. Another 2,160 secondary curls restore coverage. The first street test lost too much gray. [Beard shading](../Previews/Flax/Silver.png) compares both fittings with the painting and the original Flax result. M_Flax_Whisker decodes vertex pigment into linear color and remaps each channel x with 5.4x / (1 + 4.7x) before lighting. The beard remains a lit, rough, two-sided dielectric. The studio stills retain the original Blender shading. On Marl, 115 vertices of the photographed pendant move inside the ceramic drop. A brass stem connects the bail and cap. A dark section remains visible at the upper hoop.

The sources are 2048-square paintings and atlases from fal. The 4096-square maps combine projected color, procedural relief and baked surface structure. Cloth uses broken twill at 0.625 mm yarn spacing. The leather and twill materials tint their source maps at runtime. Geometry carries the raised nap, plies, binding and frayed edges. Eyelids, iris, stroma, cornea and tear edges have distinct treatments. The groom mixes painted hair masses, textured cards and individually modeled ribbons. The small fittings and new strand strips use vertex pigment and shader constants. They follow the fitted rig and expressions without independent strand or jewelry physics.

The forehead and gaze, ear shapes, locks of hair and some angular mouth corners still differ from the paintings. The hero maps cover the visible head and selected clothing. First-person hands, lower layers, footwear and the wider cast retain earlier assets. Keep the full-resolution residency policy specific to these two hero studies pending GPU profiling.

## Reproduce and check

1. Preserve the earlier assets and import receipts. From the project root run Blender in background mode with Tools/flax.py on both Silk heads. Follow with Tools/sable_bind.py using `-- --flax` and Tools/kohl_validate.py using `-- Flax`.
2. Run Tools/kohl_stage.py twice with `-- Brine --render --flax` and `-- Marl --render --flax`. Run Tools/enamel_angles.py with `-- --flax` for oblique expression checks.
3. Use Tools/Build.ps1 Torrid and Tools/BuildWorkshop.ps1, then Tools/ImportFlax.ps1. The importer uses Silk’s material slots and checks all 38 facial targets on the existing skeleton. Use a fresh revision name when changing an imported FBX. Tools/PackageFlax.ps1 -SkipBuild stages the launchers and controls in Builds/Flax/Windows.
4. Tools/CheckFlax.ps1 runs both characters in six modes each. Use -ReuseCaptures for review generation only. Retain prior captures and the matching binary. [Audit](../Previews/Flax/Audit.json) checks source fingerprints, import receipts, package contents, selected poses, voice files and 16 equipped 4096-square maps per character at frames 1, 60, 265 and 540. All 13 mip levels must be resident. The renderer chooses the sampled mip per pixel.
5. [Material checks](../Previews/Flax/Surfaces.json) cover six source normal maps and six masks. Each normal must be forward-facing with length error within the 8-bit RGB rounding bound. Roughness must have a nonconstant central range, and leather and cloth must be dielectric. [Continuity](../Previews/Flax/Continuity.json) checks decoded frame counts, empty frames, frozen runs and changed portrait regions. These checks establish data integrity. The artwork comparison remains visual.
