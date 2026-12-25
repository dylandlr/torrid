# Plan: human movement for Oakum and the story people

**Goal.** Someone shown our walk and a real person's captured walk, on the same body, can't say which is which more often
than chance. **Dryhands are the opposite:** clearly machines at a glance.

Nothing here replaces the present animation until the owner says yes.

## The method, the same for every movement
1. **Reference.** Real captures whose licence allows a sold game. CMU's database first.
2. **Measure.** The same numbers from any skeleton (`measure.py`).
3. **Choose and move.** One captured person whose speed is near the one we need. Their steps stay whole; only the change that
   speed brings is learnt from everyone (`walker.like`).
4. **Fit.** Onto our own bodies, with a contact solver so nothing slides.
5. **Self-play.** Against critics trained to spot it (`selfplay.py`). First run its control: untouched people must score 50%.
6. **Exam.** People kept sealed until the end (`exam.py`), then human eyes.
7. **Game.** On the real character in the streets, in Unreal, filmed beside the present version.

## Order of work

| # | movement | who | passes when |
|---|---|---|---|
| 1 | Walk, 0.9 to 1.8 m/s | Oakum, story people | inside the range of real people on both scores, no visible slide, a new critic does little better than guess on the sealed people |
| 2 | Geared walk | Dryhands | far outside the human range, no slide, slows with the spring |
| 3 | Standing: sway, breath, weight shifts | Oakum, story people | shifts and fidgets come as often as in people |
| 4 | Start and stop | both | weight moves before the foot lifts; braking step; no pop |
| 5 | Turn: step turn, curve, on the spot | both | eyes, head, chest, pelvis, feet, in that order |
| 6 | Run | Oakum first | same two scores, against captured runs |
| 7 | Stairs and slopes | both | the sole meets the step |
| 8 | Hands, gestures, talking | story people | smooth-reach shape; the stroke lands on the stressed word |
| 9 | A cast: a personal way of moving for each named character | story people | people tell them apart by outline alone |

Walking comes first because everything else starts from it or ends in it.

## Results for the walk
Chance that a critic picks the real one. 50% means it can't tell.

| | critic 1 | critic 2 |
|---|---|---|
| untouched real walks, the control | 48% | 50% |
| first walker, built from averages | 86 to 89% | 88 to 91% |
| **now: one person's steps, moved up to 0.3 m/s** | **47%** | **51%** |
| the same with a quarter of another person's habits | 53% | 57% |
| the same with half | 57% | 61% |
| now, on the 12 people of the first exam | 53% (48 to 60) | 51% (42 to 60) |
| second exam, 11 people never opened before | 50% (45 to 56) | 57% (46 to 68) |
| those 11 again, after the solver was repaired | 56% (50 to 63) | 54% (48 to 62) |

The first exam, taken with the first walker, was failed (`exam_1_result.json`); its test was unsound too. The second was fixed
and committed before it was opened (`exam_2_result.json`). It is the gentler one: those 11 walk between other actions, and only
4% of their own walks look like plain walking to the judge. The 12 plain walkers of the first exam are the stronger evidence.
Oakum's present walk is outside the human range on both scores at any speed.

**What the critics missed.** Three blind judges looked at stills of our walk, a real person's and Oakum's present one. All
three called ours made, two called the *real* one made, and both for knees that stay bent. They were right: a bug in the foot
solver bent every standing knee 11 degrees too much. Both sides of the test went through it, so no critic could see it. It is
fixed (`walker.py`), and `check_solver.py` now compares each capture with itself after the solver. The straightest standing
knee is 12.6 degrees against 8.4 captured, and was 19.3. Left over: loading and swing bend 5 to 6 degrees more than captured,
about as much as people differ from each other.

**The second blind judging, after the repair.** Three new judges, again from stills and with the order shuffled:

| | called a real person's | first round |
|---|---|---|
| the real walk | 3 of 3 | 1 of 3 |
| our walk | 1 of 3 | 0 of 3 |
| Oakum's present walk | 0 of 3 | 2 of 3 |

