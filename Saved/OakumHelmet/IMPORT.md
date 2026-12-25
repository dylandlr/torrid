# Clockwork helmet e9 and Thenar hands: import into Unreal (torrid-oakum only)

State on 2026-12-23 19:05Z: helmet e11, the Thenar hands and both sleeves refitted to them are imported and checked in game (`Tools/ImportClockHelmet.ps1 -Build e11`; without `-Build` it imports e9). Lens: opacity 0.50, specular 0.03, roughness 0.16. Thenar is worn with the plain sleeve and with `-Patina`; other editions get Nacre, and `-ThenarHands` forces Thenar for tests. The notes below were written before the import.

## Where things are
- Worktree: `$env:USERPROFILE\Documents\ChatGPT\torrid-oakum`, branch `claude/oakum-pr`. Local commits only; nothing pushed.
- `Content\` is a junction to the main checkout's Content, so we never write there.
- Target: the content-only plugin `Plugins\OakumClockHelmet\`, a real folder holding `OakumClockHelmet.uplugin` (CanContainContent, EnabledByDefault, no modules) and `Content\`.
  - Assets mount at `/OakumClockHelmet/`.
  - `Plugins/OakumClockHelmet/Content/` is kept out of git through the shared `.git/info/exclude` (line added; the repo `.gitignore` is unchanged).
- Inputs: `Saved\OakumHelmet\game_e9\`, 12 files (3 FBX, 9 PNG), still to be copied in. Keep `game_e8\` as the way back. SHA-256 prefixes are in `Tools/import_clock_helmet.py` (`EXPECT`); the script refuses to run on any mismatch.
- Skeleton: the existing one, taken from `/Game/Workshop/Player/OakumLeather/Live/SK_Rigger_Base`. It is used by reference and never saved.

## Commands, in order
1. Board: `python $env:USERPROFILE\Documents\ChatGPT\torrid\Saved\Collab\collab.py sync --as claude/aaa-character`.
   Then `... claim --as claude/aaa-character --hours 2 unreal "Clockwork helmet e9 and Thenar hands import + in-game checks (torrid-oakum)"`.
   Then `... board`, and confirm `unreal` shows claude/aaa-character before going on.
2. Check no game and no other Unreal of ours is running (`tasklist`). Ignore the dead UnrealEditor pid 83312 handle.
3. Compile the code switch:
   `powershell -ExecutionPolicy Bypass -File Tools\Build.ps1` (a raw Build.bat call fails: it cannot find the Windows SDK, which Build.ps1 takes from `.deps`).
   If linking fails with LNK1104, a stuck editor holds `Binaries\Win64\UnrealEditor-Torrid.dll`: rename the DLL and PDB, then build again.
4. Import: `powershell -ExecutionPolicy Bypass -File $env:USERPROFILE\Documents\ChatGPT\torrid-oakum\Tools\ImportClockHelmet.ps1`.
   - Writes `Saved\Logs\ClockHelmetImport.log`.
   - Success line: `CLOCKHELMET_OK`.
   - It must report `skeleton package ... clean` and triangles per LOD of exactly 75042 / 21031 / 4991.
   - It updates the e8 assets in place: textures, mesh and lens material. It stops before saving if a texture still names its old source file.
   - Lens opacity is the material parameter `Opacity`, 0.55 by default. To try another value from 0.50 to 0.68, set `$env:TORRID_LENS_OPACITY` and import again.
   - If it reports a dirty non-plugin package, nothing of /Game was saved; report which one.
5. Game check: `Tools\Play OakumMotion.cmd` options plus `-ClockHelmet`, helmet fit (F4 cycles the fit: helmet, unmasked, Vesper).
   The recorder can do it unattended: `python Tools\OakumMotion\Verify.py --run sweep --rate 60 --fit helmet` with `-ClockHelmet` appended (see the wrapper idea in `Saved/AAA/PR23_checks.md`). The cache is linked, so startup takes about 1 minute.
6. Close every process of ours, confirm with `tasklist`, then `collab.py done --as claude/aaa-character unreal "..."`.

## The code switch (Source/Torrid/PlayerRigger.inl)
- `-ClockHelmet` is off by default. Without it, or without `/OakumClockHelmet/SK_Helmet`, nothing changes.
- With it, the helmet is fitted through `Garment()`, which refuses a mesh on any other skeleton, and logs `CLOCKHELMET worn`. Otherwise it logs `CLOCKHELMET requested but not loaded`.
- Visibility: shown only in third person and in the helmet fit (`Dress==0`). While worn, only the shell and pads of the old helmet (`Layers[8]`, the hood layer) are hidden; its head and nape cushion stay, so the eyes read behind the smoky lenses.
- First person never shows it.

## Settled on the first Unreal runs
- The importer needs a renderer (`-AllowCommandletRendering`) and legacy FBX (`Interchange.FeatureFlags.Import.FBX=0`); both are in `ImportClockHelmet.ps1`.
- e8's LOD0 came in at 70,989 of 71,002 triangles: its FBX held 184 zero-area triangles. e9 has none, so the count must match exactly.
- The shell material is two-sided: the shell is an open surface, so its inside must draw behind the far lens.
- The helmet picks its own LOD (the body has only one): LOD1 from about 4 m, LOD2 from about 10 m at the game's 78 degree view.
- The head inside is the old hood layer's head: the full head with its back and sides pushed inwards, not cut. The open face (`Portrait`) has sculpted hair that pokes through the shell.
- The hard edge behind the far lens in e8 was the outline of the face, seen past the temple. e9 adds leather eyecups for it, ending in a padded suede lip.
- The old hood's nape cushion stays, as it covers the cut edge of the body's neck. Its brow, cheek and crown pads would poke through, so the hood's leather takes masked material copies in `Materials/Nape` that draw only the nape. The originals are untouched.
- The LOD needs both `bIgnoreLeaderPoseComponentLOD=true` and `bSyncAttachParentLOD=false`; measured LOD0 at 3 m, LOD1 at 8 m, LOD2 at 20 m.
- Stills and clip: `python -B Tools/OakumMotion/ClockShots.py` (`--off` runs the same shots without `-ClockHelmet`).

## Checks to run in game (stills at 1920x1080 or larger, Oakum leather outfit, normal lighting)
- Views: front, both three-quarters, side, back; a close-up of the goggles (eyes visible but dark).
- Poses: nod 22, look up 18, turn 45. Nothing may cut into the coat or skin, and there must be no gap at the neck.
- Each LOD forced at its real distance; walking; first person (the helmet must not block the view).
- Scale: 20.1 cm wide (LOD0 is 20.1 x 26.0 x 35.4 cm).
- Import and material faults: fix them here. Shape faults: report with a still; the cloud thread fixes those.
- Judge the lens opacity together with the eyecups.
- If time is left, the PR 23 look items in `Saved/AAA/Queue.md`: the collar's inner band reading as metal, its ragged inner edge, and F3 reach stills with the whole hand in frame.

## Thenar hands
Code: branch `claude/project-thread-b6zpnz` at `8eade5a` is merged here locally, the five forearm twist lines are in `HandStudy.inl`, and the Thenar switch is added.
- The game uses `/ThenarHands/Hand/SK_Thenar` when it exists. `-NacreHands` or `-EmberHands` brings back the older pairs, and `-LegacyTwist` turns the forearm twist off.
- The sleeve follows the hand: `PaceMeter.inl` picks `/ThenarHands/Sleeve/SK_TesseraThenar` for `SK_Thenar`.

Where the files go. They arrive in `Saved\OakumHelmet\hands_d3b5ec3\`; copy them, and keep that folder as the original. `Art` and `Saved` are real folders in this worktree, not junctions.

| From the delivery | To |
| --- | --- |
| Hand files (`SK_Thenar.fbx`, `Fit.json`, `Normal.png`, `Roughness.png` and the rest) | `Art\Rill\Thenar\` |
| `ThenarFull.json` | `Saved\Studio\Rill\` |
| Sleeve folder (`SK_TesseraThenar.fbx`, `Gauge.json` and the rest) | `Art\Tessera\Thenar\` |

Import, with the `unreal` claim and after the compile:
`powershell -ExecutionPolicy Bypass -File Tools\ImportThenar.ps1`
- It imports the hand and the sleeve together and runs `-Verify` after each.
- It compares the time and size of every file under `Content` before and after, and stops with a list if any changed.
- Success line: `THENAR_IMPORT_OK`. Assets land in `Plugins\ThenarHands\Content`, which git ignores.
- A rebuilt FBX is refused while an older `SK_Thenar` or `SK_TesseraThenar` exists. Move the old asset aside first.

Check in game: hands at rest, walking, F3 reach and the examine clip with the wrist bent; the sleeve against the wrist; pistol and other grips, which were fitted to the thinner Nacre palm.

The merge was made without a normal `git merge`, because git must not write through the `Content` junction. `Content/AudioSource/Orchestra/Credits.txt` is marked skip-worktree for that reason. The same file was already in the main checkout.

## Collar material and test patches (2026-12-23)

- Collar band: `Tools/ImportCollarGrain.ps1` makes `/OakumClockHelmet/Materials/Collar/M_OC_Edge` from Codex's material, which it only reads. It refuses to run if the asset exists. `-LegacyCollar` in the game keeps the original material.
- Boots (2026-12-24): `Tools/ImportBootSides.ps1` makes two-sided copies of the boot materials in `/OakumClockHelmet/Materials/Boot/`. 31% of the boot's visible surface faces inward in the supplied mesh, and the game did not draw it. `-LegacyBoots` keeps the originals. The log line is `BOOTS both sides on N of N slots`. Imported and seen in Unreal on 2026-12-24: the holes are gone, standing and running. The one material, `M_OC_Lasts`, is not in git, so run the import in every other checkout that has the plugin. `ClockShots.py --set boots` films old and new.
- `skylight-test.patch` (beside this file) is the sky light test, not applied. Its switch is `-SkyLightTest`.
- `cuff-bounds.patch` is applied in source but not built yet: build it with the next import. It stops the first-person sleeve being culled during the F3 reach. The sleeve is `SK_Tessera` only with `-Patina`.
- Hands import captures: one run with `-Patina`, so the Thenar sleeve is worn, and one default run without it. In the default run, check the Thenar hands against the default sleeve for a gap or skin cutting through, and report any.
- Human walk (2026-12-25): `Tools/ImportHumanWalk.ps1 -Fbx <A_Rigger_Walk_Human.fbx>` makes `/OakumClockHelmet/Walk/A_Rigger_Walk_Human` and writes nothing else. `-HumanWalk` plays it, `-LegacyWalk` keeps the old walk. The log line is `RIGGER WALK human, 65 frames, 161.0 cm a stride`. `HumanByDefault` in PlayerRigger.inl makes it the default.
- Weight-shifting stand (2026-12-25): the same script with `-Fbx <A_Rigger_Stand_Shift.fbx>` makes `/OakumClockHelmet/Walk/A_Rigger_Stand_Shift`. `-HumanStand` plays it, `-LegacyStand` keeps the old stand. The log line is `RIGGER STAND shifting, 841 frames`. `ShiftByDefault` in PlayerRigger.inl makes it the default.
