# Main edition: map, section, posters, plan

Drawn in code, no picture generator used. Each spread is 15 x 10 inches at 300 dots per inch.

- `map/`: run `mkmap.py` twice (the second run cuts the label boxes out of the blocks), then `page.py`, `pencil.py`, `shot.js` on both pages, then `comp.py`.
- `cut/`: `sec.py` (reads `sec_labels.py`), `shot.js`, `comp.py`.
- `post/`: `post.py`, `shot.js` on p1 to p6 at scale 3, then `comp.py posters_1`, `posters_2`, `posters_3`.
- `outline/plan.py`: the 300-page plan. It checks that every entry exists in `Docs/LoreBook`, is used once, and that the pages add up.

`shot.js` needs Playwright. Paths point at the working copy of the book in `/home/user/lorebook`.
