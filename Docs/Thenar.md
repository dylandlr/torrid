# Thenar • Hands with depth

![Open hand before and after](Thenar/Open.jpg)

![Hand on the Black Lacquer pistol before and after](Thenar/Pistol.jpg)

The Nacre hands looked right from above and below, and like a plank from the side. These two pictures show that first fix, before the wrist work below.

The next step, real finger sizes and joints that keep their shape, is in [HandStudy.md](HandStudy.md).

## Cause

`Tools/rill_fit.py` lays the artist's relaxed hand flat with one smooth warp. The warp is pinned along the bone lines only, so nothing held the back of the hand and the palm apart. Measured on the same vertices, in centimetres:

| Place | Artist's hand | Nacre | Thenar |
| --- | --- | --- | --- |
| Heel of the thumb, back to palm | 4.8 | 2.8 | 3.6 |
| Palm below the middle finger | 2.7 | 1.5 | 2.4 |
| Middle finger, middle bone, depth over width | 0.99 | 0.74 | 0.95 |

Textures and pores were not the cause. The streaks around the UV islands in the maps are padding outside the used area.

## Change

`Tools/thenar_fit.py` keeps the outline seen from above, the UVs, 51 bones and bind pose. Finger weights are unchanged. Weights change at the wrist and, by a small amount, at the heel of the palm. It measures how high each vertex sits above its own bone in the artist's hand and puts that depth back at 86% scale. The thumb gets one scale in every direction across its bones. The web of the thumb keeps its Nacre shape, because it already folds as tightly as it can. No vertex moves more than 6.8 mm. The skin reads less glossy, with a rougher map and firmer pores. The nails keep their polish.

## Wrist and forearm

![Straight wrist before and after](Thenar/WristStraight.jpg)

![Wrist and sleeve, straight, at rest and bent](Thenar/WristSleeve.jpg)

![Bare hand in the examine clip, wrist bent](Thenar/WristBent.jpg)

"Before" is the first Thenar build. The arm always had a wrist joint and two twist bones, and the bind pose is straight. Three things were wrong:

* `rill_fit.py` spread the hand's pull over about 10 cm of forearm. The clips bend the wrist back by 17 to 47 degrees, so the arm bent like a hose about 4 cm above the wrist crease. The sleeve had the same spread.
* The first Thenar build left the wrist 3.1 cm thick between two thicker neighbours, which showed as a pinch.
* When the game turns a hand after the clip has played, nothing turns the forearm with it.

`thenar_fit.py` now ends the hand's pull 3.5 cm above the joint and fills the pinch. For Thenar, `tessera_fit.py` binds the sleeve and its dial to the forearm only. `Source/Torrid/WristTwist.inl` sets the two twist bones to 32% and 64% of the hand's real roll, as the last step of each frame. No bones were added. The twist applies to the Thenar hand only.

| Check | Before | Now |
| --- | --- | --- |
| Forearm skin turned by a wrist bend, 3.5 cm or more above the joint, worst frame | 24.9° | 0.0° |
| Sleeve turned by a wrist bend, worst frame | 26° | 0.0° |
| Thinnest part of the wrist in the bind pose, before the girth below | 3.14 cm | 3.54 cm |
| Skin through skin, and sleeve through skin, with the twist rule alone, before the bend limit | not run | 1,257 frames of 16 clips (every third frame of walk, run and breath), 0 contacts |

`Tools/wrist_check.py` measures the bend and `Tools/test_wrist_twist.py` tests the twist code against stand-ins for the engine types. Nothing here has been compiled or run in Unreal: not `WristTwist.inl`, not the sleeve choice in `PaceMeter.inl` (which is live code and compiles at the next build), and neither importer. [HandStudy.patch.md](Thenar/HandStudy.patch.md) lists the five lines that hook it up. `-LegacyTwist` turns it off.

`wrist_check.py` also compares the bind pose with `Art/Rill/ThenarBefore`, a build from commit 7907795. It skips that comparison when the folder is absent.

Three limits remain. The sleeve mouth shows a dark gap around the wrist, which was there before. The clips themselves still ask for the same bends; the limit below is what softens them in play. The plain sleeve has a few shading marks about 1 mm wide along its edge, which are in the original cloth.

### Girth

