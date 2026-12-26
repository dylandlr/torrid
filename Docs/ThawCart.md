# The ice porter's thaw cart

The ice porter of the Moth row pulls a cart with a rigged model in place of the plain boxes `DrawCart` draws. `Porter.inl` still decides
where the cart is and when; nothing here moves it.

**The invention.** Ice in a warm street melts whatever anyone does. On this cart the heat has to pass through a flat Stirling engine first:
the street warms its upper plate, copper bars from the chest cool its lower one. The engine winds two clock springs in a drum round the axle.
They help her pull away and along the haul, take back part of what stopping would waste, and drive the empty cart to its parking place, which
the game already did without a reason.

| Per haul (23.7 m, four blocks) | Plain cart | Thaw cart |
|---|---|---|
| Her work | 1,052 J | 334 J |
| Hardest pull | 368 N | 238 N |
| Ice melted by the engine | 0 | about 56 g in ten minutes |

These are from the simulation (`python Tools/test_thaw_cart.py --report`). The rolling resistances (.022 with rubber tyres, .028 without) and
the masses are assumed, not measured. The engine's 1.35 W follow from West's rule at 4 bar.

| Part | Where |
|---|---|
| Physics and bones, no engine types | `Source/Torrid/ThawCart.h` |
| Posing the mesh | `Source/Torrid/ThawCartAnim.h`, `.cpp` |
| Hanging it on the porter's cart, reading its movement | `Source/Torrid/CartWorks.inl` (`TendCart`, called after `TendPorter` in `Moth.inl`) |
| Model, materials, rig, bake, film | `Tools/thaw_cart/` |
| Import | `Tools/ImportThawCart.ps1 -Folder <unpacked ThawCart_1.zip>`, into `Plugins/StoryMotion/Content/ThawCart` |
| Ice only | `Tools/ImportThawCart.ps1 -IceOnly` makes the ice's material again and imports nothing; the first film from the game showed it white as plaster |

Without the import the plain cart stays and one Warning says so. `-PlainCart` keeps it on purpose. While she pulls, all four blocks lie in the
chest; the one she lifts out leaves it when she lets go of the bar.

Checks without Unreal: `python Tools/test_thaw_cart.py`; `python Tools/thaw_cart/check_pose.py` (needs `bpy`) holds the bones of the C++ code
against the Blender rig.

Make the model again (Blender's `bpy`): `python Tools/thaw_cart/bake.py OUT lay`, then `body`, `metal`, `ice --px 2048`, then `join`.
