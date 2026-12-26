---
name: torrid-gun-design
description: Find and choose the idea for a Torrid gun, before any modelling or paid pictures. Use when asked for a new gun, a gun concept, a more creative gun, or a redesign of one. It rejects gimmicks (an object or joke hung on an ordinary gun) with fixed tests, then judges what is left on mechanism and play.
---

# Designing a Torrid gun

dyl, 26 Dec 2026, on six concepts: the wheel gun "is solid, let's go with that. but also update this workflow for making guns so ideas that are explored for interesting guns isn't a simplistic as a gimic like some of these are."

**A gimmick** is one object or one joke hung on an ordinary gun: a trumpet bell for a muzzle, a jawbone for a frame. It is new to look at and changes nothing about how the gun loads, fires, fails or is aimed.
**An idea** is one decision about how the gun works that forces everything else: its shape, its reload, its sound, its weakness and how the player shoots it.

The old steps went straight from a theme to a finished render, and the judge gave 35 points of 100 for novelty. That rewards gimmicks. In the steps below, nothing is modelled until the idea has passed on paper, and the first picture has no finish on it.

## 1. Brief: the need, not the look
Write five lines, no objects in them.
- Who carries it, and what the player must be able to do with it that no other gun in `Docs/Armoury/Roster.md` does.
- What Vey gives and refuses here: water by the cup, dry white steam and no flame, heat, dust, a tuned reed.
- Who made it, from what trade, and what problem they had. "To look frightening" is not a problem.
- Hand, eye and holster limits: size, sight line, which hand reloads.
- What dyl has fixed or ruled out.

Never start from "a gun shaped like X" or "a gun with an X on it".

## 2. Twelve cards, words only
Vary the **working question**, not the trim. Take each card from a different one: where the pressure is made; what holds the next shot; what moves it into place and what pays for that; what the player waits for; what is left over after a shot and where it goes; what the gun does when it is empty, dirty or hot; what the reloading hand does.

Start from `Docs/Armoury/Mechanisms.md`: eleven jobs a gun does, every known way to do each, and what steam changes. Look for a **tie**: something one job leaves over that another job could live off. `python Tools/armoury/mechanisms.py draw 12` proposes odd combinations to argue with, and `near` shows which real guns a card resembles. Read `Docs/Armoury/Cards.md` first, so that dead ideas stay dead.

Each card fills every line. An empty or vague line means there is no idea yet.

| Line | Content |
| --- | --- |
| Rule | One sentence on how it works, **without naming the object it resembles** |
| Cycle | Load, ready, fire, reset, empty, jam: what moves, and what pushes it |
| Choice | A decision the player makes every few seconds because of the rule |
| Price | The weakness the same rule causes |
| Tell | How the player knows its state without a HUD: seen, heard, felt |
| Maker | Why this person, in this city, solved it this way |
| Prior art | The nearest real gun and the nearest game gun, looked up, with what went wrong with them and what is different here |

Look the prior art up; do not trust memory. Unusual real guns mostly failed for a reason, and the reason is the best design material there is.

## 3. The gates: pass or fail, before any modelling
One "no" sends the card back or out. **Silence is a no**: judge what the card says, not what it could say. Write the answer down, not only the verdict.

1. **Swap.** Put the ordinary part back in place of the special one. Name one thing the player must now do differently, and what it cost them not to before. If only the look or the sound changes, it is a gimmick.
2. **Rule.** Say it as "when X, then Y, so the player Z", naming no object. If that can't be done, the object was the whole pitch.
3. **Chain.** List every push from the finger to the shot and back to ready: its source, its size, what resets it. A blank fails. Get the sizes from `steam.py` or a short solver of your own. Check the energy against what the water can give at best (330 J a gram at 350 °C) and share it among everything that moves, not only the ball.
4. **Choice.** Two sensible players use it differently, or one player does in two fights, **and no single rhythm is always best**. Put damage and time side by side to prove it.
5. **Price.** The weakness comes from the same rule. A number turned down for balance does not count, and neither does a limit that only bites when the gun is nearly empty.
6. **Three consequences**, at least two of which change a decision. Movement, noise and a dial are one consequence, not three.
7. **Hundredth shot.** Give the time per shot and what the player still attends to at shot 100. Anything funny or surprising only once is out, and so is anything with nothing left to attend to.
8. **Eye.** A clear sight line in the player's own view, and room for the fingers of both hands.
9. **Safe to hold.** Give the angle of every loaded chamber at rest and in motion, and why it can't fire at its owner. State how the gun goes into a holster.
10. **Vey.** Say which part of the rule changes if water is free, and which if the steam is replaced by powder. "None" to both fails.
11. **Ours.** Name the three nearest guns, real or from games, and the difference in use, not in looks. `mechanisms.py near` finds candidates; a large distance is not a merit by itself.

