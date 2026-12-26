# The trained shape generator

`scripts/suggest.py` uses it. It runs on numpy in seconds; the weights are `assets/generator.npz` (175 KB).

**What it makes.** The curves of the formula in `spec.md`: half width, front and back at 24 heights, plus the exponent n. That is the bare shell. Eyes are placed by the measured rules, not by the model, and it knows nothing about plates, vents or materials. Because it draws curves, not points, every shape is smooth and editable. `suggest.py` throws away what an average head cannot wear and what lies too near a known design, so about one shape in five survives.

**Training data.** 242 masks and helmets with a CC BY or CC0 licence: 117 open, 125 closed. Left out on purpose: the game and film series in the dataset, 60 more whose title names a character, game, film or product (an uploader's licence does not cover somebody else's design), and masks whose licence forbids commercial use or changes. The titles were read by eye, so an unnamed copy may still be among them. The names, authors and links are in `generator_credits.csv`.

**Model.** Two small diffusion models (open and closed, about 22,000 weights each). Each works on 16 numbers that sum up the curves. 3,000 steps, under a minute on a processor.

**How good.** Four rounds, each time trained on three quarters of the masks and compared with the quarter it had not seen. A nearest-neighbour test asks if a new shape can be told from a real one: 0.50 means no, 1.00 means always.

| | open | closed |
|---|---|---|
| real masks (the best possible here) | 0.46 | 0.55 |
| this model | 0.54 | 0.61 |
| simple statistics (principal components) | 0.59 | 0.68 |

Share of the unseen masks that get a match: 0.49 and 0.49, against 0.54 and 0.54 for real ones. Copies of training masks: none. A new shape lies a little nearer to its nearest training mask (0.053 and 0.056) than an unseen real one does (0.065 and 0.064), so it stays close to familiar shapes. These are scores for the raw curves, before `suggest.py` rounds the crown, moves the top edge and picks what fits.

**What did not work.** A larger model (2 million weights) that drew the whole surface as a picture of distances round the head. Its scores were similar, 0.61 on open masks, but in 3D the shapes were lumpy, torn sacks. 350 masks are far too few for that. To train one that draws finished masks with detail, plan for thousands of models with a licence that allows it, and a graphics card.
