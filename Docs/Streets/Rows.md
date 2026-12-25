# The Kettle Mile rows

Hall Lane's rules laid over the twelve blocks round it: blocks I -1 to 1, J 0 to 3. Approved by dyl on 25 Dec ("Yes, once the faults are fixed"). Off unless the game starts with `-VeyStreets -VeyRows`. `-VeyStreets` alone still gives Hall Lane and nothing else, so the lane can be judged first from the same build.

Status: **written and checked without Unreal, not yet compiled or filmed there.**

Code: `Source/Torrid/KettleRows.inl`. Parts come from `FirstStreet.inl`, rules from [DesignSystem.md](DesignSystem.md).

## What it does

1. The old generator runs first, then Hall Lane. `ComposeRows` then takes the ordinary houses off the pavement line.
2. A corner house goes on each corner that can hold one: two street walls and a door across the cut.
3. Each free run between corners is cut into whole houses that touch. A run over 30 m gets one passage, 2.1 m wide, that leads to the houses behind, with a room bridging it.
4. Each house takes over an old house's place in the list with its seed, so names in the Directory and saves still point at something.

| | Today | With the rows |
|---|---|---|
| Building within 5 m of the kerb line | 67% | 99% |
| Doors in the twelve blocks | 217 | 505 |
| Most block triangles at any of 14 stops (limit 1.6 M) | 1.28 M | 1.55 M |

The 451 new houses: 193 homes, 126 shops, 70 corner houses, 49 workshops, 13 offices, 8.8 m wide on average and 4.3 storeys.

## What stays

Tram halls, hand-made fronts, any building over seven storeys (there is one, a 65-storey tower in block 0,1, kept as the landmark), and the houses behind wherever they fit. Trees, lamps, stalls and the road do not move, with two exceptions: a lamp post gives way to a door, and a meter bridge slides up to 3.4 m along its street so that its foot does not stand before one.

## Rules it keeps

- 3 to 4, 3 to 5, 4 to 6 or 4 to 7 storeys by street rank. No two neighbours the same height where the rank allows it.
- No trade twice in five houses, no roof form twice in five where a third choice exists, ten wall colours.
- At most one lit window in six and one odd bay in five.
- At least 1.2 m of clear pavement. The least found is 1.8 m.
- Homes and workshops are locked. Shops, offices and corner houses open.
- At most two real lamps a block. The rest are only drawn, because each real one costs light time.
- No patches of fallen render upstairs. In small sizes they look like stickers, which was a fault of the third film.

## Checks

`python3 Tools/streets/preview/check_rows.py` draws both layouts with and without the rows, about a minute. It fails if a building outside the twelve blocks moves, a named place goes, a house stands in another, a wall can be walked through, a door is blocked or cannot be reached from the street, or a camera of the film stands in a wall.

It has already found: unseen walls before 33 corner doors, corner houses that were hollow at the back, a lamp post and a meter bridge before shop doors, and a tram hall column before a home.

Film: `-WideCity -LaneFilm -RowFilm -VeyStreets -VeyRows`, and once more without `-VeyRows` to compare. Eight places, `Saved/Screenshots/Rows_{new,old}_NN_Name.png`.

## Known gaps

- The rooms behind the doors are today's, and at 17 m they are wider than the houses. That is Phase 3 of the plan.
- The courts behind the rows are large and mostly bare.
- No arcades on the sunny side, no cloth across the street and no shortage traces beyond notices and tanks yet.
- Towers in the blocks just outside still show over the roofs.
