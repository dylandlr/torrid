# Folding blades

Five designs, all to be made: Mended (made), Heron, Two Reeds, Crescent, Tide Knife. Pictures and briefs: `Concepts/Blade`. `Tools/armoury/blades.py` builds rough models of all five.

## Mended

A blade that broke in five and was joined with gold. Each join is a hinge, so it folds like a carpenter's rule and slides into the handle.

- Handle 155 mm with the guard, 33.8 × 28.4 mm at the palm. Blade 360 mm, 23.6 mm high, 3.6 to 2.4 mm thick. The pommel's end shows behind the fist in the reversed hold, so the ampoule window is there, on the left (+Y).
- About .36 kg with 90 g of brass in the pommel, balanced 13 mm in front of the guard. The steel alone is 152 g.
- Opening takes .33 s. By the clip's own motion the tip reaches 5.6 m/s and the shards carry .9 J at most, a small part of one ampoule's heat.
- While the shards swing the blade runs 12 mm past its seat, or they would strike the guard. The pull home is the click. `--check` follows every point of the steel through both clips: the closest it comes to a wall is .48 mm.
- Source: zero at the guard's front face, X to the tip, Z to the back of the blade. Bones: `frame`, `jaw_l`, `jaw_r`, `brine` (scale along the bone empties the ampoule), `shard_0` to `shard_4`. Clips: `Idle`, `Folded`, `Unfold`, `Fold`, 60 frames a second.

Build: `mended.py --masks`, then `bake.py --item mended --out DIR`. Install: put the FBX, PNG and JSON files in `Art/Armoury/Mended`, run `Tools/ImportLacquer.ps1 -Gun Mended`, then again with `-Verify`. It goes to `/ThenarHands/Mended`, never to `/Game`: the importer refuses to save anything outside that plugin. The brine's light is the material parameter `Glow` (6, the pistol has 2).

Not done: steam at the hinges, sounds, the pulse of light through the seams.
