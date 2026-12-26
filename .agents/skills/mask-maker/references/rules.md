# What 153 masks say about proportions

Middle value first, then the range that holds the middle 80%. H is the height, W the widest width, t runs from 0 at the top to 1 at the chin. Exact numbers for the checks are in `ranges.json`. Counts: 33 face masks, 13 gas masks, 81 closed helmets, 8 open helmets, 8 diving helmets, 10 half masks. Trust the first three; the others are hints. Almost half of the closed helmets are from Star Wars, so "helmet" leans that way.

## Table

| | Face mask | Gas mask | Closed helmet | Diving helmet | Half mask |
|---|---|---|---|---|---|
| width / height | 0.72 (0.61 to 0.94) | 0.82 (0.60 to 1.15) | 0.87 (0.72 to 1.07) | 0.85 (0.74 to 1.00) | 1.19 (0.98 to 1.34) |
| depth / height | 0.54 (0.35 to 0.83) | 1.05 (0.73 to 1.52) | 1.01 (0.88 to 1.23) | 0.70 (0.62 to 1.14) | 0.86 (0.56 to 1.05) |
| eye line t | 0.47 (0.35 to 0.57) | 0.39 (0.23 to 0.47) | 0.45 (0.39 to 0.55) | 0.36 (0.34 to 0.50) | too few |
| lens centre from middle / W | 0.21 (0.17 to 0.24) | 0.20 | 0.19 | | |
| widest at t | 0.36 | 0.40 | 0.60 | 0.52 | 0.14 |
| jaw width (t 0.8) / W | 0.74 (0.54 to 0.94) | 0.93 | 0.91 (0.71 to 1.00) | 0.92 | 0.63 |
| chin width (t 0.95) / W | 0.42 | 0.50 | 0.55 | 0.59 | 0.35 |
| section exponent n | 1.9 | 1.8 | 1.8 | 2.1 | 1.6 |

## Rules

1. **Place the eyes first.** The eye line is the steadiest number in the set: the 95% interval of the middle value is 0.44 to 0.50 for face masks and 0.44 to 0.47 for closed helmets. A face has its eyes at half height; masks put them a little higher because the forehead is shorter than the skull behind it.
2. **Gas masks carry the eyes high (0.39) and the mass low.** The most forward point is 0.42 of the height below the eye line, against 0.15 on a face mask. That gap is what makes a gas mask read as one.
3. **Decide taper early: it separates mask from helmet.** A classifier given 17 shape numbers and no picture sorted the four main families with 70% balanced accuracy (chance is 25%).
4. **Sections are rounder than people draw them.** n sits at 1.6 to 2.1. Boxy sections (n over 2.8) are rare. Get sharpness from creases and plates, not from the section.
5. **Design the outline, the front profile and the back as three separate drawings.** The outline needs 5 numbers to describe 95% of the variety, the back edge 4, the front profile 8. The front profile is where masks differ most, so spend the most time there, and never skip the side sketch.
6. **Depth goes with relief.** Deeper masks have more large-scale relief (rank correlation 0.54). A shallow shell with heavy relief looks like a plaque.
7. **Surface detail at three sizes.** Typical relief on closed helmets: 1.1% of the height at fine scale, 2.3% at middle scale, 5.3% at large scale; face masks 0.6, 1.5 and 3.7%. If `check.py` shows the fine number inside the range and the large one below it, the design is decorated but flat: move the big forms.
8. **Star Wars helmets against real historic ones** (42 against 7): wider for their height (0.86 against 0.74) and the chin hardly set back (0.05 against 0.31 of the height). Both hold after correcting for 17 comparisons. The jaw also stays wider (0.95 against 0.78), but that one does not survive the correction.
9. **Symmetry**: the outline matches its mirror by 99% on the middle mask. One off-centre part is enough to break it.

## Getting a feeling without copying

These come from a few masks each (Dishonored 5, BioShock 2, Fallout 7, Halo 11), so read them as a description, not statistics.

- Tense, hand-built (the Dishonored end): narrow (W/H about 0.62), flat back, eyes just below the middle, middle-scale relief high from plates and wire.
- Heavy, drowned (BioShock's end): about as wide as tall, big ports, very high relief at every scale, little flat surface.
- Military, clean (Halo's end): W/H near 1, deep, one visor instead of eyes, flat areas over a third of the front.

## Fit to a head

Sizes for 4,082 men from the US Army's ANSUR II survey: face width 143 mm (133 to 153), chin to nose bridge 123 mm (112 to 134), pupils 64 mm apart (women 62), head 154 mm broad and 200 mm long. So: inside width at the eye line of 165 mm or more for a face mask, and an inside length of 210 mm or more for a helmet. `check.py` tests both and then tries the mask on an average head (152 mm wide, 184 mm long). Wanted: closest point about 6 mm, eye to lens 8 to 45 mm. Three things usually keep a mask off the face: a top edge that runs back over the crown, a flat front with no room for the nose (it sticks out about 29 mm further than the eyes), and a jaw that tapers too early. In a game a smaller mask can be a choice, but then the head under it has to be hidden or scaled.

## Meshes

Middle mask: 18,000 triangles (the middle 80% runs from 2,500 to 690,000), 16 separate pieces, only 16% watertight, 37% with at least one broken edge. So downloaded masks need a clean-up before cutting or printing. For one hero mask in Unreal keep the high mesh for Nanite or baking; for a mask on a crowd character 5,000 to 15,000 triangles is normal here.
