# The streets of Vey: a study

24 December 2026. Question: what makes a Dunwall street convincing, how far is Vey from it, and what has to change. The path forward is in [the plan](../../plans/pending/vey-streets.md). The parts and rules are in [the street design system](DesignSystem.md). Both build on [ArtDirection.md](../ArtDirection.md), [CityProduction.md](../CityProduction.md) and [CityKits.md](../CityKits.md), which already asked for much of this.

Marks used below: **[measured]** comes from running the game's own layout code. **[seen]** is my judgement from pictures. **[code]** was read in the source. **[source]** is a published article, linked at the end. A line with no mark is my opinion. Dishonored material is for study only and none of it is in this repository.

## Short answer

1. **The corners are missing.** Stand at the building line within 8 m of a street corner: in 62% of places there is no building within 5 m of you. In the middle of a street it is far better. [measured]
2. **Kettle Mile is a tower district by accident.** Buildings of 17 storeys or more take 20% of its frontage, and buildings of 8 to 16 storeys take another 34%. That is the "modern city" you rejected. [measured, then judged]
3. **There are few doors.** A new building front comes only about every 25 m. [measured]
4. **Rooms do not fit their buildings.** Around Kettle Mile, six buildings in seven are smaller than the ground floor the room code makes for them. [code, measured]
5. **The project already wrote the right direction.** `ArtDirection.md` asks for shared party walls and corner lots. The generator does neither. This is a gap in doing, not in taste.
6. **Rules alone will not reach Dunwall.** Dunwall was made by hand in sections [source 1]. Vey generates 4.7 million addresses. The way there is one street finished by hand first, then rules taken from it.

## What Dunwall does

I read about 30 official frames and artists' portfolio images. Nine show streets well enough to judge and nine show rooms. **Only one shows a shopfront properly**, and none shows a street plan, so the layout and shopfront rows are the weakest here.

### Streets and fronts

| Theme | What it does | Worth taking | Leave alone |
|---|---|---|---|
| Layout | The artists learned London and Edinburgh by their back streets and alleys [2]. A player's essay credits shortcuts and landmarks for how well players know it [5]. | Every street has a side way, and every view ends on something | Its street plans |
| Massing | Small gabled houses stand right beside pipes and stacks bigger than they are. One dome, bridge or tower closes the view, in layers of haze. [seen] | A clash of house and machine, and one dominant thing per view | Its landmarks |
| Front | Pale dressed stone frames the openings on darker walls. Patched corrugated iron sits over good masonry. Few windows are lit. [seen] | Openings that read by value, not by detail. Mostly dark windows. | Its brick, quoins and crests |
| Shopfront and signs | Big painted brand names on side walls, letters along rooflines, small names over doors, one projecting sign with bulbs, bars on the glass. [seen] | Three sizes of sign for three distances | Its brands and lettering |
| In the road | Rails with raised platforms and railings, shade lamps hung on wires across the street. [seen] | The middle of the street is furnished | |
| Control | The art director found London "divided and controlled by fences" [1]. | The regime is built into the street | Watchtowers, walls of light, plague marks |
| Surface | Texture detail was cut back so shapes read "as an illustration or painting" [3]. | Shape first | The painted look. Vey's own is being settled in the lore book thread. |
| Ordinary places | Arkane, on Dishonored 2: the ordinary moments "can be" the biggest challenge, and one district was reworked for a long time [6]. | Spend effort on plain corners | |

### Rooms

| What the nine frames share [seen] | Worth taking |
|---|---|
| One colour rules each room, with one contrast | A room is remembered as one thing |
| One large object names the use: a harp by a chaise, a map table, a round bed, a stair walled with portraits | Purpose before dressing |
| Light falls in a pool on a table or rug, and the edges go dark | One main light |
| Tall ceilings, pattern on the walls, folding screens | Height and layers, not clutter |
| You can see on into a second space | A room is never a sealed box |

In Dishonored 2 the plan also makes sense as a building: the kitchen sits under the dining room [4]. The kits behind this are not huge. Portfolio sheets show one mansion built from 41 wall modules and one institute from 68. [seen]

## What Vey does today

`python3 Tools/streets/measure_streets.py` compiles the layout functions of `Borough.cpp` unchanged. It matches the shipped census exactly for 353,423 sites and 183,895 towers. It counts 4,685,609 buildings where `GreaterVey.md` says 4,527,404. The difference, 158,205, is exactly the later "fill gaps from the pavement" pass, so that document is out of date.

**How to read the table.** I walk the back edge of the pavement around every built block and look inward. "Filled" means a building starts within 5 m. The cut-off matters, so both ends are given below the table. Parks, stalls, halls and street furniture are not in the measurement. Each place is the 35 blocks around its tram stop.