All were weak calls: 57 to 62% sure on ours and the real one, and one judge ranked ours above the real one. So ours is close,
not yet equal. Oakum's present walk was turned down each time for its pace, about 180 steps a minute in a walking pose.
Two judges said our rear foot leaves the ground early. It was measured: ball, toe and raised toe let go at 57, 63 and 70% of
the stride, and at 57, 64 and 70% in the same person's own capture. It is that person's habit, not a fault. Two also found our
left and right steps too alike, and that was true: evener at the thigh than nine captured people in ten. See below. Three judges are few, and stills hide timing.

## Decided: the walking speed
dyl chose on 25 December 2026: Oakum walks at about 1.5 m/s and runs as before (5.96 m/s). He walked at 2.23 m/s, and people
prefer to run from about 2 m/s, so no human walk fitted. His present walk clip is made for 1.54 m/s, so it no longer has to be
played 45% too fast even before the new walk replaces it. The number is in `BoroughVisit.inl`. Not changed with it:
- the camera test (`BoroughCameraTest.inl`) and the performance runs still move at 2.23 m/s, so that their timings compare;
- the step sound still comes every 1.36 m, about every other step. The third-person branch ties it to real footfalls, and the
  first-person branch (PR 26) has its steps retuned for 1.5 m/s. That one and this one belong together.

## On Oakum's real body
`on_body.py` puts the captured walk that all three judges took for real (person 43, moved from 1.36 to 1.5 m/s) on his 64
bones. One stride, 161 cm, 64 frames, because the game plays one stride by the distance walked and shares its phase with the
sprint. Hands, fingers and coat flaps keep the present clip's turns. It is a separate action; the present clip stays.
- The loop is the average of two strides in a row by the same person. Alone, one was evener than anyone captured and the other
  more lopsided than nine people in ten, and a loop repeats that at every step.
- Boots: at most 0.2 cm off the ground while standing and 1.4 cm clear in mid-swing. They do not slide while flat. What
  `sole_check.py` counts, 1.4 and 3.8 cm a stride, is the toe rolling off (present clip: 1.2 and 1.3).
- The leg was pinned at full stretch before the heel landed, and the knee then gave 10 degrees in one frame. The hips now drop
  up to 1.7 cm there, as people's do.
- The captured neck leans 15 degrees to one side for good and the head tilts back against it: a marker's place, not a
  movement. It opened his collar. Neck and head now move as captured but are held as in the present clip.
- Not seen in Unreal yet.

## Next: standing, setting off, stopping
Measured with `still.py`. The takes are ordinary people waiting, and walks that begin or end on the spot.

| | real people | Oakum now |
|---|---|---|
| hips while standing | drift 3 to 13 cm, 2 to 17 cm a second | do not move |
| weight from one foot to the other | up to twice in 4 to 6 seconds in some, not once in 9 in another | never |
| standing to 90% of walking pace | 0.6 to 1.7 s | not measured |
| hips over the staying foot before the other lifts | 2 to 8 cm of travel, in nearly every take | blended from clip to clip, no shift |
| walking pace to standing | 0.7 to 2.0 s | not measured |

The game loops the standing clip by time, so a longer clip needs no code. Setting off and stopping are blends between clips,
so a real first and last step does need code, in files that belong to Oakum's own branch.

**Standing, made** (`on_body_stand.py`, seen in Blender only). Two loops, feet still to the hundredth of a centimetre, no jolt at the join:
calm, 6.8 s, hips move 4 cm (CMU 82_08), and shifting weight, 14 s, hips move 14 cm (CMU 77_02). Nodding opens his collar, so nods
and tilts are held to about 4 degrees; a sliver of throat still shows when he looks to his left.

