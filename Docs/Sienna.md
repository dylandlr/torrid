# Sienna

Brine and Marl wear their Ash Stairs coats in the lift court. Brine has a weathered buckle, two hinge barrels and compass roses. Marl wears enamel badges with a short chain across the diagonal fastening.

## Play and compare

From Builds/Sienna/Windows, use Play Brine.cmd or Play Marl.cmd. The standard windows are 1920 × 1080. Play Brine 4K.cmd and Play Marl 4K.cmd request a 3840 × 2160 window at 100% screen percentage. Keep the game files together. The launchers select the new player model and clothing in the Ash Stairs development game.

Press O for the portrait. Hold [ or ] for either side and the right mouse button for the eye close-up. Hold the middle button in portrait mode for the collar. N, X and Z play the three performances. Let each line finish. Press O again to see the whole gesture. Use F6 to cycle views, F4 to change layers and F8 to hide the study. The unmodified launches of earlier releases keep their existing choices.

Open [the study](../Previews/Sienna/index.html) for original art, Windows stills, dialogue and Blender reference views. Compare lets you drag between the painted head and the game. Pick Patina for matched frame comparisons including movement. The original illustration is aligned by a single scale and translation. Its perspective, expression and lighting differ from the game. The In motion tab lets you pause on a single frame, step forward and backward or jump to the spoken lines. Movement opens the 4K action stills. The comparison video puts Patina on the left and Sienna on the right.

## Sienna changes

The revised head has a warmer skin balance, less glare across the forehead and a larger, darker pupil. Resting eyelids and gaze now sit higher on the iris during dialogue. The portrait light is broader. The brow hairs and beard are fitted in Blender. The sculpt includes new ear topology, fitted cartilage and jaw shaping. These edits build on the Patina head and coat. The revised eleven-link chain passed a bind-pose check for intersections with adjacent metal and the garment.

## Underlying models

- The two heads use their own pigment, tangent normal and occlusion / roughness / scatter maps. The paintings are existing 2048 × 2048 fal artwork. Sienna uses the earlier landmark fit and 4096 × 4096 Loom skin atlas plus rest-space pigment and newly computed microrelief. The texture size describes the output atlas, not the resolution of a skin scan. Pores, color mottling and weathering are authored detail. The shader uses Unreal subsurface shading and a coverage mask.
- The bind-space sculpt changes Brine’s cheeks and ear placement and Marl’s nose and jaw. It preserves the original eye rig and moves the jewelry with the ears. Inner lip surfaces are fitted to the enamel and beard. There are 38 expression controls per character.
- The preceding Patina pass added 3,793 individual tapered strands on Brine. Marl gained 4,006. They follow the head over sculpted hair volumes and the prior groom. There is no independent hair simulation.
- Each coat gains 9,300 modeled raised yarns and loops plus seam detail on its own skinned layer. The original braided piping and nap are retained. Thread punctures are modeled shallow relief. The leather and fabric underneath stay continuous. Both layers share the body pose and switch with the outer garment.
- The woven material uses a 16 cm tile with 256 yarn pitches, two-over-two crossings, reversed diagonals, crimp, variable tension and intermittent raised fibers. The leather has a separate grain and burnish response. A 12 cm brass tile provides abrasion, tarnish, metal coverage and roughness. Fitting colors are carried in the mesh. The metal fittings and chain move with the chest. The chain has no independent rigid body simulation.
- The voices are the existing Fish Audio takes. The video uses their logged game cue times. Both individual Sienna recordings are captured at 3840 × 2160. The Patina comparison uses a 1920 × 1080 canvas. Capture uses fixed simulation steps, so the 24 fps playback does not measure hardware frame rate.

## Reproduce the checks

From the project root run `./Tools/CheckSienna.ps1 -ReuseCaptures` to validate the packaged assets and existing evidence. Omit the switch to re-record both Windows performances and stills into the Sienna preview folder. Each pass uses a temporary user directory. This requires Blender 5.3, Python with the project dependencies, Node and the project FFmpeg binary.

The [audit](../Previews/Sienna/Audit.json) checks hashes, Unreal material slots, cooked inventory, live texture formats and full mip residency at four frames per camera. The [surface report](../Previews/Sienna/Surfaces.json) checks source normals and mask channels. The [facial replay](../Previews/Sienna/Replay.json) applies the Windows curve weights back to the authored shapes and checks eyelid and tooth visibility. The [continuity report](../Previews/Sienna/Continuity.json) decodes the recordings. These checks establish rendering and motion coverage. The [aligned portraits](../Previews/Sienna/Matched.png) use a single uniform scale based on eye spacing. The [region samples](../Previews/Sienna/Regions.json) compare mean display colors and highlight levels at those coordinates. These are sensitive to lighting and measure neither physical reflectance nor identity.

## Authoring

The editable scenes are Previews/Sienna/Brine/Studio.blend and Previews/Sienna/Marl/Studio.blend. Preserve relative paths to the project's Art directory. The rest sculpts and FBX files are in Art/Player/Sienna. Earlier Loom, Umber, Patina and Iris assets are inputs. Keep them in place.

1. Run Tools/sienna_maps.py to bake local skin and iris outputs. The weave, leather, alloy and thread layer come from the Patina release.
2. Run sienna.py and sienna_coat.py in Blender background mode. Then run sable_bind.py with `-- --sienna` and kohl_validate.py with `-- Sienna`.
3. Use kohl_stage.py with `-- Brine --render --sienna` and repeat for Marl. Run enamel_angles.py with `-- --sienna`.
4. ImportSienna.ps1 loads the FBX files and textures on the original animation skeleton. Keep changed meshes and textures under new release names so the existing reference remains usable.
5. PackageSienna.ps1 builds the Windows development game. Reserve a separate stage for a future revision.
