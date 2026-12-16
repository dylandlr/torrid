# Patina

Brine and Marl wear their Ash Stairs coats in the lift court. Brine has a weathered buckle, two hinge barrels and compass roses. Marl wears enamel badges with a short chain across the diagonal fastening.

## Play and compare

From Builds/Patina/Windows, use Play Brine.cmd or Play Marl.cmd. Keep the game files together. The launchers select the new player model and clothing in the Ash Stairs development game.

Press O for the portrait. Hold [ or ] for either side and the right mouse button for the eye close-up. N, X and Z play the three performances. Let each line finish. Press O again to see the whole gesture. Use F6 to cycle views, F4 to change layers and F8 to hide the study. The unmodified launches of earlier releases keep their existing choices.

Open [the study](../Previews/Patina/index.html) for original art, Windows stills, dialogue and Blender reference views. Compare lets you drag between the painted head and the game. Pick Glaze for matched frame comparisons including movement. The original illustration is aligned by a single scale and translation. Its perspective, expression and lighting differ from the game. The comparison video puts Glaze on the left and Patina on the right.

## What changed

- The two heads use their own pigment, tangent normal and occlusion / roughness / scatter maps. The paintings are existing 2048 × 2048 fal artwork. Patina uses the earlier landmark fit and 4096 × 4096 Loom skin atlas plus rest-space pigment and newly computed microrelief. The texture size describes the output atlas, not the resolution of a skin scan. Pores, color mottling and weathering are authored detail. The shader uses Unreal subsurface shading and a coverage mask.
- The bind-space sculpt changes Brine’s cheeks and ear placement and Marl’s nose and jaw. It preserves the original eye rig and moves the jewelry with the ears. Inner lip surfaces are fitted to the enamel and beard. There are 38 expression controls per character.
- Brine gained 3,793 individual tapered strands. Marl gained 4,006. They follow the head over sculpted hair volumes and the prior groom. There is no independent hair simulation.
- Each coat gains 9,300 modeled raised yarns and loops plus seam detail on its own skinned layer. The original braided piping and nap are retained. Thread punctures are modeled shallow relief. The leather and fabric underneath stay continuous. Both layers share the body pose and switch with the outer garment.
- The woven material uses a 16 cm tile with 256 yarn pitches, two-over-two crossings, reversed diagonals, crimp, variable tension and intermittent raised fibers. The leather has a separate grain and burnish response. A 12 cm brass tile provides abrasion, tarnish, metal coverage and roughness. Fitting colors are carried in the mesh. The metal fittings and chain move with the chest. The chain has no independent rigid body simulation.
- The voices are the existing Fish Audio takes. The video uses their logged game cue times. Capture uses fixed simulation steps, so the 24 fps playback does not measure hardware frame rate.

## Reproduce the checks

From the project root run `./Tools/CheckPatina.ps1 -ReuseCaptures` to validate the packaged assets and existing evidence. Omit the switch to re-record both Windows performances and stills into the Patina preview folder. Each pass uses a temporary user directory. This requires Blender 5.3, Python with the project dependencies, Node and the project FFmpeg binary.

The [audit](../Previews/Patina/Audit.json) checks hashes, Unreal material slots, cooked inventory, live texture formats and full mip residency at four frames per camera. The [surface report](../Previews/Patina/Surfaces.json) checks source normals and mask channels. The [facial replay](../Previews/Patina/Replay.json) applies the Windows curve weights back to the authored shapes and checks eyelid and tooth visibility. The [continuity report](../Previews/Patina/Continuity.json) decodes the recordings. These checks establish rendering and motion coverage. The [aligned portraits](../Previews/Patina/Matched.png) use a single uniform scale based on eye spacing. The [region samples](../Previews/Patina/Regions.json) compare mean display colors and highlight levels at those coordinates. These are sensitive to lighting and measure neither physical reflectance nor identity.

## Authoring

The editable scenes are Previews/Patina/Brine/Studio.blend and Previews/Patina/Marl/Studio.blend. Preserve relative paths to the project's Art directory. The rest sculpts and FBX files are in Art/Player/Patina. Earlier Loom, Umber and Iris assets are inputs. Keep them in place.

1. Generate surfaces with patina_maps.py, patina_textiles.py and patina_grain.py. All run under standard Python from Tools.
2. In Blender background mode run patina.py, patina_coat.py and patina_thread.py. Then run sable_bind.py with `-- --patina --tailored` and kohl_validate.py with `-- Patina`.
3. Use kohl_stage.py with `-- Brine --render --patina` and repeat for Marl. Run enamel_angles.py with `-- --patina`.
4. The Unreal import entry points are ImportPatina.ps1 for the heads and ImportPatinaCoat.ps1 for the garments. Both use patina_ue.py. For changed FBX files or textures, use a fresh release namespace. The importer checks previous receipts to guard against silently reusing an obsolete asset.
5. PackagePatina.ps1 stages the game. Use a separate stage for a future revision. Retain the earlier Windows packages and reference captures for comparisons.
