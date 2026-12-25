# Oakum's coat as cloth

Everything of his coat below the belt (the skirt in three panels, its straps and its rope) as simulated cloth, instead of
a skirt that is glued to the legs.

| File | What it is |
|---|---|
| `Source/Torrid/OakumCoatCloth.h` | The solver. Plain C++, no engine types, so tests and film tools run the same code as the game. |
| `Source/Torrid/PlayerCoat.inl` | The adapter: poses in, bones out. **Nothing includes it yet**, so it changes nothing in the game. |
| `Tools/oakum_coat/test_cloth.cpp` | Checks both on a made-up skirt, with a stub of the engine's math (`engine_stub.h`). |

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

## Hooking it up (`PlayerRigger.inl`, not done here)

    #include "PlayerCoat.inl"                      // beside the other solvers
    FPlayerCoat Coat;                              // a member of FRigger
    Coat.Init(P,Base);                             // in Init, after the layers; does nothing without -CoatCloth
    Coat.Solve(Legs.Get(),P->RiggerOrigin,Dt,Rebase);  // in Pose, after every solver and after Build.Apply and Refit

The old skirt must then be hidden in each garment that carries a part of it. That can only be settled on the game's own
assets, so it is still open.

## State

Never compiled in Unreal and never run in the game. Solver cost has only been measured on a shared cloud machine.
