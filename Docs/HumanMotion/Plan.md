# Plan: human movement for Oakum and the story people

**Goal.** Someone shown our walk and a real person's captured walk, on the same body, can't say which is which more often
than chance. **Dryhands are the opposite:** clearly machines at a glance.

Nothing here replaces the present animation until the owner says yes.

## The method, the same for every movement
1. **Reference.** Real captures whose licence allows a sold game. CMU's database first.
2. **Measure.** The same numbers from any skeleton (`measure.py`).
3. **Learn.** A small model of how people do it, with speed and personal differences (`walker.py`).
4. **Fit.** Onto our own bodies, with a contact solver so nothing slides.
5. **Self-play.** The walker against a critic trained to spot it (`selfplay.py`).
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

## Decision needed: the walking speed
The game walks at 2.23 m/s. People prefer to run from about 2 m/s, so **no** human walk fits that speed. The present walk
clip has to be played about 45% too fast to keep up. Three ways out:
- walk at about 1.5 to 1.7 m/s and keep the run for hurry. Most human; the city feels larger;
- keep 2.23 m/s and use a light jog there. Same pace, less calm;
- keep both, as now. It can be improved but won't pass for a person.

Until that is decided, work and scores are for 0.9 to 1.8 m/s.

## Who owns what
Oakum's body, clips and clip loader belong to his own branch. The Dryhands' code is shared with the winders work. This
branch adds tools, documents and motion data only. Changes to those files come after their owners agree.

## Known limits
- The scorer sees joints, not cloth, faces or hands. CMU did not capture fingers.
- 18 people to learn from and 12 for the exam. Enough for a walk, thin for old, heavy or young people.
- The strides are from straight, level, steady walking.
