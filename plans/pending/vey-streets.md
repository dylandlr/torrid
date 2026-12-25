# Make Vey's streets hold up next to Dunwall

Status: **approved by dyl on 25 December 2026** (start at Hall Lane; ordinary streets 3 to 7 storeys, towers rare). Phase 1 is under way behind `-VeyStreets`, off by default. The ordinary game is unchanged.
Study: [Docs/Streets/Study.md](../../Docs/Streets/Study.md). Parts and rules: [DesignSystem.md](../../Docs/Streets/DesignSystem.md). The repeating loop: [workflows/street-loop.md](../../workflows/street-loop.md).

## Goal

A player who walks the Kettle Mile quarter for five minutes always has a street closed around them, something to walk towards, and signs of a city short of water. dyl says it belongs beside Dunwall in quality and could not be any other city. It runs no slower than today.

**The path: one finished street, then rules, then a quarter, then the city.** Dunwall was hand-made in sections, so quality is proven by hand first, on one short lane in Kettle Mile. The rules are then taken from a street that works. This is the pilot that `ArtDirection.md` already asks for.

Everything sits behind one switch, `-VeyStreets`, off by default, until dyl approves the filmed result.

## The place

**The first street is Hall Lane**, the 10 m wide lane that runs out of the Kettle Mile tram hall, between blocks (0,0) and (0,1). The hall already closes one end. About 47 m from its far arch stands a two storey building in block (-1,1). New stills show that it already has a dome and a statue, but it is small and lost in haze, so it needs height and contrast more than a new design. The plain slab named in the study is at the hall's other end, in block (1,0), and is left for Phase 3. A 10 m lane is where a closed street can be proven: with 3 to 5 storeys its height to width is about 1.1 to 1.8.

![Hall Lane today and proposed](../../Docs/Streets/FirstStreet.svg)

Two buildings of 20 and 11 storeys make way for eight fronts and a passage. Buildings of 8, 14, 18 and 65 storeys remain along the hall. They stay until dyl answers on tall buildings.

It is short. Beyond the hall's arch there are about 28 m of fronts on one side and 18 m on the other, six fronts in all, and then the crossing. It proves fronts, two corners, a passage, a room and a view that ends. It does not prove a long street; the quarter does that.

Why not the Ash Stairs shops, Vey's best fronts? They face a road about 30 m wide and stand 7 to 14 m tall, so that street would look open however good the fronts are. They stay as they are and set the standard of finish. They also exist only in a test layout that shipped builds leave out.

**The quarter** is the 12 blocks I = -1 to 1, J = 0 to 3. It holds the lane, the hall and all four street types: 41 lane sides, 15 Row, 6 Market and 11 Main. None is a park block.

## Targets

These are proposals, not published standards. "Today" is the ordinary layout of those 12 blocks: `measure_streets.py --area -1 1 0 3`. Layout rules alone make repetition worse, so step 2.5 is not optional.

| Measure | Today | Trial rules reach | Target for the quarter |
|---|---:|---:|---:|
| Building within 5 m of the building line | 67% | 88% | 90% |
| No building within 5 m, near corners | 69% | 22% | 12% or less |
| Frontage under 17+ storeys | 19% | 0 to 2% | 2% or less |
| Frontage under 8 to 16 storeys | 40% | 0 to 59%, a choice | dyl's answer |
| Height to width, where both sides are built | 2.5 | 1.1 to 2.3 | 1.0 to 1.6 if dyl lowers it |
| New fronts per 50 m | 1.8 | 2.5 | 4 or more |
| Trade / roof repeated in five fronts | 78% / 100% | **97% / 94%** | 0 |
| Blank ground floor in one run | not measured | | 8 m or less on Markets |
| Doors blocked | 0 | 2 | 0 |
| Views that end on a named thing | not measured | | 12 of 16 |
| Worst frame from building a block | 60 and 72 ms, two sightings | | no worse; the fix belongs to the performance thread |
| Block triangles at Kettle Mile | 1,577,106 | | 1,600,000 or fewer, the project's limit. The first street may go over it, see 1.3. |
| Triangles with machines at Kettle Mile | 2,375,746 | | 2,400,000 or fewer, with the same exception |

