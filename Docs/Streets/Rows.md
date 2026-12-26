# The Kettle Mile rows

Hall Lane's rules laid over the twelve blocks round it: blocks I -1 to 1, J 0 to 3. Approved by dyl on 25 Dec ("Yes, once the faults are fixed"). Off unless the game starts with `-VeyStreets -VeyRows`. `-VeyStreets` alone still gives Hall Lane and nothing else, so the lane can be judged first from the same build.

Status: **filmed in Unreal twice, on 25 Dec (290faa1 and 36604a0, sixth and seventh films). The third round below is not yet compiled in Unreal.**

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
| Most block triangles at any of 14 stops (limit 1.6 M) | 1.28 M | 1.600 M |

The 446 new houses: 152 homes, 165 shops, 70 corner houses, 42 workshops, 17 offices, 4.3 storeys on average.

## What stays

Tram halls, hand-made fronts, any building over seven storeys (there is one, a 65-storey tower in block 0,1, kept as the landmark), and the houses behind wherever they fit. Trees, lamps, stalls and the road do not move, with two exceptions: a lamp post gives way to a door, and a meter bridge slides up to 3.4 m along its street so that its foot does not stand before one.

## Rules it keeps

- 3 to 4, 3 to 5, 4 to 6 or 4 to 7 storeys by street rank. No two neighbours the same height where the rank allows it.
- Each block draws the words over its doors from one of six sets, and no two blocks side by side share a set where the houses allow it. No roof form twice in five where a third choice exists, ten wall colours.
- One lit window in eight, three in seventeen on fronts that face away from the light. One column of louvred boxes to a house.
- Neighbours never share a window rhythm: single, paired, tall with a pointed head, or broad.
- At least 1.2 m of clear pavement. The least found is 1.8 m.
- Homes and workshops are locked. Shops, offices and corner houses open.
- A front is dark or bright by the sky, not by the sun. The houses opposite stop the low sun, and the sky picture is bright on one side only, about yaw -110. Fronts turned away from it get lighter walls, more lit windows and brighter shop cases.
- Every lamp over a door is real. A glowing box that leaves its own wall black looks broken.
- No patches of fallen render upstairs. In small sizes they look like stickers, which was a fault of the third film.

## Checks

`python3 Tools/streets/preview/check_rows.py` draws both layouts with and without the rows, about a minute. It fails if a building outside the twelve blocks moves, a named place goes, a house stands in another, a wall can be walked through, a door is blocked or cannot be reached from the street, or a camera of the film stands in a wall.

`python3 Tools/streets/preview/draw_street.py x --lint` reports what Unreal's compiler refuses and g++ lets through, such as a local name that hides another. Run it before asking for a build: one missed name cost a turn on 25 Dec.

It has already found: unseen walls before 33 corner doors, corner houses that were hollow at the back, a lamp post and a meter bridge before shop doors, and a tram hall column before a home.

Film: `-WideCity -LaneFilm -RowFilm -VeyStreets -VeyRows`, and once more without `-VeyRows` to compare. Eight places, `Saved/Screenshots/Rows_{new,old}_NN_Name.png`. Since main's narrower camera (67 degrees, was 78), add `-LegacyView` to compare with the first eight films.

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

dyl chose this direction on 25 Dec: "New streets, Vey's character back".

## What the second film showed, and the third round

3.50 ms on average with the rows, 3.53 without; worst frame 6.3 ms against 22.1 (one run each). The character is back. What was still wrong:

| Seen in the film | Done |
|---|---|
| Some near houses nearly black (views 2, 3, 4, 8) although the rule called them sunny | The rule was wrong: it went by the sun. Fifteen filmed places show that the sky decides, so the rule now follows the sky. The preview has the same one-sided sky, so it shows the fault too |
| Lamps that glowed but lit nothing | All real. The cost is not measured yet |
| Awnings through door hoods, a balcony over the house joint, a squeezed cast wheel | Moved or made smaller |
| Orange and green that shout | Toned down |
| Louvred boxes flat, each with the same white slot | Tilted slats, one box in three with a slat out |

Open: a harsh spot of light beside the street lamp in view 7, source not found.

## Today's pieces in the new houses, the fourth round

dyl, 25 Dec: "keep the new dj wall versions and incorporate the color and already made stuff into them, but with final textures using FAL". Read as: keep these houses, build the city's existing pieces into them, then give them final textures.

