# Warden 06  /  Old Chimes

When a car jumps the high line, the tram crew sends Six. The low brow shields the pilot from flying salt. The chevron lets a banksman read the turn of the harness through dust. The red shoulder tells a winch crew which side carries the pressure line.

An original Torrid salvage suit. The playable build is a self-contained third-person Unreal Engine 5.9 proving yard. The main Torrid project is unchanged.

## The model release

Open a GLB for a textured, animated model. Use the Rig archive for authoring or the Unreal archive for the standalone demo. Keep the two extracts separate. This release distributes source and model assets. Build the Unreal project to play. The workshop's Windows build, comparison guide and films are local previews.

### Relay run

Move onto the amber target and press **R**. Stay through the purge. Each finished plate turns green. Prime **Supply → Lift → Return** in order. Use pressure drive between plates and beat your previous time. The timer resets with Backspace. You start inside the suit.

| Input | Field | Inspection |
| --- | --- | --- |
| Tab | Inspect where you stand | Return to the run |
| W A S D | Move relative to camera | W/S lift the camera, A/D orbit |
| Mouse, arrows, scroll | Orbit, pitch, zoom | Orbit, pitch, zoom |
| Shift | Hold for pressure drive | |
| R | Prime a plate or refill low pressure | |
| F | Signal when standing still | |
| Q | | Cycle the five clips |
| E | | Separate the assemblies or put them back |
| Space | | Freeze or resume the pose |
| H | Toggle instruments | Toggle instruments |
| Backspace | Restart outside a purge | Restart |
| Esc | Quit | Quit |

Try **Tab**, **Q** twice, then **Space** as a knee bends. Orbit to the outside of the boot and follow the moving piston. Use **E** to examine the layers. In the field, stand still and tap **F** to see the two-finger dispatch signal.

## Choose the right asset

The three GLBs are separate downloads. The other art paths below are relative to `Edition/` in the Rig ZIP. Distances in Blender and FBX use centimetres, with the rig facing −Y in Blender and +Z up. GLB uses metres and standard glTF axes. The suit stands about 2.28 m high.

| File | What it contains |
| --- | --- |
| Warden06_4K.glb | Hero, 435,326 triangles and two 4096² PBR sets. Best for inspection. |
| Warden06_2K.glb | Same geometry, 2048² textures. |
| Warden06_Field_2K.glb | 325,286 triangles, 2048² textures. Use at distance. The knee loses fine edge detail up close. |
| Warden06.blend | The fitted master with separate pieces, deform skeleton and baked actions. |
| Warden06_IK.blend | The posing rig with visible control shapes, mechanical linkages and digit controls. |
| Takes/Warden06_Signal.blend | Editable examples of hand targets, finger trims and torso counter-rotation. |
| FBX/SK_Warden.fbx | Joined game mesh on the same 61-joint deformation rig. |
| FBX/A_*.fbx | Five separate animation-only files sampled at 60 fps. Pick the master skeleton on import. |
| Modules/SK_W06_*.fbx | Helmet, upper body, waist and paired shoulders, arms, gloves and legs. |
| Modules/Mounts.json | Per-equipment file hashes, source object names, material slots and influences. |
| Warden06.parts.json | The 51-piece inventory and bind pivots. |
| 4K, 2K | Base color, packed surface maps and both normal map conventions. |

### Surfaces

Use each set as a unit. **Enamel** is the Tripo painted body with a restrained surface detail pass. **Works** is the fitted machinery and glove hardware. **PilotGlass** is the separate amber slit. The six image maps used at once are two sets of the following three maps. The FBX files keep textures external. Their base color and normal links resolve to the sibling `4K` directory. Assign the packed ORM maps separately.

| Suffix | Import | Connection |
| --- | --- | --- |
| _BC | sRGB on | Base color |
| _ORM | Linear, masks | Red occlusion, green roughness, blue metalness |
| _DX | Normal, sRGB off | Unreal tangent normal. Leave green inversion off. |
| _N | Linear tangent normal | Blender or glTF alternative to _DX. Use one convention per material. |

The source GLB supplied one 4K image set. The second set was built for the added mechanical parts. Map dimensions are pixel counts. They do not imply equivalent painted detail on every square centimetre. The 4K close-up build keeps its six armor maps resident. Budget texture streaming, lower-detail meshes and draw calls before placing many suits together.

## Animate the suit

Use Blender 5.3.1. Open `Warden06_IK.blend` for a fresh pose or `Takes/Warden06_Signal.blend` for a keyed example. The example opens on frame 56. Click the two overlapping circles in the viewport to toggle overlays and see the controls. Keep the timeline at 60 fps. The script uses Blender's standard constraints and driver expressions with automatic script execution disabled.

| Controller | Function |
| --- | --- |
| CTL_base | Move the entire rig |
| CTL_waist | Lower or shift the body above planted boots |
| CTL_bellows, CTL_cuirass | Bend and turn the waist and chest |
| CTL_sallet | Turn the helmet |
| CTL_yoke_l, CTL_yoke_r | Set the left and right shoulder line |
| CTL_foot_l/r, CTL_hand_l/r | Position and orient boot and palm targets |
| CTL_knee_l/r, CTL_elbow_l/r | Choose each bend plane |
| CTL_hand_l/r custom properties | Grip from 0 to 1, then adjust Thumb, Index, Middle, Ring and Little individually |
| CTL_plant custom properties | Pressure for the gauge, Turns for rotor revolutions, Purge for both valves |

Open **Bone Properties → Custom Properties** with a controller selected. Try Grip at 0.8 with Index and Middle at −0.8. Check the thumb against the palm before closing the hand. Keep metal pivots rigid. Key the controller transforms and custom properties. Save your own blend before exporting. Avoid renaming the deformation joints.

