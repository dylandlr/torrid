# GASP + MetaHuman animation pipeline test (isolated)

Status: **planning done, in-editor steps queued** — blocked on DylPC's Remote
Control session, which is on a plan-usage pause until **2026-12-22 18:00 UTC**.
No part of this test has touched the Atelier/SK_Rigger pipeline or `main`.

## Why

dyl asked to try Epic's Game Animation Sample Project (GASP, motion-matching
locomotion) and the Mesh to MetaHuman workflow (better faces from Torrid's
busts/3D models) as a side-by-side test against the current pipeline, without
replacing anything yet.

## What Torrid's current pipeline actually is

This is not a standard UE5 AnimBlueprint + IK Retargeter setup, so GASP and
MetaHuman don't drop in for free:

- Locomotion is bespoke C++: `FPlayerJoints`, `FPlayerGround`,
  `FPlayerExpression` (`Source/Torrid/PlayerJoints.inl`,
  `PlayerGround.inl`) drive phase/stride/heading math directly, not a
  motion-matching database or an Animation Blueprint graph.
- Skeletons are custom and vary by edition: 61 bones (`Docs/Cast.md`) or 64
  bones with 38 morphs (`Docs/Spindle.md`, `Docs/Enamel.md`), not the UE5
  Manny/Quinn mannequin skeleton that GASP ships rigged for.
