# Clockwork helmet e8: import into Unreal (torrid-oakum only)

State on 2026-12-23 ~09:15Z: prep done, nothing imported, no Unreal run yet.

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
   `C:\Program Files\Epic Games\UE_5.9\Engine\Build\BatchFiles\Build.bat TorridEditor Win64 Development -Project="C:\Users\delar\Documents\ChatGPT\torrid-oakum\Torrid.uproject" -WaitMutex -NoHotReloadFromIDE`
4. Import: `powershell -ExecutionPolicy Bypass -File C:\Users\delar\Documents\ChatGPT\torrid-oakum\Tools\ImportClockHelmet.ps1`.
   - Writes `Saved\Logs\ClockHelmetImport.log`.
   - Success line: `CLOCKHELMET_OK`.
   - It must report `skeleton package ... clean` and triangles per LOD of about 71002 / 20391 / 4927.
   - If it reports a dirty non-plugin package, nothing of /Game was saved; report which one.
5. Game check: `Tools\Play OakumMotion.cmd` options plus `-ClockHelmet`, helmet fit (F4 cycles the fit: helmet, unmasked, Vesper).
   The recorder can do it unattended: `python Tools\OakumMotion\Verify.py --run sweep --rate 60 --fit helmet` with `-ClockHelmet` appended (see the wrapper idea in `Saved/AAA/PR23_checks.md`). The cache is linked, so startup takes about 1 minute.
6. Close every process of ours, confirm with `tasklist`, then `collab.py done --as claude/aaa-character unreal "..."`.

## The code switch (Source/Torrid/PlayerRigger.inl, 21 lines)
- `-ClockHelmet` is off by default. Without it, or without `/OakumClockHelmet/SK_Helmet`, nothing changes.
- With it, the helmet is fitted through `Garment()`, which refuses a mesh on any other skeleton, and logs `CLOCKHELMET worn`. Otherwise it logs `CLOCKHELMET requested but not loaded`.
- Visibility: shown only in third person and in the helmet fit (`Dress==0`). While worn, the old helmet (`Layers[8]`, the hood layer) is hidden and the face (`Portrait`) is shown, so the eyes read behind the smoky lenses. Hair is already hidden in that fit.
- First person never shows it.

## Things to confirm on the first Unreal run (written blind; API names not yet checked in 5.9)
- `SkeletalMeshEditorSubsystem.import_lod`, `get_num_sections` / `get_lod_material_slot` (the script falls back to `mesh.get_num_sections(lod)`), and `SkeletalMesh.get_num_triangles`. Fix the names if the log shows AttributeError.
- The FBX's lens slot must be named with lens, glass or smoky. The script fails clearly if not; then read the slot names from the log and adjust `LENS_WORDS`.
- `update_skeleton_reference_pose=False` keeps the shared skeleton's bind pose. If the import still marks the skeleton dirty, it is not saved (only `/OakumClockHelmet/` packages are saved).
- Lens material: translucent, surface lighting, base colour 0.010/0.012/0.011, opacity 0.68, roughness 0.16, specular 0.25, no clear coat. Check sorting and flicker on the far lens; if it flickers, set the lens section's translucency sort priority.

## Checks to run in game (stills at 1920x1080 or larger, Oakum leather outfit, normal lighting)
- Views: front, both three-quarters, side, back; a close-up of the goggles (eyes visible but dark).
- Poses: nod 22, look up 18, turn 45. Nothing may cut into the coat or skin, and there must be no gap at the neck.
- Each LOD forced at its real distance; walking; first person (the helmet must not block the view).
- Scale: about 19.6 cm wide.
- Import and material faults: fix them here. Shape faults: report with a still; the cloud thread fixes those.
- Do NOT import the Thenar hands or touch `tessera_fit.py` or SK_Tessera; the hands thread is working on the wrist.
- If time is left, the PR 23 look items in `Saved/AAA/Queue.md`: the collar's inner band reading as metal, its ragged inner edge, and F3 reach stills with the whole hand in frame.
