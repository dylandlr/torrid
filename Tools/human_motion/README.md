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
| `walker.py` | builds a walk from what the captures teach, on any body, with soles that roll |
| `selfplay.py` | the walker against a critic that is trained to spot it |
| `exam.py` | the final test, taken once, against 12 people nothing was tuned on |
| `dryhand.py` | the Dryhands' geared walk, from the game's own `WinderGait.h`; checked by `Tools/test_winder_gait.py` |
| `film.py` | films any of these on one plain figure (needs Blender's `bpy`) |
| `split_book.py` | writes `Docs/HumanMotion/Book.md` into the skill's chapters |

The data used in this project was obtained from mocap.cs.cmu.edu. The database was created with funding from NSF
EIA-0196217.
