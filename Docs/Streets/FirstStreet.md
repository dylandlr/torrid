# Hall Lane, the first finished street

The lane runs 100 m west out of the Kettle Mile tram hall, between blocks (0,0) and (0,1), and ends on the Playhouse in block (-1,1). It is 9.9 m between fronts. It exists only when the game starts with `-VeyStreets`. The numbers here are the ones in `Source/Torrid/FirstStreet.inl`; if they differ, the code is right and this page is stale.

House names and owners are working names until the lore book agrees them.

## The lane in one paragraph
Water made this street. The dispensary's main crosses it overhead, the public tap stands at its corner, and the drain down its middle carries what the tap wastes. The hall sends people in at one end, the Playhouse pulls them out at the other. Odd numbers face the light that comes over the roofs; even numbers stand in shade all day, so only the odd side has awnings.

## Houses

Width by depth in metres. Doors are at the pavement unless noted.

| No. | Who is there | What they do | Size | Storeys | Door | What decides the front |
|---|---|---|---|---|---|---|
| 21 | Families, rented by the floor | Tenement | 6.4 × 15 | 4 | Deep porch, three steps | One balcony, shade cloth on the roof |
| 23 | Tea by the Cup | Tea, one cup each | 9.4 × 15 | 3 | Centre, **opens** | Two wide lit windows, awning, large roof scoop that cools the urns |
| 25 | Valves Seated | Valve mending | 6.4 × 15 | 4 | Cart door, 3.2 m | The cart decided it: plates in the paving, hoist doors above |
| 27 | Oil and Candles | Lamp oil, candles | 7.4 × 15 | 3 | Right of the window | Bay window over the shop |
| 29 | Crew Beds | Tram crews' boarding house | 6.0 × 15 | 5 | In the 2 m cut corner | Clock, copper cap, tallest on the lane |
| 22 | The Valve Office | Decides who gets water | 6.6 × 14 | 4 | One narrow door | Barred, a dial instead of a sign, nowhere to wait |
| passage | A 1.8 m way through to the yards | | | | | The Office's bridge room lies over it |
| 24 | The Dispensary | Salts and medicine | 7.6 × 11.5 | 3 | Right of the window | Tile, bars, a rail for the queue, letters on the roof |
| 26 | Families, over the public tap | Tenement | 7.0 × 8.5 | 4 | On the lane | Upper floors step out; the tap is in the 1.8 m cut corner; tank on the roof |
| 221 | The Lantern Playhouse | Theatre | its old ground | 4 | Colonnade | A green dome on the lane's axis |

Only 23 and the Playhouse open. The other seven are locked houses, not empty halls behind a sign.

## Things in the street
- Main on a truss from 24 to 25, underside 7.1 m, with one lamp hung from it
- Two shade cloths over the tap queue, one mended with a patch that does not match
- Stone channel down the middle with three gratings; a wet line runs to it from the tap's trough
- Cart plates from the lane to the door of 25
- Worn slabs at every door, wider at the shops
- No painted crossings near the lane: the city has no cars to stop

## Inside number 23
8.8 × 13.6 m inside a house 9.4 × 15 m outside. People come in at the door, goods at the floor hatch, water at the ceiling, and the three meet at the counter. One main lamp hangs over the counter; the rest is a wall lamp, the boiler's fire and the street.

- The windows look out on numbers 22, 24 and 26, drawn by the same code that draws them outside.
- The water is the story. Of three urns the middle one is cold and has a tag. Six cups hang on fifteen hooks. The tap at the back is caged, with the Valve Office's seal on the lock.
- The stair is the family's and has a chain across it.

## Rules it keeps
| Rule | Value here |
|---|---|
| Height to width | 1.1 to 1.8 |
| Storeys | 3 to 5; in the 30 blocks around, no ordinary building over 7 |
| Towers left standing | Three, each alone: the tallest in (0,1), (-3,-1) and (-2,3) |
| Pavement before every front | At least 2.2 m |
| Triangles, block (0,0) | 170,865, where today's is 146,563 |

## Checks
- `python3 Tools/streets/preview/check_lane.py --base 0bf21cb` proves that nothing changes with the switch off, that no other building moves with it on, in both layouts, that the sixteen filmed places are open ground, and that every part of the tea shop can be walked to.
- `-LaneFilm` films the sixteen places in Unreal and times each one, with or without `-VeyStreets`. Launch it with `-WideCity` (skips the title page); it works without `-AshStairs`.
- `Tools/streets/preview/` draws the same code without Unreal. It has stand-in materials and no people, machines or imported models, so it judges shape and never finish.

## Known gaps
- Wear so far: salt drawn up the wall feet, runs under the sills, soot over the lamps, the patched cloth, worn slabs and the seals. Hand polish and steam stains wait until the finish can be judged in Unreal.

## What the first Unreal film changed (25 Dec)

- Material 7 (granite) is a photograph of square tiles, so large plain walls looked like plaid. Dressed stone here is now
  render, and `Wall(..., 7)` draws real joints: 0.56 m courses, 1.12 m blocks.