The wrist looked starved, most of all from the side. The US Army survey of 2012 (NATICK/TR-15/007) gives men a wrist of 17.6 cm round, a hand of 19.3 cm and a forearm of 31.0 cm (flexed). This hand is 17.8 cm long, so about 16.3 cm fits it. `Tools/wrist_shape.py` holds the change and `thenar_fit.py`, `arm_fit.py` and the table in `SleeveCloth.h` follow it. It was settled in four rounds, each judged from eight fixed cameras, seven round the arm and the player's eye.

| At the narrowest | Before | Now | Target |
| --- | --- | --- | --- |
| Girth | 13.9 cm | 15.7 cm | 15.6 to 17.0 |
| Across | 5.2 cm | 5.7 cm | 5.6 to 6.2 |
| Palm to back | 3.55 cm | 4.25 cm | 4.0 to 4.6 |
| Depth to width | 0.68 | 0.75 | 0.69 to 0.76 |
| Wrist width to palm width | 0.70 | 0.75 | 0.64 to 0.76 |

The girths come from the survey. The width and depth targets are derived from them and from the shape of scanned forearms. Skin moves 4.4 mm at most. From 5.5 cm past the joint to the finger tips nothing moves, and between 3 and 5.5 cm, at the heel of the hand, it moves 1.4 mm at most, so check grips there. Bones and weights are the same. The plain sleeve `SK_CuffsThenar` has to be refitted with `cuff_fit.py`, or the new wrist comes through it.

## Bend limit

The clips lean the hand up to 45 degrees towards the thumb or little finger. That is more than a wrist does comfortably. `WristTwist.inl` now also limits the bend, before it sets the twist. The limit is an ellipse: 40 degrees towards the palm or the back, 25 degrees towards the thumb or little finger. When a clip asks for more, the forearm turns about the wrist until the bend is on the limit, and the shoulder, which is out of view, shifts to match. The hand and anything it holds do not move. The elbow moves by 9.6 cm at most.

| Clip | Largest lean before | After |
| --- | --- | --- |
| Rest | 30° | 25° |
| Stride | 37.5° | 25° |
| Dash | 41° | 25° |

`Tools/test_wrist_twist.py` runs the real file against stand-in engine types on 1,494 authored frames and finds no hand moved.

The limit does not repair a wrist rotation copied from another rig. The folded wrists in the captures of 23 December came from the `-AtelierHands` switch, which put the body's wrist rotations on the first-person arms. Those two rigs have different bind poses, so that copy must stay off for these arms.

## Plain sleeve

The default sleeve in the OakumLeather and OakumClock editions, `SK_Rigger_Cuffs`, was fitted to the older, thinner hand. On Thenar it cuts the skin, and its mouth followed the hand by up to 73%. `Tools/cuff_fit.py` makes a separate copy, `SK_CuffsThenar`. It binds the mouth to the forearm and opens the lining and edge by up to 9.2 mm and 2.9 mm. The cloth keeps its shape. The original asset is not changed.

| Check | Original sleeve | `SK_CuffsThenar` |
| --- | --- | --- |
| Places where it cuts the skin in the bind pose | 534 | 0 |
| Smallest gap to the skin in the bind pose | cuts in | 1.5 mm |
| Both Thenar sleeves in motion, with the bend limit, `Tools/wrist_sweep.py` | not run | 1,320 frames of 16 clips (every third frame of walk, run and breath), 0 contacts |

`PaceMeter.inl` picks it when the hands are `SK_Thenar` and the edition is OakumLeather or OakumClock. If the asset is missing it logs a warning.

```powershell
$env:TORRID_CUFFS='<path to SK_Rigger_Cuffs.fbx>'
python Tools/cuff_fit.py
./Tools/ImportCuffs.ps1
./Tools/ImportCuffs.ps1 -Verify
```

The import writes `/ThenarHands/Sleeve/SK_CuffsThenar` and takes its materials from the edition's own sleeve. The importer has only been run against a stand-in for the Unreal Python module.

## Detailed skin

`skin_detail.py` adds what the plain maps lack at arm's length: creases across the finger and thumb joints, the fine net of lines, and uneven colour with redder knuckles and fingertips. It lays them out on the hand in centimetres, so they cross the seams of the picture. The nails keep their gloss.

```
python Tools/skin_detail.py <hand.npz> <Albedo.png> <Normal.png> <Roughness.png> Art/Rill/Thenar
```

