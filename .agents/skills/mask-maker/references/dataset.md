# The dataset behind the numbers

**Source.** Objaverse (Allen Institute for AI, on Hugging Face), a public collection of models their makers published on Sketchfab under Creative Commons licences. Out of 798,759 models, 4,152 had mask or helmet words in the name or tags; 943 were downloaded; 153 were picked and labelled by hand and 339 more openly licensed ones were kept after sorting by eye. The makers are fans and artists: these are their versions of the designs, not game or film files, so proportions can differ from the originals.

**By series.** Star Wars 47, real or historic 42, film, comics and music 15, other games 12, Halo 11, Fallout 7, Dishonored 5, Zelda 4, Dead Space 3, Predator 3, BioShock 2, Metro 1, Warhammer 1. Dead Space and BioShock are thin: no separate helmets with an open licence turned up, so those five are heads cut from full figures.

**Licences.** Hand-picked: 141 CC BY, 7 CC BY-NC, 3 CC BY-NC-SA, 2 CC BY-SA. Extras: 332 CC BY, 7 CC0. None carries Sketchfab's NoAI tag. A Creative Commons licence from the model's maker does not give rights to the character or design itself; those stay with the studio. That is why only numbers are in this skill, and the models and pictures stay private.

**Pose.** Each mask was turned to face forward (by hand for the 153; by a picture classifier for the extras, right 91.5% of the time on masks it had not seen, then sorted by eye), then its mirror plane was found by a search.

**Measured from the mesh.** Everything except the eye fields and the millimetres. Antennas, horns and straps are cut off before width and height are taken. Outline and profile are read at 24 heights. The section exponent is a robust fit to 6,000 surface points.

**Read by eye.** Eye line, spacing and opening sizes, from pictures with a grid. On 14 masks with real holes, the reading was off by 0.8% of the height for the eye line, 1.6% of the width for the spacing, 1.8% for the opening width and 1.3% for the opening height. Those 14 now use the measured value.

**Estimated.** All millimetres. The files carry no true size, so sizes assume a middle-sized man with 11 mm of padding and shell a side.

**Known limits**
- One duplicate: two clone trooper files share the same mesh.
- Textures in this copy of the collection are at most 1,024 pixels, so texture size says nothing about the original.
- `section_n` hits its upper limit of 8 on a few masks made of separate plates; treat 8 as "no good fit".
- `fingerprints.json` compares outline, front and back profile only. On known pairs it ranks a same-design pair closer than a different one 87% of the time (86 same-design pairs, 3,860 others). At the 0.05 limit it flags 13% of same-design pairs and 0.1% of the others: a hit means something, a pass means little.

**Head sizes.** US Army ANSUR II, 4,082 men.

## Test of the whole path on real masks

26 of the 153 masks were drawn as two plain outlines, traced, rebuilt and compared with the original. Middle values: front outline overlap 0.96, side 0.96, depth error 2.4% of the height (worst tenth of the surface 12%). It is weakest on open helmets, whose face opening an outline cannot show.
