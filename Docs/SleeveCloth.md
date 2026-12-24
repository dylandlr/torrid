# The sleeve that follows the arm

The first-person sleeve used to be a stiff tube bound to the forearm. It had no arm inside it and no elbow. `SK_CuffsArm` replaces it: a rigged bare arm from wrist to upper arm, his strapped leather bracer over it, and corduroy that is simulated every frame so that it lies on the arm, folds at the elbow, hangs, and trails a fast move.

**State:** checked in Blender and with stand-ins for Unreal's types. Not compiled, imported or filmed in Unreal yet.

## How it works

| Part | What it does |
| --- | --- |
| `Source/Torrid/SleeveCloth.h` | The shape of the arm and sleeve, and the solver. Plain C++, no engine types. |
| `Source/Torrid/SleeveArm.inl` | Matches bones by name, checks that the mesh was cut to the header's shape, turns the hands' pose into the sleeve's. |
| `Source/Torrid/SleeveWear.inl` | Swaps the mesh on the player and drives it once a frame. |
| `Tools/arm_fit.py` | Builds the mesh and its bones from the same header. |

The cloth is 15 rings of 12 places on each arm. Three rings are held: one by the upper arm, two by the bracer. The other 12 rings carry 144 bones an arm, `cloth_<ring>_<column>_L/R`, 288 in all. A fixed 300 steps a second keep stretch, shear, folds, gravity, drag and contact. The step never changes length, because the folds at rest depend on it: with a step cut to each frame, a still sleeve crept by up to 2 mm a frame when frame times varied. Time short of a whole step is carried over, and the sleeve rides on the arm for the rest of the frame. Contact is with the arm's own sections, a wall through the crease of the elbow, and the hand from its joint on. A cut, a pause over a quarter of a second, or an arm faster than 720 cm/s hangs the sleeve afresh in the folds it last had. Numbers that are not finite leave it as it was.

The cuff ends in a hem: a doubled band rolled over the cut edge and turned in towards the wrist, with two rows of thread stitches. It is geometry, so it shades the hand. Small folds are modelled into the loose cloth above the straps, raised only, and they fade out next to the leather. The large folds still come from the solver and change as the elbow opens.

The 288 bones are on a skeleton of the sleeve's own. The visible sleeve follows an unseen poseable copy of itself, and that copy takes the arm's finished pose by bone name.

## Checks

| Check | Result |
| --- | --- |
| `test_sleeve_cloth.py`: shape, rest, following, 30 to 240 frames a second, uneven frames, waking, an idle that rolls the arm 35 degrees, 600 frames of abuse, bad numbers (also with fast maths), mirrored space, wrong skeletons refused | pass |
| `sleeve_sweep.py`: all 16 clips, every third frame (506), both arms, wrist solver on | no bare skin, no hand or arm triangle through the cloth |
| The same with `look`: 70 degrees up and down, swinging sideways, bobbing, uneven frames | the same, 0 on all 506 |
| Holes in the cloth: `arm_fit.py` draws the pinholes left by joining the upper sleeve on together, and stops if one remains or a patch faces the arm. `sleeve_sweep.py` does not look for holes | 5 closed, 0 left; finds 9 of 9 holes cut on purpose |
| The same sweep with the cloth shrunk by a fifth, to prove that it can fail | up to 543 bare points |
| `test_import_arm.py` | pass |
| Solver time, both arms, one frame at 60 a second, cloud CPU | about 0.4 ms |
| The frame on which the hands appear again | about 2 ms, and about 16 ms the first time |
| The open upper end, from the player's eye: 11 clips while standing, walking, running, strafing, backing and looking around, every third frame, both arms (2,034 views, Blender, bare hands), then all of it again with a wall 2 cm from each hand | never in the picture; the nearest is 2.2 half-screens outside it, or 2.0 at the walls, both in `examine` at a run |
| Longest gap between cloth rings with the left arm carried out and swung in front of the camera | 3.34 cm, no tear |
| Unreal, 24 December: walk, run and seed, and the left arm carried out and swung (mesh `2858f727`) | follows the arm, elbow and upper sleeve whole in about 40 frames, no skin through it, no errors in the log |

