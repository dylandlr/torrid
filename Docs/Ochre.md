# Ochre

Brine and Marl wear their Ash Stairs coats in the lift court. Brine has a weathered buckle, two hinge barrels and compass roses. Marl wears enamel badges with a short chain across the diagonal fastening.

## Play and compare

From Builds/Ochre/Windows, use Play Brine.cmd or Play Marl.cmd. The standard windows are 1920 × 1080. Play Brine 4K.cmd and Play Marl 4K.cmd request a 3840 × 2160 window at 100% screen percentage. Keep the game files together. The launchers select the new player model and clothing in the Ash Stairs development game.

Press O for the portrait. Hold [ or ] for either side and the right mouse button for the eye close-up. Hold the middle button in portrait mode for the collar. N, X and Z play the three performances. Let each line finish. Press O again to see the whole gesture. Use F6 to cycle views, F4 to change layers and F8 to hide the study. The unmodified launches of earlier releases keep their existing choices.

Open [the study](../Previews/Ochre/index.html) for original art, Windows stills, dialogue and Blender reference views. Compare lets you drag between the painted head and the game. Pick Sienna for matched frame comparisons including movement. The original illustration is aligned by a single scale and translation. Its perspective, expression and lighting differ from the game. The In motion tab lets you pause on a single frame, step forward and backward or jump to the spoken lines. Movement opens the 4K action stills. The comparison video puts Sienna on the left and Ochre on the right.

## Ochre changes

The eye opening and lash margin are shaped to follow the painted eyelid arc. The 4096 × 4096 moving lid atlas holds four independently fitted bands, each transitioning to the updated surrounding skin at its outer rows. The lip grooves are defined in bind space. The in-game light, iris pigment, costume, voiced lines and body animation remain consistent with Sienna.

Brine's hair sweeps across the crown in 2,210 long waves with 608 guides at the temples. On Marl, 720 ribbons follow the braid. A line of 24 scalp-colored strips and 308 short hairs marks her part. These changes reuse the existing hair topology. The underlying braid mass is still visible in profile.

The outer corners of Brine's eyelids sit 1.85 mm lower. Marl's sit 2.18 mm lower. The lash roots and tear film follow the moving margins. The [isolated blink study](../Saved/Ochre/Lids/BlinkComparison.mp4) shows the geometry change using the previous Blender materials, with Sienna at left and Ochre at right. Use the Windows close-ups for the final shading. Small shadows persist at the inner corners, and a test ray above Brine's left eye missed the underlying surface at rest.

## Inherited Sienna fitting

The revised head has a warmer skin balance, less glare across the forehead and a larger, darker pupil. Resting eyelids and gaze now sit higher on the iris during dialogue. The portrait light is broader. The brow hairs and beard are fitted in Blender. The sculpt includes new ear topology, fitted cartilage and jaw shaping. These edits build on the Patina head and coat. The revised eleven-link chain passed a bind-pose check for intersections with adjacent metal and the garment.

## Underlying models

- The two heads use their own pigment, tangent normal and occlusion / roughness / scatter maps. The paintings are existing 2048 × 2048 fal artwork. Ochre uses the earlier landmark fit and 4096 × 4096 Loom skin atlas plus rest-space pigment and newly computed microrelief. The texture size describes the baked output atlas. Pores, color mottling and weathering are authored detail. The shader uses Unreal subsurface shading and a coverage mask.
- The bind-space sculpt changes Brine’s cheeks and ear placement and Marl’s nose and jaw. It preserves the original eye rig and moves the jewelry with the ears. Inner lip surfaces are fitted to the enamel and beard. There are 38 expression controls per character.
- The preceding Patina pass added 3,793 individual tapered strands on Brine. Marl gained 4,006. They follow the head over sculpted hair volumes and the prior groom. There is no independent hair simulation.
- Each coat gains 9,300 modeled raised yarns and loops plus seam detail on its own skinned layer. The original braided piping and nap are retained. Thread punctures are modeled shallow relief. The leather and fabric underneath stay continuous. Both layers share the body pose and switch with the outer garment.
- The woven material uses a 16 cm tile with 256 yarn pitches, two-over-two crossings, reversed diagonals, crimp, variable tension and intermittent raised fibers. The leather has a separate grain and burnish response. A 12 cm brass tile provides abrasion, tarnish, metal coverage and roughness. Fitting colors are carried in the mesh. The metal fittings and chain move with the chest. The chain has no independent rigid body simulation.
- The voices are the existing Fish Audio takes. The video uses their logged game cue times. Both individual Ochre recordings are captured at 3840 × 2160. The Sienna comparison uses a 1920 × 1080 canvas. Capture uses fixed simulation steps, so the 24 fps playback does not measure hardware frame rate.

## Rendering and performance in the Windows build