**The final judge is not a number.** Vey stills are set beside private Dunwall stills in matched greyscale and rated for street quality, and dyl decides.

## Phases

Sizes: S is one or two files, M is three to five. New tools and files are marked (new).

### Phase 0: Film and measure today
Verified when: 16 fixed views and a cost per block exist for the unchanged game.

#### 0.1 Layout measurement (S). Done.
`python3 Tools/streets/measure_streets.py`

#### 0.2 Fixed views (S)
- 16 views in today's fixed daylight (Greater Vey has no night): 6 along streets, 3 corners, 2 down passages, 2 of nothing special, 1 from the hall arch, 1 court (`CourtLife`), 1 room
- Three of them use the `-LightBench` cameras from draft PR 50, so today's frames there already exist
- Same time, same walkers; camera data saved beside each frame
- Check: two runs agree within the visual judge's noise. Files: `StreetViews.inl` (new), `BoroughVisit.inl`
- Blocked by: approval, a turn on DylPC's Unreal

#### 0.3 Cost per block (S)
- Build time and triangles, split into walls, roofs, shops and kerbs, at three stops, with the two buildings on Hall Lane listed alone
- `Previews/City/City.json` made again, because `city_budget.py` cannot run without it
- Check: `PlaySpeed.py`, three runs with the spread; `python -B Tools/city_budget.py --check`
- Blocked by: 0.2; the timing code from the performance thread

### Phase 1: One finished street
Verified when: dyl says the street is worth copying.

#### 1.1 The street on paper (S)
- One drawn elevation of both sides, one plan, one section, with every front's trade, owner and door
- The view's end made tall and clear enough to read from the arch, keeping its dome; the passage; both corners
- Names agreed with the lore book thread
- Check: critique loop. Files: `Docs/Streets/FirstStreet.md` (new)
- Blocked by: approval

#### 1.2 Reserve the ground (S)
- **Done another way than planned.** The generator runs first and unchanged; then `ComposeLane` swaps the lots that stand on the lane's ground. That gives what a saved list would have given (no other building moves, renumbers or changes its seed) and also works with `-AshStairs`, where the list would have been a second list. In the blocks the lane can see, I -4 to 1 and J -1 to 3, ordinary buildings over 7 storeys are lowered to 3 to 7, as dyl chose.
- Works in the ordinary game and in a Shipping build. With the switch off, every lot is the same. With it on, only the lots named above differ. `-AshStairs` keeps its own lots.
- Every new front stays inside every street's pavement line
- `PlaySpeed.py` and the measuring tool can turn the switch on
- Check: lot list before and after, with and without `-AshStairs`. Files: `Borough.cpp`, `FirstStreet.inl` (new), `PlaySpeed.py`, `Tools/streets/`
- Blocked by: 0.2, 1.1

#### 1.3 Stand it up (M)
- Eight fronts, one passage with a bridge room, two corners, in plain shapes; every door reachable
- Triangle allowance: 35,000 a front and 50,000 for the view's end. The three Ash shops use 273,166 between them, so these are lighter. Only 22,894 are free under the project's limit, so **behind the switch this street may break two project limits**: blocks up to 1,910,000 against 1,600,000, and everything with machines up to 2,710,000 against 2,400,000. The two removed buildings are not credited. This holds only while p95 stays under 16.7 ms, and the quarter must come back under both.
- Check: walk both ways; views; triangle count. Files: `Borough.cpp` (the places that draw a lot by its `Arcade` number), `FirstStreet.inl`, Blender sources
- Blocked by: 1.2

#### 1.3b Finish fronts, ground and the view's end (M)
- Base, middle and top for each front from existing kits and `FC_07`; paving that follows doors, drains and carts
- The five structural rules readable in grey with signs hidden
- Check: 2 m, 15 m and 50 m views; triangle count
- Blocked by: 1.3

#### 1.4a A room that fits its shop (M)
- One 9.4 by 15 m lot gets its own room function, as the Reed houses have, about 8.8 by 14 m inside
- Counter, goods route, stair, locked tap, one main light
- Check: a new test that reads the room and the lot from the game. `test_borough_rooms.py` cannot do it, because it is a separate copy of the formulas. Files: `Borough.cpp`, `FirstStreet.inl`, the test (new)
- Blocked by: 1.3

