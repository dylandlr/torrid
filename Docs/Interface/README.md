# Torrid in one place

Open [Torrid](../../Torrid.html) at the root of the game project. The project menu works offline. Play Torrid.cmd and Play Greater Vey.cmd start the game. With the editor and local module installed they start the current development build. They can fall back to a packaged build which may be older.

## What to edit

| Purpose | Source |
| --- | --- |
| Current campaign and opening | [Torrid.md](../Campaign/Torrid.md) |
| Story Agent world seed | [Torrid.json](../Campaign/Torrid.json) |
| Supporting story material | Docs/Campaign/Review and Docs/Campaign/Previous draft |
| Current game implementation | Source/Torrid and Content |
| Shared screen components | [Interface guide](Interface%20guide.html), base.css, mark.svg and symbols.svg |
| In-game artwork | [Art notes](Art%20notes.md), [fal generation record](Fal%20artwork.json) and [production assets](../../Content/Story/Ink) |
| Web journal paintings | Case.png and Harbour.png |
| Journal presentation | journal.py, journal.template, journal.css and journal.js |
| Studio and help pages | studio.py, studio.css, rain.py and rain.css |
| Story Agent and private archive presentation | desktop.py, reports.py, archives.py and their stylesheets |
| Unreal controls | Source/Torrid/VeyUI.h and TideHUD.cpp. Generate VeyPalette.h from base.css. |

Campaign edits belong in Docs/Campaign. Existing playable scenes still use their own script. Updating the book does not change game logic, dialogue, recording or save data. The Story Agent world is a starting state. Its working database is separate. Keep that database, the private reference archive and third-party studies out of the game package.

## Build

From the project root with Python 3.11 or later, run the following. The second command verifies the generated kit, campaign reader and Studio pages without writing.

```powershell
python -B Docs/Interface/build.py
python -B Docs/Interface/build.py --check
```

For the local archive use the same commands with `--export "path/to/outputs"` pointing to the existing outputs folder. This refreshes the reader at its original path, the interface files, the desktop presentation and the archive and report themes. Keep both readers at their existing paths to retain browser bookmarks. Their preferences and bookmarks are stored per browser and file. Re-export only after any useful edits have been brought back into the project. The build skips unchanged files. ZIP bundles are separate local snapshots.

For a changed game header, painting or HUD, run `.\Tools\Build.ps1 -Target TorridEditor` and verify the game at the target resolution. Include Content/Story/Ink when packaging. No other art or research files need to ship with the game.

## Screen rules

Use a dark field and a single strong focal point. Keep reading copy on ivory or dark enamel. Use a serif for story text and a narrow sans for actions. Use the compass seal once. Keep controls live, including on top of illustrations. Label the active selection and pair the turquoise highlight with a diamond, a shaped edge or an underline. Preserve keyboard focus, contrast, touch size, reduced motion and the print layout. The native menus use the painted backgrounds in Content/Story/Ink, the brush atlas for selections, and Barlow Condensed for short action labels. The web reader keeps its engraved folio. See [Screen studies](Screen%20studies.html) to compare 14 game layouts to the local reference archive.

Check a short desktop viewport, a 320-pixel phone and a large desktop. Try keyboard navigation, deep links, the loupe, bookmarks, print and recovery when browser storage is unavailable.

## In-game screens

Open the [screen gallery](../../Previews/Interface/index.html) for the current 1600 × 900 captures. The [sky comparison](../../Previews/Interface/sky.html) uses the previous save menu, Exchange and Iona captures alongside the current build. Use the PNG links to see the original pixels.

After building TorridEditor, run this command from the project root with PowerShell 5.1 or later, Python, Pillow and NumPy installed.

```powershell
.\Tools\ReviewUI.ps1
```

Each run uses a new TorridQA directory under Saved. Use `-Set Main` or `-Set Region` to run one sequence. The test drives the game pawn and native HUD in unattended editor play. The Greater Vey sequence includes the development Ash Stairs route. The harness supplies saved progress, character flags, simulated write failures and combat outcomes for repeatable captures. These screenshots show representative content in each layout. They do not test every possible story branch or controller.

The tool checks the required files in screens.json and tests the PNGs for the known sky coverage warning. If a precondition fails, inspect the matching mode log before publishing. Run `python -B Docs/Interface/shots.py Previews/Interface` to rebuild the local index after updating the approved PNGs in shots and copying the corresponding screens.json. Three original PNGs in the before directory and the matching same-layout Exchange-test.png enable the comparison. Keep private player profiles and logs out of the gallery.

## Keeping the UI together

The [before-and-after viewer](Before%20and%20after.html) pairs the approved PNGs under Previews/Interface/shots with the matching baselines under Previews/Interface/previous. Neither folder depends on an Unreal test profile. Keep both alongside Content/Story/Ink, the story portraits, typefaces and licenses when moving the project. These assets and the gallery are excluded from normal Git tracking.

Run the following in the project root to verify the comparison, the gallery ZIP and the optional private studies. Substitute the path to the local visual archive. Omit the archive option when the private collection is unavailable.

```powershell
python -B Docs/Interface/review.py --archive "path/to/outputs"
```

The interface guide carries reduced copies of every capture, the six paintings and the game typefaces, so it opens offline from any folder. A normal build keeps the pictures it already has. After approving new captures, run `python -B Docs/Interface/guide.py --plates Previews/Interface`. If a screen is added to screens.json, list it under SCREENS in guide.py with its renderer and controls.

After approving new captures and rebuilding the gallery with shots.py, add `--apply` to refresh the viewers and screenshot ZIP. Only the original Torrid gallery goes into that ZIP. The studies keep local links to the private archive.
