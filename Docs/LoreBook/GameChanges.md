# What the game must change to match the book

Paths are inside the Torrid repo. Each item gives: **Game** (what it says now), **Book**, **Fix** (smallest change), **Work**. "Text" includes the companion books.

**Limit.** The shipped dialogue file, `Content/Story/story.json`, is not in this checkout (`.gitignore` drops `/Content/`). Its lines, films and recordings could not be read. Voice line work below is a likely need, not a confirmed one.

## 1. Must change

1. **The hanging rain.** Game: the clock "caught the rain in the air" (`Docs/Vey.md:57`, also `Docs/FieldGuide.md:5`, `README.md:26`, `Docs/Rainbook/witnesses.txt:1`). `Source/Torrid/Court.cpp:454` keeps drops still "while time is stopped". Book: the last rain fell seventeen years ago. It lies in a basin under Bell Street. Fix: say "the last rain was caught in the basin", and let the drops fall or remove them. Work: text, code, voice line.
2. **The floating ferry.** Game: the *Mercy* hangs nine metres up (`Docs/Vey.md:84`, `Docs/Rainbook/atlas.txt:2`). `Court.cpp:371-377` makes her bob there. `Tools/mercy.py:447` adds "arrested rain". Book: she stands on blocks in a brick dock under the clock. Fix: keep the ship model, move it into a dock set, drop the bobbing and the beads. Work: art, code, text.
3. **People who did not age.** Game: seventeen years are not on Hessa's face (`Docs/Vey.md:86`, `:282`). Odo is "still the age he was" (`:310`). Book: Hessa is 48 and Odo 55. They have trodden a bellows all that time. Fix: age both, and make them know how long it has been. Work: text, art, voice line.
4. **Stepping through the lens.** Game: the player walks the deck in a "stopped instant" (`Docs/FieldGuide.md:367`, `Docs/Vey.md:88`, `Source/Torrid/Flow.cpp:99`). Book: the lens is an inspection glass that looks into the dock. Fix: make the deck walk a memory of the crossing, played on the day of the wreck. Keep the pail, coat and tiller. Work: text, small code change.
5. **The Long Watch.** Game: the horse and seventeen years of life buy a cup a day (`Docs/Vey.md:467`, `Source/Torrid/TideHUD.cpp:429`, `Source/Torrid/Plates.cpp:242`). Book: nothing stops time and no years can be paid. Fix: turn this ruling into the book's refusal. The lot is resealed and a child from the dyer's fills the empty tread. Work: text, film, code, voice line.
6. **Another Childhood.** Game: the clock runs backwards and undoes seventeen years (`Docs/Vey.md:471`, `Docs/FieldGuide.md:537`, `Court.cpp:357`). Book: it has no equal. Fix: cut it. That leaves six endings, so change the "/ 7" counter (`TideHUD.cpp:684`). Keeping seven would need a new idea from the owner. Work: code, text, film.
7. **White Linen and A River for an Hour.** Game: full yield drops the ferry and kills forty-three (`Docs/FieldGuide.md:500`, `:507`; `Docs/Rainbook/witnesses.txt:15-16`). Book: the forty-three stay at work. The player goes below as the forty-fourth. Fix: replace the fall and the salt names with the player's descent. Work: text, film, code, voice line.
8. **Soundings and Rain in the Kitchens.** Game: half the storm cushions a fall from the sky (`Docs/Vey.md:94`, `:459`, `:463`). Book: half the water floods the dock and lifts the boat nine metres to the old landing. Salt still spoils that half. Fix: reverse the direction. The pump and the two short, one long signal can stay. Work: text, film, code (`Court.cpp:375` now sinks the ship).
9. **A Pear in Winter.** Game: the ferry falls (`Docs/Vey.md:475`). Book: the lot goes to the drowned orchard and the player goes down with the seed. Nine winters still pass. Fix: rewrite the ferry line and add the descent. Work: text, film.
10. **"Still" in the Ninth Bell.** Game: a trial skill shows TIME HELD (`Source/Torrid/NinthBell.cpp:527`, `Docs/Interface/screens.json:358-359`). Book: no one holds time. Fix: rename the banner "BREATH HELD". Moths follow damp breath, so they lose the player and slow down. Work: text only.

## 2. Should change

