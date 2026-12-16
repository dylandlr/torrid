# Keeping the sculpt and the surface together

[Slide between captures](SurfaceReview.html) · [Open the Windows build](../Builds/AshStairs/Windows/Play%20Ash%20Stairs.cmd) · [Import checks](../Saved/Logs/NativeCheck.log) · [Packaged run](../Saved/Logs/AshPortable.log)

In Ash Stairs hold the right mouse button on foot to bring the view down to 24 degrees. Release to return. Start at Mira Lockley's and examine the staple repair on the pitcher. To the right, the green fountain at E. Linn & Sons shows the previous problem particularly well.

## What changed

The earlier conversion wrote colour, metallic and roughness samples to triangle corners. At runtime the city renderer selected a general material and generated new coordinates for each face. The green basin picked up a tread pattern from a metal plate. Thin lines between vertices disappeared. The source normal maps never reached the shader.

The twelve commissioned objects now use Unreal static mesh components attached to the streamed block. They move with the block when the world origin shifts, hide when a shop interior loads and retire with the block. Interiors use the same component path. The game checks the material assignment and reports a missing asset instead of quietly substituting a generic surface. Only the editor's explicit comparison mode can load the old prop rendering. The packaged build still uses the measured Blender row and the articulated inspector's separate formats.

| Stage | Acceptance check |
| --- | --- |
| Input | One opaque triangulated mesh and one material, a complete UV set, known sampler and texture layout, three embedded 2048 × 2048 PNGs. The current profile rejects unsupported conventions. |
| Blender | Preserve source files, extract embedded PNG payloads byte for byte, keep per-corner UVs and normals through coordinate conversion, fit uniformly in centimetres and check placement against old geometry. |
| Unreal | Full-precision UVs and high-precision tangent basis. Use sRGB BC7 for base colour, linear normal compression with a green-channel flip for DirectX, linear masks with green roughness and blue metallic. No extra projected city texture. |
| Mesh readback | Exact triangle count and fitted dimensions. Require all 80 sampled position, normal and UV tuples per mesh. Check tangent length and perpendicularity at every render vertex. Verify the material's four connected inputs and three textures after reopening and compiling. |
| In game | Capture all twelve objects with the old and new materials at matched positions in the editor, then retake the views in the Windows game. Check actual mesh names, triangle counts, assigned materials, visibility, image dimensions, visits, doors and zoom events. |
| Art review | Check seams, chipped edges, lettering, material response, silhouette, visible undersides and contacts in close-up and at walking distance. Differences between the editor and Windows catch packaging problems. They cannot decide whether the source is attractive. |

## Results for this set

All 960 sample matches and 534,739 final tangent tests passed. Two FBX import warnings led to direct inspection of the ferry pilot and workshop bell. Each initially had one zero tangent. Both now use Blender's exported tangents. The transient FBX import can still warn before the final mesh build. Reopening the saved assets returned zero suspect tangent vectors. The editor's CPU-readback warning concerns runtime conversion of a static mesh into procedural geometry. This game uses the cooked static meshes directly.

The original twelve files had 600,000 triangles. The saltbush retained 33,530 triangles attached to its root after detached fragments were removed. Each other mesh retained 50,000. This gives 583,530 triangles across the twelve distinct meshes. Repeated placements are separate instances. [Source identities](../Art/Commissions/Native/Verified.json) bind each object to the GLB and embedded texture hashes tested.

During the dry season check a passer-by covered the tail of the salt fish in one view. The two passes were running on different clocks. The comparison now advances the simulation by 1/60 second per frame in all three runs. This leaves pedestrians enabled and keeps the same acceptance limit. In the twelve matched views the largest per-image mean absolute RGB difference from the editor was 0.060 for the staged program and 0.056 for the extracted game, on a scale from 0 to 255. These numbers describe agreement between builds at the recorded angles. They do not compare the game to a particular Blender light rig.

In the earlier Water Line build, the largest mean absolute difference over twelve matching editor and staged Windows captures was 1.019 on the same 0–255 scale. The clean extraction measured 0.066 at worst. This comparison includes light, haze and pedestrians anywhere in the frame. The [camera review](SurfaceReview.html) is the visual check for the original details.

