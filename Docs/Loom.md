# The Loom

Brine and Marl are the two player studies in this pass. Open Previews/Loom/index.html to compare their original art, Livery and the Windows build. All frames come from the current game executable except the labelled Blender and concept views and the earlier Livery comparison. The previous actor camera was off-axis. The new portrait is frontal. Open an individual still to see the original uncropped frame.

## Play

Use Builds/Loom/Windows/Play Brine.cmd or Play Marl.cmd. Press O to see the face and outfit. Hold the right mouse button in that view for a closer lens. N and X play the two mine calls. Let each line finish. Press O again and Z while stationary to play the standing gesture. F4 changes the outfit outside the close-up. Use F6 for perspective, F7 to inspect and F3 to reach.

## How the look is built

- The original fal concepts and face atlases are 2048 pixels square. The 4096 bake projects registered forehead creases, pigment, lip color and beard detail onto the facial UVs and adds pore structure in tangent space. The source illustrations give no reliable side or rear information. Keep the original UVs, lids, teeth, corneas and jaw movement independent. Use the registered albedo score for projection debugging only.
- LoomFinish broadens the cheek planes and shortens the lower face. The original 38 expression shapes remain. New fine brows, beard and moustache strips follow the animated surface. The brow shafts are geometry, while the hair cards sample the tapered shafts in StrandMasks. These are not individually simulated hairs.
- The 4K stroma uses the original fal pigment and radial fiber breakup. The eye white uses the original vertex colors. The cornea remains translucent. Both characters use the same sclera shader. The cornea light follows its dome.
- Weft has a nominal 160 mm repeat, 256 yarns per axis and a 2/2 broken twill structure. Individual fiber relief is baked at yarn scale. The real raised nap, binding, frayed ends and twisted piping ride a separate weighted mesh. The leather UVs use a nominal 120 mm repeat. Upper layers follow the skeleton. Lower coat movement uses the previous drape solver.
- The character materials use BC7 sRGB base color, linear BC5 DirectX tangent normals and linear mask textures. Mask channels carry occlusion, roughness and metallic for hide, subsurface coverage in blue for skin, and opacity, roughness and pigment gain for hair. Cloth uses Unreal's cloth shading model. Brass uses conductor parameters.
- To avoid visible loading seams the currently equipped hero surfaces keep all 13 mip levels resident. This uses approximately 213 MiB for the 12 maps at BC7, BC5 and BC1 rates. The GPU still chooses an appropriate mip for the projected pixel footprint. Do not apply this memory policy to crowds. First-person hands, the hood, boots, underlayers and other characters still use earlier assets.
- The Blender studio scenes use relative paths into Art/Player/Loom. Preserve the project folder layout. The two saved studio performances use their own 60 Hz fitted animation and the embedded Fish Audio take. The in-game curves are driven by runtime performance timing.

## Verification and rebuilding

1. In Tools, loom_face.py, loom_weft.py, loom_grain.py, loom_strand.py and loom_stroma.py generate the material inputs. Archive old exports and use a fresh asset revision if changing imported geometry or texture hashes.
2. Use Blender background mode for loom_sculpt.py, loom_fibers.py, loom_coat.py and loom_bind.py. Run loom_stage.py with -- Brine --render and -- Marl --render separately. The bind check compares each character's 64 world bind matrices, checks weights and reads all expressions. Unreal can still report an incomplete FBX bind pose for the face. Inspect the blinking eyes and the moving jaw in game as well.
3. Use Tools/Build.ps1 Torrid, Tools/BuildWorkshop.ps1, Tools/ImportLoom.ps1, then Tools/PackageLoom.ps1 -SkipBuild. The final Brine head uses LoomBeard. Marl uses LoomFinish. The earlier Loom head is retained as an iteration.
4. Run python -B Tools/test_player_loom.py --edition Brine and repeat for Marl. Use --loupe and --collar separately for the other lenses, and --film for continuous 1080p recordings. Run sequentially. The automated offscreen runs use isolated user directories and a fixed 24 Hz simulation. Films align the existing Fish Audio WAVs to speech triggers. Audio device latency and real-time frame rate are outside this test.
5. Run python -B Tools/verify_loom.py and python -B Tools/loom_sheets.py. Archive review media and the test reports. The automation can recreate the temporary numbered frames.

