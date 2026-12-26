# claude/oakum-integration-2 (local only, not pushed)

Base: Codex's final handoff drop 6dc47bb (drop/oakum-leather/20261222T190735-6dc47bb, codex/warden 19:07Z, on f69773e;
supersedes 6593859 and f3d0b37). Plus Source/Torrid/VeyUI.h and VeyPalette.h read-only from codex/vey-interface f5ff2aa3
(blobs c79788b, ec2f96a; owned by the Vey interface thread) so Codex's BoroughVisit.inl compiles as written. Merged: main
12ca28f (PR 17, PR 8's Oakum), fetched by URL. Rules: Codex is the base wherever it is ahead; main kept only where it adds
what Codex lacks; Hood stays Layers[8]; suit, face, Vesper mask and collar untouched; default hair OakComb with
simulation off (Codex's WardenHair.cpp default; -WardenSimLocks opts in). The earlier claude/oakum-integration (on
f3d0b37) is kept as a reference only.

Auto-merged: BoroughVisit.inl (Codex's file, with its VeyUI use and Oakum camera hunks), TideAudio.cpp, and every file
only one side touched.

| File | Hunk | Codex (6dc47bb) | main (12ca28f) | Resolution |
| --- | --- | --- | --- | --- |
| Config/DefaultEngine.ini | 1 | r.SkinCache.CompileShaders=True | same + comment + r.SkinCache.Mode=1 | main (superset) |
| Source/Torrid/Torrid.Build.cs | 1 | Case.png runtime dependency; HairStrandsCore, Niagara private | TidePhysics.json runtime dependency; RenderCore, HairStrandsCore public | union: both dependencies, RenderCore public, HairStrandsCore + Niagara private (Codex) |
| Torrid.uproject | 1 | 2-space format, HairStrands | tab format, HairStrands + AlembicHairImporter | Codex format + AlembicHairImporter |
| HandStudy.inl | 1 | no groom includes | GroomComponent/GroomAsset/GroomBindingAsset includes | main |
| HandStudy.inl | 2 | MorphTarget + skeletal render data includes (OakumLeather) | none | Codex |
| HandStudy.inl | 3 | no edition redirect | Models/RiggerDefault.txt redirect (PR 8) | main |
| HandStudy.inl | 4 | none | Atelier hand layer on the first-person arms | main |
| HandStudy.inl | 5 | Leather.Start; Dress forced to 1 only when !Leather.Live | Dress forced to 1 | Codex (superset) |
| PlayerRigger.inl | 1 (whole file) | 17 Dec base + Oakum Leather + Warden hunks | PR 8: Bistre/groom, Atelier, Tailored marker, cost ledger, etc. | main's file with Codex's 10 hunks re-applied verbatim: OakumLeather.inl + WardenHair.inl includes; FOakumLeather Leather, FWardenHair Locks, OakumTest.inl; Asset() Live lookup; Leather.Init(...,Layers[8],Layers[4],Layers[5]); Locks.Show before the !World return; RearLook bounce under RiggerView==3; Leather.Animate after Drape.Solve; Leather.Apply(...,Layers[5]) + Locks.Pose after Expression.Update; OakumProof → RecordLeather in Proof |

Checks done without a build: no conflict markers; every symbol the Codex hunks use is defined in OakumTest.inl,
OakumLeather.inl (Init/Apply take Hood, Sling=Layers[4] Trim, Mantle=Layers[5]) or WardenHair.inl (FWardenHair,
Show, Pose); main's garment order still Boot, Belt, Hide, Coat, Trim, Mantle, Sleeves, Gloves, Hood. Not verified
yet: compile, test_player_assets.py, -Rigger still (queued for the unreal item after GASP).

Ignored files Codex says the build needs, which stay in the main checkout (not copied): Content/Workshop/Player/
OakumLeather, OakumClock, Content/Workshop/Crest/WardenFlow (G_OakComb, M_FlowLocks, G_OakBound), Saved/Crest/Oak*.wgr,
Saved/WardenDetail/Oakum.

## Vey interface merge (19:17Z)

Merged claude/vey-interface b318866 (the Vey thread's f5ff2aa3 on main 12ca28f) in place of the read-only
VeyUI.h / VeyPalette.h / VeyRegion.inl picks (92a20b4, 60bb98a). No conflicts. Checked after the merge:
- VeyUI.h, VeyPalette.h, VeyRegion.inl are byte-identical to b318866 (the earlier picks are superseded, not edited).
- BoroughVisit.inl equals b318866's interface version plus only 6dc47bb's Oakum camera lines: RearPC/RearLook
  (-OakumMotion, Backslash or -OakumRear turns the portrait 180 deg), the Harness height and FOV, and PlayerLens (keeps
  the close lens on the player in Oakum's portrait). Nothing else differs.
Not compiled yet. Interface files are owned by the Vey thread; compile errors in them go to that thread, not patched here.

## Fresh worktree and Vey fc224c9 (19:45Z)

torrid-rah3mb had junctions into the main checkout for Previews, Art, Saved, Content, Builds, .deps and
DerivedDataCache, so its branch switches and stashes wrote into main's tracked Previews/Art/Saved files (reported;
the Drive library thread restored Previews/Studio from stash@{0}). Its Previews, Art and Saved links were removed
(rmdir, link only) and that worktree is parked. Work continues in torrid-oakum on local branch claude/oakum (from
d9f4b85), where only Content, .deps and DerivedDataCache are linked; the hair-sim inputs are copied into its Saved.

Merged PR 22's claude/project-thread-a2k5jf at fc224c9 (contains b318866; adds place-name stroke and coordinates in
BoroughVisit.inl, text backing in Plates.cpp, StreetMap.cpp, TideHUD.cpp, and the interface guide). No conflicts.
Checked: Plates.cpp, StreetMap.cpp, TideHUD.cpp, VeyUI.h, VeyPalette.h, VeyRegion.inl identical to fc224c9;
BoroughVisit.inl = fc224c9 plus only 6dc47bb's Oakum camera lines (RearLook/OakumRear, Harness, PlayerLens).
The branch has since moved to 90179c4 (Studio theme for the character and heron page); not merged, as asked.

## Codex leather handoff 1c3808b (21:40Z)

codex/leather handed `leather` to claude/aaa-character at 21:33Z: codex/leather 1c3808b on main 12ca28f (motion rig,
fitted masks, mesh checks; evidence in ~/Documents/Codex/2026-12-21/use/outputs/Oakum/Motion/Handoff.md and Results.md).
Its note: bring over the five glove/sleeve parent-bounds lines and the recorder 3 line, Tools/OakumMotion, the launchers
and the guides, without overwriting the other integration. Merged 1c3808b; 4 conflicts, resolved to our side plus
exactly those lines:
- Source/Torrid/PlayerRigger.inl (1 hunk): ours + Garment(): Gloves and Sleeves use the attach-parent bound when
  FOakumLeather::Enabled() (a raised hand is not culled by a close camera). Result is identical to 1c3808b's file
  (ignoring whitespace), i.e. our earlier Leather/Warden integration matches Codex's own.
- Source/Torrid/OakumTest.inl (2): ours + the "OAKUM recorder 3 full panels ... fixed dt" log line. Equals 1c3808b's.
- Source/Torrid/OakumLeather.inl (1, add/add): ours; differs from 1c3808b only by a blank line.
- Source/Torrid/Torrid.Build.cs (1): ours (Case.png and TidePhysics.json runtime dependencies; RenderCore public;
  HairStrandsCore, Niagara private), a superset of 1c3808b's modules.
Added cleanly: Docs/OakumClock.md, Docs/OakumMotion.md, Tools/OakumMotion (Closest.py, Panels.py, Verify.py,
panels.npz, stream.py, surfaces.json), Tools/Play OakumClock/OakumLeather/OakumMotion.cmd. Hood Layers[8], Mantle
Layers[5] unchanged. Porter shim 706ba34 kept. Not built yet.
