# Oakum in motion

Use the [Oakum launcher](../Tools/Play%20OakumMotion.cmd) in the local Torrid checkout. It opens Ash Stairs in Unreal Engine 5.9 with the high-resolution Vesper mask and the portrait camera active. The launcher needs a Development Editor build of Torrid. If the engine is installed elsewhere, the launcher recognises UE_ROOT.

## Inspect the fit

Hold **N** until the peaked brow rises, release it, then hold **X**. Watch the stitches just above the eye sockets. Hold **Z** and watch the bottom rim lift with his cheeks. Keep the smile and turn toward one shoulder. When you release the turn, the strap and buckle should finish settling after the face.

Press **F4** for the clockwork helmet. Hold **backslash** and **right mouse**. Look at the side gussets and the two rivets on the padded leather as you turn and lower the chin, then reverse direction. A head turn loads one fold and releases the other.

| Control | In the player |
| --- | --- |
| Hold N, X or Z | Raise a brow, frown or smile. Inputs can overlap. |
| Hold comma or period | Turn the head toward the left or right shoulder. |
| Hold minus or equals | Lower or raise the chin. |
| Tap F4 | Cycle Vesper, clockwork helmet and uncovered face. The expression continues through the change. |
| Hold right mouse | Magnify the eye openings in portrait view. |
| Hold backslash | Look from behind. Add right mouse for the retaining band and helmet support. |
| Hold middle mouse | Inspect the collar. |
| Hold right and middle mouse together | Inspect the chest strap, hardware and watch chain from the front. |
| Hold [ or ] | Orbit the portrait camera without steering the character. |
| Tap O | Switch between portrait and full character. F6 cycles the regular views. |
| Move with WASD, turn, sprint with Shift, tap F7 or F3 | Test the fit in motion, while inspecting a hand or reaching. |

Use a clear patch of street for the rear view. The camera still checks nearby walls. A confined space can shift it to a clear side.

## Construction

The 64-bone character, neutral face, hair, fitted neck height and existing texture coordinates on the head and leather are preserved. Five skeletal layers live in `/Game/Workshop/Player/OakumLeather/Live`. Their materials use the existing texture assets, with morph support on the affected shaders. The full helmet keeps the compressed hair and downturned collar. The separate Vesper strap fits over the original hair. The portrait launcher pins the optional combed strands to the head with `-WardenStillLocks`. This keeps stray strands out of the eyes during a turn. The mask, band, collar, harness and rear leather continue to simulate.

A nine-channel expression rig moves the brows, cheeks and mouth in the Vesper and uncovered states. The helmet uses six of those channels behind its rigid shell. Running, turns and gestures feed the expression rig alongside player input. There is no live face capture or speech recognition.

The C++ solver tracks 17 independent displacements and velocities. It advances at 240 Hz in five iterations per step with extended position-based dynamics. Mass, damping and elastic constraints govern how each span reacts. Angular acceleration, head speed, a change of stride and the difference between head and chest rotation load the straps and support. Each substep solves attachments and stretch across the bridge, folds, band and chest strap. The simulation drives sparse morph targets on the actual fitted render meshes. Stitching follows its panel and hard fittings travel with their anchors.

A contact envelope computed from 70,931 adjacent skin and lining samples limits how far the leather can lag during an expression. The solver also checks the final displayed pose between fixed steps. It limits the two sides of the neck independently. A large change of world position clears the old velocity and preserves the held look direction.

The neck piping keeps the center of each round section attached to the coat. Each side shares the load over its cross section when a turn pulls the back of the collar tight.

The rolled collar compresses on the same side as the neck support. At the front, the edge curves away from the throat and rises 17.4 mm at center. A continuous inner lining covers the base of the neck in close-up. The head and neck keep their original positions. The diagonal harness strap is 3.62 mm thinner on its underside, preserving the grain on top and leaving room for the clasp and watch links. The cloth beside the jaw blends into the head movement gradually to stay clear of the helmet rim.

## Where to work

* `Source/Torrid/OakumLeather.inl` contains the solver, expression and motion drivers, constraints and mapping to the five layers.
* `Source/Torrid/PlayerRigger.inl` and `HandStudy.inl` evaluate the head after the body pose and submit weights to the visible components.
* `Source/Torrid/BoroughVisit.inl` keeps right-click on the portrait camera in this mode. The regular street magnifier still handles normal play.
* `Source/Torrid/OakumTest.inl` records game frames, fitted mesh data and actual applied weights only in a requested test.

The physics follows the OakumLeather edition when Weave is enabled. The OakumMotion switch also selects the starting outfit and inspection cameras. For comparison, the original OakumLeather launcher with the extra switch `-StillLeather` uses the earlier assets and behaviour.

## Repeat the tests

From the project directory, using Python 3.11 with NumPy and Numba installed, run

```powershell
python Tools/OakumMotion/Verify.py --run stress --rate 30
python Tools/OakumMotion/Verify.py --run sweep --rate 60 --fit helmet
python Tools/OakumMotion/Verify.py --run sweep --rate 60 --fit vesper
python Tools/OakumMotion/Verify.py --run stress --realtime --rate 90
```

The checker runs the game off screen in a new directory under `Saved/OakumMotion`. For the portrait camera and movement controls, use `--run tour`. Leave out `--fit` to cycle through all three states. Use `--inspect PATH` on an existing test directory to repeat the geometry checks without opening Unreal. The replay refuses a different set of mesh buffers. A reimport that changes vertex order needs a matching panel selection.

Use `--realtime` for the actual game intervals and `--rate` for the upper frame-rate limit. Without `--realtime`, the game uses a fixed interval so a sequence can be repeated.

The output `audit1.json` records every tested pair and any crossing frames. The checker uses the first detail level of each actual game mesh, its triangle indices and quantized skin weights, the applied morph weights, the imported deltas and the per-frame bone matrices. Tests include garment contacts, clear lines through the eye openings and detection of stalled poses. It checks opaque geometry along nine rays for each eye. The clear lens and translucent effects transmit the view.

The panel test runs with `python Tools/OakumMotion/Panels.py PATH`. It checks each individual layer for non-adjacent triangles crossing each other and records its smallest and largest area ratios. It includes the curved leather piping, collar facing and suede lining. Supply a passing run directory.

After a passing run, use `python Tools/OakumMotion/Closest.py PATH` to measure clearances for the mask, retaining band, helmet support and harness. Supply the same run directory you would give to `--inspect`. The script writes `closest.json` alongside the contact log. It searches both triangle interiors and edge pairs, with an upper limit of 5 mm. The snapshot of each closest triangle pair is in millimeters in the coordinate system of the head.

This is an artist fit for Oakum's current head, clothes and local Unreal game mode. The checks cover the recorded tests and named surfaces. They do not prove clearance for every possible pose or scene. New head shapes, retargeted animation, custom grooms and different clothing need their own validation. The character uses the current editor development path. A standalone mesh file will not run the C++ simulation and the packaged shipping target is untested.
