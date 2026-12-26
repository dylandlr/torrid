# Oakum's coat as cloth

Everything of his coat below the belt (the skirt in three panels, its straps and its rope) as simulated cloth, instead of
a skirt that is glued to the legs.

| File | What it is |
|---|---|
| `Source/Torrid/OakumCoatCloth.h` | The solver. Plain C++, no engine types, so tests and film tools run the same code as the game. |
| `Source/Torrid/PlayerCoat.inl` | The adapter: poses in, bones out. Off unless the game starts with `-CoatCloth`. |
| `Tools/oakum_coat/test_cloth.cpp` | Checks both on a made-up skirt, with a stub of the engine's math (`engine_stub.h`). |
| `Source/Torrid/OakumFolds.h` | Trousers and upper coat: picks fold shapes (morph weights) from his pose with a small taught network. No engine types. |
| `Source/Torrid/PlayerOutfit.inl` | Wears the new upper coat and trousers with those folds, once they are imported. `-OldOutfit` keeps the supplied parts. |
| `Tools/import_outfit.py` | Their import, run by `ImportCoatCloth.ps1 -Outfit <folder>`. |
| `Tools/oakum_coat/test_folds.cpp` | Checks it on a made-up network; with a real garment file also against the Python that taught it. |

Run the checks:

    g++ -std=c++20 -O2 -o /tmp/coat Tools/oakum_coat/test_cloth.cpp && /tmp/coat

The mesh, its textures and the measured cage (`OakumCoat.cage`) are made from the art, so they stay out of this public
repository and travel with the content.

## How it works

- 281 particles in the middle of the cloth and 22 along two ropes, one bone each. Small time steps, 480 a second.
- Stretch and shear along the weave; bending is measured against the tailored shape, so the coat keeps its cut.
- Legs and hips are measured profiles, not capsules. Where the coat was cut touching the leg, that is its fit.
- Hands and forearms are capsules that press the cloth aside. The leg behind has the last word.
- The back flap stays outside the side panel it overlaps.
- A jump of more than 65 cm in a frame (a door, a loaded save) puts the coat back in its cut shape.

## How the player wears it (`PlayerRigger.inl`)

    #include "PlayerCoat.inl"                      // beside the other solvers
    FPlayerCoat Coat;                              // a member of FRigger
    Coat.Init(P,Base);                             // in Init, after the layers; does nothing without -CoatCloth
    Coat.Solve(Legs.Get(),P->RiggerOrigin+Drape.Trail,Dt,Rebase);  // in Pose, after every solver and after Build.Apply and Refit

The old coat is drawn in parts by several garments, all under the slot `OL_Sable`. `Coat.Dress({...},On,Upper,Full)` hides those
parts and shows the cloth coat, which holds the whole supplied piece. Call it when the view changes:

| View | Call |
|---|---|
| Whole body | `Dress({Legs,Sleeves,Coat,Belt,Mantle,Hide},true,true,Full)` |
| Looking down in first person | `Dress({all six},true,false,false)`: torso, no sleeves |
| Fitting view, body hidden | `Dress({all six},false,true,Full)`: `Base` keeps its own full copy |

`Full` says whether the camera is outside him. Only a change of `Full` starts the cloth afresh.

Counted on the game's assets on 25 December 2026 with the look-only step below: those six garments draw the supplied coat's
69,609 triangles exactly once. The new mesh keeps 49,579 of them. The 20,030 it replaces (skirt, rope, straps) all lie below
95 cm. In first person, check on film that nothing above the belt goes missing.

## Importing it (`Tools/ImportCoatCloth.ps1`)

    .\Tools\ImportCoatCloth.ps1 -LookOnly          # imports nothing: lists which garments draw the old coat
    .\Tools\ImportCoatCloth.ps1 -From <folder>     # mesh, textures and cage, to Plugins/OakumClockHelmet/Content/Coat
    .\Tools\ImportCoatCloth.ps1 -Looks -Lift 2.2    # imports nothing: changes the imported coat's materials

Run `-Looks` after every import. The binding and the rope in the mesh are inside out, so without it Unreal leaves out their
outer side and the edges look dotted. It also brightens the cloth, which reflects only 2% of the light and goes black in shade.
`-Lift 1` gives the supplied darkness back. It also makes `M_CC_Waist`, the torso he sees when he looks down.

The coat gets a skeleton of its own, because its 303 cloth bones must not be added to the body's shared one.

## State

Built, imported and filmed in the game on 25 December 2026. Solver cost has only been
measured on a shared cloud machine.

## Upper coat and trousers

Simulated offline as heavy cloth in about 28,000 poses each. The result became 40 fold shapes a side (morph targets
`F0_00` to `F1_39`) and a small network that picks them from the turns of 13 bones. The meshes hang on the body's bones
like any garment. Five more numbers (elbows, arms, waist) drive fine creases in the coat's normal map. Belt, straps,
pouches and collar are part of the new coat, so the old ones are hidden with it; the cuffs on the sleeves stay.

## The long leather coat (second outfit, 26 December 2026)

A new coat for the same slots: knee length, flared, waist at 106 cm. A folder that holds `T_Hide_Color.png` is imported as this one
with the same `-Outfit <folder>` step. It differs from the first outfit in three ways:

- its skirt hangs on 288 cloth points instead of 303 and brings its own `OakumCoat.cage`, which lands in `Content/Outfit` and wins over
  the one in `Content/Coat`;
- the upper coat uses the same 80 fold shapes and the same `OakumCoatFolds.ofld`. The new mesh is tied to the cloth it was simulated as;
- skirt and upper coat meet at 106.2 cm under the belt. The belt belongs to the skirt.

112,610 triangles. Against the full coat in 21 poses of the walk, run and arm clips the game's version is off by at most 0.7 cm above
the belt and 1.2 cm below it (8 bones a point). Never built, imported or timed in Unreal yet.