#### 1.4b The window tells the truth (S)
- Going in hides the city and builds the room apart from it, so the window needs its own copy of the room's front few metres, made by the same code
- Check: matched views from both sides of the glass
- Blocked by: 1.4a

#### 1.5 Wear, shortage and light, here only (M)
- Salt, hands, steam and repair with a cause each; seals, queue and notices; deep shade and lamp pools
- Uses today's materials. Ordinary streets have no lamp lights today, so this street gets a few real ones, counted in the frame cost
- Check: 64 pixel thumbnails in today's sun and in one low-sun test light; frame cost
- Blocked by: 1.3b

**Checkpoint A. dyl walks the finished street and sees it beside today's.** If it is not clearly better, stop and rethink. Nothing citywide has been touched.

### Phase 2: Turn it into rules
Verified when: the quarter meets the layout targets, every door opens, and cost is no worse.

#### 2.1 One place for the rules (S)
- All layout choices move into one function that takes the rules as an input, `Subdivide(..., FStreetRules)`. The game, the census and the measuring tool all call it.
- With the switch off, every lot in the city is identical, checked by a hash, with and without `-AshStairs`
- Any rule protects things, not whole blocks: hall footprints, landings, gates, named shops and their lots reserve their ground first
- Check: `python3 Tools/test_streets.py` (new); `BoroughTour.ps1` gains a way to pass the switch. Files: `Borough.cpp`, `BoroughCensus.inl`, `BoroughTour.ps1`, `Tools/streets/`
- Blocked by: Checkpoint A

#### 2.2 Tall buildings on purpose (S)
- A spacing rule worked out from block numbers, comparing neighbours, so two never stand side by side. In the quarter, a short hand-written list of landmark blocks, chosen from measured view ends.
- Ordinary heights follow dyl's answer
- Check: `measure_streets.py`; the far skyline view
- Blocked by: 2.1, **dyl's answer on tall buildings**
- **Goes first because nothing else frees budget**

#### 2.3 Out to the corner (M)
- Rows run to the corner as ordinary rectangular lots, with one door and one address each
- A dressed side wall and a corner piece, as geometry with its own collision box
- Check: `measure_streets.py`; every door and court reachable, by flood fill in `test_streets.py`. Files: `Borough.cpp`, `BoroughFacades.inl`
- Blocked by: 2.2

#### 2.4 Narrower fronts that touch (M)
- A new overlap test for lots only. `Overlaps` is also used by stalls, walkers and named shops, so it is not edited. The player's clearance stays separate from building size.
- Hidden walls are not built. This saves little and is done to close gaps, not to save budget.
- Check: as 2.3, plus the full tour, which fails on one blocked step
- Blocked by: 2.3

#### 2.5 Fronts that differ (M)
- Five front types with base, middle and top, from Phase 1; no repeat of trade or roof in five fronts; upper floors stop repeating above the fourth storey
- All shop names stay unique
- Must land before any of Phase 2 is shown to dyl, because 2.3 and 2.4 make repetition worse without it
- Check: `test_streets.py`; `Tools\BoroughTour.ps1 -Census`. Files: `BoroughFacades.inl`, `BoroughCrowns.inl`, `BoroughFrontage.inl`
- Blocked by: 2.4

#### 2.6 Behind the fronts (M)
- The grid of huts becomes rear wings, stairs, tanks and walls round a court with one locked tap
- Check: passage and court views; courts still reachable
- Blocked by: 2.4

### Phase 3: Compose the quarter
Verified when: someone new names three landmarks and draws a rough route after five minutes.

#### 3.1 The quarter on paper (S)
- Every street has a name, a type, an end to its view, a side way and a reason to exist. Blocked by: 2.5

#### 3.2 Build it (M, once per four blocks, so three times)
- Barriers, gantries, viaduct, stairs, passages and landmarks; each route walked both ways. File: `KettleQuarter.inl` (new). Blocked by: 3.1, 2.6

#### 3.3 The shortage layer (M)
- Extends the water points, take-offs, chit office and meter bridges that exist. Different by class.
- Check: a fresh critic names the shortage from a still with no readable signs. Blocked by: 3.2

#### 3.4 Retire the modern tells (S)
- Green and red crosses, zebra crossing, roller shutters. Blocked by: none after approval; can fill waiting time

