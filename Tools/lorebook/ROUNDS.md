# Picture rounds
Run a round with `run_fal.py <file> out <cap>`. The cap is the running total of the ledger, and never passes 19.50.
Push the .webp files and ledger.jsonl to `claude/lorebook-art`, adding to what is there. A failed picture is reported, not resubmitted.

| Round | File | Cap (running total) | Pictures | State |
|---|---|---|---|---|
| 0 | round0.json | 0.90 | 8 | done, $0.4532 |
| 1 | style1.json | 1.65 | 18, 1K | ready to run |

For round 2: look up the image-input endpoint of google/nano-banana-3 (fields, image limit, price) without spending. References are only our own pictures, from raw.githubusercontent.com on `claude/lorebook-art`.