`hand.npz` holds the bind pose: `v`, `n`, `t`, `uv` by corner, and `bn`, `bp` for bone names with head and tail. `Albedo.png` is the shared skin colour, `Ember/Albedo`. With `SkinAlbedo`, `SkinNormal` and `SkinRoughness.png` in `Art/Rill/Thenar`, `ImportNacre.ps1 -Hand Thenar` puts them on `M_Thenar` under those names. If `SK_Thenar.fbx` is not in that folder, only the skin of the hand already in the project changes. The plain maps stay in the project. Take the three files away and import again to go back. Seen in Blender only.

## Thumbs

The clips and the old fist bent the thumb about the wrong line. Its two outer joints fold about the width of the nail, which in the bind pose is about (.38, -.35, .86) for the middle joint and (.40, -.23, .89) for the tip. The old line was about 70 degrees away from that, so the thumb bent sideways and looked broken from the side. The mesh and weights were right and did not change.

The angles live in `Source/Torrid/ViewHands.h` on the first-person branch (PR 26, b8cf424), and their reasons are in `Docs/ViewHands.md`. The first Unreal film of them showed two faults in motion and a dark slot under the index. A second set of angles and timings fixes those in Blender: there the thumb sinks at most 0.12 cm into the hand through every fidget, the drift, the run, and into and out of the run. The old angles gave 0.59 cm. That second set has not been seen in Unreal yet.

## Checks

| Check | Result |
| --- | --- |
| Skin through skin, `rill_sweep.py`, every frame of six clips | 632 frames, 0 contacts |
| The same test on 1,065 frames, with the bell and slip clips added | 0 contacts |
| Unreal import and in-game view | **not done** |

Grip poses fitted to Nacre need fitting again, because the palm and pads are thicker. The wrist work moved nothing more than 4 cm past the joint towards the fingers.

## Build and import

Build Nacre first ([Nacre.md](Nacre.md)). `nacre_fit.py` can stop on its face check with the bpy 5.3.1 wheel, because two vertices sort in the other order there.

`thenar_fit.py` needs SciPy and Pillow, and Blender's bundled Python is not known to include them (not checked on Windows). The tested route is Python with `bpy` 5.3.1, NumPy, SciPy and Pillow, running `python Tools/thenar_fit.py`. Set `$blender` as in [Nacre.md](Nacre.md).

Move an old `Art/Rill/Thenar` aside first. Before importing a rebuild, delete an older `SK_Thenar` and `SK_TesseraThenar` in the project. The Nacre Tessera assets must already be in the project. The block stops when a command fails.

```powershell
try {
    function Confirm-Exit { if($LASTEXITCODE){throw 'The last command failed.'} }
    python Tools/thenar_fit.py; Confirm-Exit
    $env:TORRID_PALM='Thenar'; $env:RILL_STEP='1'
    & $blender -b --factory-startup --disable-autoexec --python-exit-code 5 --python Tools/rill_sweep.py; Confirm-Exit
    & $blender -b --factory-startup --disable-autoexec --python-exit-code 5 --python Tools/tessera_fit.py; Confirm-Exit
    ./Tools/ImportNacre.ps1 -Hand Thenar
    ./Tools/ImportNacre.ps1 -Hand Thenar -Verify
    ./Tools/ImportTessera.ps1 -Hand Thenar
    ./Tools/ImportTessera.ps1 -Hand Thenar -Verify
} finally {
    Remove-Item Env:TORRID_PALM,Env:RILL_STEP -ErrorAction SilentlyContinue
}
```

Import the hand and its sleeve together. Both go into a content plugin, `Plugins/ThenarHands`, and the Thenar run saves nothing in `/Game`:

| Asset | Path |
| --- | --- |
| Hand | `/ThenarHands/Hand/SK_Thenar`, with `M_Thenar`, `Normal` and `Roughness` |
| Sleeve | `/ThenarHands/Sleeve/SK_TesseraThenar` |

The plugin's `Content` folder stays out of git, so back it up with the rest of the runtime content. `Config/DefaultGame.ini` lists the plugin for cooking. That is not tested in a packaged build. The old sleeve, `SK_Tessera`, stays for the Nacre hands.

The game still draws Nacre. `HandStudy.inl` needs a switch for Thenar, which lands with the character branch that is already editing that file.
