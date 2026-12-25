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
left and right steps too alike. Still open. Three judges are few, and stills hide timing.

## Decided: the walking speed
dyl chose on 25 December 2026: Oakum walks at about 1.5 m/s and runs as before (5.96 m/s). He walked at 2.23 m/s, and people
prefer to run from about 2 m/s, so no human walk fitted. His present walk clip is made for 1.54 m/s, so it no longer has to be
played 45% too fast even before the new walk replaces it. The number is in `BoroughVisit.inl`. Not changed with it:
- the camera test (`BoroughCameraTest.inl`) and the performance runs still move at 2.23 m/s, so that their timings compare;
- the step sound still comes every 1.36 m, about every other step. The third-person branch ties it to real footfalls.

## Who owns what
Oakum's body, clips and clip loader belong to his own branch. The Dryhands' code is shared with the winders work. This
branch adds tools, documents and motion data only. Changes to those files come after their owners agree.

## Known limits
- The scorer sees joints, not cloth, faces or hands. CMU did not capture fingers.
- 18 people to learn from. Enough for a walk, thin for old, heavy or young people.
- A character's walk is one real person's. A cast needs one captured person each, not one person with sliders.
- The strides are from straight, level, steady walking.