**Checkpoint B. dyl walks the quarter.**

### Phase 4: Style, wear and light everywhere
Verified when: light and dark grouping reads in a 64 pixel thumbnail of every view.

- **4.1 Plug in the chosen art style (M).** Fill the `style.` tokens. The lore book's look was locked on 25 December for the book only: black tar scraped back to salt white, colour as a stain, one hard light. Whether the game takes it is **dyl's choice, asked at Checkpoint A**, with one street shown both ways. Blocked by: that answer, Checkpoint B
- **4.2 Wear as a system (M).** Masks in vertex colour first, decals only if they prove to land on generated walls. Blocked by: 4.1
- **4.3 Light by street type (M).** Greater Vey has one fixed sun and no night. First, stop the sky light filling every recess evenly, by storing blocked sky light in the wall material. Then decide whether the city needs a night at all, because lamps, lit windows and shade only pay off fully with one. In that thread's Blender model, surface wear changed about twice as much of the picture as sky blocking (17% against 9%), so 4.2 comes first. Its Unreal test (draft PR 50) then ruled out two quick fixes at Kettle Mile: wider ambient shading did not darken covered places, and shadows on the arcade lamps cost 0.6 to 1.1 ms and were hard to notice. Check: p95 under 16.7 ms on DylPC. Blocked by: 4.1, their results

### Phase 5: Rooms, people and sound
Verified when: a player enters four places and says what each is for, with no labels.

- **5.1 Rooms that fit (M).** The room code takes the building's real size as its limit. Today it needs at least 17.4 by 17.6 m, and only 14% of buildings around Kettle Mile fit the room made for them. Check: a test that no room exceeds its building. Blocked by: 1.4a, 2.4
- **5.2 Three more real rooms (M).** Dwelling, workshop, valve office, from the drawn plans. Blocked by: 5.1, 4.1
- **5.3 Street life with reasons (M).** A queue at the tap, an argument at a sealed door, Dryhands at their posts. Blocked by: 3.3
- **5.4 Sound by street type (S).** One spatial bed and two local sources each; five recordings matched to five types by ear. ElevenLabs is allowed for the sound but its licence for sale needs checking first. Blocked by: 3.2

### Phase 6: Judge, then widen
- **6.1 Blind comparison (S).** New against old, order hidden and swapped: at least 80% for the new, no view worse. Then beside private Dunwall stills in grey. Then dyl. Blocked by: 4.3, 5.2, 5.3, 5.4
- **6.2 Roll out one ward at a time.** Planned again with real numbers. Park blocks get edges here; Old Chimes and the Spindle markets are left out unless their thread asks. Blocked by: 6.1, **Old Chimes finished**, dyl's yes for each ward

## How long
Not estimated in days. Phase 1 needs roughly six to eight Unreal turns on DylPC, and the waiting for those turns, and for dyl to finish playing, will take longer than the work.

## What can run at once
0.2 beside 1.1. 3.4 at any time. Phase 2 is a single line on purpose, because its steps edit the same files. Everything that opens Unreal shares one queue and waits while dyl is playing.

## Decision log

| Decision | Chosen | Why |
|---|---|---|
| Order | One finished street, then rules | Grey boxes cannot prove quality, and rules drawn from a good street are better than rules drawn from numbers |
| First place | Kettle Mile. **dyl approved, 25 December** | Default test street, best existing scene, worst tower problem. Risk: least room in the triangle limit. Old Chimes belongs to another thread with a large open pull request. |
| First street | Hall Lane, not the Ash Stairs side | A 10 m lane closed by the hall can prove enclosure. A 30 m road cannot. |
| Tall buildings | Rare landmarks, ordinary streets 3 to 7 storeys. **dyl chose this, 25 December** | At Kettle Mile over half the frontage is 8 storeys or more. Only this frees budget. |
| Step order in Phase 2 | Heights, corners, then touching walls | Tested one at a time: corners gain most, heights pay for it, touching walls pay for nothing |
| Corners | Rectangular lots plus dressed corners | A true two-faced lot would touch layout, doors, collision, signs, walkers and the tests |
| Road network | Keep | Widths are good where both sides are built |
| Moving buildings | Ordinary lots may move behind the switch, named places never | A moved lot becomes a different shop |
| Colour and surface style | Open | The art style loop owns it |
| Frame spikes | Not ours | The performance thread has a fix waiting to be measured |
| Judging before Unreal | A preview that compiles the game's own street code and renders it in Blender (`Tools/streets/preview/`) | DylPC is often in use. Shapes can be judged in a minute here, so Unreal turns go to finish and frame time |
| Doors on the lane | Only the tea shop and the Playhouse open | A 6 m house that opens on a 17 m hall is the fault the study named |
| Rejected: import a street kit | No | dyl rejected a generic modern look before |
| Rejected: only add detail | No | Detail does not close a corner |
| Rejected: hand-build the city | No | 353,423 blocks |