| Piece | Where it is now |
|---|---|
| Shop goods (bottles, books, fruit, loaves, candles, casks, cloth, tea jars) | Two shelves in every show window, chosen by the trade on the sign. They replace plain boxes. The city's own shelf code draws them, so they fill in within 28 m |
| Splayed bay window | The odd column of half the homes and some shops, one or two floors high, with a copper cap |
| Gallery with washing on the rail | The other half of the homes, where the small balcony was |
| Copper and green water mains | One edge of every works |
| Tide dial | The clock on one corner house in three, and a pressure dial in place of the cast wheel on one works in three |
| Pointed heads | First floor of every office too |

Most triangles at any stop after the fifth round: 1.599 M with the shelves in their plain form. Near shelves add to that: a whole block of them is about 94,000, and only the shops within 28 m fill in. Today's streets carry the same kind of cost.

## What the third film showed, and the fifth round

Build c3675eb, 25 Dec: 0 errors. 4.17 ms on average with the rows, 3.61 without; worst frame 14.7 ms against 16.4 (one run each). Of the 0.56 ms, 0.18 is the graphics card. Near houses are no longer black.

| Seen in the film | Done |
|---|---|
| The lit side of a bay window was a blank wood-grained board | The sides are windows with a room behind, like the front. The foot sits above the stone band, and no bay stands near a hanging sign |
| Awnings across shop doors | Two awnings, one each side of the door |
| The same tins in five shops, bunched in the middle | Goods for hotels, stalls and general stores; two lots on the lower shelf of a wide window; the rail over the books runs on |
| Rust and dark red turned brown on shaded fronts | Lightened in their own colour, not mixed with lime |
| Lamps burn a red spot on red paint | The light stands 0.55 m in front of its lamp |
| Copper mains like planks | Round pipes |
| A balcony bracket through a window head | Shorter bracket |
| The harsh white spot in view 7 | Probably the fill light of the porter machine, 1 m to its side and now against a wall. With the streets on, that light falls only on the machine. Not confirmed until the next film |
| The valve mender's front in Hall Lane black | A lamp at the cart door and a lighter wall |
| 0.56 ms slower | Door lamps past 65 m no longer cast light, only glow. Effect not measured yet |

Open: small signs break up at a distance. Preview only so far.

## What the fourth film showed, and the sixth round

Film nine (89561f9, main merged in, `-LegacyView`) built without errors. The 12 blocks take 3.47 and 3.50 ms a frame with the new houses, 3.36 and 3.41 without: about 0.1 ms, in the order new, old, old, new. The same view differs by up to 0.5 ms between two identical runs, so single runs prove nothing here.

Gone since the third film: blank bay window sides, awnings over doors, one kind of goods everywhere, brown reds, flat pipes, the white spot in view 7, the bracket through a window.

| Still wrong | Now |
|---|---|
| The trade painted on a works wall faded once the shaded walls were lightened | Painted on a dark band |
| Both sides of a bay window show the same room | Each side has its own |
| Red walls glow beside a lamp | The two red coats are lightened less than the others |
| Shop names break up along the street | Trade larger, owner smaller and quieter. At that angle a letter is two or three pixels wide, so the hanging signs do the work |

Left alone: goods look pushed to one side of a deep window when seen at an angle. That is parallax, and the lots are centred. Not compiled or filmed yet.

## Final surfaces, `-VeySkins`

Off by default. With it on, ten new surfaces replace or join the regional finishes; without it every drawing is byte for byte what it was.

- Swapped for the whole city: render (style 0), canvas (5), setts (9), flags (10). Painted wood (4) and iron (1) keep the regional finishes: two rounds of drafts for them were blank or had circles pressed in.
- New, only on the new houses: worn render on works, brick behind fallen render and on chimneys, cut stone on trim, plinths and the offices, raw wood on works doors and passage beams, copper sheet on domes and dormers, slate on roofs. Each falls back to the finish it stands on.
- A house tells the pen its paints (`FLaneDress`), and the pen picks the surface from the paint. Soot, damp and cracks take the surface they lie on.
- With the brick surface the single drawn bricks are left out, so the city's 1,449,512 previewed triangles become about 1,438,000.

Order: `Tools/streets/surfaces/fal_surfaces.py` (drafts, then finals), `Tools/bake_veyskin.py`, `Tools/ImportVeySkin.ps1`, then again with `-Verify`. The bake levels broad light and dark, measures the seam and turns the green of the normal map if the height map says so. The import goes to `Content/Streets`, a real folder: `Content/Workshop` in the streets checkout is a link into the main one. `render_street.py --skins DIR` shows pictures on the houses before Unreal.

Compiled, imported and filmed on 26 December (tenth film, below); still off by default. A new bake is read into the same assets by `ImportVeySkin.ps1`, and `-Verify` checks that they hold the last one. Before `-VeySkins` becomes the default, add `/Game/Streets` to the always-cooked folders in `DefaultGame.ini`.

