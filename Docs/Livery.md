# Two Short Knocks

This character study runs in Ash Stairs. Brine and Marl are separate playable choices in Builds/Livery/Windows. The review intercuts separate playthroughs. There is no interactive lamp transfer or new campaign quest in this build.

## Review

Press O to reveal the head and outerwear, N for the opening line and X for the reply. Allow each take to finish. Press O again to see the front of the body, then Z for the new performance. Movement and hand interactions can interrupt the body gesture while the line finishes. F6 changes perspective and F4 cycles layers. The fitted outer layer accompanies the open-faced outfit.

The review at Previews/Livery/index.html has the six-line scene, full gameplay runs, an Iris comparison, matched stills and studio portraits. The in-game captures are 1600 × 900 at 24 simulation frames per second. The test uses offscreen output with no sound device. The video edit places the Fish Audio WAVs at the speech events logged by Unreal. This measures cue timing and excludes sound-device latency. The Blender performances use the three-second gesture with authored facial accents. Dialogue.blend contains all three takes for that character with the sampled in-game facial curves.

## Production choices

- Tools/player_retopo.py repairs split vertices along UV boundaries and refines the existing triangular face locally. It blends the orbital transition, transfers motion from the cheek and brow and removes collapsed faces. Tools/player_chin.py lines the opening under Brine's jaw with inset geometry that follows his speech. The original facial UVs are retained. This is a local repair on a scan-derived asset. A new all-quad facial cage remains future work.
- Tools/player_groom.py fits rows of individually tapered hair cards, flyaways and facial hair over the existing sculpt. The two models keep different hair direction, density and color. The 2K fal atlas provides the opacity mask. The hair follows the head. It has no strand physics. Extreme side views can expose small mismatches under the beard.
- Tools/player_layers.py constructs an independently skinned garment over the base clothing. Brine's ochre cape and Marl's pleated wrap each have separate cloth, leather, brass and thread slots. The dye multiplies the fal herringbone tile. The yoke and collar follow the upper body, while the original lower coat retains the runtime drape solver. Free upper-cloth simulation remains future work.
- Tools/player_signal.py builds a 181-key, 60 Hz action for each existing 64-bone body. It plans the wrist trajectory and finger closure, distributes forearm twist, rotates the torso and solves the leg chain with both ankle targets fixed. Unreal blends the performance into movement and adds acceleration and cornering response. The two lines and listening marks are under Art/Player in Signal.json and SignalPerformance.json for each character.
- Retain a blend when matched before and after views improve the silhouette, shading and movement. Inspect open and closed eyes, brow motion, profile, lifted arms and back view. Avoid blurring hard garment edges, metalwork and lash lines. Keep moving layers independent when fusing them would restrict motion.

## Reproduction

1. With the supplied receipts and media, run python -B Tools/player_voice.py --signal. This step is local. Never rerun the paid Fish batch for a rebuild.
2. Use Blender background mode on Tools/player_layers.py, Tools/player_livery.py and Tools/player_signal.py. Tools/livery_stage.py combines the layers, the new body action and the Fish take. Existing exports are ready to import. Import receipts pin the FBX hashes. Use new asset names for changed revisions.
3. Run Tools/Build.ps1 Torrid and Tools/BuildWorkshop.ps1. Run Tools/ImportLivery.ps1 followed by Tools/PackageLivery.ps1 -SkipBuild. UE reports incomplete FBX bind poses on the morph meshes. Check the fitted head during speech, head turns, reach and locomotion. Garment bind transforms are checked against the original Mantle.
4. Run python -B Tools/test_player_livery.py --editor --edition Brine, then separate packaged tests with --edition Brine and --edition Marl. Run them sequentially to limit pagefile pressure. The test writes one numbered PNG per frame under a dedicated Saved/Livery directory. The editor and packaged checks cover four views, all three outfits, the calls, the extended body pose, the reach, gait, step, acceleration and turn.
5. Use Blender on Tools/livery_dialogue.py to bake the facial tracks. Run python -B Tools/test_livery_release.py and python -B Tools/compare_livery.py. The comparison reads the earlier Iris movies. The release test uses fresh captures. Regenerate the replay frames before rebuilding the edit if the temporary frames have been cleared. Audit.json records the run metrics and build comparisons.

