# Blades

Five designs, all modelled: Mended, Heron, Two Reeds, Crescent, Tide Knife. All five are in Unreal and filmed in the hand (24 December 2026). Crescent (brine higher in its slot) and Tide Knife (softer steel layers) were corrected and filmed again. Two Reeds' ball still looked loose in its gold cup, so it now sits in a closed gold ring; that version needs importing. All are fixed blades: dyl took the folding out on 24 December 2026, after seeing Mended fold. Pictures and briefs, written when they still folded: `Concepts/Blade`. `Tools/armoury/blades.py` builds rough models of all five.

## Mended

A blade that broke and was joined with gold. One solid piece, fixed in its guard. The cracks follow the reference sheet, go right through the steel, and three of them hold brine.

- Handle 155 mm with the guard, 33.8 x 28.4 mm at the palm. Blade 360 mm, 23.6 mm high, 5.0 to 3.5 mm thick. The pommel's end shows behind the fist in the reversed hold, so the ampoule window is there, on the left (+Y).
- The steel is 27.3 cm3, so 214 g.
- Source: zero at the guard's front face, X to the tip, Z to the back of the blade. Bones: `root`, `frame`, `brine` (scale along the bone empties the ampoule). One clip, `Idle`. Drawing it is the hand's job.
- `--folding` on `mended.py` and `bake.py` still builds the first version, as `MendedFolding`: five shards that folded like a carpenter's rule into the handle, with the clips `Folded`, `Unfold` and `Fold`.

Build: `mended.py --masks`, then `bake.py --item mended --out DIR`. Install: put the FBX, PNG and JSON files in `Art/Armoury/Mended`, run `Tools/ImportLacquer.ps1 -Gun Mended`, then again with `-Verify`. It goes to `/ThenarHands/Mended`, never to `/Game`: the importer refuses to save anything outside that plugin. The brine's light is the material parameter `Glow` (6, the pistol has 2).

Not done: sounds, the pulse of light through the seams.

## Heron, Two Reeds, Crescent, Tide Knife

They share `bladekit.py`: the lacquer handle with its gold seams, the ampoule window, the rig, the views. From 19 to 91 mm behind the guard the handle of each is Mended's, so one hold fits all five. Between 13 and 19 mm, under the edge of the fist, the shapes part by up to 1.6 mm, and Two Reeds is the one that is thicker there: look at that finger first in the game. Axes, bones and the clip `Idle` are Mended's too.

| Blade | Module, `-Gun` | Over all | What it is |
|---|---|---|---|
| Heron | `heron.py`, `Heron` | 517 mm | The handle is a heron's folded neck with a brine eye, the guard three rows of lacquer feathers, the blade its bill. |
| Two Reeds | `two_reeds.py`, `Reeds` | 517 mm | A tuning fork: two tines 6.9 mm apart that meet in one steel shoulder. The ball set in the pommel tunes it. |
| Crescent | `crescent.py`, `Crescent` | 505 mm | A curved blade with a thread of brine in a slot under its back. A round lacquer hub is the guard. The tip hangs 60 mm below the handle's line. |
| Tide Knife | `tide.py`, `Tide` | 513 mm | Layered steel like the lines of a falling tide, three gold bands, a lacquer lip as the guard, a gold spiral on the pommel. |

Build: `heron.py --masks`, then `bake.py --item heron --out DIR`; the same for the others. Install as Mended, with the name from the table. The right sides are ours: the design pictures show only the left.
