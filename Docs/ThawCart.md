# The ice porter's thaw cart

The ice porter of the Moth row pulls a cart with a rigged model in place of the plain boxes `DrawCart` draws. `Porter.inl` still decides
where the cart is and when; nothing here moves it.

**The invention.** Ice in a warm street melts whatever anyone does. On this cart the heat has to pass through a flat Stirling engine first:
the street warms its upper plate, copper bars from the chest cool its lower one. The engine winds two clock springs in a drum round the axle.
They help her pull away and along the haul, take back part of what stopping would waste, and drive the empty cart to its parking place, which
the game already did without a reason.

| Per haul (23.7 m, four blocks) | Plain cart, flat | Thaw cart, flat | Thaw cart, over the street | The same without its spring |
|---|---|---|---|---|
| Her work | 1,052 J | 344 J | 146 J | 594 J |
| Hardest pull | 368 N | 301 N | 158 N | 450 N, all she has at the kerb |
| Ice melted by the engine | 0 | about 56 g in ten minutes | the same | |

These are from the simulation (`python Tools/test_thaw_cart.py --report`, `python Tools/test_haul.py --report`). The street costs her less
than the flat because it goes down on her way. The rolling resistances (.022 with rubber tyres, .028 without), the tyres' grip (.55, damp
setts) and the masses are assumed, not measured. The engine's 1.35 W follow from West's rule at 4 bar.

**Up and down.** The mechanism helps her over heights with the parts it has, and each does its part by itself:

- *Up.* The axle hangs in shackles. A kerb that pushes a wheel back throws in that wheel's climbing dog, and the spring turns the wheel up
  over the edge with nine tenths of what the kerb asks. What one tyre can't grip goes to the other.
- *Down.* A drop pulls the axle forward and puts the band brake on. It lets the wheel down on the spring and winds it: of about 110 J at the
  kerb, a little over half is kept.
- *Her own step.* The bar tells it what comes. Lifted, because she has stepped up, it lets the spring push her on, up to 70 N; lowered, it
  holds the cart behind her.
- *Stopped on an edge*, the pawl keeps the wheels from running back.

On her own route the spring saves her strength, it doesn't decide whether she arrives: without it she gets up the kerb too, with all of her
450 N against 158 N. A kerb of 14 cm met from a slow start, as in the table below, she does not get up without it.

It shows: the drum on the axle runs ahead of the wheels while the spring lets go and back while it is wound (ten turns for all of it), the brake
lever moves, the gauge falls and rises.

What it can't do (`Tools/thaw_cart/climb.cpp`, checked by `Tools/test_haul.py`), full spring, four blocks:

| | Without the spring | With it |
|---|---|---|
| A step met askew, one wheel first (12.7 degrees, as on her route) | up to 10 cm | 24 cm tried and climbed; from 20 cm on she pulls with nearly all she has |
| A step met straight on, both wheels at once | 5 cm | 14 cm, with all she has; not 17 cm |
| Stairs of 17 cm, met askew | none | three or four, then the spring is empty; no flight of stairs |
| Slopes | | about half a metre of height on a full spring; then the engine needs about ten minutes to wind it again |

What turns the wheels also lifts the bar: for a moment she leans up to 21 kg on it. That, not the spring, is the limit at a high step.

**The street.** Her haul goes down a kerb of 14 cm, over two copper mains of 5 cm and up another kerb, 12.7 degrees askew. The game takes the
floor at one point, so she and the cart used to jump there. Now:

- `CartWorks.inl` reads every drawn triangle of the near blocks (the block's mesh and its pieces, not the hidden occluder) on her way into a
  grid of heights, a share each frame, once; again only when a block there has been drawn anew. `CART street read` logs its time.
- Each wheel rolls on that grid (`ThawCart.h`): it meets an edge with its rim, one wheel after the other. The cart tilts, swings and bounces,
  is held back by a kerb, and runs on behind her after one. It may be up to .16 m behind its place in the schedule, .32 m
  when someone makes her slow down or stop right at a kerb.
- The schedule stops from one frame to the next; she and 150 kg can't. So she looks where the player, the vendors and the residents will
  be in the next .6 s and asks what the hold will ask (`HaulWatch.h`, `HaulSoonStops`). If it may stop her, or her haul ends, she
  drops back about .13 m, which is what stopping takes, and comes to rest short of her place, never beyond it. With nobody near she keeps to
  her place: always trailing would put the cart's tail in the way of whoever passes behind. Someone who appears from nowhere still costs up to .12 m.
- She answers to it (`HaulBody.h`, run by `StoryAnim.cpp` on top of her clips): her hands stay where the bar is, she leans into the
  pull, shortens her steps when the cart slows her, chooses where to step at a kerb, lets herself down on the other knee, and a foot that stands
  stays where it is.
- `Porter.inl`'s route, times, stops and rules are as they were. Because what is drawn may be behind the schedule, `CART drawn` logs once a
  round how near the drawn cart and she came to the player and the residents, and for how many frames nearer than .22 m and .45 m.

The first pass rule asked for no `CART drawn too near` line and `overlaps=0` for the player and the residents alike, in all 20 points of
the porter's block test. The run at bd338167 (26 December) **failed** it: nothing for the player, but residents near the drawn cart in 18
of 20 points, 11,662 frames. No cart could have met it. `Porter.inl`'s own counter (`residents=`), which goes by the schedule and never
reads what is drawn, has 11,391 frames in that same run, 10,592 in the run before the kerb work and 12,640 in `Spindle/Logs/Round17/
BlockTest20`: residents walk near and through the plain cart too.

So each resident is now measured twice in the same frame, against what is drawn and against the schedule. The run of bee05b56 does that
with the old stop, for a base to judge by. The runs of bee05b56 and b0dfd437 (a shorter stop, .15 m) both **failed** the rule below: 27 and 39
frames of `insidenew`, 24 and 23 of them for one resident. Every large case was the same: the schedule held for a resident, and the drawn
cart stood .09 to .15 m beyond it while that resident walked past close by. Hence the looking ahead. `Tools/thaw_cart/meet.cpp` has
people walk across her way; at the spot where two rounds failed the cart of b0dfd437 stands .15 m too far and this one at most 1 cm. The
rule stays as it was, for all 20 points:

- the player: no `CART drawn too near a player` line and `overlaps=0`;
- `inside only drawn=0`: nobody stands in the drawn cart in a round who does not stand in the scheduled one in that round;
- `insidenew` (frames, summed over residents, in the drawn cart but not in the scheduled one in that same frame): at most 60 in all, and
  `worst` (the most of them for one resident in a round) at most 8;
- `new` (frames near only as drawn): at most 500 in all and 150 at any one point, **and** no more in all than bee05b56 had in its run;
- the block test itself passes 20 of 20, and the film has 0 faults.

`spared` (near only by the schedule), `behind` and `ahead` (the furthest from her place, m) are reported. A run without any `CART drawn` line does not count.

| Part | Where |
|---|---|
| Physics and bones, no engine types | `Source/Torrid/ThawCart.h` |
| When she may have to stop | `Source/Torrid/HaulWatch.h`; `HaulSoonStops` in `CartWorks.inl` |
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
frames a second, with stops at eleven places, and 1,350 meetings with someone on her way); `Tools/thaw_cart/street.py` films what `haul.cpp` writes, with her real clips, in Blender; `python Tools/thaw_cart/check_pose.py` (needs `bpy`) holds the bones of the C++ code
against the Blender rig.

Make the model again (Blender's `bpy`): `python Tools/thaw_cart/bake.py OUT lay`, then `body`, `metal`, `ice --px 2048`, then `join`.

Her model has nothing between boots and skirt. `CartWorks.inl` hangs a dark stocking on each shin, seen only while that foot is behind her.