Sizes follow real pieces: a brick picture is 0.8 m wide (ten courses), setts 2.7 m, flags 1.4 m, canvas 0.45 m. The worn render borrows the third new render draft, because every real worn draft had bald patches that repeat like spots. The stone keeps only the broad tones of fal's picture: its scratches ran on across joints and sills, so its grain and pits are made in the bake.

### Depth

dyl, 26 December: the surfaces need "3D properties like dishonored textured walls". Unreal's Nanite displacement does not apply, as the streets are drawn at run time as procedural meshes, so the depth comes from three places:

- **The height map.** `Tools/VeyRelief.ush` follows the look down into the wall, so near bricks and setts cover the joints behind them. The bake keeps the height in the colour picture's alpha (no extra texture) and the pit depth in cm in `Skins.json`: setts 3.0, copper 2.0, slate 1.8, brick 1.6, flags 1.4, worn render 1.3, bare wood 1.0, render 0.8, stone 0.5, canvas none. It fades from 12 m and stops at 20 m, where it could not be seen, so far walls pay nothing.
- **Normals and pits.** The finals' normal maps lean 1 to 14 degrees to one side as a whole; the bake takes the lean out, or entire walls would catch the light wrongly. Render, stone and flags came back smoother than their drafts, so their fine grit is read from the picture fal sends with the maps (`NAME_final_1`). On those, only cracks and pits sink; broad swells would make a wall swim.
- **Drawn edges.** Where render has fallen off brick, its broken edge now stands 1.6 cm proud of it and falls back to the wall, for the same number of triangles.

`Tools/streets/preview/relief.cpp` compiles the shader's own text without Unreal and compares it with the real pits: 0.015 cm off or less for 95 of 100 points nearer than 12 m. Outlines stay straight: a wall's corner does not show the notches of its bricks. The cost in Unreal is 0.04 ms.

Tenth film, build fe57a59, 26 December: 0 errors, ten of ten surfaces, 0.04 ms of graphics time (2.40 against 2.36 ms). Road and brick read as deep. The walls were far too glossy, because fal's roughness maps are near 0.2 for plaster, wood and canvas; they mirrored the blue sky and shifted the paints. The bake now sets each surface's average roughness from the city's own finishes and keeps only fal's variation. It also takes out the stone's one-way scratches and weakens the plaster's gouges.

Eleventh film, build bd10278, 26 December: 0 errors. The shine is gone and the paints are back within 3 of 255 on the five spots measured. Graphics time 2.48 against 2.34 ms, average 3.90 against 3.44 ms, one run each, so the difference is not settled. Road, exposed brick and the gate gained; the rest did not reach Dunwall. Two soft hollows in the plaster's height map sank into dark slashes like claw marks (`FILL` closes them), the plaster's cracks, the slabs and the dressed stone were flat. Without glare a matt pit needs help, so the bake now darkens the pits in the colour (`JOINT`) and steepens setts, flags and brick (`RELIEF`).

Twelfth film, 0a58708 (no new build), 26 December: 0 errors, slashes gone, the road deep into the middle distance, paints within 3 of 255 on eight walls. Cost settled with paired runs: 0.05 ms (GPU 2.39 and 2.39 against 2.34 and 2.33; average 3.86 and 3.80 against 3.92 and 3.63). New fault: the short joints of the setts lined up near the middle of the picture and drew a straight line down some roads. The bake now slides each course sideways so that no short joint meets one in the next course (`courses`), and rounds and stains the slabs.

Thirteenth film, 0ec41b8 (no new build), 26 December: 0 errors, the straight joint line gone, no stone cut. The slabs were stained but the clouds ran on across the joints. The picture holds only two slabs, so shading them there would draw light and dark rows; the material now gives every slab its own shade (`Tools/VeySlab.ush`, joints measured by the bake as `bond`), the stain stays inside its slab at half strength, and the joints are darker. Needs a bake and an import, no build. Not filmed yet, and shimmer in motion is unchecked.

To judge shimmer, which stills can't show: `-WideCity -LaneWalk -NoWarden -LegacyView -VeyStreets -VeyRows -VeySkins -usefixedtimestep -fps=96`. Three walks of six seconds at 1.5 m/s (RowTwo, RowOne, Hall Lane), 432 pictures `Saved/Screenshots/Walk_skin_NNNN.jpg`, to be joined at 24 a second. Run it again without `-VeySkins` for `Walk_plain`. Not a timing. Needs a build, not compiled yet.