## Money
Phases 0 to 3 cost nothing: code, Blender and assets the project has. Generated hero objects make sense only after the style is chosen. On this project's power armour one object cost about $1.05 at fal, so six objects with one retry each would be about $13. **No spending is asked for now.** I would ask at Checkpoint B.

## Not yet known
- Does any save or story script store a lot number? Step 2.1 answers it before code changes.
- Why do wide corners stay open? Step 2.3 counts the refusals by reason first.
- Do decals land on generated walls? 4.2 tests it.
- Phase 6 is fog on purpose.

## Assumptions
1. "The streets of Vey" means Greater Vey's street walk.
2. dyl wants the street grid and the districts kept.
3. The Old Chimes thread keeps that district.
4. DylPC at 1600 x 900 is the machine to judge on.

## Always / Never
- Always: switch off by default; same views before and after; report cost beside looks; back up to Drive before deleting; claim files and `unreal` on the collab board.
- Never: Dishonored images in the repo or in a generator; a new road network; spending without dyl's yes; touching Old Chimes files; pushing to main; heavy jobs while dyl plays; the floating ferry or the stopped rain.

## Progress

| Phase | Status |
|---|---|
| 0 Film and measure today | Done 25 Dec. Sixteen views filmed and timed in Unreal, old and new (`Docs/Streets/Film`) |
| 1 One finished street | Built, filmed twice in Unreal and corrected, see `Docs/Streets/FirstStreet.md`. 3.56 ms a frame against 3.49 today (one run each). Checkpoint A, 25 Dec 02:58Z: "Right direction, finish it first". Walls, dirt, a tap queue and a tea keeper added and filmed (3.53 ms against 3.41). Checkpoint A again, 25 Dec 05:15Z: "Yes, once the faults are fixed". Fourth film: two of five faults gone, three not. Fifth film: all five gone, 3.57 ms |
| 2 Rules | approved 25 Dec for the 12 blocks around the lane (I -1..1, J 0..3). Written behind `-VeyRows`, all checks pass, see `Docs/Streets/Rows.md`. Filmed once on 25 Dec (sixth film): laid out better than today, but plainer and too dark. Second round (signs, paint, shutters, light, shops) filmed: character back, no slower, a few near houses still black. Third round written (light by the sky, not the sun), to be filmed next |
| 3 to 6 | not started |

## Revisions
- **Round 1** (three critics, 30 findings). The order changed: a finished street now comes before any citywide rule. Tall buildings come before party walls, because a test showed party walls free almost nothing. Protected blocks became protected things. Corner buildings got a cheaper first version. Rooms, ground, block interiors and front proportions were added. The plan now extends the project's own art direction, which the first draft had ignored. Several figures in the study were corrected or relabelled.
- **Round 2** (one new critic, 10 findings, all accepted). The first street moved from the Ash Stairs side to Hall Lane, because the old choice did not face the hall and was 30 m wide. The quarter moved so that it includes Market streets. The first street has a stated triangle allowance, its own ground reservation in the ordinary game, and a room step split in two. The table now admits that the trial rules make repetition worse.
- **Round 3** (one new critic, 6 findings, none blocking, all accepted). The three blocks of the first street now use a saved list of lots, because the generator reshuffles. The corners moved back off the pavement, so nine fronts became eight. The second triangle limit and the true length are stated. The loop stopped at its limit of three rounds; these last fixes have not had a critic.
- **After round 3.** Unreal stills from the lighting thread corrected which end of the hall has the plain slab, and its test results went into 4.3.
