---
name: torrid-human-motion
description: "Human-like movement for Torrid's characters: walk numbers, contact, weight, arm swing, variation, turns, idles, gestures, mechanical gaits, and scoring against motion capture. Use when making, fixing or judging any body animation."
---

<!-- argument-hint: [topic, body part, or chapter number] -->

# How People Move
**Source**: Torrid's own motion book (`Docs/HumanMotion/Book.md`), built from 24 sources and our measurements of 18 captured walkers | **Chapters**: 12

## How to use
- Making or fixing a movement: read Core rules, then the chapter for it.
- Judging one: run the numbers first (`Tools/human_motion/check_judge.py`, `selfplay.py`), then look.
- In Torrid: Oakum and the story people move like humans. Dryhands are "clearly mechanical" (the owner's choice): use chapter 10.

## Core rules

**Whole-Body Rule.** Speed, step length, step rate, arm swing, knee bend, hip rise and lean change together. Never just play a walk faster. Up to 10% is free, 25% is the limit, then make a new clip.

**Four Signs of a Fake**, in checking order: contact (feet slide, float, sink), weight (hips ignore the legs, or drop sharply at heel strike), order (all joints start and stop together), sameness (every step, side and person a copy).

**Keep captured steps whole.** Pick one real person near the wanted speed and change only the speed, by at most 0.3 m/s. Critics then can't tell (about 50%). Averaging people, or mixing two, is what gives a walk away.

**Test the test.** Real people passed off as ours must score 50% with any critic, or its verdicts mean nothing. And compare each capture with itself after the pipeline: a critic can't see a fault that both sides share.

**Inside the range, not at the middle.** The average person is too smooth and too even. Aim to be one believable person.

**Rolling Foot.** Heel, flat, ball, toe. The pressed part of the sole stands still and the ankle moves over it. Don't lock the ankle.

**Hips come from the legs.** Place the feet, roll them, let the hips ride as high as the standing leg allows. Never key a bounce and drag the feet to it.

**Two Knee Waves.** Small at 5–20% as weight arrives, big (about 70°) at 76–78%. One wave or three is wrong. The knee starts to bend before the toe lifts.

**Drag Chain.** Pelvis, chest, upper arm, forearm, hand, each a little later. Arms swing with the opposite leg.

**Quiet Head.** Held nearly level; it nods 2–3° a stride and doesn't copy the chest.

**Order of the Turn.** Eyes, head, chest, pelvis, feet. Step round with the outer foot by default; spin on the inner foot only for quick reversals.

**Slow drift, not jitter.** Stride time varies about 2%, and each stride is like its neighbours. Left and right differ by about 2%, fixed for that person. Loop at least 6–8 strides.

**Smooth Reach.** `x = start + (end − start)(10p³ − 15p⁴ + 6p⁵)`. Eyes first, wrist before fingers.

**Begin before the foot lifts.** Weight shifts back and towards the stepping foot, which tips the body forward and over the standing leg.

## Walk numbers (leg 0.90 m, our measure)

| | 0.95 m/s | 1.35 m/s | 1.75 m/s |
|---|---|---|---|
| steps a minute | 87 | 107 | 115 |
| stride | 1.30 m | 1.53 m | 1.76 m |
| thigh, back to front | −17 to 29° | −19 to 31° | −23 to 34° |
| most knee bend | 68° | 71° | 73° |
| hip rise and fall | 2.3 cm | 2.9 cm | 4.5 cm |
| hip sway | 7.4 cm | 5.3 cm | 2.8 cm |
| pelvis turn | 9° | 9° | 15° |
| arm swing | 13° | 26° | 49° |

People's own pace is about 1.4 m/s and 118 steps a minute, with stance about 61% of the stride. Near 2 m/s, or 135–140 steps a minute, they start to run. A 2.2 m/s "walk" is a jogging speed.

## If you see this, do this

| fault | first thing to check |
|---|---|
| feet slide | step length against real speed, then the sole's roll; leg IK last |
| hips stab down at each step | the knee isn't giving in loading; hips keyed apart from the legs |
| marching | knee locked in loading, no overlap, arms too stiff |
| gliding | no hip rise, or sway missing at slow speeds |
| limping by accident | pelvis drops on the standing side, or left and right steps differ in time |
| toy soldier | forearm fixed to the upper arm; shoulders not turning against the pelvis |
| crowd of clones | give each person fixed lean, arm carriage, toe-out and lopsidedness |
| statue | idle has no sway, breath or shift: shift about every 200 s, fidget about every 50 s |
| jittery | noise per frame; use drift over several strides |
| floaty reach or landing | easing into contact; a foot lands, it doesn't ease in |

## Making a machine walk (Dryhands)
Break the human rules one by one, on purpose: joints move in turn, constant speed between hard stops, level hips, flat soles, arms geared to the legs, head turning in clicks, equal steps whose rate sinks with the spring. Keep two: no sliding, and weight over the standing foot. Avoid almost human.

## The judging loop
1. Set some people aside before the first walk. Use them once, at the end.
2. Test the judge on real people it hasn't met and on spoiled captures.
3. Score two numbers: *distance* (the whole stride) and *worst parts* (the three oddest joints). Distance alone passes a walk with its hips on rails.
4. Train a critic to tell ours from people. Read why it can: that is the to-do list.
5. Change settings until it is fooled, train a new critic, keep the old ones.
6. Finish with eyes: ours and the capture on the same body, unlabelled.

## Licences
CMU mocap: fine in a sold product, never resold as data; credit it. 100STYLE: CC BY. LAFAN1, Bandai Namco, SFU, AMASS: no commercial use, so measure at most, never ship.

## Chapters
| # | Title |
|---|---|
| [1](chapters/ch01-what-makes-movement-look-alive.md) | What makes movement look alive |
| [2](chapters/ch02-the-walk-cycle-in-numbers.md) | The walk cycle in numbers, the Eight Moments |
| [3](chapters/ch03-contact-and-weight.md) | Contact and weight |
| [4](chapters/ch04-the-upper-body.md) | The upper body |
| [5](chapters/ch05-variation.md) | Variation, the Three Layers |
| [6](chapters/ch06-starting-stopping-turning.md) | Starting, stopping, turning |
| [7](chapters/ch07-standing-still.md) | Standing still |
| [8](chapters/ch08-hands-and-gestures.md) | Hands and gestures |
| [9](chapters/ch09-the-animator-s-principles-checked-against-bodies.md) | The animator's principles |
| [10](chapters/ch10-machines-that-walk.md) | Machines that walk |
| [11](chapters/ch11-from-capture-to-game.md) | From capture to game |
| [12](chapters/ch12-judging-and-the-self-play-loop.md) | Judging and the self-play loop |

The chapters sit beside this file in the repository. If they aren't there, read `Docs/HumanMotion/Book.md`.