- Damp is five fading layers instead of a zigzag band.
- Anything that stands on the pavement goes 0.5 m below it, and the footing follows cut corners.
- The tap's waste line now runs down the kerb. The channel and plates sit 26 to 45 mm above the setts.
- The oil shop's bay starts above its sign. The Playhouse sign stands in front of its columns.
- Tea room: three shaded lamps at 2300, spill lamps at 900. Other shops keep 1900.
- Shop window cases sit 2 cm inside their posts; the shared plane showed as a ragged pale patch in the second film.
- The tap's waste runs in a stone runnel from the trough's foot.
- Known: view 15 (Court) has a blank panel over its left third, in both versions.
- Kerbs near the lane lose the tiled granite and go grey. The dispensary, tap and tap house colours are darker, because
  the game's grade pushes mid greens to lime. The Playhouse sign is larger.

## The finish asked for at Checkpoint A (25 Dec)
dyl looked at the second film and chose "Right direction, finish it first". Added, all behind `-VeyStreets`:

- **Walls.** Render has fallen off brick along the foot of 21 and 29 and in patches higher up, low under the windows and tall at the corners. Repairs in whatever lime was to hand, cracks from window corners, smoke under every cornice, a metered service pipe with a wheel and drops, cellar grilles, and bills that say what the house allows. The Valve Office stays clean, because somebody is paid to keep it so.
- **Dirt.** Silt and standing wet in both gutters, paper where the wind leaves it, a wet half circle and a trail of drips at the tap, slime on the trough, grease where hands and shoulders touch a door.
- **The queue.** Five of the street's own residents (8, 9, 10, 12 and 13) stand in line at the tap. Each gets 17 seconds, steps aside to drink, and walks round to the end again, because it is one cup each. Four numbered pails against the wall hold places for people who are not there. They come out while the player is within 76 m and go back to their errands past 84 m.
- **The tea shop.** Resident 14 keeps it, moving between the urns, the middle of the counter and the till. Three customers stand: one paying, one waiting, one at the last table. Greater Vey's residents are Dryhands now, so the keeper and the queue are too.
- `LanePeople.inl` is a function of the clock only. `Tools/streets/preview/people.cpp` walks it for 200 seconds and fails on a jump, a spin, an overlap or a foot off the pavement.

## What the third Unreal film changed (25 Dec)
dyl looked at it and chose "Yes, once the faults are fixed": fix these, film once more, then take the rules to the 12 blocks around the lane.

- **No flat dirt on patterned ground.** Silt, wet and drips use the paving's own material (9 on the road, 10 on the pavement), two or three shades darker in steps. A plain dark quad reads as a hole cut in the stone.
- **No outlined patches.** Fallen render has a wandering edge, shadow only under its upper lip, light only on its lower one. Behind red render the brick is sooted, or only the outline tells them apart.
- **No single dark wedges.** Runs under sills, slime on the trough and damp on the tiles fade in four steps.
- Kerbs, wheel wear and gutter aprons near the lane lose the tiled granite too.
- The bill between number 29's two end windows is gone. The gap was narrower than the paper.
- The tap's wheel is a wheel now. It was a tube seen end on.
- **Tea shop.** The urns stand together at the far half of the counter, the keeper spends most of his time at the near end, and the waiter stands a step back, so all four people can be seen from the door. The last table moved to the foot of the stair under a fourth lamp.
- The pale line across the courtyard in view 15 is sunlight between two buildings. It is gone when the sun is off in the preview.

## What the fourth Unreal film changed (25 Dec, build 1257797)
The builds passed and the frame time held (3.51 ms on average). The damp marks and the cut-off bill were right. Three things were not, so the 12 blocks were not filmed:

- **The keeper was still hidden.** His round took him to the till, and the urns hide the till from the door. The till and the slip spike now stand at the door end, and he never goes behind the urns. `people.cpp` now fails if anyone in the shop is behind an urn, the till or another person, or out of the film's frame.
- **Round patches still read as stickers.** Upstairs, render now falls away only under sills, where the water runs. It hangs from the sill and thins to nothing at both ends, so there is no closed outline. Along the foot of a wall it breaks at a slope, never in a spike, and stays low between two close windows.
- **Road dirt still had ruled edges.** Two causes. The city's own wheel-wear strips are straight, so they are off near the lane. The lane's dirt floated 2 cm up and cast a line of shadow; it now lies flat at its edge, in four faint steps with a broken outline. The blue slivers were the city's gutter tiles showing through; they take the road's stone here.
- Drain stones differ from each other and stand out less. Cart plates are dull iron instead of a mirror for the sky.

## What the fifth Unreal film showed (25 Dec, build 6445cc7)
All five faults dyl was shown are gone. 3.57 ms on average, worst frame 12.5 ms. Three leftovers were corrected after it, and are not filmed yet:

- The drain down the middle read as a long stain, because its stones were nearly the road's colour. Its two rows of dressed stones now stand 5 cm proud and its bed is the road's own setts, wetter.
- The cart plates read as shadows. They have ribs now.
- Repairs on red walls looked like stuck-on paper. They are closer to the wall's colour.

## Sixth film, 25 Dec (290faa1)

No errors, 3.59 ms on average, worst 13.5. The drain reads as built, but its stones stood up like beams and ended unevenly at the gratings. They now lie level with the road and each run between gratings is cut into whole stones.

## Seventh film, 25 Dec (36604a0)

No errors, 3.76 ms on average, worst 18.5 (south corner). The drain stones lie level.
