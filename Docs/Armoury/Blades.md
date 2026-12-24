# Blades

Five designs, all to be made: Mended (made), Heron, Two Reeds, Crescent, Tide Knife. All are fixed blades: dyl took the folding out on 24 December 2026, after seeing Mended fold. Pictures and briefs, written when they still folded: `Concepts/Blade`. `Tools/armoury/blades.py` builds rough models of all five.

## Mended

A blade that broke and was joined with gold. One solid piece, fixed in its guard. The cracks follow the reference sheet, go right through the steel, and three of them hold brine.

- Handle 155 mm with the guard, 33.8 x 28.4 mm at the palm. Blade 360 mm, 23.6 mm high, 5.0 to 3.5 mm thick. The pommel's end shows behind the fist in the reversed hold, so the ampoule window is there, on the left (+Y).
- The steel is 27.3 cm3, so 214 g.
- Source: zero at the guard's front face, X to the tip, Z to the back of the blade. Bones: `root`, `frame`, `brine` (scale along the bone empties the ampoule). One clip, `Idle`. Drawing it is the hand's job.
- `--folding` on `mended.py` and `bake.py` still builds the first version, as `MendedFolding`: five shards that folded like a carpenter's rule into the handle, with the clips `Folded`, `Unfold` and `Fold`.

Build: `mended.py --masks`, then `bake.py --item mended --out DIR`. Install: put the FBX, PNG and JSON files in `Art/Armoury/Mended`, run `Tools/ImportLacquer.ps1 -Gun Mended`, then again with `-Verify`. It goes to `/ThenarHands/Mended`, never to `/Game`: the importer refuses to save anything outside that plugin. The brine's light is the material parameter `Glow` (6, the pistol has 2).

Not done: sounds, the pulse of light through the seams.
