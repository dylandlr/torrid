# Picture rounds
Run a round with `run_fal.py <file> out <cap>`. The cap is the running total of the ledger, and never passes the owner's limit, now $39.
Push the .webp files and ledger.jsonl to `claude/lorebook-art`, adding to what is there. A failed picture is reported, not resubmitted.

| Round | File | Cap (running total) | Pictures | State |
|---|---|---|---|---|
| 0 | round0.json | 0.90 | 8 | done, $0.4532 |
| 1 | style1.json | 1.98 | 18, 1K | done, 17 of 18, running total $1.5753 |
| 2 | style2.json | 2.60 | 12, 1K | done, 11 of 12, running total $2.4038; the owner then chose other styles |
| 3 | style3.json | 3.40 | 12, 1K | done, 12 of 12, running total $3.2330 |
| 4 | style4.json | 4.10 | 10, 1K, 6 with our own pictures as reference | done, 10 of 10, running total $3.8828 |
| 5 | style5.json | 4.60 | 8, 1K, one own picture as reference | done, 8 of 8, running total $4.4369 |
| 6 | style6.json | 5.60 | 10, 1K, colour | 10 of 10, running total $4.9988 |
| 7 | style7.json | 5.80 | 8, 1K, people and objects as slabs | 8 of 8, running total $5.5291 |
| 8 | style8.json | 6.10 | 7, 1K, scraped not painted | 7 of 7, running total $6.0184 |
| 9 | style9.json | 6.50 | 3 fixes at 1K, 1 double page at 2K | 4 of 4, running total $6.2907 |
| Chapter 2 | chapter2.json | 8.30 | 18 paintings at 2K for the war chapter | 18 of 18, running total $7.9004 |
| Chapter 2, redos | chapter2b.json | 8.50 | 5 at 2K, stronger colour | 5 of 5, running total $8.3556; the tram needs one more try |
| Chapter 3 | chapter3.json | 14.60 | 18 at 2K | 18 of 18, running total $9.9596 |
| Chapter 4 | chapter4.json | 14.60 | 18 at 2K | 18 of 18, running total $11.6125 |
| Chapter 5 | chapter5.json | 14.60 | 19 at 2K, and the tram again (c5_tramnight) | 20 of 20, running total $13.3444 |
| Fixes | fixes.json | 16.40 | 13 at 2K (fx_*) | 13 of 13, running total $14.4915 |
| Opening | opening.json | 16.40 | 12 at 2K for the opening chapter, 2 covers | done, running total $15.69 |
| Ending | ending.json | 18.30 | 16 at 2K for the closing chapter and the depot again | done, running total $17.06 |
| Redos | redos.json | 18.30 | 4 at 2K | done, running total $17.4182. All book paintings finished |
| Masks | masks.json | 18.40 | 10 at 1K: steampunk masquerade masks, ten different art treatments, asked for by the owner on 25 Dec | 10 of 10, running total $18.0830 |
| Plain half | plain.json | 26.50 | 86 at 2K for the first half, "Vey, Told Plainly"; limit raised to $27 by the owner on 25 Dec | 86 of 86, running total $26.0078 |
| Plain fix | plain.json (`p1_day_of_b`) | 26.50 | the Mercy's roll clerk is a woman; an edit of our own finished picture | 1 of 1, running total $26.0773 |
| Plain, later chapters | plain2.json | 33.50 | the four chapters 9 to 12, 76 pictures; the owner raised the limit to $34 | 76 of 76, running total $33.0975 |
| Plain, later chapters, fix | plain3.json | 33.95 | eight repaints whose first try missed the brief (ids end in `_b`) | 8 of 8, running total $33.8259 |
| Cast, heads, test | cast1_test.json | 34.30 | 4 at 2K, front and side of one head; the owner raised the limit to $39 on 26 Dec for the cast | done, $34.2208; style right, two faces too ordinary |
| Cast, heads | cast1_rest.json | 35.30 | the other 8, and Hale and Culver again with stronger shapes | 10 of 10, running total $35.0816. All 12 heads kept (Hale and Culver: `_heads2`) |
| Cast, figures | cast2.json | 36.50 | 12 at 2K, full figures made from the heads | 12 of 12, all kept, running total $36.1190 |

For round 2: look up the image-input endpoint of google/nano-banana-3 (fields, image limit, price) without spending. References are only our own pictures, from raw.githubusercontent.com on `claude/lorebook-art`.

`refs/` holds our own model renders (guns, armour, helmet, cicada), used only for shape in chapter 5.
