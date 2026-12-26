# Workflow: street loop

One turn of the loop improves one named fault in one street and proves it. It serves [the Vey streets plan](../plans/pending/vey-streets.md).

## Trigger
A plan step is unblocked and its files are claimed on the collab board. One step at a time per street.

## Steps
1. **Name the fault.** One sentence, one view, one measure. "Corner at Kettle Mile, view C2: no building within 5 m on 71% of it."
2. **Predict.** Write what the number and the picture should do before changing anything.
3. **Change** the smallest shared part or rule that owns the fault.
4. **Measure for free.** `measure_streets.py --area`, then `test_streets.py` once step 2.1 has made it. Fail here means back to 3 without opening Unreal.
5. **Capture** the affected views plus two unrelated ones, same cameras, on DylPC, only if dyl is not playing.
6. **Gate.** Automatic checks: frame not blank, no missing texture, budget met, unrelated views unchanged.
7. **Compare blind.** Fresh critic, old and new in random order, then swapped. A pick that flips with the order counts as a tie.
8. **Keep or undo.** Keep only if the target view wins, no other view loses and the cost is within budget. Write one line in the log either way: fault, prediction, result, kept or undone.

Store kept and rejected pairs together. They are the preference set for later choices between variants.

## Stops
- The step's acceptance points pass, or
- three turns in a row win nothing: stop, and rethink the approach with dyl, or
- ten turns on one step.

## Checkpoint
As late as possible: checkpoint A (the finished street), checkpoint B (the quarter) and the final comparison. Between them the loop does not ask dyl anything. Exceptions are spending, a protected place, or a change to the goal.

## Push right
Before a checkpoint, finish everything that does not need dyl: measures, matched frames, a 20 second film, costs, and what was tried and dropped.

## Brief for dyl
One message: the verdict, one before and after pair, one film, cost before and after, the weakest thing left, one question.

## Prompts

Both take only what is in their brackets. Never paste the maker's reasoning into them.

### Blind street critic
```
You are judging two game frames of the same street taken from the same camera. You do not know which is newer.

Frame 1: [path]
Frame 2: [path]
What this view is for: [one sentence from the view list]

Look at each frame at full size, then at 64 pixels wide. Then answer in this order.
1. In each frame, what do your eyes go to first, and is it where the street leads?
2. In each frame, name the weakest area by position, and say what is wrong with it.
3. In each frame, what tells you this city is short of water and who controls it? Quote only what is visible. Say "nothing" if there is nothing.
4. Which frame is the more convincing street: 1, 2 or tie?
5. How sure are you, from 0 to 100?

Judge street walls, corners, roofline, what the view ends on, repeated fronts, light and dark grouping, and evidence of use. Do not reward extra detail by itself. Do not guess which frame is newer. Do not suggest fixes.

Reply as JSON with keys focus, weakest, evidence, pick, confidence.
```

### Builder for one step
```
Do one step of the Vey streets plan and nothing else.

Step: [paste the step with its acceptance points]
Files you may change: [list]
Things that must not move: [halls, landings, gates, named shops and their lots]
Measured before: [numbers]

Work behind the -VeyStreets switch. With the switch off, the city must be identical to today. Reuse parts from Docs/Streets/DesignSystem.md; if a part is missing, stop and say which, rather than inventing one.

Run these and paste their real output: [verification commands].

Do not spend money, start Unreal without the claim, copy or trace another game's work, or change colour and surface style.

Report: what changed, before and after numbers, what got worse, and what you could not check.
```