Then a **prosecutor**: a fresh reader gets the card alone and must argue that it is a gimmick and that an ordinary revolver would do. Answer in the mechanism, not in the story. If you can't, it is out.

At least half the cards should fail. If they all pass, the gates were read too kindly. If fewer than two pass, write new cards; do not lower a gate.

## 4. Grey blockouts
The two to four that passed, in one flat grey: no brass, rivets, gauges, wear or lighting mood.
- Side, three-quarter and the player's own view.
- **A strip of the cycle:** ready, fire, reset, reload, with the parts really moved by the rule. If the strip can't show the idea, the player won't see it either.
- A test of the sight line, and of moving parts passing through each other.

### The schematic, required
dyl, 26 Dec, on the 1901 Webley patent drawing: "you need to be making a schematic like this when designing weapons btw". **No gun goes to judging, to dyl or to a finish without its own patent-style plate.** `Tools/armoury/schematic.py` draws one from the 3D model (outlines, and hatching wherever the saw goes through metal); `driver_schematic.py` is the worked example.
- Black line on white, never an image generator. Side view with overall sizes, a section on the middle plane, the drive enlarged, a section across the chambers, and any joint the side can't show.
- Every part gets a letter with a leader line, and a key that says what the part does.
- **Draw the inside for real:** what holds each part, what springs it back, how steam gets from one place to the next, how it comes apart. A part you can't draw a fixing or a way in for isn't designed yet.
- Work out the strokes: each lever's travel against what it has to move, and the metal left between a pocket and the outside. On the Driver this showed a steam cylinder too short for its own 10 mm stroke, which the pictures and the collision test had missed.
- Say on the plate what is in the 3D model and what is only drawn. Redraw it after each change of shape.

## 5. Blind judging
Shuffle and number the guns. Show strips with the rule under each. The score leaves out finish.

| Points | For |
| --- | --- |
| 30 | Mechanism: understood from the pictures, and every push has a source |
| 25 | Play: the choice, the price and the tell |
| 20 | Silhouette and character: known by its outline, and the outline comes from the rule |
| 15 | Hand and eye |
| 10 | Vey |

There are no points for being unusual. A gate the judge finds failed caps the score at 5 of 10. Scores compare guns on one sheet only: the same gun moved by .9 between sheets. Keep the last winner on every sheet. Stop after two rounds in a row without a gain of .5.

## 6. Deepen the winner
- List every visible part with its job in the rule. A part with no job goes, however good it looks. A job with no visible part gets one.
- Fix the faults the prior art warned about in the open, as visible parts.
- Decide the marks of use from the cycle: where the thumb, the holster and the steam really touch.
- **Build it on a real gun.** dyl, 26 Dec: it must "still come out looking like a manufactured product". Pick the nearest real gun, get its measurements and a side drawing (old patents are free to use: `patentimages.storage.googleapis.com/pdfs/US<number>.pdf`), and lay yours over it at one scale after every change, as `Tools/armoury/driver_compare.py` does. Do this for the grey blockouts too. Only what the rule forces may differ. Look for: one frame that everything is fixed to, a visible way to fix and remove each part, flat machined faces, a shouldered barrel root, a normal grip and guard.
- **Then climb the shape.** Give the model named shape values, change one part four ways a round, shuffle, and let two fresh judges score each against the real gun's drawing (`Tools/armoury/driver_climb.py`). Feed the winner's faults into the next round, check collisions on every leader, and look at enlarged joints before judging: a small step or tooth sinks a good idea. Stop when the judges ask for what already lost. End with a blind start-against-winner duel, and say what the winner gave up.
- Repeat the strip, the collision test and the sight line.

### The care pass

Before a chosen gun is shown as finished, study its surfaces (`Docs/Armoury/DriverCare.md` is the worked example, `Tools/armoury/driver_care.py` the code).

1. Look at every surface large and list the faults in order of harm.
2. Give each metal one job, and let one dark metal lead.
3. Take the ornament from what the gun does, not from a pattern book. Draw it from the model's own edges and let most of the metal stay plain.
4. Every colour, stain and scratch needs a cause: heat, water, hand, holster, soot. No even wear.
5. Add at most three marks of the owner.
6. Compare beside today's gun under the same lamps, judge blind, fix the judge's faults, and check collisions again.

## 7. Show dyl, then finish
Show at most three that passed: the strip, the rule, the choice and the price, with one line on what was thrown out and why. Say what was not checked. Only after dyl's choice come the finish, fal pictures (dyl's own typed yes for the money) and the steps in `Docs/Armoury/README.md`.

Worked example, with the gates run on six real concepts: [Driver.md](../../../Docs/Armoury/Driver.md).
