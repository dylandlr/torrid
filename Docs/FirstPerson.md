# The last wet hand

[Current Unreal visit](AshStairs.html#finish) · [Palm and nail colour atlas](../Art/FirstPerson/Finish/Palms.jpg). The editor now uses the bind-pose colour and roughness atlas. The original mesh, pose and future production requirements follow.

**TORRID · First-person art and animation**

[Silent motion study](../Previews/HandsRig.mp4) · [Blender rig](../Art/HandsRig.blend) · [Combined hands FBX](../Art/FirstPerson/Hands.fbx) · [Animation takes](../Art/FirstPerson/Clips) · [56-clip production list](../Art/FirstPersonClips.csv)

![A fingertip testing a pear pip in the opposite palm, with the pearwood cuff and enamel surround](../Previews/HandsRig.jpg)

The image and 7.73 second film are Blender renders of the weighted proxy. The study uses simple skin shading, separate nail plates and project textile, wood and enamel swatches. The motion film uses a tilted review camera so both wrists can be inspected. It shows Listen, a pear pip and the three trial gestures. It is silent and has no game overlays.

## What exists

| Deliverable | Current evidence | Next production decision |
| --- | --- | --- |
| One paired armature | 71 authoring bones including controls, prop channels, sockets and fingertip markers. Two wrist IK chains, elbow poles, two twists per forearm, four metacarpals and fifteen digit segments per side | Keep the naming and bind transforms through the topology and skin replacement |
| Hand and cuff study | Weighted proximal pads, palm and wrist creases, opposed thumbs, curved cuticles, enamel lip and a pearwood insert | Sculpt the skin and tailored folds at camera distance. Build a clean deformation mesh and unique UVs |
| 11 timed actions | `breath`, `walk`, `run`, `listen_open`, `listen_wait`, `listen_release`, `seed`, `bell_rest`, `still`, `toll`, `slip` | Test blends, contact and framing in the actual pawn. The other 45 rows are proposed work |
| One mesh interchange file | 151,412 skinned vertices and 302,696 triangles after simplifying the stud caps. 51 exported bones including root. Ten material slots. UV0 with temporary tiling coordinates and cuff UVs. Vertex colour. Seed performance baked into the FBX | Import textures and materials explicitly. Use the separate animation files for the trial gestures |
| Test records | [Blender readback](../Art/HandsRig.json) and [FBX roundtrip](../Art/FirstPerson/Export.json) | Recheck the packaged camera, gameplay transitions and frame cost after integration |

The high vertex count comes from fusing the proxy hand surfaces. It is a cost to reduce during retopology. The separate Blender prop channels animate the pip and water bead. The FBX contains only the hands, sleeves and baked bones. The game must supply the objects and their visibility.

## A gesture the player will remember

At six, the pilot's child touched the last rain. Seventeen years later the Exchange still keeps the print. The player can see the same palm for themselves. The first time Listen opens the fingers, the old pearwood beneath the left cuff darkens. A bead rises over the palm. The forefinger hesitates. The hand closes empty.

Crick, a pressure inspector on three wheels, uses a spacer cut from the same orchard wood. In [the automaton study](../Art/Crick.blend), the sound at frame 30 precedes the spoon touching the lid at frame 36 by a quarter of a second. At a Kettle Mile drain the player can hear the tap just before the drum strikes. Later, holding the recovered pip, the player makes the same waiting gesture. Leave the interval unexplained. The artist should make the relationship readable in the grain, timing and sound. This is a proposed encounter. The current proxy demonstrates only the hand gestures, the hovering bead and the seed.

Build the silhouette against the warm, eclipsed light of [City and Freeze](../Art/Shots.json), the chain and speaking horn in [Horse](../Art/Film/Horse.mp4) and the [three trade emblems](../Content/Story/Origins.png). Carry over the oxidised teal shadows, bright rubbed edges, dry ochre dust and sparing vermilion. Keep the broad brush marks in albedo. Let actual geometry and roughness catch the moving sun. The end of a thread, a chipped lip and the thumbprint on glass each need a reason to be visible.

### Three careers, one person's bones

| Trade | Cuff and wear | Performance |
| --- | --- | --- |
| City clerk | Bottle-green ledger cloth, Selvedge braid, plum ink worked into the side of the middle finger. Fine squared brass clasp | Turns a receipt along its old crease. Checks the indentation on the seal with a nail |
| Canal rigger | Sun-faded storm blue duck, rope-polished palm heel, mended thumb guard and a hook-shaped keeper for the cuff | Tests weight before committing both arms. Lets slack out through the last two fingers |
| Ward medic | Rolled ivory twill, narrow red seam, repaired cobalt button, scraped knuckle and worn linen wrist wrap | Supports a vial beneath its base. Smooths the loose end of the wrap with the opposite thumb |

All three share the exposed left palm and a recessed sliver of Scion pearwood. Keep the adult actor's proportions and scars consistent across the three careers. In direct regional visits with no selected trade use a plain ferry cuff. Keep the wrist seam under the sleeve at full extension. A material switch handles staining and wear. The three cuff geometries share the same skin weights at the seam.

## Required art before final capture

1. **Proportions and hand poses.** Start from one approved pair of adult anatomical studies. Request original reference sheets of palms, backs, three-quarter views and side views with the same bone lengths, asymmetry and nail shapes. Include a relaxed spread, a loose fist and a thumb-to-index touch. Keep generated studies out of the runtime mesh until an artist has checked joint count, thumb orientation, knuckle arch, finger length, tendon placement and the web between every pair. Do not generate each clip or trade as a new pair of hands.
2. **Sculpt and topology.** Retain actual volumes at the heel of the palm and beneath the thumb. Route edge rings around each joint and nail bed. Add loops for opposition and the folds at the base of the thumb. Preserve the knuckle silhouette and separate the nail plate from its pale edge. Budget an initial 55–85k triangles for the paired visible arms, hands and active cuffs, then measure the near-camera cost. The proxy has no shipped LOD or final unwrap.
3. **Deformation.** Work at 1 cm per scene unit. Use the source wrist and elbow targets, distribute rotation over both twist helpers and keep at most four normalized weights per vertex for the first pass. Transfer weights to the final mesh, then repaint the thumb saddle, web, proximal pads and sleeve opening. Sculpt correctives for pinching, splaying, fist compression, wrist flexion and forearm roll. Hide covered skin only under a validated cuff overlap. Inspect each pose against a flat backlight before judging materials.
4. **Textures.** Budget unique 4096² base colour, tangent normal and linear packed occlusion, roughness and metal maps for both hands. Use an additional 2048² mask for thickness, blood flow and roughness breakup. Keep nails and palms distinct in the masks. Give each cuff a 2048² set. Make 1024² the floor for reusable jewellery and trim sets. Preserve visible grain and cloth direction. Use sRGB for colour, linear masks, DirectX normals for Unreal and no baked studio reflections. For the prototype, the packed 1024² [Selvedge, Scion and Kiln](../Art/Drought/Index.json) maps contribute base colour and relief in Blender. The FBX exports independent tint values.
5. **Props.** Give the camera case, journal, folded slip, coin, warrant, brass horse and chain, two bottles, seed, dial, lift key and ink stamp their own silhouettes and local pivots. One shared editorial prop list can cover multiple clips. Use clean contact surfaces, separate moving parts and marker transforms. Keep the three-legged horse and the chain length consistent with the film. Give the bead separate light response and a single short condensation cue. Do not add permanent rain in dry streets.

## Blender handoff

The artist scene looks along +Y with +X to the right and +Z up. The review camera tilts down. The camera named **Eye** keeps the gameplay axes and an 82° horizontal field. Open **SK_Vey_FP_PROXY** in Pose Mode. Select an action in the Action Editor and set playback to its action range. Collection 01 exposes the wrist and elbow controls. Collection 02 exposes the fingers. Unhide 03 to inspect twist weights or 04 for markers. Motion is sampled at 60 Hz.

- The two wrist controls use the `ik_wrist` prefix. Move the matching `pole_elbow` to change the arc of a reach. Index, middle, ring, pinky and thumb are FK chains of three segments each. The extended binding pose gives every finger space during the surface fusion. The actions compensate for this in the first joint.
- The left palm marker sits 5.6 cm forward and 1.14 cm above the hand bone in the artist bind frame. Rebuild that socket using the imported bone axes. The seed accent is frame 51. For that pose, the left wrist is at approximately (−6.4, 32.0, −9.27) cm in the artist frame. Check this before adding a game-camera offset.
- Bind the final retopology to the same armature. If the skeleton must change, match both clavicles, upper arms, forearms, wrists, metacarpals and all digit chains in the rest pose. Copy wrist and elbow target trajectories in camera space, restore palm and fingertip contacts from markers, solve twist and bake visual transforms onto the export bones. Compare left and right separately. Preserve the hand, paper and seed positions when varying the cuffs.
- Each tiny stud pole is consolidated before FBX export. Flat edges have separate UV projections where a cylindrical seam would give them zero UV area. The export includes explicit normals, tangents and binormals. Import the stored basis into Unreal. Fresh Blender readback checks triangle area, UV area, normal length and a recomputed tangent frame on the exported mesh. The smallest reconstructed tangent length was 0.99999982. A separate parser checked all 908,088 exported corners directly in the FBX. None of the three stored basis vectors had zero length. The largest absolute pairwise dot product was below 0.000001.
- The FBX includes only the deformation skeleton and a single root. Author-facing controllers, tip markers and props stay in Blender. Preserve local arm transforms and a unit import scale. On reimport check the 27 cm forearm and the 36 cm wrist separation in the bind pose. The artist camera's right axis must point to the player's right after conversion to Unreal. Keep the camera fixed and the root motion in place. Do not apply the measured centimetre conversion twice.

## Gameplay integration

The existing pawn creates a camera in [Tide.cpp](../Source/Torrid/Tide.cpp). [Court.cpp](../Source/Torrid/Court.cpp) resolves the active camera in `Animate`. [NinthBell.cpp](../Source/Torrid/NinthBell.cpp) currently positions trial props independently. [Citizens.cpp](../Source/Torrid/Citizens.cpp) and [Figures.cpp](../Source/Torrid/Figures.cpp) animate other characters. Their hand poses are useful reference for a time offset between elbow, wrist and fingers.

The [Unreal editor importer](../Tools/import_arms.py) targets the separate workshop folder `/Game/Workshop/FirstPerson`. [ArmsWorkshop](../Tools/ArmsWorkshop.ps1) imports the mesh, materials and takes. Its `-Verify` mode reads back those assets. The opt-in [camera visit](HandCamera.md) uses these assets in the running city. Normal startup uses the original pawn view.

Connect a camera-relative skeletal mesh and one animation instance to the local pawn. Update the pose from accepted gameplay events and the final camera transform. Preserve the existing game timers and sound decisions. Before showing the new hands, suppress the matching independently drawn prop in the old renderer. Check any hard asset references in a clean package because the current explicit cook directory is `/Game/Court`.

### Reading the clip list

Each [CSV row](../Art/FirstPersonClips.csv) names a source file, C++ function and literal token, a gameplay condition, a motion layer, nominal duration and visual accent in milliseconds, three poses, a contact anchor and an interruption rule. The token identifies an integration point. It does not install an event. P0 covers the first 17 actions, P1 adds 29 interaction and trial gestures, P2 adds 10 character flourishes. The seed, Listen, locomotion and three power studies are the first 11 P0 actions. The six remaining P0 actions are `regional_walk`, `camera_up`, `door_arrival`, `cache`, `tonic` and `dew`.

| Situation | Runtime rule |
| --- | --- |
| Walking, running and stopping | Advance the two-step cycle by the distance actually covered. The ordinary step interval is 152 cm. The regional interval is 1.36 m. Convert units once and preserve phase through a pace change. Suppress bob in Still head-movement mode |
| Listen | On accepted Pulse, raise the left cuff. Follow Echo through the hold and release from the sampled pose. Region input has no Listen event today. A future Crick encounter needs an explicit cue there |
| Item and station contact | Resolve the chosen station or floor after successful input. Apply a small wrist correction only if the object has a valid local contact in reach. For a distant target use a low acknowledgement or skip it. Suppress hand overlays immediately on portrait, ending or film cuts |
| Seed, receipt and evidence | Show a close-up only on a fresh mark in a safe view. Ignore repeats, loads and failed interactions. Only defer until the same encounter returns to walk. Drop the queued pose on travel or a new command |
| Ninth Bell | Existing timers are 550 ms for each power, 480 ms for Slip displacement, 620 ms for either drink, 240 ms for a selection change and 340 ms for the damage response. Start gameplay on acceptance. Visual accents and animation notifies must never charge resources twice |
| Simultaneous power and drink | Keep the bottle contact primary on the left. Play the power through the cuff and separate effect at the accepted time. Preserve the right-side action. Resume from the current pose if the hand becomes available before the effect ends |
| Shutter and album | [Expose](../Source/Torrid/Plates.cpp) can queue a screenshot immediately. Hide hands and finder geometry before capture and through completion. A shutter rebound can follow the image. Rejects receive no success animation |
| Lifts, trams and sewers | [UseDoor](../Source/Torrid/Borough.cpp) can replace room geometry in the same tick. Discard old world anchors first. Play a destination reaction after the new camera resolves. Keep the cache clue and both verdicts responsive even when the user skips the gesture |
| Driving or sailing | Hide the arm mesh in chase, bonnet and bow views. [DriverEye](../Source/Torrid/Traffic.cpp) and [BoroughCamera](../Source/Torrid/BoroughVisit.inl) currently have no cockpit. A later cockpit needs independent wheel or tiller sockets and a new view |
| Pause, retries and restore | Freeze trial time during its pause. Flush transient animation, contact targets and prop visibility on leave, retry, restore, film skip and travel. Rebuild persistent career wear from the selected save. Never store control-bone transforms in the story file |

## Review and release gates

1. Review contact at normal speed and frame by frame. Test the left palm, index to seed, bottle to hand, folded paper, coin, winding dial and camera. Hold a planted contact within 2 mm during the locked portion. Reject reversed twists, a floating finger, fused webs, collapsing wrists, visible shoulder caps and cloth through the palm.
2. Compare the Exchange, blue-hour ferry, Salt Apron and blue and amber underground light. Use 4∶3, 16∶9 and 21∶9 at minimum and maximum settings. Check the ordinary 70–106° base FOV range, regional 78–102°, a 60° finder and dynamic changes from running, Listen and Slip. Check motion-off and clean-display modes separately. Keep prompts, the horizon and dialogue legible.
3. Replay interrupted Listen, rapid camera capture, seizure of focus by a menu, a paid shop exchange, a failed exchange, two verdicts, upper-floor restore, cab dispatch, a bridge crossing, both drinks and a simultaneous power. Confirm the existing cue is played once. Compare with [the original timing log](../Art/NinthTiming.txt) at the 24 fps trailer rate, including Toll at 177, Still at 194, dew at 212 and Slip at 248.
4. Run the cooked build on the target GPU with identical camera paths and profile character animation, skinning, draw calls, texture residency and frame-time percentiles. Set the hand budget from the measured headroom before approving final meshes. Pass the existing story, travel, input and save tests with the hands enabled. Review the saved camera photos for leaked hands.
5. Current readback covers 959 sample frames across 11 actions. The largest measured wrist angle between forearm and hand axes was 47.45°. Mesh tests cover both hand surfaces in the 97-frame seed take. At frame 51 the nearest seed vertex is about 0.12 mm from the right-hand surface. The topology probe found four distinct finger branches past each palm. These checks do not measure every nail, sleeve or self-intersection. FBX validation compares seven marker positions on five seed frames, checks the skeleton and duration of every take, and reimports all twelve files into clean Blender scenes.

### Rebuild the local study

Run from the project directory with Blender 5.3 and Python on the command path. The review film uses the local FFmpeg binary in `.deps/imageio_ffmpeg/binaries`. The scripts replace their own generated files. Keep hand edits in a separate artist source file.

```powershell
blender --background --factory-startup --python-exit-code 7 --python Tools/hands_rig.py -- --render
blender --background --factory-startup Art/HandsRig.blend --python-exit-code 7 --python Tools/hands_review.py -- --validate --film
blender --background --factory-startup Art/HandsRig.blend --python-exit-code 7 --python Tools/hands_export.py
blender --background --factory-startup Art/HandsRig.blend --python-exit-code 7 --python Tools/hands_review.py -- --vectors
python -B Tools/test_firstperson_plan.py
```

[Surface builder](../Tools/hands_surface.py) · [Action builder](../Tools/hands_rig.py) · [Contact tests and film](../Tools/hands_review.py) · [FBX export and reimport](../Tools/hands_export.py) · [Offline consistency test](../Tools/test_firstperson_plan.py)
