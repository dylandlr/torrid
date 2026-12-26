# The ice porter's thaw cart

The ice porter of the Moth row pulls a cart with a rigged model in place of the plain boxes `DrawCart` draws. `Porter.inl` still decides
where the cart is and when; nothing here moves it.

**The invention.** Ice in a warm street melts whatever anyone does. On this cart the heat has to pass through a flat Stirling engine first:
the street warms its upper plate, copper bars from the chest cool its lower one. The engine winds two clock springs in a drum round the axle.
They help her pull away and along the haul, take back part of what stopping would waste, and drive the empty cart to its parking place, which
the game already did without a reason.

| Per haul (23.7 m, four blocks) | Plain cart, flat | Thaw cart, flat | Thaw cart, over the street |
|---|---|---|---|
| Her work | 1,052 J | 334 J | 196 J |
| Hardest pull | 368 N | 238 N | 369 N, at the kerb |
| Ice melted by the engine | 0 | about 56 g in ten minutes | the same |

These are from the simulation (`python Tools/test_thaw_cart.py --report`, `python Tools/test_haul.py --report`). The street costs her less
than the flat because it goes down on her way. The rolling resistances (.022 with rubber tyres, .028 without) and the masses are assumed, not
measured. The engine's 1.35 W follow from West's rule at 4 bar.

**The street.** Her haul goes down a kerb of 14 cm, over two copper mains of 5 cm and up another kerb, 12.7 degrees askew. The game takes the
floor at one point, so she and the cart used to jump there. Now:

- `CartWorks.inl` reads every drawn triangle of the near blocks (the block's mesh and its pieces, not the hidden occluder) on her way into a
  grid of heights, a share each frame, once; again only when a block there has been drawn anew. `CART street read` logs its time.
- Each wheel rolls on that grid (`ThawCart.h`): it meets an edge with its rim, one wheel after the other. The cart tilts, swings and bounces,
  is held back by a kerb, and runs on behind her after one. It may be up to .36 m behind its place in the schedule, .56 m if she was
  stopped with the wheels right before a kerb; she shares part of that.
- She answers to it (`HaulBody.h`, run by `StoryAnim.cpp` on top of her clips): her hands stay where the bar is, she leans into the
  pull, shortens her steps when the cart slows her, chooses where to step at a kerb, lets herself down on the other knee, and a foot that stands
  stays where it is.
- `Porter.inl`'s route, times, stops and rules are as they were. Because what is drawn may be behind the schedule, `CART drawn` logs once a
  round how near the drawn cart and she came to the player and the residents, and for how many frames nearer than .22 m and .45 m.

Pass for that in Unreal, set before the first run: in all 20 points of the porter's block test no `CART drawn too near` line and `overlaps=0`
twice in every `CART drawn` line. The report names the smallest space of all points. A run without any `CART drawn` line does not count.

| Part | Where |
|---|---|
| Physics and bones, no engine types | `Source/Torrid/ThawCart.h` |
| The street as heights | `Source/Torrid/HaulGround.h` |
| Her hands, feet and weight | `Source/Torrid/HaulBody.h`; `FStoryAnimProxy::Stand` in `StoryAnim.cpp` |
| Posing the mesh | `Source/Torrid/ThawCartAnim.h`, `.cpp` |
| Hanging it on the porter's cart, reading its movement | `Source/Torrid/CartWorks.inl` (`TendCart`, called after `TendPorter` in `Moth.inl`) |
| Model, materials, rig, bake, film | `Tools/thaw_cart/` |
| Import | `Tools/ImportThawCart.ps1 -Folder <unpacked ThawCart_1.zip>`, into `Plugins/StoryMotion/Content/ThawCart` |
| Ice only | `Tools/ImportThawCart.ps1 -IceOnly` makes the ice's material again and imports nothing; the first film from the game showed it white as plaster |

Without the import the plain cart stays and one Warning says so. `-PlainCart` keeps it on purpose. While she pulls, all four blocks lie in the
chest; the one she lifts out leaves it when she lets go of the bar.

Checks without Unreal: `python Tools/test_thaw_cart.py`; `python Tools/test_haul.py` (the whole haul over the drawn street, at 30, 60 and 120
frames a second, with stops at eleven places); `Tools/thaw_cart/street.py` films what `haul.cpp` writes, with her real clips, in Blender; `python Tools/thaw_cart/check_pose.py` (needs `bpy`) holds the bones of the C++ code
against the Blender rig.

Make the model again (Blender's `bpy`): `python Tools/thaw_cart/bake.py OUT lay`, then `body`, `metal`, `ice --px 2048`, then `join`.

Her model has nothing between boots and skirt. `CartWorks.inl` hangs a dark stocking on each shin, seen only while that foot is behind her.