| Place | Line filled | No building near corners | Frontage, 17+ storeys | Frontage, 8 to 16 | Typical height | Both sides built |
|---|---:|---:|---:|---:|---:|---:|
| Kettle Mile | 68% | 67% | 20.4% | 34.4% | 28.8 m | 40% |
| Old Chimes | 68% | 61% | 7.3% | 1.9% | 18.0 m | 28% |
| Cold Foundry | 70% | 65% | 21.0% | 33.7% | 28.8 m | 36% |
| Glass Hill | 72% | 53% | 14.0% | 27.2% | 21.6 m | 34% |
| White Steps | 67% | 68% | 0% | 0% | 10.8 m | 40% |
| City sample, 603 blocks | 68% | 62% | 5.9% | 7.6% | 14.4 m | 36% |

With a 3 m cut-off the city's corners are 72% open; with 10 m, 39%. Whatever the cut-off, corners are far emptier than the rest of the street. All sixteen stops and all four cut-offs are in [Measured.json](Measured.json).

![Kettle Mile, today and under trial rules](KettleMileMap.webp)

**Width is not the main fault.** Where buildings stand on both sides, the four street classes are 10, 14, 20 and 30 m apart, and a walker's view is blocked after about 53 m. But only 36% of street has buildings on both sides, so those figures describe the best third. The fault is the other two thirds. From the films I had first blamed wide roads.

### Gaps, with causes

| # | Gap | Evidence | Cause in the code |
|---|---|---|---|
| 1 | Corners are empty | 62% open at 5 m [measured] | `Subdivide` starts each row 2 to 5 m plus a pavement width in from the corner |
| 2 | Neighbours never touch | Typical gap 2 m, not one shared wall [measured] | `Cursor += W + 1.31 to 2.65`, and `Overlaps` asks for 0.75 m more |
| 3 | Tall buildings everywhere, so none is a landmark | 183,895 of 20+ storeys [measured] | In dense areas 37% of large lots become towers, one lot at a time, and other lots gain up to 13 storeys |
| 4 | Few fronts, much alike | A front per 25 m. In 93% of runs of five fronts, a trade comes twice; the same share for roof form. [measured] | Lots are 10 to 30 m wide. Nothing compares a lot with its neighbours. |
| 5 | Squares have no walls | Park and market blocks have real centrepieces and stalls, but no buildings around them [code] | `Green` blocks skip `Subdivide`, then build `Park` and `SpindleRows` |
| 6 | Upper floors repeat | [seen] | Below about the fourth storey, fronts have varied screens, galleries and dials. Above it one bay count repeats inside each tier. This hits 46% of frontage citywide and 82% at Kettle Mile. |
| 7 | Views end on nothing | At one end of the tram hall, Vey's best scene, the arch frames a plain pale slab with garage-like openings. At the other, a small domed building is lost in haze. [seen] | Nothing places a building by what is seen from the street |
| 8 | Districts look alike | Ochre walls and green trim in most frames [seen] | Ward colours exist and reach about 40% of buildings, but the colours are close to each other. About half of street lots draw a random trade. |
| 9 | Water does not read as short | The parts exist: capped take-offs, water points, a water chit office, meter bridges, ration towers [code]. In the films they read as street furniture. [seen] | Nothing shows a limit: no seals, queues, wear, notices or refusals |
| 10 | Clean walls | [seen] | Dirt stops at 1.52 m and there is no decal layer |
| 11 | Even light, few dark masses | [seen] | One low sun, plus a sky light of .82 that nothing blocks, so it fills every recess. Lamps in ordinary streets only glow. Real lamp lights exist only in the tram arcades and at market stalls. The sun never moves, so there is no night. [code] |
| 12 | Modern tells | Green cross sign, zebra crossing, roller shutters; red crosses in the hospital hall [seen] | Kerb, sign and hall pieces |
| 13 | Block interiors are a grid of huts | [measured, seen on the map] | The second pass drops free-standing boxes on a grid |

### Vey's rooms

- **They do not fit.** The room code makes a ground floor at least 17.4 by 17.6 m, or about 20 by 28 m for homes, offices and hotels, and 24 m wide for offices. Of 1,346 buildings around Kettle Mile, 14% are that big. The typical one is 16 by 18 m. [code, measured]
- **The window lies.** The displays behind the glass are little scenes, well made, but not the room you enter. `GreaterVey.md` says so. [code]
- **They are too tidy.** In the six window scenes I looked at, shelves are evenly stocked and one curtain frame is reused. Nobody is short of anything and nobody has just left. [seen]
- **Halls are symmetrical corridors** with repeated doors and even light. They do have a clear object at the end. [seen]
- **The pipes, gauges and valve wheels by the doors are the most Vey thing indoors.** Build on them. [seen]

### What is good and must survive

The tram hall at Kettle Mile, for its enclosure, lamps and rails. Shop bays, stock and water points at arm's length. The bent street plan. Condenser roofs, wind scoops, tower families and the named trades, which belong to no other game. The three authored Ash Stairs shops.

## Vey's own answer

Dunwall is a wet whaling city with a plague. Vey is a dry steam city where water is counted by the cup. A Vey street should be recognisable **in grey, with no signs**, by five things:

