# Clockwork helmet e8: import into Unreal (torrid-oakum only)

State on 2026-12-23 ~09:50Z: compiled, imported and saved in the plugin; in-game checks passed (stills and clip in `Saved/OakumMotion/20261223-035909-clock-on`).

## Where things are
- Worktree: `C:\Users\delar\Documents\ChatGPT\torrid-oakum`, branch `claude/oakum-pr`. Local commits only; nothing pushed.
- `Content\` is a junction to the main checkout's Content, so we never write there.
- Target: the content-only plugin `Plugins\OakumClockHelmet\`, a real folder holding `OakumClockHelmet.uplugin` (CanContainContent, EnabledByDefault, no modules) and `Content\`.
  - Assets mount at `/OakumClockHelmet/`.
  - `Plugins/OakumClockHelmet/Content/` is kept out of git through the shared `.git/info/exclude` (line added; the repo `.gitignore` is unchanged).
- Inputs: `Saved\OakumHelmet\game_e8\`, 12 files (3 FBX, 9 PNG, 64 MB), copied in by the coordinator. SHA-256 prefixes are in `Tools/import_clock_helmet.py` (`EXPECT`); the script refuses to run on any mismatch.
- Skeleton: the existing one, taken from `/Game/Workshop/Player/OakumLeather/Live/SK_Rigger_Base`. It is used by reference and never saved.

## Commands, in order
1. Board: `python C:\Users\delar\Documents\ChatGPT\torrid\Saved\Collab\collab.py sync --as claude/aaa-character`.
   Then `... claim --as claude/aaa-character --hours 2 unreal "Clockwork helmet e8 import + in-game checks (torrid-oakum)"`.
   Then `... board`, and confirm `unreal` shows claude/aaa-character before going on.
2. Check no game and no other Unreal of ours is running (`tasklist`). Ignore the dead UnrealEditor pid 83312 handle.
3. Compile the code switch:
   `powershell -ExecutionPolicy Bypass -File Tools\Build.ps1` (a raw Build.bat call fails: it cannot find the Windows SDK, which Build.ps1 takes from `.deps`).
   If linking fails with LNK1104, a stuck editor holds `Binaries\Win64\UnrealEditor-Torrid.dll`: rename the DLL and PDB, then build again.
4. Import: `powershell -ExecutionPolicy Bypass -File C:\Users\delar\Documents\ChatGPT\torrid-oakum\Tools\ImportClockHelmet.ps1`.
   - Writes `Saved\Logs\ClockHelmetImport.log`.
   - Success line: `CLOCKHELMET_OK`.
   - It must report `skeleton package ... clean` and triangles per LOD of about 71002 / 20391 / 4927.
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
- LOD0 comes in at 70,989 triangles: its FBX holds 184 zero-area triangles and the importer drops some.
- The shell material is two-sided: the shell is an open surface, so its inside must draw behind the far lens.
- The helmet picks its own LOD (the body has only one): LOD1 from about 4 m, LOD2 from about 10 m at the game's 78 degree view.
- The head inside is the old hood layer's trimmed head, not the open face (`Portrait`), whose sculpted hair pokes through the shell.
- The old hood's nape cushion stays, as it covers the cut edge of the body's neck. Its brow, cheek and crown pads would poke through, so the hood's leather takes masked material copies in `Materials/Nape` that draw only the nape. The originals are untouched.
- The LOD needs both `bIgnoreLeaderPoseComponentLOD=true` and `bSyncAttachParentLOD=false`; measured LOD0 at 3 m, LOD1 at 8 m, LOD2 at 20 m.
- Stills and clip: `python -B Tools/OakumMotion/ClockShots.py` (`--off` runs the same shots without `-ClockHelmet`).

## Checks to run in game (stills at 1920x1080 or larger, Oakum leather outfit, normal lighting)
- Views: front, both three-quarters, side, back; a close-up of the goggles (eyes visible but dark).
- Poses: nod 22, look up 18, turn 45. Nothing may cut into the coat or skin, and there must be no gap at the neck.
- Each LOD forced at its real distance; walking; first person (the helmet must not block the view).
- Scale: 20.1 cm wide (LOD0 is 20.1 x 26.0 x 35.4 cm).
- Import and material faults: fix them here. Shape faults: report with a still; the cloud thread fixes those.
- Do NOT import the Thenar hands or touch `tessera_fit.py` or SK_Tessera; the hands thread is working on the wrist.
- If time is left, the PR 23 look items in `Saved/AAA/Queue.md`: the collar's inner band reading as metal, its ragged inner edge, and F3 reach stills with the whole hand in frame.