1. **What the clock and rain are.** Game: the clock holds the storm's charge (`Docs/Vey.md:92`). Writers must leave its origin open (`Tools/storygen/lore.py:21`, `Docs/VeyStory/README.md:19`). Book: it is a bellows built to air the orchard. Dust in people's breath made the rain, and bluestone in the taps ended it. Fix: update both writer rules, then add one clue in play. Work: text.
2. **Who did it.** Game: the clock simply caught the storm (`Docs/Vey.md:57`). No game text found names a culprit or a war. Book: Minister Arden's Dry Order and a war with the Sarn League. Fix: name both in one ledger page. Work: text.
3. **How the orchard died.** Game: ferry slips took the last tree (`Docs/Vey.md:41`). Book: slips took half and the state drowned the rest in brine. Fix: change one paragraph. Work: text.
4. **Forty-five days.** Game: half the lot lasts the ward forty-five days (`Docs/Vey.md:459`, `Docs/FieldGuide.md:514`). Book: Mara plans on forty-five but gets thirty-five, because the basin is padded with rubbish and bodies. Fix: keep her promise and change the result. Work: text, voice line.
5. **The scales.** Game: silver weighs exactly as much as copper (`Docs/Rainbook/witnesses.txt:1`). Book: three tons against thirty-six, on a beam cut twelve to one. Fix: say the pans hang level. Work: text. The scale model could not be checked.
6. **The eighteen cups.** Game: three children draw a second cup (`Docs/Vey.md:434`, `Docs/FieldGuide.md:456-458`). Book: three cups are Iri's own price. Both give fifteen children. Fix: change what the red knots mean and keep the sum. Work: text, voice line.
7. **The crossing.** Game: heron, mill, pear tree (`Docs/FieldGuide.md:383`). Book: Hessa calls mill, sandbar, heron, pear tree. Fix: easiest is to change the book. In the game it means a new puzzle answer. Work: text, or code.
8. **A day's water.** Game: two litres each (`Docs/VeyStory/README.md:25`). Book: a litre and a half, six cups, 384,000 tons a day. Fix: change the figures. Work: text.
9. **First live shad.** Game: a salvage train brings one twelve years before (`Docs/VeyStory/README.md:34`). Book: Vey takes them from League springs thirteen years before. Fix: change the year and the source. Work: text.
10. **What Rinn hides.** Game: fish throats that can shut valves and move people (`Docs/VeyStory/README.md:61`). Book: ninety houses of forty-four people, breathing for rain. Fix: keep the valves as her tool and make the houses her purpose. Work: text.
11. **Oakum and Warden 06.** These are two things in the repo. Oakum is the rigger's leathers (`Docs/Rainbook/names.txt:53`, `Docs/OakumClock.md:3`). The likeness to Warhammer Space Marines belongs to the Warden: huge shoulder plates, chest chevron, squad number (`Docs/Rainbook/plates/32.jpg`, viewed). Book: a riveted diver's suit for deep brine, with a round helmet, one small green window and no shoulder plates. Fix: remodel the Warden and leave Oakum alone. Work: art.
12. **What the Warden can do.** Game: it must kneel and it fails in deep-sea pressure (`Docs/Rainbook/abyss.txt:39`). Book: its boots resist deep brine, but the wearer must not kneel. Fix: rewrite that entry and `witnesses.txt:24`. Work: text.
13. **The Capstan.** Hand-held is confirmed for one picture only: `Tools/lorebook/refs/capstan.jpg` shows a pistol grip and six barrels. `Tools/lorebook/ROUNDS.md:28` calls it our own model. No game document or source file in this checkout uses the name. Book: as long as a cart, walked round by two men. Fix: give the pistol another name. Build the big gun only if the war is shown. Work: text, later art.

## 3. Can stay, with a new reason

1. **The tie law and the palm print** (`Docs/Vey.md:15`). The player was the last hand on the rain. The law's second half says that hand goes with it.
2. **The eclipse** (`Docs/Vey.md:76`). It cools the roofs enough for drops to land.
3. **The orrery's High, Low and lower sluice** (`Docs/Vey.md:92`). It sets louvres and sluices, not time.
4. **The emergency basin and its salt** (`Docs/Vey.md:94`). It drains by gravity into the dock.
5. **Hessa's blink** (`Docs/Vey.md:75`). It is pilots' code, and a warning.
6. **The Ninth Bell and brass moths** (`Docs/Vey.md:106`). The drill secretly finds people who still carry rain dust.
7. **Forty-three certificates and forty-two pensions** (`Docs/Vey.md:63`). The dead are the workers, and the pensions are their wages.
8. **Odo's lost purse and the three-legged horse** (`Docs/Vey.md:63`, `:308`). He walked home with the purse, and the court refused him.
9. **The Keeper, her book and nine winters** (`Docs/Vey.md:316`, `:475`). She was built to wash fruit, and her seed still has living dust.
10. **Vespers steam and the thousandfold claim** (`Docs/Rainbook/Vespers.md:11`). Rain spoils it, so the state wants it dry.
11. **The Pin Alley minute** (`Docs/Vey.md:150`). The drive failed when the clock was turned to a new use. This reason is mine, not the book's.
12. **Ages of Iona (70), Sef (27) and Mara (46)** (`Docs/Vey.md:286`, `:294`, `:302`). They already match.

## 4. New things the game could use

1. **The quarter-hour wind.** Bell Street draws toward the clock, then stops nine days before the sale. Sound and cloth.
2. **The dock.** Forty-four treads, forty-three worn hollow, one sharp and newly oiled.
3. **Forty-three sheets.** Ossa washes them nightly and does not know whose they are. She is already a resident (`Docs/Vey.md:513`).
4. **Tull's sum.** The basin loses 172 litres every day, four for each of forty-three.
5. **The gilded law.** The Exchange wall shows the clause, with its last words left black.
6. **The blue nought.** Chalk on a doorpost marks a home nobody will miss. It is a dark twin of Odo's blue zero.
7. **The bluestone spoon.** A wooden spoon turns blue in tap water. Crick could carry one.
8. **The suit that keeps a pulse.** A Warden stands in a doorway with a dead man inside and dinner tins at its feet.
9. **Rinn's brass weight.** Her father hid it to teach her to catch a cheat. It sits on her desk.
10. **A sheet of thirty beds.** Seven are left, about three years of steam. It gives Rinn a fair case.

## Not verified

- Every line in `story.json`, all films and all recorded voices.
- Whether the playable build still contains the hand-held gun or the Warden model.
- Text drawn into finished art, PDFs and built HTML pages. They are made from the files above and need rebuilding.