1. **Shade is bought.** Rich streets have deep arcades on the sunny side. Poor ones have patched cloth, and a painted line showing where the noon shade ends.
2. **You can follow the water.** Condenser on the roof, pipe down the front, tank at the back, tap in the street. One line, always traceable.
3. **Buildings cross the alleys.** Upper rooms bridge the Cuts, because shade below is worth money.
4. **Scoops face one wind.** The whole skyline leans the same way.
5. **The middle of the block belongs to the tap.** Back walls close around a locked court.

Then the marks people leave: salt tide lines, taps sealed with the owner's lead tag, a dry trough used as a shelf, cup measures cut into doorposts, a rail worn by a queue. Rinn bought the water debts and owns the valves, so barriers are valve cages and notices are relocation forms. The blue zero marks a household without papers. The floating ferry and the stopped rain stay cut.

## Would new layout rules close the streets?

I tried each rule alone on a copy of the layout code, then together. The game is unchanged. Kettle Mile, 35 blocks:

| Rule | Line filled | No building near corners | Frontage, 17+ storeys | Outside wall to build, against today |
|---|---:|---:|---:|---:|
| Today | 68% | 67% | 20% | |
| **Build out to the corner** | **79%** | **25%** | 15% | 6% less |
| Rare towers | 68% | 68% | 3% | 34% less |
| Straighter building line | 69% | 65% | 24% | 10% more |
| Neighbours touch | 75% | 65% | 21% | 1% more |
| All four | 89% | 18% | 3% | 36% less |
| All four, and ordinary buildings lower | 89% | 18% | 1% | 65% less |

What this says:

- **The corner rule is the best single change**, and it adds little wall (6% less here, 3% more citywide). I had expected party walls to be.
- Every rule also reshuffles the random draws, so differences of a few points between rows are noise.
- **Party walls do not pay for themselves here.** Neighbours differ in height and depth, so only 11 to 15% of wall is hidden, and the extra buildings use that up. Citywide they save about 7%.
- **Only fewer tall buildings free real budget.**
- Corners wider than a right angle stay a third open (32% at 3 m), square ones 12%. That fits the idea that they need a building that turns the corner. It is not proven: retry order and minimum lot size could also play a part.
- **The trial makes repetition worse.** In runs of five fronts at Kettle Mile, a repeated trade goes from 88% to 96%. More fronts from the same short list need a rule against neighbours matching.
- **The trial broke 3 of 691 doors** at Kettle Mile, which today has none blocked. Any real version needs a door test.
- The city would grow from 4.69 to 5.97 million buildings, and one block would hit the limit of 48 lots.

Trials by rule are in [MeasuredTrial.json](MeasuredTrial.json). "Outside wall" is wall length times storeys. It stands in for triangles, which only Unreal can count.

![Grey massing: today left, trial right](Massing.webp)

These are plain boxes, not game frames, with all four rules and lower ordinary buildings. There is sky, a readable top edge and closed walls. It is also dull. Layout is necessary and nowhere near enough.

## What it costs to run

On a 60 second walk on 23 December the game averaged 3.4 ms a frame, with 5% of frames over 4.6 ms. The project's limit is 16.7 ms. The problem is single frames: the two longest block builds were 60 and 72 ms, each for one close block. The performance thread has a change for that, written and not yet measured. These are its figures, not mine, and that run had a stuck editor in the background.

So Kettle Mile being at 98.6% of its triangle limit is a limit the project set for itself. The measured speed suggests room, but only a new measurement can say how much.

## Limits of this study

- I judged Vey from existing films, not by walking it. The plan starts by filming fixed views.
- Dunwall was not measured. I have no level geometry, so nothing here says "Dunwall has X%".
- The targets in the plan are my proposals. No source sets them.
- Lighting is being tested by the thread "Raise quality with Blender and Unreal features". In a Blender model under Vey's sun, surface wear clearly changed 17% of the picture and blocked sky light 9%. That says how much changed, not whether it looks better. A later test in Unreal at Kettle Mile found that neither wider ambient shading nor lamp shadows is worth switching on.

## Sources

1. [GamesBeat, 2012](https://gamesbeat.com/?p=25336): Antonov and Mitton on oppression, fences, hand-crafting and building only sections of the city.
2. [PC Gamer on Mitton's GDC talk, 2013](https://www.pcgamer.com/dishonored-dunwall-london-edinburgh/): walking the back streets.
3. [Edge, "The making of Dishonored"](https://gamesradar.com/making-dishonored): legibility over texture detail.
4. [Game Developer on the Clockwork Mansion, 2017](https://www.gamedeveloper.com/design/level-design-deep-dive-i-dishonored-2-s-i-clockwork-mansion): rooms with functions. Dishonored 2, not Dunwall.
5. [Game Developer, "Spatial and social realism in Dishonored"](https://www.gamedeveloper.com/design/spatial-and-social-realism-in-dishonored-): a player's essay.
6. [Bethesda, "Designing an Arkane game level", 2020](https://bethesda.net/en-US/news/designing-an-arkane-game-level): ordinary moments; the Aventa District. Dishonored 2, not Dunwall.