**Setting off and stopping, written** (`Source/Torrid/SettleSteps.h`, in the game by default, seen from outside only, `-LegacySteps` keeps the old way; run by `settle_steps.py` with the
game's own formulas, 24 starts and 24 stops spread over the stride). A boot on the ground is held where it is; it leaves the ground
when the walk lifts it, or to be placed where he can stand. The body trails the game's position by at most 17 cm, and comes to rest up to 12 cm ahead of it, over the boot in front, so the other closes up beside it.
He ends with his boots at most 8.5 cm off their standing places in 24 stops.

| | the game now | with `SettleSteps.h` |
|---|---|---|
| boots slide while setting off, both together | 38 cm, worst 49 | 0 |
| boots slide while stopping | 41 cm, worst 62 | 0 |
| turning 90 degrees on the spot | boots twist 180 degrees in all on the ground | 0, he steps round |
| standing to 90% of walking pace | about 0.15 s | 0.33 s (people 0.6 to 1.7) |
| last boot down after letting go of the key | at once, by sliding | 0.5 s, worst 0.9 |

He still starts faster than people do, because the player's key must answer at once. `Tools/test_settle_steps.py` checks 24 to 144
frames a second, walking, running, backwards, curving and turning on a flat floor. `Tools/human_motion/settle_ground.py` runs it together
with `PlayerGround.inl` on his real bones: over set-off, stop, turn, a kerb, run to walk, and stopping from a run, the boots slide at most
0.5 cm in a whole take, every goal is reached within 0.1 cm, and the hips jump about as hard as without it (0.9 against 0.65 cm a
frame in the hardest stop, 3.2 in both when running). It found two faults that the flat test could not: slowing from a run to a walk was taken for a stop, and
stopping at full running speed dragged a leg past its reach. On a
14 cm kerb, up, down, and stopping beside it, a standing boot is at most 3.9 cm off the floor for a moment. Walking up a kerb jolts the
hips a little more than without it (3.4 against 2.7), stopping on one less. With and without it the edge of a kerb can cut into a boot by
up to 14 cm. Built in Unreal without errors and filmed on 25 December: the lower boot
slips 0.5 cm at set-off (34.5 without) and 1.2 cm at the stop (20.3 without), as measured by the main character's thread. That film
ended one stop with a boot 16 cm ahead of the other; the closing-up above is the cure, filmed the same day:
his boots end about 4.5 cm apart after the walk and 9 cm after the long stand (17 before).

**A fault in the first merged version, found while measuring turns.** No test and no film had changed direction by key. There the path
turns 90 degrees or more in 0.2 s while a boot stands. The short dip in speed was also taken for a stop. The planted boot was left
behind and dragged the hips down by up to 16 cm. Now a turn of the path is no longer taken for a stop, and a boot left more than 14 cm
behind steps after him in 0.2 s. In 48 such turns the hips then move as smoothly as without the steps, up to 90 degrees; at 180 a boot
still flies at 21 m/s, because the body itself spins round too fast. Not yet built in Unreal.

**Turning while walking, measured** (`turning.py`; plus is into the turn, each person against their own straight walk):

| path turns at | people | hips ahead of path | shoulders | face | trunk leans in | Oakum leans in |
|---|---|---|---|---|---|---|
| 15 to 30 deg/s | 15 | 1.4 | 1.9 | 2.7 | 0.9 | 0.9 |
| 30 to 50 | 13 | 2.8 | 4.9 | 5.3 | 1.7 | 1.6 |
| 50 to 80 | 7 | 6.9 | 8.3 | 17 | 3.7 | 2.6 |
| 80 to 120 | 4 | 9.3 | 12 | 19 | 5.4 | 4.0 |

The upper rows rest on few people. People lean half the angle that would balance the turn, `atan(speed * turn rate / g) / 2`,
within 0.3 degrees in every row. Oakum's lean is right in gentle turns and too small in sharp ones. The real fault is the change of
direction by key: his body spins round at up to 542 degrees a second and is through 90 degrees in 0.2 s. The sharpest person of all
turns 119 degrees in a whole second while walking on. The path must keep answering the key at once, so the body and the
boots have to come round after it.

**His body now comes round after the path** (`Source/Torrid/BodyTurn.h`, the default, `-LegacyTurn` for the old way; `Tools/test_body_turn.py`). Only while he
walks or runs freely; standing or going backwards he turns as before, and so he must with a gun out (the third-person branch adds that test). In a curve his hips lead the path by 2.3, 4.3, 6.9
and 10.7 degrees at 22, 40, 65 and 100 deg/s, his shoulders by up to 2.5 more, and he leans by the formula above, 8 degrees at most. By key he is 90% round
in 0.22, 0.37, 0.50 and 0.60 s for 45, 90, 135 and 180 degrees, at 233 to 384 deg/s instead of 249 to 2120. That is still quicker than any person
measured, because the path itself turns at once and his legs must not trail it. On his real bones the boot that flew at 21 m/s at 180 degrees
now moves at 5.5, as in a straight walk, and the legs cross by 2.5 cm at most there instead of 14. The cost: in a fast curve with the mouse
(100 deg/s) his feet cross by 8 cm, where before they stayed 2 cm clear, though the boots keep 8 cm apart. The worst hip jolt over all key turns
goes from 1.5 to 1.9 cm a frame squared. At a run the legs change little. Not yet built in Unreal; the coat, the straps and the guns have to be seen with it.

**Boots kept apart** (`SettleSteps.h`, always on). The first film in Unreal showed one boot going into the other in a U-turn by key. A boot in the air now goes
round the other one, 12 cm to its own side and a little higher, and stays where it lands. In 16 U-turns outside Unreal boots came closer than 9 cm (centre line to
centre line) in 67 frames; with this alone in 40, with the slower body too in 6, and never closer than 6 cm. The shins did so in 31 frames, now in none.
Straight walks, stops and kerbs are unchanged.

Next: the film in Unreal, then his run.

## Running
CMU has no steady, straight run above 4.2 m/s, and dyl kept the game's 5.96. `on_body_run.py` therefore starts from the fastest usable one,
127_06: 4.17 m/s at 185 steps a minute, which is the 186 the first-person view already uses. The timing stays, the stride becomes 384.5 cm (the old
clip: 308 cm, 232 steps a minute), and what changes is what must: less time on the ground (0.15 s instead of about 0.21), more in the air, and hips
that rise and fall as gravity asks. **Assumed, not measured:** that a standing foot is passed over by 1.1 leg lengths, and that his feet land 3 cm
further ahead. Trunk and arms are the runner's own, straightened by 10 degrees, because he was still gaining speed and leaned 28; 60% of the
difference between his left and right is evened out.

| through the game's own files, outside Unreal | old run | new run |
|---|---|---|
| hips rise and fall | 10.9 cm | 5.7 |
| worst hip jolt, cm a frame squared | 3.19 | 0.55 |
| worst while going from run to walk, and in a stop | 3.2 | 1.2 |
| elbows bend | 61 to 83 degrees | 74 to 138 (seven captured strides of five people: 63 to 139) |
| thigh swings back | 19 degrees | 43 (people, at 3.4 to 4.2 m/s: 18 to 37) |

Boots stay within 0.9 cm of the floor's surface. On the back swing his elbows and wrists go 6 and 10 cm further out than the runner's, because
his hands went into the coat. In Unreal, filmed 25 December 2026: hip jolt 0.55 against 3.2, as outside it. It is the default; `-LegacyRun` keeps the
old run. `Tools/ImportHumanWalk.ps1` makes the clip, and the stride of 384.5 cm is set with it in `PlayerRigger.inl`.

## Who owns what
Oakum's body, clips and clip loader belong to his own branch. The Dryhands' code is shared with the winders work. This
branch adds tools, documents and motion data only. Changes to those files come after their owners agree.

## Known limits
- The scorer sees joints, not cloth, faces or hands. CMU did not capture fingers.
- 18 people to learn from. Enough for a walk, thin for old, heavy or young people.
- A character's walk is one real person's. A cast needs one captured person each, not one person with sliders.
- The strides are from straight, level, steady walking.