The [native detail sheet](../Previews/Ochre/Native.png) crops the Windows captures without scaling. The [overall comparison](../Previews/Ochre/FromGlazeMatched.png) uses the same eye spacing for the illustration and the Glaze and Ochre views. In nine of ten rectangles, Ochre reduced the mean color difference relative to Glaze. The exception is Marl's lips, where the average channel difference increased from 1.83 to 2.51 levels out of 255. The [measurements](../Previews/Ochre/FromGlazeRegions.json) do not score likeness. The [motion check](../Previews/Ochre/Continuity.json) retains the wider mouth measurement and separately checks the exposed lip area because Brine's beard covers much of the surrounding rectangle.

The packaged game used 19 monitored maps per character, 22 distinct 4096 × 4096 maps across the pair. Each reported 13 resident levels at every checkpoint. The monitor covers the head, eyelids, iris, twill, leather and brass. Several other details, including individual fibers, rely on geometry and vertex colors.

The tests used the RTX 5070 and a Ryzen 5 9600X in this computer. Runs used offscreen rendering without sound, with Unreal's CSV profiler on the game thread. Measurements are frame times in milliseconds. Lower is faster.

| View | 1080p median | 1080p 95th percentile | 4K median | 4K 95th percentile |
| --- | ---: | ---: | ---: | ---: |
| Brine portrait | 3.57 | 4.06 | 8.40 | 9.17 |
| Marl portrait | 3.47 | 3.93 | 8.20 | 8.85 |
| Brine street | 3.24 | 3.93 | 7.79 | 8.44 |
| Marl street | 2.98 | 3.68 | 7.82 | 8.52 |

The [portrait test](../Previews/Ochre/PortraitTimes.json) samples 78 frames per run in two short intervals between screenshot requests. It uses 100% screen percentage with dynamic resolution off. The [street test](../Previews/Ochre/FrameTimes.json) measures 760 steady frames facing the shops on Kettle Mile. These figures cover two specific camera positions. Streaming, combat, crowds and long play sessions can change the result.

Run `python -B Tools/ochre_perf.py` and `python -B Tools/ochre_portrait_perf.py` separately with the GPU otherwise idle. The early startup CSV profiler returned 777003 on shutdown in diagnostic runs. The non-profiled control exited normally. Both scripts start profiling after startup using the console and process CSV on the game thread. Each requires a successful process exit and checks the resolution of the screenshots. All eight reported runs passed.

## Separate Blender studies

These studies are outside the Windows build. The [eye repair](../Saved/Ochre/Seam/BrineSeamComparison.mp4) addresses the small line near the bridge of Brine's nose and two gaps near the temples. See [test notes](../Saved/Ochre/Seam/Readme.md) for the residual crease and inconsistent edges. The [Brine](../Saved/Ochre/Crown/BrineCrown.blend) and [Marl](../Saved/Ochre/Crown/MarlCrown.blend) crown studies change the silver highlights and bring the braid forward. They require a separate Unreal evaluation.

## Reproduce the checks

From the project root run `./Tools/CheckOchre.ps1 -ReuseCaptures` to validate the packaged assets and existing evidence. Omit the switch to re-record both Windows performances and stills into the Ochre preview folder. Each pass uses a temporary user directory. This requires Blender 5.3, Python with the project dependencies, Node and the project FFmpeg binary.

The [audit](../Previews/Ochre/Audit.json) checks hashes, Unreal material slots, cooked inventory, live texture formats and full mip residency at four frames per camera. The [surface report](../Previews/Ochre/Surfaces.json) checks source normals and mask channels. The [facial replay](../Previews/Ochre/Replay.json) applies the Windows curve weights back to the authored shapes and checks eyelid and tooth visibility. The [continuity report](../Previews/Ochre/Continuity.json) decodes the recordings. These checks establish rendering and motion coverage. The [aligned portraits](../Previews/Ochre/Matched.png) use a single uniform scale based on eye spacing. The [region samples](../Previews/Ochre/Regions.json) compare mean display colors and highlight levels at those coordinates. These are sensitive to lighting and measure neither physical reflectance nor identity.

## Authoring

The editable scenes are Previews/Ochre/Brine/Studio.blend and Previews/Ochre/Marl/Studio.blend. Preserve relative paths to the project's Art directory. The rest sculpts and FBX files are in Art/Player/Ochre. Earlier Loom, Umber, Patina, Sienna and Iris assets are inputs. Keep them in place.

1. Run Tools/ochre_maps.py to bake local skin and lid outputs. The iris and fitted coat come from Sienna. The weave, leather, alloy and thread layer come from the Patina release.
2. Run ochre.py in Blender background mode. Then run sable_bind.py with `-- --ochre` and kohl_validate.py with `-- Ochre`.
3. Use kohl_stage.py with `-- Brine --render --ochre` and repeat for Marl. Run enamel_angles.py with `-- --ochre`.
4. ImportOchre.ps1 loads the FBX files and textures on the original animation skeleton. Keep changed meshes and textures under new release names so the existing reference remains usable.
5. PackageOchre.ps1 builds the Windows development game. Reserve a separate stage for a future revision.