Before the district lighting pass, the greatest per-image mean absolute difference between matching editor and Windows views was 0.092 for the staged installation and 0.086 for the fresh extraction, in 8-bit RGB units. This measures agreement with the editor at these camera angles. It does not measure source quality.

The [conversion](../Tools/exhibit_native.py), [material importer](../Tools/import_native.py), [in-game camera pass](../Tools/test_ash_camera.py) and [capture comparison](../Tools/surface_proof.py) are local. Run the commands in [the Windows build notes](AshWindows.md). The divider starts on the original GLB in Blender and the Windows build. [Source cameras](../Tools/source_cameras.py) reproduce the review angles under neutral area lights. The saltbush is framed approximately because of its detached pieces. Previous and Native show the Unreal editor passes. The Windows build adds soft fill at the displays, scaled to the object and fixed to the scene. The game retains the warmer street lighting.

## Multiple materials and animated workers

[One litre short](Reeds.html) uses a separate [Blender surface reader](../Tools/reed_finishes.py) and [Unreal importer](../Tools/import_reeds.py). The reader captures linear colours, metallic, roughness, emission and the houses' texture remapping. The scene name is part of the material identity. The bench and the houses use different colours even when their slot names match. Keepers and Tools use the authored solid finishes. They have no individual painted wear maps yet.

The current building sources are Houses_V2.blend, SM_Orr_V2.fbx and SM_Reeds_V2.fbx. The revised exports use retessellated signs, full-precision UVs and Blender tangents. The earlier files remain available. Running the house generator with the extra arguments `-- --revised` stages a candidate in Saved/Houses/Revised. Use fresh IDs for changed assets and update the references in the importer, placement and test together.

Nib and Sedge use separate mechanical rigs. Sef Linn reuses the existing body and portrait with a new 50-bone rig. The face blend uses the third UV set. The blue mask channel carries metallic. Each active worker is attached to its room and retires with that room. The two handheld-sized items detach visually with scripted movement. The scale, bench, doors and façades are static. The visit has written dialogue and repeating work gestures. It has no new spoken lines, facial performance or independent daily schedules.

[Verification](../Saved/Logs/ReedsCheck.log) reopens the assets and tests shader compilation, material assignments, skeleton bindings and sequence lengths. [The game test](../Tools/test_reeds.py) exercises both entrances, lifts, item exchange and exit. It checks the centre of seven frames for warm and cool colours, which catches gray fallback surfaces on this set. The [motion study](../Tools/reed_motion.py) samples 432 frames from the packaged build. Review the footage for contacts, skin deformation and clipping as well as checking the logs.

## Limits and reuse

This is a repeatable profile for this class of static prop. The Blender fit table is in [exhibit_exchange.py](../Tools/exhibit_exchange.py). Give a new prop a new ID and choose its real-world measurements, pivot and orientation. Register a placement and review angle, then check the source, in-game and packaged views. The twelve-object gallery and the route assertions describe this particular set. A new set requires corresponding review fixtures.

A revised source under an existing identifier stops the importer to prevent a stale Unreal texture from passing unnoticed. Use a new revision ID and validate it before switching the placement. Keep the prior source until the comparison is approved. New features such as transparency, skinning, multiple material slots, additional UV sets or separate occlusion textures require a matching profile.

The bell's painted metal, the pale cutoff on the stump and the broad stone planes on the basalt come from the source art. The pitcher has an open underside hidden by its seat. Display models are fixed. They still need underside repairs where visible, surface work on the simpler source models, collision review and distance meshes before wide reuse. The original film predates this change. The eight older GLBs in Art/Figures each supply two WebP textures. Their material metadata identifies image 0 as base colour and image 1 as metallic and roughness. They have no normal map. The earlier figure exporter keeps UVs and uses both images, with a separate portrait projection for principal faces. This check covered source metadata and code only. Characters, architecture, hands and vehicles still require separate art reviews.