- Faces are driven by `FPlayerExpression` + per-character morph targets and
  Blender-built blendshapes (Tools/*_bind.py, Tools/kohl_validate.py), not
  MetaHuman's ARKit-style rig.
- "Atelier" (`Art/Motion/Editions/Atelier/`) is Torrid's own hand-animation
  edition built by `Tools/BuildPerformance.ps1`, separate from this test.

## Engine/version compatibility (checked 2026-12-17, verified on Fab/Epic docs directly)

- Torrid's `EngineAssociation` is **5.9** (`Torrid.uproject`).
- **Confirmed**: Epic's official "Game Animation Sample" Fab listing lists
  supported Unreal Engine versions **5.4 - 5.9** (last updated 2026-12-10), so
  GASP itself is fine on Torrid's engine. No override needed.
- Mesh to MetaHuman is a current built-in MetaHuman plugin; Epic's docs carry
  no version ceiling, and note that as of UE 5.6 the identity is finished
  in-engine with "Conform from Identity" in the MetaHuman Character asset
  editor rather than the old MetaHuman Creator web app. Nothing here blocks
  5.9.
- **Caveat found**: a third-party Fab asset, "QuickMotion - Instant GASP
  Character Setup" (not Epic's), automates exactly the retarget-bridge step
  below for arbitrary skeletons (MetaHuman, Mixamo, Blender/Rigify, custom
  bone names, by mesh shape not bone names) and generates a working IK
  Retargeter + Blueprint in one click. Useful if hand-building the retargeter
  turns out slow. It is pinned to **"UE 5.8 only"** as of this check, so it
  is a maybe, not the plan: build the retargeter by hand first, and only
  reach for QuickMotion if its own 5.9 support lands or Torrid is tested on
  5.8 in parallel.

## Isolation plan

- Branch: `claude/gasp-metahuman-test` (this doc). No existing `.inl`, Tools,
  or Content files for the live pipeline are touched.
- Any GASP content and the MetaHuman test face live under a new
  `Content/Workshop/GASPTest/` folder and a dedicated test map/level, never
  `Content/Workshop/Player/` (the live Rigger/Brine/Oakum editions).
- Test character: **Oakum Rigger** (current default `-Rigger` edition,
  per production state) for locomotion; **Orso** or the **Heron**
  (`Art/Figures/Heron.glb`) as the Mesh to MetaHuman face candidate, since
  both already have a bust/mesh and no AAA-gate dependency yet.

## Steps (need the Unreal Editor on DylPC — queued)

1. Open Torrid in editor on DylPC, add GASP from Fab into a disposable test
   project first (not Torrid directly) as a sanity check, since Fab lists
   5.9 support but no one has run it on this specific 5.9 build yet.
2. Once confirmed, migrate only the GASP content needed for
   locomotion (Motion Matching database, Chooser assets, AnimBP, Manny anim
   data) into `Content/Workshop/GASPTest/` in Torrid.
3. Build an IK Retargeter: Torrid's Oakum Rigger skeleton (61/64 bone, custom)
   -> UE5 Manny skeleton that GASP's Motion Matching data is authored for.
   Expect retarget-mapping work; this is the likely rough edge, same class of
   issue as the existing Atelier retarget gap (61 vs 64 bones) noted in
   production state.
4. Drop a test pawn in the GASPTest map driving Oakum Rigger's mesh through
   GASP's AnimBP via the retargeter, instead of `FPlayerJoints`/`FPlayerGround`.
5. Run Mesh to MetaHuman on the Orso or Heron mesh to produce a MetaHuman face
   rig; compare against the current morph-target face.
6. Capture side-by-side footage (current pipeline vs GASP+MetaHuman) with
   frame-time cost (reuse `Tools/Benchmark` conventions), same route/lighting
   both times.
7. Publish the comparison (clips + frame-time numbers) to
   `/Previews/Studio/index.html` and `project-room/LIVE.md`. No merge into
   the live pipeline from this branch; this stays a test until dyl decides
   otherwise.

## Blocker

DylPC Remote Control (env_01U55FkAEr68Ehs1oA4hs2Kb) hit its plan usage limit
earlier 2026-12-17 and resumes automatically at 2026-12-22 18:00 UTC. Steps 1-7
need the Unreal Editor GUI and Fab, so they're queued for then. This doc and
branch are the prep work done ahead of that.

## Results (run started 2026-12-22, DylPC)

Test ran against the **last-committed Oakum Rigger** from
`origin/claude/project-thread-rah3mb` (merged into this branch at `70e3e26`),
not the uncommitted Oakum rig/groom/motion work Codex had open in the main
checkout at the time. If that work lands, the retarget mapping below needs
re-checking against the new skeleton.

### Environment

- Engine: UE 5.9.0, `++UE5+Release-5.9-CL-61469031` (the only engine on the box).
- Game Animation Sample: added to dyl's Fab library 2026-12-22 (free), 5.9
  build, 7.0 GB download. The launcher's own "Create project" copy failed on
  disk space (C: had ~4.8 GB free; it wanted 7.0 GB more), so the vault copy
  was moved, not copied, to `Documents/Unreal Projects/GASPThrowaway`.
- Disk is the real constraint on this machine (C: swung between 1 and 15 GB
  free during the session as other threads built and cleaned up). Plan step 2
  (migrating GASP into `Content/Workshop/GASPTest`) was therefore inverted:
  Oakum Rigger's meshes, materials and their texture dependencies (37 assets +
  34 dependencies, 486 MB, no animations) were copied into the throwaway
  project under the same `/Game/Workshop/Player/Oakum` path, and the
  retargeter/test pawn live there. Torrid's `Content/` was not written to.
- Collab board (`Saved/Collab`) was used: `unreal` item claimed for the editor
  time and released on the pause; test paths claimed under
  `claude/gasp-metahuman-test`.
- Every Unreal start on the box queues behind the UBT mutex while another
  agent's build runs (Build.bat `-Mode=ValidatePlatforms` waits on it); the
  first ~35 min of editor time went to that wait.

### Step 1: does GASP run on this 5.9.0 build

**Yes.** GASPThrowaway opened to `/Game/Levels/DefaultLevel` (Traversal Gym)
with its shipped `UnrealEditor-GameAnimationSample.dll` (BuildId 61469031,
matches the engine, no module rebuild). 1,070 shaders compiled on first open.
Log had no plugin, module or Blueprint warnings; the only notice was the
editor's free-space toast. GASP's plugin list (PoseSearch, Chooser, Mover,
ChaosMover, AnimationWarping, MotionWarping, AnimationLocomotionLibrary,
Locomotor, AnimationLayering, GameplayInteractions, SmartObjects, RigLogic,
HairStrands) all loaded. Play-in-editor check: pending (paused for disk space).

### Correction to the plan: target skeleton

GASP's Motion Matching databases (`PSD_Dense_*`, `PSD_Sparse_*`,
`PSD_SM_CMC_*`) and its 500+ animations are authored on the **UEFN Mannequin**
(`/Game/Characters/UEFN_Mannequin`, 2.7 GB), not UE5 Manny. Manny, Quinn, Echo
and the Paragon heroes in the sample are themselves driven through
`Blueprints/RetargetedCharacters/ABP_GenericRetarget` plus an IK Retargeter
from the UEFN Mannequin. So the Oakum retargeter is UEFN Mannequin -> Oakum
Rigger, following the same path GASP uses for its own extra characters.

### Steps 3-4: Oakum Rigger bone list and the IK Retargeter (done headless)

Read with a transient SkeletalMeshComponent, the way `Tools/import_*.py` do:

| Mesh | Bones | Skeleton |
|---|---|---|
| Oakum `SK_Rigger_Base` (and every `SK_Rigger_*` part) | 64 | `SK_Rigger_Legs_Skeleton` |
| GASP `SKM_UEFN_Mannequin` (motion-matching source) | 93 | `SK_UEFN_Mannequin` |
| GASP `SKM_Manny` (UE5 Manny, itself retargeted in GASP) | 161 | `SK_Mannequin` |

Oakum's 64: root, pelvis, spine, chest, neck, head, per side clavicle /
upper / lower / hand, 4 metacarpals, 5 x 3 digit bones, thigh / shin / foot /
toe plus `patella_*` and `flap_*`. One spine bone (UEFN has five), one neck
(UEFN two), no twist bones, no IK or weapon bones, no `attach`.

What happened:

- The IK Rig auto-template (`apply_auto_generated_retarget_definition`) does
  not recognise Oakum's naming: it set the pelvis to `spine`, made the arm
  chains `hand_L -> hand_L`, and produced no spine, neck, head, clavicle or
  finger chains. So this skeleton needs a hand-written retarget definition,
  the same class of gap as the Atelier retarget note in production state.
- Hand-written rig `IK_OakumRigger` (30 chains named after the UEFN chains:
  Root, Spine `spine->chest`, Neck, Head, Left/Right Clavicle, Arm
  `upper->hand`, Leg `thigh->foot`, Toe, Thumb/Index/Middle/Ring/Pinky
  `digitN_0->digitN_2`, four metacarpals; pelvis = `pelvis`). Auto FBIK then
  worked (`AllOk`): one Full Body IK solver with LeftHandIK, RightHandIK,
  LeftFootIK, RightFootIK goals, wired to the arm and leg chains. It warned
  that its template expects `shoulder_*`, `forearm_*` and `spine_003`, which
  Oakum lacks, so those per-bone FBIK settings were skipped.
- `RTG_UEFN_to_Oakum` is a duplicate of GASP's own
  `RTG_UEFN_to_UE5_Mannequin` (op stack: Pelvis Motion, Retarget FK Chains,
  Blend to Source, Offset Goals, Speed Plant IK Goals, Run IK Rig, Pole
  Vector Alignment, Remap Curves) with the target IK Rig swapped to
  `IK_OakumRigger` and the target preview mesh set to `SK_Rigger_Base`.
  Exact-name auto-mapping maps **30 of 30** target chains; no source chain
  is left without a target. `auto_align_all_bones` was run for the
  retarget pose; the result still needs a visual check in the editor.
- Known mapping losses, by construction: UEFN's four spine bones collapse
  onto `spine->chest`, two neck bones onto `neck`, twist bones are not
  retargeted (Oakum has none), `patella_*` and `flap_*` get no motion from
  the retarget (they are driven by Torrid's own code today), and the
  `Remap Curves` op carries UEFN curve names that Oakum's meshes do not have.

Assets live in the throwaway project under `/Game/Workshop/GASPTest/`
(`IK_OakumRigger`, `RTG_UEFN_to_Oakum`). They are ordinary uassets and can be
dropped into Torrid's `Content/Workshop/GASPTest/` later, with the source
UEFN rig, if dyl wants the test inside Torrid.

Mesh to MetaHuman candidates: `Art/Figures/Heron.glb` exists (8.9 MB) but the
Heron is the quay bird (`A_Heron_Flap`, `A_Heron_Glide`), not a face. Orso is
the Moth Salt Fish proprietor (`Art/Moth/SK_Orso.fbx`, Brine's 64-bone body
with 38 facial controls). Oakum's own `SK_Rigger_Face` is the morph-target
face the plan wants compared, so that is the first input; Orso is the second.

### Step 5 prep: the Oakum pawn for GASP's sandbox (done headless)

GASP shows its extra characters through a `VisualOverride` child-actor slot on
`SandboxCharacter_CMC`: each `Blueprints/RetargetedCharacters/BP_*` is a tiny
actor (scene root + one SkeletalMeshComponent running `ABP_GenericRetarget`,
which copies the pose from the pawn's UEFN mannequin through the IK Retargeter
named in its `ik_retargeter_map`). The Oakum version follows the same pattern:

- `/Game/Workshop/GASPTest/ABP_OakumRetarget`: duplicate of
  `ABP_GenericRetarget` with `ik_retargeter` defaulting to `RTG_UEFN_to_Oakum`.
- `/Game/Workshop/GASPTest/BP_Oakum`: duplicate of `BP_Manny` whose mesh
  component template now holds `SK_Rigger_Base` and `ABP_OakumRetarget`
  (edited through `SubobjectDataSubsystem`, compiled, verified by spawning:
  mesh and anim class read back correctly).
- Only the base body is in the Blueprint; Oakum's garment parts
  (`SK_Rigger_Coat`, `_Hood`, `_Boot`, ...) follow as leader-pose children
  at runtime in the capture script, the way Torrid layers them.

Editor-side script `Intermediate`-free: everything above was built with
`UnrealEditor-Cmd -run=pythonscript -nullrhi` on the throwaway project, no
editor window, while the machine's screen was in use.

### Step 5 result: Oakum in GASP's Traversal Gym (PIE, 2026-12-22 20:55Z)

Captures: `Previews/Studio/GASPTest/GASP_Oakum_PIE_1.png`, `_4.png`
(1920x1080 HighResShot from the PIE viewport) and the 7-frame CSV profile.
That folder is git-ignored like the rest of `Previews/`, so these stay local
on DylPC until they go onto the dashboard.

- The sandbox pawn's `VisualOverride` child actor was switched to `BP_Oakum`
  at runtime and the mannequin hidden. Oakum's torso and legs appear in the
  gym and are **live-retargeted** from the mannequin: the retarget AnimBP is
  running, pelvis and head track the source within ~4 cm.
- Rough edges seen: the **arms are mangled** (elbows bent hard, hands pulled
  to the chest), the classic retarget-pose mismatch; `auto_align_all_bones`
  did not produce a usable arm alignment for this skeleton, so the arm chains
  need their retarget pose set by hand (or the Oakum rest pose exported as the
  retarget pose). **Head and hands are missing** because Oakum keeps them as
  separate meshes (`SK_Rigger_Face`, `SK_Rigger_Hands`); attaching them at
  runtime from Python failed (component registration is not scriptable), so
  they have to be added to `BP_Oakum` as leader-pose children headless.
- Movement did not happen yet: GASP 5.9 spawns `SandboxCharacter_Mover`
  (Mover plugin), which ignores `AddMovementInput`; the route needs either the
  CMC sandbox pawn possessed or Enhanced Input injection. Walk/run/jump
  footage is therefore still pending.
- Frame time while Oakum stood in the gym (PIE viewport 1014x650, stat unit):
  15.5 ms frame, 15.6 ms game thread, 4.4 ms GPU, ~64 fps. The CSV profile
  from this run caught only 7 frames (the stop command fired early), so it
  gives no usable average; median frame 17.6 ms, GPU 6.7 ms.

  **Not a clean number**: another thread's `Torrid.uproject -game` instance
  (HandsStudy) was running on the same GPU throughout, and the game thread
  was the bound thread. Re-take with the machine quiet before comparing.

Session ended at 21:04Z to hand the editor to Old Chimes; the throwaway
project keeps every asset above, so the next session resumes at the arm
alignment and the movement route.

### Steps 5-7 result: Oakum on GASP motion matching, side by side (PIE, 22:30Z)

Second editor session, nothing else on the GPU (no game, no other editor or
Torrid build running; checked by process list before the claim).

- `BP_Oakum` now carries the whole figure: `SK_Rigger_Base` plus Face, Hands,
  Legs, Coat, Hood, Boot, Belt, Cuffs, Gloves, Hide, Mantle, Seams, Sleeves
  and Trim as leader-pose children (added to the Blueprint through
  `SubobjectDataSubsystem`, compiled and saved).
- GASP 5.9 spawns `SandboxCharacter_Mover` by default; it ignores
  `AddMovementInput`, so for the scripted route `GM_Sandbox`'s default pawn
  was switched to `SandboxCharacter_CMC` (CharacterMovement). That is a test
  convenience only, not a change to GASP's shipped setup.
- Route (26 s, same for both figures): walk 200 cm/s east, run 500 north with
  a jump, sprint 700 west with a jump, 90-degree turns, stop. Both figures
  reach every speed and both jumps land (pawn Z 88 -> 216 and 188 -> 88).
  Captures: `Previews/Studio/GASPTest/GASP_Oakum_route_1..8.png` and
  `GASP_Mannequin_route_1..8.png` (same shot times), JSONs alongside.
- What the captures show: Oakum walks, runs, sprints, turns and jumps on
  GASP's motion matching with hood, mantle, coat and boots following the body.
  **Correction (found reviewing the stills, not caught when this was first
  written up):** this is more than muted arm swing. In `route_5` and
  `route_7`, `SK_Rigger_Base`'s bare arm/sleeve mesh hangs loose behind
  Oakum's back (crossing the belt in `route_5`), while the armoured
  sleeve/hand leader-pose children (Coat, Gloves, Cuffs) hang straight down
  and do not swing with the body at all — the mannequin's arms pump normally
  at the same points. So the base mesh is only partly following the
  retargeter, and at least the arm-bearing garment layers are not following
  it at all; this reads as a leader-pose binding gap on the arm chain, not
  (only) a retarget-pose amplitude issue. One Oakum spine bone still receives
  four mannequin spine bones, and the arm retarget pose is auto-aligned, not
  hand-set — both need redoing. Needs an in-editor look once Unreal is free
  (close-ups: `/mnt/project-files/visual-updates/2026-12-22/4-animation-test.jpg`,
  flagged by the visual-updates thread). No limb explodes, no foot slides
  worse than the mannequin's in these shots. The 1 m body offset seen in the
  diagnostics is the child-actor slot's own transform, the same for every
  GASP override character.
- Frame time, measured as the editor tick delta inside the route (PIE
  viewport, HighResShot stalls included in the max):

| Figure in GASP gym | ticks | mean ms | median ms | p95 ms |
|---|---|---|---|---|
| Oakum Rigger via `RTG_UEFN_to_Oakum` (15 skeletal meshes) | 1245 | 15.82 | 13.9 | 23.92 |
| GASP's own UEFN mannequin (1 skeletal mesh) | 1173 | 17.22 | 13.99 | 35.75 |

  Retargeting Oakum's full layered figure costs nothing measurable over the
  mannequin at this scene size; both sit around 14 ms median, bound by the
  editor's game thread, not the GPU.
- Two editor traps worth recording: an unfocused editor throttles PIE to
  3-8 fps (`bThrottleCPUWhenNotForeground`, now off in the throwaway
  project's per-user settings), and a CSV profile started from Python came
  out ragged, hence the tick-delta measure.

### Step 6 result: Mesh to MetaHuman — first attempt failed, retry succeeded end to end

The 5.9 MetaHuman plugins expose the identity pipeline to Python
(`MetaHumanAnimatorScriptingSubsystem`: `create_identity_from_mesh`,
`promote_and_track_camera_frame`, `conform_identity_face`,
`generate_identity_rig`). In the throwaway project:

**First attempt (Oakum's face plate) — failed:**
- `create_identity_from_mesh(SK_Rigger_Face)` worked: `MHI_OakumFace` and
  `SK_Rigger_Face_CaptureData` now exist under
  `/Game/Workshop/GASPTest/MetaHuman/`.
- Tracking never found facial contours: the automatic front view and twelve
  hand-placed views (all four sides, 18 to 30 cm, lit and unlit, aimed at
  the head bone) all returned `TrackingProducedNoContours`. Oakum's
  `SK_Rigger_Face` is a face plate whose asset bounds are a 0.6 cm box, not a
  full head, and the tracker wants a head that fills the frame. The conform
  step was therefore never reached.

**Retry with real heads — succeeded, both of them:**
- Exported two cleaned static heads (skin materials only; eyes, lashes,
  groom, teeth, jewellery, shape keys and rig stripped): `Orso_Head.fbx`
  (167k verts) from a scratch copy of `Art/Moth/Orso.blend`'s `SK_Orso`
  (412k verts, real head+neck), and a head cut from a scratch copy of
  Codex's current `Oakum Leather.blend` (`"OC / Seed3D HD"`, 101k verts).
  Both source `.blend` files were copied, never touched.
- Both imported as static meshes (`SM_OrsoHead`, `SM_OakumLeatherHead`) and
  both tracked valid contours on the **automatic front view alone** — no
  hand-placed views needed, unlike the failed face-plate attempt.
  `conform_identity_face` solved for both: `ID_SM_OrsoHead` and
  `ID_SM_OakumLeatherHead`, gate `ConformedFace` satisfied.
- `generate_identity_rig` (Epic's AutoRig cloud step) needs a Body part with
  a body-type preset added first (the editor's own gate), and must be
  started by the owner signed into their Epic account — a script cannot do
  that part. In the 5.9 UI the button is labelled **"Auto-Rig MetaHuman
  Identity"**, not "Mesh to MetaHuman".
- dyl ran it for both: Orso signed in via the Epic account portal and
  clicked it himself (2026-12-23 01:31Z, "Autorigging service executed",
  DNA applied in 4.7s); the PC session clicked it for the Oakum leather head
  at his request once the Epic session was already valid (01:40:54Z, DNA
  applied in 5.2s, no new sign-in needed). Both gates now read `AutoRigged`
  satisfied: `SK_ID_SM_OrsoHead` and `SK_ID_SM_OakumLeatherHead`, each with
  an embedded MetaHuman DNA asset, exist in the throwaway project.
- **The pipeline runs end to end, but the result quality is mixed, not
  uniform.** Side-by-side renders against each source head
  (`Previews/Studio/GASPTest/FaceCompare/face3_*.png`, +Y camera, front and
  three-quarter) show: **Orso's autorigged face is a bad fit** — pinched,
  faceted nose bridge, nostrils collapsed, a noticeably narrower/flatter
  face and shorter nose than Orso's own broad-faced, long-nosed morph head,
  plus dents/hard creases on the scalp and one brow. **OakumLeather's
  autorigged face is clean** — plausible nose and jaw, one minor dent at the
  temple; likeness can't be judged since there's no comparable Oakum morph
  head outside Torrid's own dressed-up rendering (Oakum's `SK_Rigger_Face`
  has no visible geometry until Torrid's morph driver and hood dress it).
  Both heads render as untextured white clay (the identity plugin's masked
  head material didn't render in the throwaway project; texturing was never
  in scope) and lashes show as solid white clumps, same cause.

  **Confirmed with a geometry measurement**, not just by eye: nearest-surface
  deviation from each conformed MetaHuman template (LOD0 head, 24,049 verts
  both heads) to its source static head, in Blender, headless:

  | | Source dims (w×d×h, cm) | Template dims (cm) | mean dev | median | p95 | max |
  |---|---|---|---|---|---|---|
  | Orso | 20.0 × 22.7 × 31.4 | 16.0 × 11.1 × 18.6 | 1.92 cm | 1.71 | 3.63 | 4.97 |
  | OakumLeather | 18.8 × 23.1 × 34.1 | 34.5 × 23.7 × 41.1 | 0.67 cm | 0.45 | 1.83 | 9.22 |

  OakumLeather's template hugs its source to well under a centimetre over
  most of the face (its 9.2 cm max is at the neck/shoulder skirt the source
  head doesn't have, not the face). **Orso's template actually shrank and
  flattened relative to the source** — 11 cm deep against a 23 cm deep
  source, 19 cm tall against 31 cm, 1.9 cm mean / 3.6 cm p95 error over the
  whole face — which is exactly the pinched-bridge, dented-brow look in the
  renders. So this isn't a rendering artifact: Orso's autorig genuinely
  diverged from the source geometry; OakumLeather's tracks it closely.
  Likely cause (not confirmed): Orso was only tracked from the automatic
  front view, no second promoted frame; a three-quarter promoted frame
  before the Identity Solve, or a cleaner neutral capture, is the next thing
  to try for a re-solve — not attempted in this test. Nothing from this step
  touched Torrid or Codex's files.

### Step 7 result: the current pipeline's cost, for scale

Torrid itself, from the test worktree (last-committed Oakum through
`-Rigger`), launched the way `Tools/moth_bench.py` launches it but windowed on
screen (1280x720, `-AshStairs -WideCity -SpindleBench`), with a command-line
CSV capture of 2,400 frames; the loading third is dropped:

| Run | mean ms | median ms | p95 ms |
|---|---|---|---|
| Torrid game, Oakum Rigger via `FPlayerJoints`/`FPlayerGround`, Old Chimes route | 8.14 | 6.67 | 15.29 |
| GASP PIE, Oakum via retargeter + motion matching, gym route | 15.82 | 13.90 | 23.92 |
| GASP PIE, GASP's own mannequin, gym route | 17.22 | 13.99 | 35.75 |

Not like for like: Torrid is a `-game` run of its own city, GASP an editor
PIE viewport of the sample gym. The numbers do say that in GASP the Oakum
figure is no dearer than the mannequin, and that GASP's PIE frame is
game-thread bound at ~14 ms. A real comparison needs GASP's locomotion inside
Torrid's own `-game` run, which this test deliberately did not attempt (no
GASP content in Torrid, by the test-only brief and the disk budget).
Local copies of all profiles: `Previews/Studio/GASPTest/*profile*`.

### Verdict, 2026-12-22

- GASP works on this 5.9.0; Oakum Rigger can be driven by GASP's motion
  matching through a hand-written IK Rig and a duplicated GASP retargeter,
  with the whole layered figure following, at no extra cost over GASP's own
  character.
- The rough edges are mostly where the plan expected them, plus one found
  late: no IK Rig template matches Oakum's naming; the one-spine-for-five
  collapse and an auto-aligned (not hand-set) arm retarget pose leave arm
  swing and sprint lean muted; **the base-mesh arm and at least the arm-
  bearing garment leader-pose children (Coat, Gloves, Cuffs) don't follow the
  retargeter at all in some frames** (base arm swings loose behind the back,
  armoured sleeve hangs static — needs an in-editor fix, not yet done);
  `patella_*` and `flap_*` get no motion; head and hands ride as leader-pose
  children.
- Mesh to MetaHuman's mechanics run end to end on this 5.9.0 build (track,
  conform, autorig) given a real head mesh — it fails outright on a face
  plate (Oakum's shipped `SK_Rigger_Face`). Fit quality is **measured, not
  just eyeballed, and it's uneven**: nearest-surface deviation from each
  conformed template to its source head is 0.67 cm mean / 1.83 cm p95 for
  OakumLeather (tracks the source closely) versus 1.92 cm mean / 3.63 cm p95
  for Orso, whose template is measurably smaller and flatter than its source
  (11 cm deep vs 23 cm, 19 cm tall vs 31 cm) — a real divergence, matching
  the pinched-bridge look in the renders, not a rendering artifact. Likely
  cause: Orso was tracked from the automatic front view only, no second
  promoted frame; OakumLeather may have gotten a better initial track.
  Untried fix: a three-quarter promoted frame before the Identity Solve. So
  "it works" is true of the pipeline mechanics, not yet true of the output
  quality on every head — don't read this as a usable face pipeline without
  more work on the fit. The only manual step either way is the owner's
  one-time Epic sign-in for the cloud autorig call.
- Against the uncommitted OakumLeather work: same 64-bone skeleton per
  `Docs/OakumClock.md`, so the rig and retargeter should carry over, but that
  was not verified bone by bone; its leather motion lives in C++ morph curves
  that GASP's path would not drive.
- Not done, by scope: nothing merged, no Torrid content or `Player/` files
  changed, no Atelier/SK_Rigger pipeline change. The throwaway project
  (`Documents/Unreal Projects/GASPThrowaway`, 7.6 GB plus 0.5 GB of copied
  Oakum assets) is the only artefact outside this branch and can be deleted.

### Step 6 retry (2026-12-23, 00:35Z and 01:05Z): real heads track

Both retries used a *copy* of the Blender master in the worktree's own
`Saved/GASPTest/`, Blender at below-normal priority, skin faces only, shape
keys and armature removed, static FBX, imported as a StaticMesh into the
throwaway project, then `create_identity_from_mesh` (default output location
beside the mesh), `promote_and_track_camera_frame` with the automatic front
view, `conform_identity_face`.

| Head | Source object | Vertices kept | Tracker | Conform |
|---|---|---|---|---|
| Orso | `Art/Moth/Orso.blend`, `SK_Orso` (materials Head, VeyFace, Brow) | 166,904 | contours on the automatic view, first try | solved |
| OakumLeather | Codex's `Oakum Leather.blend`, `OC / Seed3D HD` (material OC_Oakum) | 101,197 | contours on the automatic view, first try | solved |

So the earlier failure was the input, not the pipeline: a face plate
(`SK_Rigger_Face`) has no head silhouette for the tracker; a complete head
with neck tracks at once. Identities `ID_SM_OrsoHead` and
`ID_SM_OakumLeatherHead` sit at the `AutoRigged` gate ("ready for rig
generation"). A Body part was added to each (the autorig button needs a
Body part and a Body Type preset); the cloud step `Mesh to MetaHuman`
(`generate_identity_rig`) runs under the owner's Epic account and is left to
dyl. Two housekeeping notes: `create_identity_from_mesh` refuses an explicit
output name even when the path is empty, so use the default location; and
an unfocused editor crawls at 3 fps until `bThrottleCPUWhenNotForeground` is
switched off on the live settings object.

### Step 6 closed (2026-12-23, 01:31Z and 01:41Z): both heads autorigged

- `ID_SM_OrsoHead`: dyl pressed the autorig himself at 01:31Z (Epic account
  portal sign-in, "Autorigging service executed", DNA applied in 4.7 s).
- `ID_SM_OakumLeatherHead`: pressed by Claude at 01:41Z on dyl's "do this for
  me"; the Epic session was still valid, so no sign-in or EULA appeared; the
  service answered within seconds ("Apply DNA To Rig took 5.2 s").
- Results, saved in the throwaway project under
  `/Game/Workshop/GASPTest/MetaHuman/`: `SK_ID_SM_OrsoHead` and
  `SK_ID_SM_OakumLeatherHead` (rigged skeletal meshes with embedded MetaHuman
  DNA) plus their `_DNA` assets. Both identities read `AutoRigged` satisfied.
- 5.9 specifics learned: the toolbar button is **Auto-Rig MetaHuman
  Identity** (not "Mesh to MetaHuman"); it stays disabled until the identity
  has a Body part with a body-type preset; a Body part added from Python must
  be saved after `modify()` or it is lost on reload; an unfocused editor
  throttles to 3 fps until `bThrottleCPUWhenNotForeground` is cleared on the
  live `EditorPerformanceSettings` object (the ini key alone did not take).
- Still open: the visual comparison of the two MetaHuman faces against the
  38-control morph faces, and whether a MetaHuman face would ever ride on
  Torrid's 64-bone body (it would need the MetaHuman face rig retargeted or
  attached as a leader-pose child, the way the garments are).

### Garment layers and face shots (2026-12-23, 03:52Z to 04:20Z slot)

- The bare arms hanging straight in the route captures were Oakum's
  first-person layers: `SK_Rigger_Hands` and `SK_Rigger_Cuffs` live on the
  51-bone `SK_Hands_Skeleton`, so they can never follow a 64-bone leader.
  Removed from `BP_Oakum`. `Gloves` and `Sleeves` share Oakum's skeleton and
  stay.
- Bone-for-bone measurement in PIE shows the remaining 64-bone layers do not
  track the base under this child-actor setup either (leader reference stays
  on the Blueprint template; a runtime `set_leader_pose_component` did not
  take). They ride attached in rest pose. The proper fix is a leader-pose
  hookup inside the Blueprint's construction (or C++, as Torrid does), not
  attempted here.
- Face comparison: eight shots under `Previews/Studio/GASPTest/FaceCompare/`
  (MetaHuman rigs vs `SK_Orso` and `SK_Rigger_Face`), mis-framed (meshes
  face +Y; camera was at -Y and too far). Redo from +Y at ~60 cm.

### Garment binding fixed; face shots redone (2026-12-23, 09:07Z to 09:50Z slot)

- Binding: the 64-bone layers failed in PIE because the child actor's parts
  held the Blueprint template as leader and the runtime rebind ran before the
  new child's components existed. Binding each part to the live base a few
  frames after the `VisualOverride` swap fixes it: at 500 cm/s the coat's
  `hand_L` and the legs' `shin_L` equal the base's bone positions in
  component space over three samples. Check frame
  `Previews/Studio/GASPTest/GASP_Oakum_rebind_check.png`. First-person hand
  layers (`SK_Hands_Skeleton`) stay out of `BP_Oakum`.
- Face shots (`Previews/Studio/GASPTest/FaceCompare/face3_*`, +Y at 60 cm,
  front and three-quarter): MetaHuman Orso, morph Orso (`SK_Orso`), MetaHuman
  OakumLeather, and `SK_Rigger_Base` for Oakum. The MetaHuman heads show as
  white clay (the identity plugin's masked head material rendered invisible;
  head slots switched to the engine basic material). Oakum has no morph face
  to photograph outside Torrid: `SK_Rigger_Face` carries no visible geometry
  until Torrid's morph driver and hood dress it, and the base is headless.
- Capture gotcha: `HighResShot` fires on the next rendered frame; move the
  viewport camera, let a full frame render, then shoot (a tick callback
  spaced 60 frames apart worked; `AutomationLibrary.take_high_res_screenshot`
  needs a float `delay` and was not used).

### Autorig fit check (2026-12-23, 09:30Z, headless)

Conformed MetaHuman LOD0 head (24,049 vertices) against the source static
head, nearest-surface distance after aligning box centres (template sits
~18 cm lower by convention):

| Head | Source w x d x h (cm) | Conformed w x d x h (cm) | mean | median | p95 | max |
|---|---|---|---|---|---|---|
| Orso | 20.0 x 22.7 x 31.4 | 16.0 x 11.1 x 18.6 | 1.92 | 1.71 | 3.63 | 4.97 |
| OakumLeather | 18.8 x 23.1 x 34.1 | 34.5 x 23.7 x 41.1 | 0.67 | 0.45 | 1.83 | 9.22 |

OakumLeather's template fits to under a centimetre over the face (the 9 cm
max is the template's neck skirt, absent from the source). Orso's template
came out half the depth and 60 % of the height of its source with a 1.9 cm
mean error: the solve flattened the head (pinched bridge, dented brow in the
`face3_MH_Orso_*` shots). Orso needs a re-solve with a second promoted and
tracked frame (three-quarter view) before `MetaHuman Identity Solve`; only
the automatic front frame was used. Measurement script:
Blender, `BVHTree.FromPolygons` in world space (an object-space BVH gives
~200 cm nonsense; the OBJ export is Y-up).

## Results, 2026-12-23 evening: GASP inside Torrid's own `-game` run

Done on DylPC in the `torrid-gasp` worktree between 21:29Z and 22:34Z of the
shared `unreal` slot, with the owner's standing approvals and nothing under
`Content/` (a junction into the main checkout) written.

### How the sample got into Torrid

- GASP's locomotion set lives in a content plugin, `Plugins/GASPTest`
  (`/GASPTest/...`), never in the shared `Content/` junction. The editor's
  Advanced Copy duplicates packages and rewrites every reference from
  `/Game/...` to `/GASPTest/...` as it goes; a plain file copy would have left
  2,500 packages pointing at paths that do not exist in Torrid.
- Two things the copy needs that are not written down anywhere: several roots
  are flattened into the target and collide (`IMC_Sandbox` was asked for at two
  places and the whole copy refused), and a dependency keeps only the path
  below the longest prefix it shares with the root. So the root is one
  throwaway collector Blueprint at the content root (child actor components for
  `SandboxCharacter_CMC` and `BP_Manny`, a mesh whose AnimBP defaults to the
  mannequin retargeter), and every dependency lands at its `/Game`-relative
  path. Game mode and player controller must not be child actors: they spawn
  the game framework inside the construction script and crash the editor.
  Torrid uses its own anyway.
- Hard closure of that root: 2,094 packages; the copy wrote 2,529 assets,
  2.65 GB (`Blueprints`, `Characters`, `Input`, `Levels`, `MetaHumans`, `Audio`,
  `Misc`). In 5.9 the Python call wants a completion delegate as its third
  argument, and the copies stay dirty until saved in chunks (one
  `save_packages` over all 2,523 did nothing).
- Plugins added to `Torrid.uproject` on the test branch only: PoseSearch,
  Chooser, MotionWarping, AnimationWarping, AnimationLocomotionLibrary, Mover,
  ChaosMover, AnimationLayering, MovieSceneAnimMixer, CurveExpression,
  Locomotor, GameplayInteractions, SmartObjects, IKRig, RigLogic,
  NetworkPrediction, and GASPTest itself. `TorridEditor` rebuilt in 47 s.

### Oakum retarget chain, this time against Torrid's real assets

Built by `Tools`-style Python in the Torrid editor into `/GASPTest/Oakum/`,
reading `Content/Workshop/Player/Oakum/*` and writing nothing there:
`IK_OakumRigger` (30 chains, pelvis root, Auto FBIK `AllOk`, four goals on
arms and legs), `RTG_UEFN_to_Oakum` (30 of 30 chains mapped, target preview
`SK_Rigger_Base`), `ABP_OakumRetarget` (default retargeter set, map cleared),
`BP_Oakum` (base `SK_Rigger_Base` plus twelve leader-pose garment layers;
Hands and Cuffs skipped, they sit on the 51-bone hands skeleton). The layers
are rebound to the live base five frames after the child-actor swap, as the
PIE test found necessary.

### The hook: `Source/Torrid/GASPBench.inl`

Flag-gated, included from `Benchmark.inl` inside the Old Chimes bench, one
line each in `BoroughVisit.inl` (camera) and `HandStudy.inl` (Rigger
visibility). Nothing changes without a flag.

- `-GASPTest` spawns GASP's `SandboxCharacter_CMC` from the plugin with
  `BP_Oakum` as the visual override and stands it 2.3 m ahead and 0.7 m to the
  right of the bench camera, beside the vendor each stop looks at.
- `-GASPBaseline` grounds today's procedural Oakum Rigger (`FPlayerJoints`) at
  the same point. The plain bench never grounds the Rigger and the hand study
  only initialises with `-HandsStudy`, so **the 8.14 ms "Torrid, Oakum
  Rigger" number of 2026-12-22 had no Oakum body in frame** and is withdrawn.
- `-GASPFace=<stop>` turns the camera onto the figure's head for one shot
  during that stop's hold; `-GASPNoShots` keeps one bench still in sixty so the
  profile measures the game and not PNG encoding (with a still every frame the
  game thread sits at ~89 ms).

### What did not work, honestly

GASP's locomotion did not drive in Torrid. Torrid's streets have no collision
floor for a character capsule (a ground trace from eye height never hits), and
the controller-less input path never moved the character; the first GASP runs
filmed it standing where it spawned, two metres up. The final runs carry the
figure to each stop with physics off, so motion matching runs on a standing
figure and the walk itself is not exercised here. A real locomotion test needs
either collision on the street blocks or a scripted route that moves the
character by hand, as the PIE test did.

### Numbers, same flags both runs: a stationary, carried figure

Midday, 1280x720 windowed, fixed 12 fps timestep, `-GASPNoShots`, 3,600
frames, one figure beside the vendors. **Read these as the cost of a
standing figure.** In both runs the figure is set down at each stop and holds
an idle: the GASP one is carried with physics off (see above), so its
motion-matching search runs against a near-zero trajectory and the locomotion
databases are never exercised. The numbers do not show what GASP's motion
matching costs during actual walking or running in play. Wall time per frame reported by the
bench at each stop (mean ms; stop 0 includes loading and is left out of the
average). Stray `UnrealEditor` pid 83312 (another thread's `-game` run from
01:49Z, idle) was alive during every measurement; nothing else ran.

| Stop | Procedural Rigger (`-Rigger -HandsStudy -GASPBaseline`) | GASP Oakum (`-GASPTest`) |
|---|---|---|
| Market row | 8.58 | 9.40 |
| Orso's counter | 7.51 | 7.55 |
| Ice cart | 7.19 | 7.27 |
| Pear house | 7.68 | 7.81 |
| Pottery | 7.50 | 7.56 |
| Instruments | 8.92 | 8.37 |
| Public tap | 6.82 | 6.79 |
| Skyline | 5.96 | 6.22 |
| **Mean, stops 1 to 8** | **7.52** | **7.62** |

One tenth of a millisecond apart, inside run-to-run noise, **for a stationary,
teleported figure**: the retargeter, the garment layers and an idling
motion-matching graph add nothing measurable to Torrid's frame. Whether GASP
as a whole is affordable in play is still open; it needs a run where the
figure actually walks and runs the route. CSV profiles of both runs are kept beside the stills; their rows are
ragged (the profiler writes a varying column set), so the per-stop bench times
above are the figures to quote.

### Face comparison

Both figures wear the same `SK_Rigger_Face` plate, so the two face shots at
Orso's counter show the same brass mask; the GASP one sits on GASP's idle pose,
the Rigger's on `FPlayerJoints`. Neither has a MetaHuman head in the game. The
MetaHuman identity heads from the morning (`face3_MH_OakumLeather*`,
`face3_MH_Orso*`) remain editor renders only; putting one on the in-game figure
is a separate piece of work.

Stills, face shots, profiles and bench lines of the final pair, plus one still
each from the first (invalid) pair: `Previews/Studio/GASPTest/RealGame/`
(local, git-ignored). Earlier run folders stay in the session scratch.

## Results, 2026-12-24 02:28Z to 02:38Z: the figure walks

A ten-minute `unreal` turn in `torrid-gasp` (local commit after 200f2a5). The
carried-figure runs above are superseded for cost; they stay as the record of
how the stationary pair was reached.

### How it walks without a street floor

The sample's pawn derives its own OnGround/InAir enum from the movement
component's `IsFalling` and `IsMovingOnGround`, and the AnimBP feeds the
chooser from that, so flying with gravity off would have put every frame in
the in-air set. Instead a hidden 4 m by 4 m by 10 cm collision tile (engine
cube, BlockAll) is spawned once and moved every frame to sit under the
figure's feet at the height the region's height field gives
(`Anchor.Z + 100 * (Height(Q) + 0.14 on a walk)`, `Q = Shift + (World -
Anchor) / 100`, the same arithmetic as `ATidePawn::RiggerFloorZ` and the
walkers). Ordinary `MOVE_Walking` with gravity stays. Two things had to be
forced: the sample leaves an unpossessed character in `MOVE_None`, so the mode
is set to Walking at spawn and whenever it is lost, and a kerb step that
moves the tile up through the capsule once left it Falling at 177 m/s for a
frame (recovered by the same reset). Stops further than 25 m away are hops.

### Evidence of locomotion

Once a second the hook logs the pawn's planar speed and movement mode. Of 298
samples, 130 (44 %) are moving faster than 0.5 m/s: 63 at walking speed
(below 2.5 m/s), 59 at running speed (2.5 to 4.5 m/s), 8 at the sample's
sprint (5 m/s). The figure arrives beside the vendor at Market row (0.9 m
off), Orso's counter, Ice cart (0.4 m), Pottery and Public tap (0.5 m); at
Pear house, Instruments and Skyline it was still on its way when the camera
settled. The attempt to log the selected database and clip by name failed
honestly: the sample's AnimBP keeps no plain variables, and the MotionMatching
node's reflected state exposes no animation asset or database reference
(blend-stack players are not reflected), so clip names need the editor's
pose-search debugger, not a `-game` log. What the run does prove is real
velocity through the motion-matching trajectory and a walking movement mode;
the stills show the figure beside Orso after a 15 m approach.

### Numbers, same flags both runs, the figure walking

Midday, 1280x720 windowed, fixed 12 fps timestep, `-GASPNoShots`, 3,600
frames. Bench wall time per frame at each stop (mean ms; stop 0 includes
loading and is left out of the average). Stray pid 83312 (another thread's
idle `-game` run) was alive during both. Another thread hashed 117 MB on disk
at 02:30:00Z to 02:30:07Z; that fell inside the first walking run, which is
discarded, and outside this pair (02:35:27Z to 02:37:53Z).

| Stop | Procedural Rigger (`-Rigger -HandsStudy -GASPBaseline`) | GASP Oakum walking (`-GASPTest`) |
|---|---|---|
| Market row | 8.76 | 8.80 |
| Orso's counter | 7.46 | 7.58 |
| Ice cart | 7.72 | 7.56 |
| Pear house | 7.67 | 8.38 |
| Pottery | 7.28 | 7.35 |
| Instruments | 8.79 | 7.91 |
| Public tap | 6.45 | 6.87 |
| Skyline | 5.82 | 5.81 |
| **Mean, stops 1 to 8** | **7.49** | **7.53** |

Four hundredths of a millisecond apart, inside run-to-run noise, with the GASP
figure walking and running between stops for 44 % of the samples and
standing for the rest. Within what this bench can resolve, GASP's retargeted
motion matching on Oakum costs Torrid's frame no more than the procedural
Rigger does. The bench is a short route with one figure; a crowd of them, or
the sample's traversal and interaction databases, were not measured.

Stills, face shots, profiles and bench lines of this pair:
`Previews/Studio/GASPTest/RealGame/Walking/` (local, git-ignored).