### Bake another take

From inside the extracted Edition directory, with Blender on PATH, run the following command. Substitute your blend path and a short action name. The timeline determines the frame range.

```powershell
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P BakeMotion.py -- "MyRig.blend" Haul
```

The adapter samples the live IK, checks reach and the 24.89–50.12 cm piston envelope, then reconstructs the 61-joint animation on the master. It writes `Takes/A_Haul.fbx` and a measurement report beside it. Existing takes are protected by default. A target more than 1 mm out of reach or a piston outside travel stops the bake. Review fingers, hips and hard plate contacts in new actions.

| Take | Frames at 60 fps | Use |
| --- | --- | --- |
| A_Idle | 1–241 | Four-second breathing and balance cycle |
| A_Walk | 1–61 | Walk in place at 134 cm/s |
| A_Drive | 1–41 | Pressure drive at 294 cm/s |
| A_Vent | 1–97 | Bring the arms out and vent |
| A_Signal | 1–157 | Signal the line clear |

### Build equipment

Work on a copy of `Warden06.blend`. L and R are the wearer's sides. The black shoulder bearing belongs to the arm. It stays in place when the shoulder cap comes off. To replace a pauldron, retain the bearing and use `shoulder_cap_l` or `shoulder_cap_r` for the plate. Check the open sleeve and the raised dispatch pose before installing a new piece. Keep the 51 object names, the 61-joint rest pose, a single UV set, the original material slots and one full-weight influence per vertex. The detailed inventory in `Modules/Mounts.json` maps source objects to the eleven FBX files. Use a new empty output directory.

```powershell
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P Modules.py -- --source MyWardrobe.blend --out MyModules
```

This joins each equipment group while preserving all its moving elements. A precision pass removes scale drift from the rigid FBX bind bases and recomputes cluster inverses before hashing. **Precision.py applies only to this specific 61-joint Blender FBX layout.** It rejects unexpected binary structures. Do not run it on unrelated rigs.

## Unreal project

Extract the Unreal ZIP. Generate project files for `Runway/BK06.uproject` and compile the BK06Editor Win64 Development target with Unreal Engine 5.9 and a supported Windows C++ toolchain. Open the project and press Play. The standalone project starts in the engine entry level and constructs the yard in C++.

* The ready-to-use imported package is under `Content/Bellkeeper`. The joined mesh, eleven modules and five clips share `SK_Warden_Skeleton`. For a new import use the FBX importer, scene and unit conversion, imported normals and tangents, sRGB vertex color replacement, and no auto materials or embedded textures. Keep the bind pose. For motion select that skeleton, no mesh, and custom 60 fps sampling.
* `Source/BK06/Modules.inl` contains the shared-pose setup. Mount the eleven meshes at the driver's identity transform and keep the hidden pose driver ticking. The packaged test deliberately checks the fitted model’s triangle count. Update that check with the expected count if you change topology. The map provides developer assembly and inspection, with a single matching set of equipment.
* `Pilot.inl` evaluates motion, aligns the piston halves after clip blends and connects the pressure dial to the drive state. The avatar collision uses a 54 cm radius and 115 cm half-height capsule. The mesh sits 116.9 cm below its centre at −90° yaw. The yard is level. Test stairs, doorways and uneven terrain separately before using this pawn in a city level.
* `Diagnostics.inl` and `Review.inl` contain repeatable input, material and camera checks. The packaged tests use a fixed simulation timestep. They do not measure sustained interactive frame rate on another machine.

## Evidence and limits

The full local workshop retains the original art, pose checks and review images. The public Rig and Unreal archives work independently.

* **Model.** Seven original image studies, a four-view Tripo H3.5 part build, relighting removal and 4K PBR. The final design uses the G study's swept brow and open hands. Fitted gloves, knee linkages, the moving pressure needle and rear hardware were built in Blender. The early bell-shaped helmet remains a private study. Seventeen profiles tested how to close the sleeve around the shoulder bearing. Profile X returned the inner edge beneath the bearing while keeping the painted plates and original UVs. The most distant cut vertex sits 14.87 cm or less from the left pivot and 14.96 cm or less from the right. Both measurements use the wearer’s left and right. The selected lip passed a sleeve self-intersection check and kept the raised-arm silhouette. See `QA/shoulder_fit.json` in the artist kit.
* **Motion.** All five baked clips passed the sampled finger check over 1,194 hand frames. The check covers contacts between different fingers and fingertip-to-palm strikes. Intentional pivots, same-finger hinges and unseen custom poses need separate review.
* **Rendering.** Nine poses compared the reopened 4K GLB to the packaged app. The reference test samples 61 joints in each view before the live knee piston correction. The largest position difference was below 0.731 mm. The two gameplay runs use that correction at runtime. Unreal uses a long lens for the comparison and its own lighting and tonemapping. The measured interior RGB difference spans 13.51–18.21 per 255. The joined and modular configurations had at least 99.9996% foreground mask overlap across all nine cameras. The foreground mask counts pixels above 6 in any 8-bit color channel, which can exclude deep shadows. The joined and eleven-piece builds completed the three relays with all six armor maps resident and all ten yard materials on their intended shaders.
* **Scope.** A PC keyboard-and-mouse demonstration. It has pressure drive, venting, a signal animation, a timed relay task and a service view. The suit has its own mechanical skeleton and independent animation controls. There is no human occupant mesh, boarding sequence, first-person view, combat system or link to the main RPG inventory. New bodies require a fit and retargeting pass.
