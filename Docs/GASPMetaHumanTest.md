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
