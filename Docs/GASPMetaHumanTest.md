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

## Engine/version compatibility (checked 2026-12-17)

- Torrid's `EngineAssociation` is **5.9** (`Torrid.uproject`).
- Epic's own blog confirms GASP was updated through UE 5.8. There is no public
  confirmation yet that the Fab listing has a 5.9-verified build; this has to
  be checked directly in the Epic/Fab launcher on DylPC before import, and the
  project may need the "allow newer engine version" override if Fab still
  lists 5.8 as the ceiling.
- Mesh to MetaHuman and MetaHuman Creator are current built-in UE plugins;
  Epic's docs don't call out a 5.9-specific blocker, but this still needs a
  live check once the editor opens, same as GASP.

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

1. Open Torrid in editor on DylPC, install GASP from Fab into a disposable
   test project first (not Torrid directly) to confirm the 5.9 install even
   works before touching the real project.
2. If it opens clean on 5.9, migrate only the GASP content needed for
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
