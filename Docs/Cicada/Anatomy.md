# Inside the cicada

dyl asked on 24 December 2026 for insides that match a real cicada while staying a working steam automaton. Each part below does the same job as the organ it copies. Blueprint sheets: `Concepts/stage3/blueprint_1_outside.jpg` to `blueprint_4_pieces.jpg`.

| Real cicada | What it does there | Steam part |
| --- | --- | --- |
| Pump behind the ribbed face. The ridges are where its muscles attach. | Sucks up plant water through the beak | Leather diaphragm pulled by six rods from the ribs |
| Beak, a three-jointed sheath round a fine needle, resting in a groove between the front legs | Pierces the plant | Three-jointed brass sheath, hollow steel needle |
| Upright flight muscles, back to belly | Pull the back down, wings go up | Two braided steam muscles |
| Lengthwise flight muscles | Bow the back up, wings go down | Three braided steam muscles |
| Fold that locks each hindwing to its forewing | Makes two wings act as one | Small hook |
| Singing muscles and ribbed tymbals | Click the ribs in and out | Two slim steam muscles in a V, two ribbed plates |
| Air sacs filling the front of the abdomen | Sound box | Empty chamber lined with silver |
| Eardrums under two belly flaps | Hearing | Mica discs, hinged brass flaps |
| Gut with a filter that gets rid of extra water | Handles a very watery diet | Feed pipe with a flat coil |
| Tube-shaped heart along the back | Moves blood forward | Steam pipe along the back |
| Nerve cord along the belly | Carries signals | Control rod along the belly |
| Row of breathing holes on each side | Air in and out | Steam vents |

Two parts are not from a cicada. The vocal folds are copied from people, at dyl's request. The water tank fills the back of the abdomen, where a real male is mostly air.

## How it flies

A braided muscle is a rubber tube in a woven sleeve. When pressure swells it, it gets shorter and pulls. Real ones shorten by about 20 to 30%.

1. Steam enters the upright pair. They shorten 24% and pull the springy back plate down 2.5 mm. The plate presses the inner ends of the wing levers down, so the wings rise to 42°.
2. The falling plate pushes a rod that slides the valve. The upright pair empties through the side vents.
3. Steam enters the lengthwise three. They shorten 16%, pull the ends of the plate together and bow it up. The wings drive down to 28° below level.
4. The rising plate slides the valve back, and it starts again.

`Tools/cicada/flap.py` checks this movement. A first version with a longer wing lever failed, because the upright muscles would have had to shorten 28%. The check covers movement only. It does not show that the steam is strong enough to lift the insect, or how long a tank would last.

Textbooks describe flight this way. Newer work on moths suggests that the edges of the back plate do more of the work than its middle. The machine follows the textbook version.

## Sizes

80 mm across the wings, 40 mm long, 17 mm deep, 17.5 mm across the eyes. The current game model is 37.6 mm long.

## Pieces

fal makes 16 meshes, which become 29 pieces once the matching ones are mirrored or repeated. Blender builds the parts that need an exact fit or change shape: the braided muscles, valve, rods, pipes, iris blades, water, and the moving folds of the voice box.

## Drawing mistakes to correct in the model

- The voice box piece has a coat-of-arms shape for its front plate. It should be a plain curved plate.
- The head piece already has a stub of needle. The needle belongs to the beak piece only.
- The chest piece has two extra holes on each side. Only the wing sockets should stay open.
- The singing plate sits on the front belly ring, not on the chest as the cutaway shows.
- The V of singing muscles should spread left and right to the two plates. The cutaway shows it front to back so that both can be seen.
- The belly flaps are missing from the view from below.
- The back plate must be one springy piece. The outside views show overlapping plates behind it, and those belong to the chest.

## Sources

- [Cicada anatomy, Lander University](https://lanwebs.lander.edu/faculty/rsfox/invertebrates/tibicen.html)
- [Insect flight](https://en.wikipedia.org/wiki/Insect_flight) and [the moth study that questions the older model](https://sicb.org/?p=36587)
- [Water filter in the cicada gut](https://link.springer.com/doi/10.1007/BF00215788)
- [Air sac and sound](https://cob.silverchair.com/jeb/article-pdf/198/4/1001/3385828/jexbio_198_4_1001.pdf)
- [Braided pneumatic muscles](https://softroboticstoolkit.com/book/pneumatic-artificial-muscles)