The mesh has 105,921 triangles, against 63,765 for `SK_CuffsBracer`. The hem and its stitches are 20,800 of them. The upper end is open: there is no shoulder, and the materials are one-sided. Turned towards the camera it looks like torn cloth, with a ragged edge and loose shards, because only the folds that face the eye are drawn. No clip shows it (see the checks). A film or a new pose that lifts the elbow into view must keep the upper arm pointing away from the camera. 16-bit bone indices are off by default in Unreal, which caps a mesh section at 256 bones, so the cloth section probably splits in two and costs one more draw call.

### With the fixed shoulders

PR 26 hangs the arms from fixed shoulders and solves the elbow, so the sleeve bends more than in the clips. Checked in Blender at a25c00c:

- 21 of its solved poses show no bare skin, and no hand skin comes through the cloth.
- Arm skin cuts the cloth at the right elbow in two examine poses, where it folds to 113 degrees. At 105 degrees it is clean. Keep the bend under 105 if a camera ever shows that elbow from outside.
- In all 12 clips at 16:9, measured on every fourth frame, an elbow 7 cm thick stays at least 1 cm outside the picture and the open upper end at least 9 cm outside. Reach brings the right elbow closest.

## Build and import

Needs `Bracer.blend` and the three `T_Bracer_*.png` in `Art/Cuffs/Bracer`, and the two source sleeves. The art stays out of git.

```powershell
$env:TORRID_CUFFS='<SK_Rigger_Cuffs.fbx>'; $env:TORRID_SLEEVES='<SK_Rigger_Sleeves.fbx>'
python Tools/arm_fit.py
python Tools/sleeve_sweep.py
./Tools/ImportArm.ps1
./Tools/ImportArm.ps1 -Verify
```

`SK_Thenar` and `SK_CuffsBracer` must be imported first (`Tools/ImportBracer.ps1` is in PR 32). The result is `/ThenarHands/Arm/SK_CuffsArm` and its skeleton. Nothing in `/Game` is saved. The folds and the hem change only the mesh, so a new one needs no rebuild of the game. Delete the old `SK_CuffsArm` and its skeleton before importing it. Changing the shape or the rings in `SleeveCloth.h` needs a new mesh: the game logs `SLEEVE SK_CuffsArm does not fit this build` and keeps the old sleeve.

The mesh now in Unreal (`2858f727`) has a black triangle about 4 mm wide outside the left elbow: a patch that lay with its back outwards on cloth already folded over itself. Four smaller patches had the same fault. The builder now draws such corners together, and the mesh after it had none. No clip shows the elbow.

It also has a flap on the left sleeve: a fold of the bracer's own cloth, between the two straps nearest the hand, stood up in a point 0.8 cm above the cloth round it. It showed as a jagged edge in every stride of a run. The builder now measures how high the cloth between the straps lies without its peaks and presses the peaks down to that. Leather and the least room to the skin are unchanged. Mesh `ef3abee8` has both fixes. All 506 frames of the 16 clips are clean with it. It has not been imported.

## Hooking it into HandStudy.inl

The sleeve goes on only where the game already wears `SK_CuffsBracer` on `SK_Thenar`. That choice is `FittedCloth` in PR 32 (`claude/project-thread-rah3mb`): the `OakumLeather` edition, without `-PlainCuffs`. A build without PR 32 keeps its old sleeve, and the log says which two meshes it found.

Four additions. `Garment` and `FittedCloth` stay as they are, because the swap happens after them.

1. At the top of the file that includes `HandStudy.inl`, outside every struct and namespace: `#include "SleeveCloth.h"`.
2. After `#include "WristTwist.inl"`: `#include "SleeveArm.inl"` and `#include "SleeveWear.inl"`. Inside `FViewer`, beside `FWristTwist Forearm;`: `FSleeveWear Sleeve;`.
3. In `Begin`, after `if(Rigger.Active&&Focus){DressCuffs();PrimeFirstPerson();}`:

```cpp
        if(Rigger.Active)Sleeve.Begin(P,Rig,Rigger.Cuffs.Get());
```

4. In `Draw`, after `Body->RefreshBoneTransforms();` and `Body->MarkRenderDynamicDataDirty();`:

```cpp
        Sleeve.Tick(Body.Get(),Dt);
```

`-LegacySleeve` keeps the stiff bracer sleeve. When it works the log says `SLEEVE cloth on 339 bones`.
