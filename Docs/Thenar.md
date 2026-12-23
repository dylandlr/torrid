# Thenar • Hands with depth

![Open hand before and after](Thenar/Open.jpg)

![Hand on the Black Lacquer pistol before and after](Thenar/Pistol.jpg)

The Nacre hands looked right from above and below, and like a plank from the side.

## Cause

`Tools/rill_fit.py` lays the artist's relaxed hand flat with one smooth warp. The warp is pinned along the bone lines only, so nothing held the back of the hand and the palm apart. Measured on the same vertices, in centimetres:

| Place | Artist's hand | Nacre | Thenar |
| --- | --- | --- | --- |
| Heel of the thumb, back to palm | 4.8 | 2.8 | 3.6 |
| Palm below the middle finger | 2.7 | 1.5 | 2.4 |
| Middle finger, middle bone, depth over width | 0.99 | 0.74 | 0.95 |

Textures and pores were not the cause. The streaks around the UV islands in the maps are padding outside the used area.

## Change

`Tools/thenar_fit.py` keeps the outline seen from above, the UVs, weights, 51 bones and bind pose. It measures how high each vertex sits above its own bone in the artist's hand and puts that depth back at 86% scale. The thumb gets one scale in every direction across its bones. The web of the thumb keeps its Nacre shape, because it already folds as tightly as it can. No vertex moves more than 6.8 mm. The skin reads less glossy, with a rougher map and firmer pores. The nails keep their polish.

## Checks

| Check | Result |
| --- | --- |
| Skin through skin, `rill_sweep.py`, every frame of six clips | 632 frames, 0 contacts |
| The same test on 1,065 frames, with the bell and slip clips added | 0 contacts |
| Gap to the sleeve in the bind pose | unchanged to 0.01 cm at each of five heights |
| Unreal import and in-game view | **not done** |

Grip poses fitted to Nacre need fitting again, because the palm and pads are thicker.

## Build and import

Build Nacre first ([Nacre.md](Nacre.md)). `nacre_fit.py` can stop on its face check with the bpy 5.3.1 wheel, because two vertices sort in the other order there.

```powershell
& $blender -b --factory-startup --disable-autoexec --python-exit-code 5 --python Tools/thenar_fit.py
$env:TORRID_PALM='Thenar'; $env:RILL_STEP='1'
& $blender -b --factory-startup --disable-autoexec --python-exit-code 5 --python Tools/rill_sweep.py
./Tools/ImportNacre.ps1 -Hand Thenar
./Tools/ImportNacre.ps1 -Hand Thenar -Verify
```

The game still draws Nacre. `HandStudy.inl` needs a switch for Thenar, which lands with the character branch that is already editing that file.
