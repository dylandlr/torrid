# The Kettle Mile rows

Hall Lane's rules laid over the twelve blocks round it: blocks I -1 to 1, J 0 to 3. Approved by dyl on 25 Dec ("Yes, once the faults are fixed"). Off unless the game starts with `-VeyStreets -VeyRows`. `-VeyStreets` alone still gives Hall Lane and nothing else, so the lane can be judged first from the same build.

Status: **filmed in Unreal once, on 25 Dec (commit 290faa1, sixth film). The second round below is not yet compiled in Unreal.**

Code: `Source/Torrid/KettleRows.inl`. Parts come from `FirstStreet.inl`, rules from [DesignSystem.md](DesignSystem.md).

## What it does

1. The old generator runs first, then Hall Lane. `ComposeRows` then takes the ordinary houses off the pavement line.
2. A corner house goes on each corner that can hold one: two street walls and a door across the cut.
3. Each free run between corners is cut into whole houses that touch. A run over 30 m gets one passage, 2.1 m wide, that leads to the houses behind, with a room bridging it.
4. Each house takes over an old house's place in the list with its seed, so names in the Directory and saves still point at something.

| | Today | With the rows |
|---|---|---|
| Building within 5 m of the kerb line | 67% | 99% |
| Doors in the twelve blocks | 217 | 503 |
| Most block triangles at any of 14 stops (limit 1.6 M) | 1.28 M | 1.597 M |

The 446 new houses: 152 homes, 165 shops, 70 corner houses, 42 workshops, 17 offices, 4.3 storeys on average.

## What stays

Tram halls, hand-made fronts, any building over seven storeys (there is one, a 65-storey tower in block 0,1, kept as the landmark), and the houses behind wherever they fit. Trees, lamps, stalls and the road do not move, with two exceptions: a lamp post gives way to a door, and a meter bridge slides up to 3.4 m along its street so that its foot does not stand before one.

## Rules it keeps

- 3 to 4, 3 to 5, 4 to 6 or 4 to 7 storeys by street rank. No two neighbours the same height where the rank allows it.
- Each block draws the words over its doors from one of six sets, and no two blocks side by side share a set where the houses allow it. No roof form twice in five where a third choice exists, ten wall colours.
- One lit window in eight, three in seventeen on fronts that face away from the sun. One column of louvred boxes to a house.
- Neighbours never share a window rhythm: single, paired, tall with a pointed head, or broad.
- At least 1.2 m of clear pavement. The least found is 1.8 m.
- Homes and workshops are locked. Shops, offices and corner houses open.
- At most fourteen real lamps a block, first where the sun never reaches. The rest are only drawn, because each real one costs light time. (It was two, and the shaded sides came out nearly black.)
- No patches of fallen render upstairs. In small sizes they look like stickers, which was a fault of the third film.

## Checks

`python3 Tools/streets/preview/check_rows.py` draws both layouts with and without the rows, about a minute. It fails if a building outside the twelve blocks moves, a named place goes, a house stands in another, a wall can be walked through, a door is blocked or cannot be reached from the street, or a camera of the film stands in a wall.

`python3 Tools/streets/preview/draw_street.py x --lint` reports what Unreal's compiler refuses and g++ lets through, such as a local name that hides another. Run it before asking for a build: one missed name cost a turn on 25 Dec.

It has already found: unseen walls before 33 corner doors, corner houses that were hollow at the back, a lamp post and a meter bridge before shop doors, and a tram hall column before a home.

Film: `-WideCity -LaneFilm -RowFilm -VeyStreets -VeyRows`, and once more without `-VeyRows` to compare. Eight places, `Saved/Screenshots/Rows_{new,old}_NN_Name.png`.

## Known gaps

- The rooms behind the doors are today's, and at 17 m they are wider than the houses. That is Phase 3 of the plan.
- The courts behind the rows are large and mostly bare.
- No arcades on the sunny side, no cloth across the street and no shortage traces beyond notices and tanks yet.
- Towers in the blocks just outside still show over the roofs.

## What the first film showed, and the second round

Frame time is unchanged: 3.39 ms on average with the rows, 3.43 without. The eight places look like streets of touching houses, and the open crossing (2) and the south corner (6) gained most. But next to today's fronts the new ones were plain, and that was the bigger fault:

| Seen in the film | Done |
|---|---|
| Today's fronts have bolder signs, paint, shutters and dials; the new ones lost them | Painted dressings on half the coats, louvred boxes with one bright slot, pointed windows, iron fans, a cast wheel over each works, two-line gilt signs with the owner's name, lit guild signs with the number |
| Shaded sides nearly black | Up to fourteen real lamps a block instead of two, brighter shop cases, more lit windows, a lamp at every works gate |
| Side ways with no shop | Twice as many shops on the smallest ways |
| Same words in two views, same window shapes | Words dealt by block, four window rhythms |
| A hanging sign across an upstairs window, a notice cut off by a door frame | Both moved onto solid wall |
| Hard outline round bare brick | Thinner, in the wall's own tone, no bright edge |

Whether the rows should keep this stronger Vey character is dyl's choice (asked on 25 Dec).
