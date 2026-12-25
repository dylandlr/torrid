# Human motion tools
Needs Python with numpy, scipy and scikit-learn. Captures download to `~/.cache/torrid-captures` (or `TORRID_CAPTURES`)
and stay out of git.

| file | what it does |
|---|---|
| `capture.py` | reads a captured skeleton as joint positions |
| `people.py` | which captures are used, who is kept for the exam, licence note |
| `measure.py` | cuts a walk into strides; 7 numbers and 27 joint curves each |
| `judge.py` | how far a stride is from real people: `distance` and `worst` |
| `check_judge.py` | tests the judge on real, spoiled and acted walks. Run it before trusting a score |
| `oakum.py` | plays Oakum's present walk through the same measure |
| `walker.py` | puts a captured person's steps on any body, at another speed, with soles that roll (`take`, `perform`, `like`); `synth` is the older walker built from averages, which critics catch |
| `selfplay.py` | our walks against critics trained to spot them. `selfplay.py control` must score about .5 |
| `check_solver.py` | each captured walk against itself after the foot solver. Run it after touching `walker.py` |
| `exam.py` | the final test, taken once, on people nothing was tuned on. Results: `exam_1_result.json` (failed), `exam_2_result.json`, and the same people again after the solver was repaired, `exam_2_after_fix.json` |
| `dryhand.py` | the Dryhands' geared walk, from the game's own `WinderGait.h`; checked by `Tools/test_winder_gait.py` |
| `film.py` | films any of these on one plain figure (needs Blender's `bpy`) |
| `rig_dump.py` | reads Oakum's rest pose, boots and present clips out of his Blender file (not in git) |
| `on_body.py` | one captured stride on his real bones, as a loop the game can play: boots settled on the ground, hips lowered where a leg would be too short |
| `on_body_run.py` | the same for a run: one captured runner (CMU 127_06, 4.17 m/s) taken to the game's 5.96 m/s at the same number of steps |
| `on_body_stand.py` | a captured person waiting, on his real bones: his feet and posture stay, the person's weight shifts, sway, head and arms are added |
| `sole_check.py` | does the real boot stand, clear the ground and not slide |
| `write_action.py` | writes the clip as a Blender action, with its `Stride.txt`, and reads it back |
| `film_body.py` | films a clip on his real body |
| `still.py` | how captured people stand (`stand`), set off and stop (`go`): what our own will be held against |
| `settle_steps.py` | setting off, stopping and turning with the game's formulas, now and with `Source/Torrid/SettleSteps.h`: slide, twist, speed and reach of the boots |
| `settle_ground.py` | `PlayerGround.inl` with `SettleSteps.h`, the game's own files, outside Unreal on his real bones: do the boots slide, float or sink, do the hips jump, in set-off, stop, turn, kerb, run and stop from a run |
| `settle_body.py` | the same on his real bones, as a run of poses for `film_body.py` |
| `turning.py` | how captured people lean and look when they turn while walking, against the formulas Oakum uses now |
| `split_book.py` | writes `Docs/HumanMotion/Book.md` into the skill's chapters |

The data used in this project was obtained from mocap.cs.cmu.edu. The database was created with funding from NSF
EIA-0196217.
