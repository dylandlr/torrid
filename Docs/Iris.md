# The Bell Below  /  Iris

Brine, the lift mechanic, hears an empty car arrive. Marl, the canal surveyor, recognizes an old signal. The exchange is a four-line acting study in the Ash Stairs player build. The edit cuts between separate gameplay runs. It does not create a live two-person quest.

## Play

Open either launcher in Builds/Iris/Windows. Press O for a close-up with the hood removed. N is the first line and X is the reply. The controls ignore a second line while one is in progress. Press O again for a front view. F6 changes cameras, F4 changes layers, F7 inspects a hand and F3 reaches. Walk with WASD and sprint with Shift.

Open Previews/Iris/index.html locally for playback, frame stepping and comparisons. The portrait slider uses the two packaged Windows builds at the same frame. The earlier Bell builds and source meshes are retained. Blend.blend is the current rest mesh. Dialogue.blend is the animated version. The game loads SK_Rigger_Blend. Rig.blend and SK_Rigger_Iris are earlier iterations. The captures use a fixed 24 fps simulation with offscreen output and no sound device. The edit places the actual Fish Audio WAVs at the recorded gameplay cues. It cannot measure audio hardware latency or real-time performance.

## Rig and materials

- Tools/player_iris.py opens each original Expression.blend. Tools/player_orbit.py removes the painted eye surface and builds inset globes, iris recesses, clear domes, lids, tear margins and lashes. The iris uses a painted pupil with a fixed diameter. The per-eye directions interpolate rotated poses. The gaze is authored for this conversation, with a small convergence offset.
- Tools/player_articulate.py adds lower teeth, a tongue and paired cheek, lip corner, frown, nostril, brow and upper lip shapes. Tools/iris_dialogue.py records the first 252 frames of in-game facial curves into editable Blender actions with packed speech. Head and neck accents run on the body in Unreal. The Blender file isolates the face.
- Tools/dermis_maps.py derives the face masks from each source atlas and generates a shared normal texture from the 2K pore relief. Tools/player_dermis.py builds the Unreal subsurface material, roughness, specular response, wet corneal surface and view-dependent highlight. Tools/player_surface.py wires those same three maps into a Blender material with the DirectX green channel inverted, using the skin mask to suppress pores on hair and metal. The lid generator samples the original cheek and orbital UV colors, blends split normals across the outer eyelid loops, and thins the lower lid where the two surfaces meet. The eyes, lids and jaw remain separately movable pieces in a shared skinned mesh. The modeled lids use vertex color and the original face uses UV textures. Check oblique light across that junction when changing the palette. Both characters share the iris source.
- The fal generation receipts live beside the images under Art/Player/Weave. The second lines are Art/Player/{Brine,Marl}/After.json and their Fish Audio ledgers. Tools/player_voice.py --reply verifies local digests and derives 60 Hz jaw, round, spread and lip closure curves. PlayerExpression.inl supplies the tongue marks, eye rotations and expressions. New recordings require new timing marks.

## Local reproduction

Use the existing Bell source scenes, skeletal assets, Visual Studio toolchain, Unreal 5.9, Blender 5.3 and the project Python environment. No generation service is needed for a rebuild.

1. Run python -B Tools/dermis_maps.py and python -B Tools/player_voice.py --reply. Run Tools/player_iris.py in background Blender on a fresh head edition. Keep the existing FBX for an unchanged import. A newly exported FBX may have different metadata, and Tools/import_iris.py checks the recorded digest to prevent mixing revisions.
2. Build the game and editor using Tools/Build.ps1 Torrid and Tools/BuildWorkshop.ps1. Run Tools/ImportDermis.ps1, Tools/ImportDermis.ps1 -Verify and Tools/ImportIris.ps1. The importer validates the shared skeleton, all 38 target names and five slots per mesh. Unreal’s FBX importer reports an incomplete bind pose. Verify the fitted face during the head turn and sprint after export.
3. Run Tools/PackageIris.ps1 -SkipBuild. Run python -B Tools/test_player_iris.py --edition Brine --editor followed by separate packaged tests without --editor for Brine and Marl. Each replay produces 468 PNGs under its own Saved/Iris folder.
4. Run Tools/iris_dialogue.py and Tools/iris_study.py in background Blender, then python -B Tools/test_iris_release.py and python -B Tools/compare_iris.py. Comparison also needs the original Bell replay frames. Release checks include the staged executable, manifest, mesh receipts, recording hashes, speech times, motion and contact limits, Brine editor parity and movie decode. Results live in Previews/Iris/Audit.json.
