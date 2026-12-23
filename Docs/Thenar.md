# Thenar • Hands with depth

![Open hand before and after](Thenar/Open.jpg)

![Hand on the Black Lacquer pistol before and after](Thenar/Pistol.jpg)

The Nacre hands looked right from above and below, and like a plank from the side. These two pictures show that first fix, before the wrist work below.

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

`thenar_fit.py` now ends the hand's pull 3.5 cm above the joint and fills the pinch. `tessera_fit.py` binds the sleeve and its dial to the forearm only. `Source/Torrid/WristTwist.inl` sets the two twist bones to 32% and 64% of the hand's real roll, as the last step of each frame. No bones were added.

| Check | Before | Now |
| --- | --- | --- |
| Forearm skin turned by a wrist bend, 3.5 cm or more above the joint, worst frame | 24.9° | 0.0° |
| Sleeve turned by a wrist bend, worst frame | 26° | 0.0° |
| Thinnest part of the wrist in the bind pose | 3.14 cm | 3.54 cm |
| Skin through skin, and sleeve through skin, with the new twist rule | not run | 1,256 frames of 16 clips (every third frame of walk, run and breath), 0 contacts |

`Tools/wrist_check.py` measures the bend and `Tools/test_wrist_twist.py` tests the twist code against stand-ins for the engine types. The twist code has **not been compiled in Unreal**. [HandStudy.patch.md](Thenar/HandStudy.patch.md) lists the five lines that hook it up. `-LegacyTwist` turns it off.

Two limits remain. At 47 degrees the back of the wrist folds into a fairly tight hollow. The bend itself comes from the clips, so a straighter wrist in play means changing the animation.

## Checks

| Check | Result |
| --- | --- |
| Skin through skin, `rill_sweep.py`, every frame of six clips | 632 frames, 0 contacts |
| The same test on 1,065 frames, with the bell and slip clips added | 0 contacts |
| Unreal import and in-game view | **not done** |

Grip poses fitted to Nacre need fitting again, because the palm and pads are thicker. The wrist work moved nothing more than 4 cm past the joint towards the fingers.

## Build and import

Build Nacre first ([Nacre.md](Nacre.md)). `nacre_fit.py` can stop on its face check with the bpy 5.3.1 wheel, because two vertices sort in the other order there.

```powershell
& $blender -b --factory-startup --disable-autoexec --python-exit-code 5 --python Tools/thenar_fit.py
$env:TORRID_PALM='Thenar'; $env:RILL_STEP='1'
& $blender -b --factory-startup --disable-autoexec --python-exit-code 5 --python Tools/rill_sweep.py
& $blender -b --factory-startup --disable-autoexec --python-exit-code 5 --python Tools/tessera_fit.py
./Tools/ImportNacre.ps1 -Hand Thenar
./Tools/ImportNacre.ps1 -Hand Thenar -Verify
./Tools/ImportTessera.ps1 -Hand Thenar
./Tools/ImportTessera.ps1 -Hand Thenar -Verify
```

Import the hand and its sleeve together. The old sleeve, `SK_Tessera`, stays for the Nacre hands. The Thenar sleeve is a separate asset, `SK_TesseraThenar`.

The game still draws Nacre. `HandStudy.inl` needs a switch for Thenar, which lands with the character branch that is already editing that file.
