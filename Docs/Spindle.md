# Spindle · The water dockets

[Open the market atlas](../Previews/Studio/Markets.html) · [Compare the street](../Previews/Studio/Spindle.html) · [Capture data](Spindle/Street.json) · [Return to the production room](../Previews/Studio/index.html)

![The market in Old Chimes](Spindle/After9.webp)

### Visit

Open **Visit Spindle.cmd** in the Westgate development Windows build. This starts a visitor with a separate user directory at the fish stall in Old Chimes. On foot, face the counter and press **G** or **X** on a controller to read the delivery docket. Look at a public tap to use the same key to work the valve. The main game launchers still have the ordinary start.

The salt fish trade, pear houses, potters and instrument makers each hold one piece of evidence. A second stall in the same trade confirms its account. Visit the four trades in any order to learn where the missing water went. Active story saves use the existing checkpoint marks. A visitor without an active story keeps the evidence for that visit. The short investigation ends with a deduction. It does not award currency or change the main ending.

### From a blank apron to a street

At Old Chimes three neighboring garden parcels meet the tramway. Each garden occupies a circle inside a much wider polygon. The original crossing camera showed the bare apron beyond the bell. The concessions use the space between that circle and the kerb. They leave breaks for crossing the row, a clear strip along the street and two short walks per counter. Each trade has its own sign type, counter height, canopy curve and inventory. Residents can now approach a counter on an errand, turn towards the merchandise and return. These are routes for the existing residents. The stands have no permanent vendor roster.

A second pass locates deep pockets of paving clear of stalls and footways. Here the city collects dew, at least in the story. The fluted shade canopies drain into enamel pillars with working taps, brass reliefs and seats. The taps reuse the copper mechanism. The canopy does not simulate condensation. Curved side castings and bevelled walnut slats also replace the angular street bench around the city. Collision and the existing sequence of street variations are preserved.

### Detail checks

The booths and shelters use procedural mesh sections. Stock uses existing fal castings with their original UVs, tangents and material slots. Each item seats against the counter at its imported lower bound and scales uniformly. The awnings reuse the two-sided Suncloth material with separate UVs for the weave and print. No new binary asset pack is required.

In the first editor pass, only three of the 36 texture observations had the full mip chain loaded. Nearby stock now requests all levels for seven seconds. The requests refresh during play when the player travels five metres or after 2.7 seconds. Partially loaded requests get a shorter refresh interval. At instant arrivals only, outstanding loads for objects within 4.5 metres can finish before the first view. This can add loading time. The radius is 17.5 metres. These checks cover twelve displayed items at four counters with repeated use of some maps.

The [residency check](../.agents/skills/unreal-import-fidelity/scripts/residency.py) compares every sampled use, including repeated samples of shared textures. In the second editor test two pear textures were at 7/12. All 36 observations of the 21 distinct stock maps reached 12/12 in the packaged test. The [audit results](Spindle/Residency.json) include previously recorded hand, sleeve and crossing data. They are separate tests, with different maps, resolutions and camera paths. Loaded detail is only part of the visual result.

### Orso Moth

[Compare the counter](../Previews/Studio/Moth.html) · [Capture and residency data](Spindle/Moth.json)

![Orso Moth at the Moth Salt Fish counter](Spindle/MothAfter.webp)

The Moth Salt Fish pitch on the main charter parcel now has a permanent proprietor. Orso Moth stands 1.02 m behind the counter on the vendor side, facing the street, and works a fifteen-second reel of five three-second actions: weighing, wrapping, serving, acknowledging a customer and closing up. His body uses Brine's 64-bone skeleton with the 38 facial controls. The oilskin apron is a separate skeletal mesh that follows the body as a leader pose. Both reuse the compiled skin and clothing materials. The figure is attached to the streamed block for the parcel and is retired with it. The bare garden switch places nobody.

When the player stands at his counter, the reel cuts to the greeting on the next shared rest between actions. Away from a customer, an action outside the current phase's work is replaced at the next rest three times in four (`Key(...)%4` in `TendMoth`) by one of that phase's actions; the greeting is one of the midday actions. The salt fish stock and the docket are unchanged. His skin and apron maps are requested at full resolution within 24 m, with the same refresh rule as the stock. His routine follows the market day clock (`MarketClock` in `Moth.inl`, described below): the phase picks what he works at.

The Windows test adds a thirteenth camera at conversation distance, 2.5 m from the street side at eye height, and checks that the proprietor exists on the current block, that the counter prompt reaches him, that a forced cut lands on the greeting segment, and that every observed skin and oilskin map is fully resident. The [Blender studies](../Saved/Studio/Moth/Blender) came from `Tools/moth_tailor.py` and `Tools/moth_look.py`; the import receipt is `Art/Moth/imported.json`.

| Check (editor launcher, 1280 × 720) | Result |
| --- | ---: |
| Rig bound on the counter | 64 bones, 38 morphs, 6 garment layers, 15.00 s reel |
| Old Chimes counters and walk samples | 34 counters, 1,972 positions |
| Docket readings and tap | 4 / 4 receipts, tap reply |
| Forced cut to the greeting | lands at 9.01 s |
| Texture uses at the counter camera | 29 / 29 full chain, 29 distinct maps |
| Counter camera, Control against Live | mean RGB difference 32.1 |

Not verified: the packaged game, controller input at his counter, his look at night, how distinct his face reads in the street next to Brine. The ice porter and the delivery discrepancy once listed here as missing are now in the code; see the ice porter and the tally below.

### The counter and the market

![The market day at the Moth Salt Fish counter](Spindle/MothMorning.webp)

The Moth pitch alone is dressed around a day's work, in `DressPitch`. Brine rings and salt crust sit on the walnut rim, a lighter band runs along the front lip, runoff and crust mark the paving behind the counter, and a swept walk runs along the vendor side with the broom against one post and a refuse basket by the other. A brass balance stands on the vendor side with the pear-house weight casting in its near pan. An ochre patch is sewn over a tear in the street valance. The ice porters' hand cart stands at the western end of the pitch, clear of both walks, with sacking and ice on its bed. The brine helper on the counter is a 12-tooth pinion on a crank shaft driving a 24-tooth wheel on a ribbed salt drum under a hopper; both pieces are procedural meshes posed every frame from one shaft angle, with the frame, winding key and drip tray drawn into the block.

Each fal casting is 50,000 triangles, so the dressing adds exactly one casting, the weights, and the morning's extra stock is paper-wrapped parcels rather than more fish. The count at LOD 2 is in the table below.

The market day is a twelve-minute clock for the Old Chimes visitor, four minutes a phase: morning deliveries, midday trade, evening cleanup. `-MarketPhase=Morning|Midday|Evening` fixes it for matched captures. Without it the clock is free: it starts at midday on the market's first tick (`OpenMarket`, called by `FocusStock` before `TendMoth`), not when the borough was made, so the turns come 240 s and 480 s after the opening however long the city took to load. The clock is wall time (`FPlatformTime`), so a pause or a menu does not stop it. When the phase turns, the three charter parcels retire and build again with the new stock, cart and canopy; nothing else in the city, and no story time or save, is touched. The opening and each turn log a whole line, `MOTH market Midday`, `MOTH market Evening`, `MOTH market Morning` (`MarketName` now gives the phase as `-MarketPhase` spells it, so the brine valve, helper, greeting and `BENCH complete` lines say `phase Morning` where they said `phase Morning deliveries`). Each turn then logs `MOTH market retire X,Y built|absent` for each of the three charter keys and `MOTH market rebuilt N evicted M`, the blocks the street stream built and dropped while it put them back. In the morning the parcels stack behind full trays, the cart carries two ice blocks and Orso weighs and wraps. At midday he trades, serves and greets. In the evening one fish is left, salt is heaped in the empty trays, the vendor-side bolt is rolled onto the ridge, the cart is gone and he closes up.

Orso also carries a line no other fish house does: split, pressed salt cod, laid flat at the front of the centre tray below the upright fish. It is procedural (a thin skin-side slab with a pale kite-shaped top, 14 triangles each, no casting), three in the morning, two at midday and the last one in the evening, so it runs down with the rest of the stock. It is there so that his trays never repeat another salt-fish house's plan: without it his midday trays (three fish) matched plan row 11 and his evening trays (salt, fish, salt) matched row 6, which the fish trade's order 6 shows on parcel (-12,3) if that parcel's Salt gives the trade a third permit. With it, his centre tray holds fish and salt cod in every phase, which no row of the twelve plans holds. Not verified: the slabs have not been built or seen in Unreal; whether they clear the S02 casting's footprint in the centre tray and read at the counter camera rests on the next run and stills; the face counts in the table below were recorded before the brine and salt decals, the trade-link pieces and the salt cod, so they are not current; by count the salt cod alone adds 42, 28 and 14 faces in the morning, midday and evening over a run of the same phase without it, and leaves the castings at 4, 4 and 2. The formal gate (round 3) still reports EN-07 as UNKNOWN with the Moth evening clash, because its model of the Moth goods (`moth_plans()`) is fixed in the gate and reads only the shared salt-fish branch, not the Moth-only tail where the salt cod is drawn; the gate needs re-deriving before it can confirm this.

| Check (editor launcher, 1280 × 720) | Morning | Midday | Evening |
| --- | ---: | ---: | ---: |
| Dressing faces added at LOD 2 | 9,446 | 9,218 | 8,624 |
| Castings at the pitch (50,000 triangles each) | 4 | 4 | 2 |
| Added triangles at LOD 2, dressing and the one added casting | 59,446 | 59,218 | 58,624 |
| Counters, walk samples, dockets, tap | 34 / 1,972 / 4 / pass | same | same |
| Skin and garment uses at the counter camera | 29 / 29 full | 29 / 29 full | 29 / 29 full |
| Counter camera, Control against Live, mean RGB | 33.1 | 32.9 | 32.2 |
| Orso at the forced cut | greeting 9.01 s | greeting 9.01 s | greeting 9.01 s |

Not verified: the day clock turning during play (only the command-line phases were captured; the market-day run below is built for it but has not been run), the cart from a close camera, the packaged game. Still below the brief: no clockwork helper beyond the brine drum, no sound for the helper or the cart, and stains that are flat tiles rather than decals.

### Permanent vendors

The other fifteen pitches on the main parcel have a proprietor each, at background tier, in `Vendors.inl`. The two fitted street rigs alternate by lease: Sef Linn's gait body with his boots, breeches, jacket, belt and silk, and Mara's body, each with its existing idle, standing 1.02 m behind the counter facing the street. Each is named from the sign. At the counter, the vendor turns to the player at 140 degrees a second and turns back when the player leaves. Orso stays the one unique face. The cost against the 2.4M-triangle district review threshold is in the table below. No new sculpts, no new textures.

| Cost (editor launcher) | Figure |
| --- | ---: |
| Vendors seated | 15 (7 Sef, 8 Mara) |
| Mesh LODs carried by the assets | 1 each, so the forced background LOD is the full mesh |
| Triangles, Sef with clothes / Mara | 324,776 / 239,316 |
| Triangles, all fifteen | 4,187,960, above the 2.4M district review threshold |
| Distinct texture maps, all vendors | 24, 2K and 4K cloth plus 32×32 skin stubs |
| Resident texture memory at the counter | 14.2 MB (84.3 MB at the full chain) |
| Counter stock residency with the vendors present | 36 / 36 at 2K 12/12 after the tier change; one run at 9/12 before it |

Not verified: how the two faces read at gameplay distance across fifteen counters, the packaged game. Still below the brief: two faces repeated across fifteen leases, no distinct inventory layouts or relationships between trades, the same idle for every Sef and every Mara, and no background crowd upgrade.

### Vendor LODs

Both street rigs carried a single LOD, so the first vendor pass drew 4,187,960 triangles. [`Tools/vendor_lods.py`](../Tools/vendor_lods.py), run through `Tools/VendorLods.ps1`, now adds two reduction LODs to `SK_EX_Sef`, his five garments and `SK_EX_Mara` with Unreal's skeletal reduction: LOD0 untouched, LOD1 asked for 35% of the triangles and LOD2 for 12%, the head, neck and hands weighted to survive, screen sizes 0.26 and 0.10 so a vendor behind a counter sits on LOD1 from about 6 m and on LOD2 from about 15 m at 1280 × 720. The settings live in a `LS_Vendors` asset beside the meshes. Content is not in the repository; the script, [the record](Spindle/VendorLods.json) and [the measurements](Spindle/VendorPerf.json) are. Vendors no longer force a LOD; screen size picks it.

| Measure | Before LODs | After, screen-size LODs |
| --- | ---: | ---: |
| Vertices, Sef body / Mara body (LOD0 → LOD1 → LOD2) | 115,698 / 180,335 | 49,355 → 31,120 / 91,125 → 50,477 |
| Fifteen vendors at LOD0 / LOD1 / LOD2 | 4,187,960 / same / same | 4,187,960 / 1,453,386 / 490,547 |
| Frame time at the Moth camera, mean / p95 | 5.96 / 7.72 ms | 5.58 / 6.87 ms |
| Frame time at the market centre, mean / p95 | 5.47 / 6.45 ms | 5.64 / 6.97 ms |
| Exchange gallery, Sef and Mara at LOD0, 7 matched frames | — | mean RGB difference ≤ 0.027 |

Not verified: LOD1 and LOD2 faces and hands under a close inspection camera (judged from the 6 m stall view only), the packaged game. The reducer kept more vertices than asked at LOD2 (about 27%, not 12%); a stricter pass is possible if the silhouette holds.

### The skyline

Every tall lot (17 floors and more) now belongs to one of four tower trades, chosen by its seed in [`BoroughTowers.inl`](../Source/Torrid/BoroughTowers.inl) and read by the façade generator for massing, window rhythm and crown. **Condensers** step three times to a slender top where a stem tank sits under a ring of green ceramic lobes that catch the night dew; their windows are paired narrow slots. **Pressure heads** make one high setback to a shaft that carries a riveted drum on four raking struts with its standpipe down the middle and a pale gauge on the drum; their windows come in porthole bands every third floor. **Salt and grain stores** rise as one solid mass with blank banded walls, a long stepped ridge, ventilator cowls and a hoist arm over the street with its loading door. **Bell houses** keep a light top under an open cage with the ration bell, a pyramid cap, the municipal red cloth down the front and the pale dial beneath. Each crown keeps a silhouette at the far tier and adds pieces only when near. `-PlainTowers` restores the old roofs for a matched control; the Windows test now adds a fourteenth camera, the Tram 02 approach along the row from the tram side with the towers behind the canopies; in this pass a passer-by stands in its foreground and the crowns touch the frame edge, so the row view is the better read until the camera is raised.

| Measure | Figure |
| --- | ---: |
| Arrival geometry at the fish stall, old roofs (-PlainTowers) | 6,405,807 faces |
| Arrival geometry with the tower families | 6,412,346 faces |
| Increase | 0.102% (limit 3%) |
| Tiers after (near / mid / far) | 6235633 / 127772 / 48941 |
| Control vs Live mean RGB, Tram approach / Row / Stall / Overhead | 5.833 / 4.188 / 2.171 / 0.093 |

Not verified: the families from street level inside the tower districts themselves, night, the packaged game. Still below the brief: the lower floors of the towers are unchanged, the hoist and the bell do not move, the red cloth does not hang or stir, and the four crowns are the same four everywhere a seed lands on them.

### The benchmark

[Open the benchmark page](../Previews/Studio/Benchmark.html) · Release [spindle-1](https://github.com/dylandlr/torrid/releases/tag/spindle-1): [OldChimes-Morning.mp4](https://github.com/dylandlr/torrid/releases/download/spindle-1/OldChimes-Morning.mp4) · [OldChimes-Midday.mp4](https://github.com/dylandlr/torrid/releases/download/spindle-1/OldChimes-Midday.mp4) · [OldChimes-Evening.mp4](https://github.com/dylandlr/torrid/releases/download/spindle-1/OldChimes-Evening.mp4) · [SHA256SUMS](https://github.com/dylandlr/torrid/releases/download/spindle-1/SHA256SUMS.txt)

`-SpindleCheck -SpindleBench` runs a continuous five-minute route in [`Benchmark.inl`](../Source/Torrid/Benchmark.inl): the Tram 02 landing, the market row, Orso's counter, the ice cart, the pear house, the pottery, the instrument makers, a public tap and the skyline, with a four-and-a-half-second move between stops and a slow drift at each hold. At each counter it reads the docket; at the tap it works the valve. [`Tools/moth_bench.py`](../Tools/moth_bench.py) films the route at twelve frames a second from the editor launcher, pipes the frames straight into the encoder and keeps one still per stop. Each stop logs whether the standing spot is walkable and the counter solid, whether the prompt reaches the right trade, the receipts held, the resident texture uses in view, any engine fallback material, and the wall-clock frame time while the camera holds. The films are published in the GitHub release `spindle-1` (links below) with their SHA-256 manifest ([Films.json](Spindle/Films.json)); the stills, the per-stop records and the mixer readings are in `Docs/Spindle/Bench*.json`. The main-submix meter reads about 0.12 to 0.13 RMS at every stop in every phase: the street score dominates the level, so the meter proves the mix is live under the loops rather than isolating them.

**The delivery in the Morning film.** Until now the Morning film never showed the delivery. She was seated when the Moth block was built, just before the bench's first frame (the round 5 log seats her 0.9 s before `BENCH arrive 0`, 16.7 s after the market's clock began, with the market loops), and her round of about 59 s at the documented pace was over before the bench reached the ice cart at 98 s of film, about 138 s into the run: the round 5 bench logged her stages at 21.3, 22.8, 24.9, 35.9 and 38.0 s after seating, and the combined-tip bench logged her leaving before the Ice cart stop. The stops and their order are unchanged (3600 frames at 12 a second, nine stops, the Ice cart stop from 98 to 122 s of film). Instead a Morning bench now holds her seating, on the bench only. At its first frame it retires her seating, since in every Morning log so far she is already seated by then, sets the porter's own no-seat guard (`PorterFailed`, which `SeatPorter` reads first, so nothing of hers is built or drawn) and logs `BENCH porter seating held (bench only, her earlier seating retired) ...`. Her cart's loop, mounted with that first seating, stays in the market loops, silent (it sounds only while she hauls) and no longer on a cart, until the release. It clears the guard once the duck reading at Orso's counter has ended and the Ice cart stop is at most 9 s of film ahead (`BenchPorterLead`), or when that stop begins if neither has happened, and logs `BENCH porter seating released (bench only) at frame <F>, <T> s into the film and <S> s before the Ice cart stop`. She is then seated by her own rule (her seat and her first pose clear of everyone), and her schedule, her holds and her clock run as in play; nothing moves her. Her cart is built only when she is seated, and `MountMarketAudio` starts the cart's loop only when a cart exists, so at the release the bench retires the market loops and they mount again with her cart: a Morning log lists the `MARKET audio start` lines twice, the second time at her seating, and every loop restarts there, about 8 s before Orso's counter stop ends. That stop's `BENCH mixer 2` reading, which resumes after the duck reading, takes in the restart and her cart's loop, 17 to 27 m off, while she hauls. Normal play is unchanged: the bench is the only code that sets or clears the guard, and only in a Morning bench. The Ice cart stop's eye now stands further out on the street side of the row end (−2.6, −3.8, 1.62 m up, from −2.2, −2.9) with a 70° field of view (from 62°), still aimed at the cart's parking place. By the code's geometry (the 70° taken as the horizontal field of view) the view then reaches from her walk about 5 m west of the parking place (8.2 m west of the pitch centre, so roughly the last 4.5 s of her haul) to the counter's west end, with the set-down ice (−1.25, 0.3) 3 to 5° inside the edge past the hold's 2.5° drift; before, the set-down ice was about 4° outside the frame. Orso himself stays just outside the frame on the counter side; her stand at the counter, where she sets the ice down, is inside it. After the release the bench logs `BENCH porter stage <N> at frame <F> in stop <I> <name>` for each stage it sees (stage −1 marked `(left)` when she goes), and at the end of the Ice cart stop `BENCH porter delivery framed 1: set down in stop 3 Ice cart at <T> s of film, the camera settled at 102.5 s, stage <N> at its end`, or a warning `BENCH porter delivery framed 0: ...` when the ice was not set down during that stop after the camera had settled there (at frames slower than about 150 ms she could set it down while the camera is still moving). `Tools/moth_bench.py` keeps those lines in the record as `porter`. Predicted, at the last Morning record's frame times and with no holds: the release at about 89.8 s of film, her haul ending at 106.6 s (the camera has settled at 102.5 s), the ice set down at 109.3 s, the beat to 117.8 s, back at the cart at 119.4 s and walking out until the stop ends at 122 s; she leaves at about 136 s, during the pear house stop. The stop's still, taken 3 s before its end, would show her walking back from the cart. The timing hangs on wall-clock frame times, since her clock is wall time and the stops are film time: with frames faster than about 80 ms the duck reading and the stop are shorter in wall time, and the set-down falls after the stop ends, which the `framed 0` warning reports. Her line and his now play about 5 m from the Ice cart stop's standing spot (18.7 m in the current BenchMorning.json), so that stop's mixer reading takes them in. Not verified: none of this has been built or run; no frame of the new view has been looked at, and whether anything stands between the new eye and the counter is not known.

The film SHA requirement needs new films from the PC. The release `spindle-1` cannot be fixed by editing records: a published release's films do not change, and the canonical `Bench*.json` `filmSha` values already disagreed with Films.json for `spindle-1` in the history. So the three phases are filmed again on a build of the commit that holds this change and published as a new release. Each phase goes in its own run folder, with its outputs committed before the next phase runs: a bench writes the tracked `Bench<Phase>.json` and stills, so a second bench in the same uncommitted tree starts dirty, and a run folder with any dirty invocation is never bound. `Tools/moth_films_manifest.py` takes `--release=<name>` for that and writes Films.json and `SHA256SUMS.txt` from the films themselves; `Tools/moth_release.py <name>` publishes them, downloads each one back, checks its digest and writes Release.json. Neither Films.json, Release.json nor any `filmSha` is ever written by hand. The links at the top of this section name `spindle-1` until that release exists.

| Phase | Stop | Stand | Counter | Prompt | Receipts | Maps resident | Vendor maps | Fallback | Capture ms mean / p95 |
| --- | --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| Morning deliveries | Tram 02 approach | pass | pass | pass | 0 | 9 / 9 | 3 / 12 | 0 | 113.7 / 102.2 |
| Morning deliveries | Market row | pass | pass | pass | 0 | 21 / 21 | 6 / 12 | 0 | 98.3 / 103.1 |
| Morning deliveries | Orso's counter | pass | pass | pass | 1 | 50 / 50 | 6 / 12 | 0 | 97.5 / 103.8 |
| Morning deliveries | Ice cart | pass | pass | pass | 1 | 15 / 15 | 0 / 0 | 0 | 96.9 / 102.8 |
| Morning deliveries | Pear house | pass | pass | pass | 2 | 30 / 30 | 12 / 24 | 0 | 98.0 / 103.9 |
| Morning deliveries | Pottery | pass | pass | pass | 3 | 18 / 18 | 12 / 24 | 0 | 98.5 / 103.5 |
| Morning deliveries | Instruments | pass | pass | pass | 4 | 18 / 18 | 9 / 21 | 0 | 98.0 / 103.5 |
| Morning deliveries | Public tap | pass | pass | pass | 4 | 0 / 0 | 0 / 0 | 0 | 92.8 / 97.6 |
| Morning deliveries | Skyline | fail | pass | pass | 4 | 0 / 0 | 0 / 0 | 0 | 88.5 / 94.6 |
| Midday trade | Tram 02 approach | pass | pass | pass | 0 | 9 / 9 | 3 / 12 | 0 | 128.7 / 122.8 |
| Midday trade | Market row | pass | pass | pass | 0 | 21 / 21 | 6 / 12 | 0 | 101.0 / 112.1 |
| Midday trade | Orso's counter | pass | pass | pass | 1 | 50 / 50 | 6 / 12 | 0 | 98.6 / 103.2 |
| Midday trade | Ice cart | pass | pass | pass | 1 | 15 / 15 | 0 / 0 | 0 | 98.5 / 102.6 |
| Midday trade | Pear house | pass | pass | pass | 2 | 30 / 30 | 12 / 24 | 0 | 98.8 / 103.3 |
| Midday trade | Pottery | pass | pass | pass | 3 | 18 / 18 | 12 / 24 | 0 | 99.4 / 103.7 |
| Midday trade | Instruments | pass | pass | pass | 4 | 18 / 18 | 9 / 21 | 0 | 99.9 / 105.7 |
| Midday trade | Public tap | pass | pass | pass | 4 | 0 / 0 | 0 / 0 | 0 | 102.7 / 135.3 |
| Midday trade | Skyline | fail | pass | pass | 4 | 0 / 0 | 0 / 0 | 0 | 91.4 / 102.2 |
| Evening cleanup, night | Tram 02 approach | pass | pass | pass | 0 | 9 / 9 | 3 / 12 | 0 | 111.6 / 99.1 |
| Evening cleanup, night | Market row | pass | pass | pass | 0 | 15 / 15 | 6 / 12 | 0 | 99.7 / 104.5 |
| Evening cleanup, night | Orso's counter | pass | pass | pass | 1 | 44 / 44 | 6 / 12 | 0 | 100.1 / 105.3 |
| Evening cleanup, night | Ice cart | pass | pass | pass | 1 | 9 / 9 | 0 / 0 | 0 | 98.1 / 104.7 |
| Evening cleanup, night | Pear house | pass | pass | pass | 2 | 24 / 24 | 12 / 24 | 0 | 97.2 / 102.5 |
| Evening cleanup, night | Pottery | pass | pass | pass | 3 | 18 / 18 | 12 / 24 | 0 | 97.8 / 103.0 |
| Evening cleanup, night | Instruments | pass | pass | pass | 4 | 18 / 18 | 9 / 21 | 0 | 98.2 / 103.3 |
| Evening cleanup, night | Public tap | pass | pass | pass | 4 | 0 / 0 | 0 / 0 | 0 | 92.9 / 98.7 |
| Evening cleanup, night | Skyline | fail | pass | pass | 4 | 0 / 0 | 0 / 0 | 0 | 88.5 / 95.6 |

`Tools/restore_runtime.py --verify` now stops at `SK_EX_Mara.uasset`: the vendor LOD pass rewrote the two street rigs and Sef's garments, which the runtime release tracks, so a fresh checkout must restore the runtime archives and then run `Tools/VendorLods.ps1` again, or the next runtime release must carry the LOD-bearing assets. Not verified: a true save reload (the visitor keeps dockets for the visit by design), controller input, the day clock turning during the film (each phase was fixed by switch), sustained frame rate outside the offscreen capture, sound. Night now falls with the evening phase, or at any phase with `-MarketNight`: the sun sits at a dusk angle and dims with the sky and the fog, the ambient falls, the exposure opens two stops and every city lantern goes from 18 to 44 candelas; the evening film, stills and numbers above predate this change and are daylit, and no night run has been filmed yet. Still below the brief: vendor faces from only two sculpts (the two cast faces plus eight heads deformed from them in `Tools/vendor_heads.py`, so at most ten faces for fifteen vendors), towers whose lower floors repeat, no audio on the route.

### The ice porter and the tally

Each morning **Wes Claywyn**, named from the register and not from any sign, hauls the hand cart in along the vendor walk from the western end of the row at the pace of Mara's hurry (1.11 m/s), parks it at the row end, carries a block to Orso's counter, shares a beat with him (his reel cuts to the greeting while she stands there), sets the block down by the refuse side of the counter and goes back the way she came. The cart is a moving piece now ([`Porter.inl`](../Source/Torrid/Porter.inl)): walked in each morning, parked through midday with its own collision block over its whole footprint, gone by evening, and shown only where nobody stands. Every walk position she uses is checked against the same rule as the residents when she is seated; the count is logged.

At the Moth counter the docket key reads a fifth item once the docket is held: Orso's ice tally, paid for 240 litres against the porter's chit for 240 and a drum that took 190. It does not count towards the four trades; when the deduction fires it adds one line about the fifty litres that went up the same hill. The test reads the Moth counter twice and sees the tally exactly once.

The porter's morning is a fixed schedule in `TendPorter`, timed from when she is seated, less any time she has held for someone in her path. In play she is seated as soon as the Moth block is built; on the Morning bench the bench holds her seating until shortly before the Ice cart stop (see the benchmark below), and her schedule then runs from that seating as in play. The positions are pitch-local metres along the row and across it (the counter is at 0, the walk at 2.47). The end times use the documented pace of 1.11 m/s; the code takes her speed from the length of Mara's hurry clip (1.0028 m a cycle). The second table is a prediction, not a measurement: the second of the Morning film at which each stage would end with no holds, if the bench releases her seating as the duck reading at Orso's counter ends (film 89.8 s at that stop's 103.8 ms frames) and the stops keep the frame times of the last Morning bench record (Orso's counter 103.8 ms, Ice cart 108.7 ms, pear house 104.5 ms).

| Stage | What the code does | Position | Clip | Stage ends at | At 1.11 m/s |
| --- | --- | --- | --- | --- | ---: |
| 0 | Hauls the cart in from the western end, the cart 1.25 m behind her | along −27 to −3.3, across 2.47 | hurry | Haul = (CartX − FarX) / v = 23.7 / v | 21.35 s |
| 1 | Parks the cart (it gains its collision block) and steps across to the counter side | along −3.3, across 2.47 to 1.95 | gesture | Haul + 1.5 s | 22.85 s |
| 2 | Carries the block to the counter | along −3.3 to −1.35, across 1.95 | hurry | + Carry, Carry = abs(CartX + 1.35) / v × 1.2 = 2.108 s | 24.96 s |
| 3 | The beat: the block is set down by the counter (−1.25, 0.3, 0.938 m up), the counter exchange plays and Orso cuts to the greeting | along −1.35, across 1.95 | gesture | + Beat, Beat = `ExchangeBeat()` = 11 s (`ExchangeHold`, both takes on disk) | 35.96 s |
| 4 | Walks back to the cart | along −1.35 to −3.3, across 1.95 | hurry | + Carry | 38.07 s |
| 5 | Walks back out to the west | along −3.3 to −27, across 1.95 to 2.47 over the first 1.5 s | hurry | + Haul | 59.42 s |
| 6 | Hidden; logs that she left | none | none | none | none |

On the Morning bench, predicted (not measured) with no holds, the stages would end at these seconds of film:

| Stage | Ends in the Morning film | During the stop |
| --- | ---: | --- |
| seated | 89.8 s | Orso's counter, as the duck reading ends |
| 0 | 106.6 s | Ice cart (the camera settles at 102.5 s) |
| 1 | 107.7 s | Ice cart |
| 2 | 109.3 s | Ice cart |
| 3 | 117.8 s | Ice cart (the ice is set down at 109.3 s) |
| 4 | 119.4 s | Ice cart |
| 5 | 136.3 s | pear house (the Ice cart stop ends at 122 s) |

The arithmetic at 1.11 m/s: Haul = 23.7 / 1.11 = 21.351 s and Carry = abs(−3.3 + 1.35) / 1.11 × 1.2 = 1.95 / 1.11 × 1.2 = 2.108 s. The stage ends are 21.351; 21.351 + 1.5 = 22.851; 22.851 + 2.108 = 24.959; 24.959 + 11 = 35.959; 35.959 + 2.108 = 38.068; 38.068 + 21.351 = 59.419, which the table rounds. The beat is `ExchangeBeat()`: the counter exchange's `ExchangeHold` of 11 s when both voice takes are on disk, and the old 4.5 s when either is missing. With 4.5 s the rows for stages 3 to 5 read 29.46, 31.57 and 52.92 s, as this table did before the exchange. The round 5 Morning bench on the PC (`Docs/Spindle/Logs/Round5/BenchMorning.log`, built at 9a9833f) logged stages 1 to 5 at 21.3, 22.8, 24.9, 35.9 and 38.0 s, so the beat ran 35.9 − 24.9 = 11.0 s. Each of those is the schedule time of the first frame at or past the stage end, to 0.1 s. At exactly 1.11 m/s stage 3 could not be logged before 24.96 s, so her pace there was a little faster than the 1.11 the seating line rounds to. A hurry clip of 0.900 s (1.0028 / 0.900 = 1.114 m/s) gives 21.27, 22.77, 24.87, 35.87 and 37.97 s and a stage 5 end of 59.24 s, which those lines fit; the clip's length is not logged.

Carry takes the distance from the cart to the counter as a magnitude, so every stage is positive and the stages run 0 to 6 in order. Earlier `Carry = (CartX + 1.35) / v × 1.2` was negative, so stages 2 and 4 were skipped, she jumped 1.95 m and then about 4.3 m, and `PorterBeat` was never cleared. Stage 5 now eases across from the counter line to the walk over 1.5 s instead of stepping 0.52 m sideways. The times above are worked out from the code; the real pace follows the hurry clip's length. Stage 0 and stage 6 log no `stage` line (she is seated in stage 0, and stage 6 logs that she left); the round 5 and combined-tip Morning benches logged stages 1 to 5 in order and her leaving. She takes at most one stage a tick: a frame longer than a stage (a hitch or a stall) starts her on the next stage from its beginning, and the time it skipped counts as held, so she never jumps over stage 1, where the cart parks, or stage 3, where the exchange starts and the block is set down. Such a frame logs `MOTH porter long frame skipped <S> s into stage <N>`, and the stage times then come later by S. Not verified: no run has logged that line.

Not verified: the porter in the packaged game, her LOD at distance, the tally in an active story save (the visitor holds it for the visit), and that neither she nor the cart she pulls ever passes through the player or shuts them in. What the code does: each frame she works out where her schedule would put her and takes that step only if it is clear. Her own step (`PorterBlocked`) is swept along its direction, with 0.45 m more ahead of it, against the player, every resident on the street and every vendor; if it would take her within 0.55 m of any of them, and nearer than she already is, she holds where she stands and her clock pauses. The same move is also swept for what moves with her (`PorterSweeps`): the cart she pulls in stage 0 (1.25 m behind her, turned across the walk; from `DrawCart`, its wheels reach 0.44 m either side of her line, its handles 1.515 m from its centre and its tailboard 0.775 m) and the ice block she carries in stages 0 to 2 (from `DrawIce` on her rig, 0.175 m either side and 0.21 to 0.47 m ahead of her, turning with her). The sweep turns her in place from the yaw she is drawn at to the new one, since a stage change turns her at once, and then moves her with 0.45 m more ahead, in samples 0.02 m and 2 degrees apart. If the cart or the ice would come within 0.35 m of the player or a resident, and nearer than it already is, she holds. That is 0.13 m more than the player's own 0.22 m padding, which covers the sampling. Both tests are one function now (`PorterBlocked`), which also says who holds her: the player is asked first, so a hold the player is part of is always the player's, then the vendors, then the residents in order. Vendors are left out of this sweep: along the row they stand 1.02 m in from their pitch's centre line, 1.45 m from her walk line where their pitch lines up with Orso's. A pitch can sit up to 0.7 m nearer her line than his, which puts its vendor 0.75 m from it: the cart's 0.44 m then passes them at about 0.3 m, outside the 0.22 m padding but inside the 0.35 m she keeps from the player. Adding vendors to the sweep would hold her for good beside such a pitch, since vendors never move. This applies to every moving stage in the direction she is actually going, including the stage 1 step across from the walk to the counter line, the turn at the start of it, and the eased return in stage 5. So a person in her way stops her and the cart about a metre short. One beside her path is passed no nearer than 0.55 m by her, and the cart and the ice stay outside the player's 0.22 m padding.

The cart is made hidden when the block is built and is shown only where nobody is. In the morning she is not seated (her clock does not start, and the cart and the ice are not shown) while the player or a resident stands within 0.6 m of her seat at the west end of the walk, or within 0.35 m of the cart or the ice in her first pose. If her rig fails to bind, the morning cart is never shown. At midday the cart is first shown when it parks. It parks only while the player stands at least 0.45 m from its whole footprint, handles included, which puts them outside its collision block. That block (`CartBox`) now covers the whole footprint, handles included, padded 0.22 m like every other solid, so a player can no longer walk through the parked handles. She holds before parking while the player stands that near. If they stay for 3 s, timed from when the cart's place was first not clear rather than from the start of the hold (which may have begun for a resident in her way), she leaves the cart unparked (shown, standing where she let go of it, passable), and it parks once they step away, even after she has gone. That release gives up only the parking, and her next step is checked like any other, so it never moves her into them.

The cart also never parks where its block would shut anyone in. The first time parking is asked about after a seating, `CartLeavesWay` lays a 5 cm grid 2.5 m round `CartBox` over the solids `Allowed()` reads. Every free cell next to the block must reach every other one without crossing it. Then any way that ran over the cart's place still runs round it, so the block cuts no space off. If that fails the cart stays unparked and passable for the phase, and a warning is logged. A throwaway Python check of the Moth stall's own solids (the counter, the four posts and the refuse basket, with or without a neighbouring stall 7 m west, set up to 0.7 m either way across the row) found every way left open. But some of the ways round the block are narrow. Between the block and the west end of the counter, the ways out are the 0.1 m gaps between the block and the two west posts and the 0.2 m strip between the counter and the street-side post. Those are gaps for the player's point between padded solids: 0.54 m and 0.65 m between the real faces. Before the block covered the handles, that spot had an open way out to the street. The player moves in steps of up to 0.12 m and slides only along the world's axes, so a gap that narrow may be hard to find. So the same pass also marks, with the block and without it, every cell that reaches the edge of the grid by gaps of at least 0.24 m (0.68 m between real faces). The cart does not park, and she holds before parking as she does for the footprint, while the player stands where such a way out existed without the block but not with it (`CartFreesPlayer`). For the Moth stall that is the space between the block and the counter's west end. They can still walk in there after it has parked, by the narrow gaps they came in by. Not checked: the block's other solids in the game, and how the player's movement copes with those gaps. Neither the porter nor the moving cart has collision, so neither can pin the player. Only the parked block is solid.

She has no way around anyone: she waits for as long as someone stands in her way, and the stage times in the table above then come later by the time held. With no one in her way she never holds and the table is unchanged.

Residents give way to her instead of making her wait. The round 5 sweep holds her for residents near the cart and the ice as well as for the player, and the round 5 Morning bench showed what that costs: 3 holds for 11.0 s in all, one of them 9.2 s during stage 1 (the step across from the walk to the counter line, as the cart parks), against one hold of 0.5 s on the combined tip. The player was at the bench's first stop then, about 20 m away, so residents held her. Now each frame `PorterInWay` runs the same two tests against every resident with the sweep reaching 2 m past her step instead of 0.45 m, and marks anyone she brushes (the overlap rule below) and the resident she is holding for, so one who stopped just outside the 2 m sweep (it is sampled at other points than the hold's) still steps on rather than holding her while they stand. From 3 m before the end of her haul until the cart parks it also marks anyone within 0.45 m of the cart's parking place. `StepAside` then moves each marked resident at 1 m/s: across the line she is walking and away from it (straight away from her when she has no line), or along the row away from the parking place, to at most 1.4 m off their own route. One within 0.25 m of her line who cannot step to their side steps to the other. They never step into a solid `Allowed()` reads, nor nearer the player once within 0.6 m of them. They go back to their route at the same pace once the way back is 1.5 m from her and 1 m from the cart and the ice, and not into a solid unless they already stand in one. So a resident who has stepped away from the parking place does not step back into the parked cart. Only the steps aside and back are checked, not their route: a resident whose route runs through the cart's place still walks through the parked cart, offset or not, as residents always have. `MetroWalker` moves the resident's whole leg with them, route and steps, so their feet stay under them, but a resident who steps aside while walking slides sideways rather than taking side steps. Service attendants (`ServePerson`) walk their lanes beside their machines and do not step aside: they still only hold her. The player rule is unchanged: the same tests, the same distances, and the player is never moved.

She still holds for a resident who cannot step aside (a solid on both sides, or 1.4 m not enough), as before. The hold sweep reaches 0.45 m past her step and the give-way sweep 2 m, so a resident who can step aside is moving from about a metre before she would hold for them. One coming straight at her along her line closes at about 2.3 m/s, so she can still hold for a fraction of a second while they finish stepping aside. None of this has been run: the pace and these numbers come from reading the code.

A morning run logs `MOTH porter held by <holder> at stage <N> for <S> s` for each stretch of a hold with one holder, when the holder changes or the hold ends, so a hold's lines add up to the time it put on her clock. The holder is `player` (her step or what moves with her comes too near them, or they stand by the cart's parking place), `vendor <i>` (the index in `Vendors`) or `resident <i> <name>` (the resident's index and the name from their round, spaces made underscores, `Pil<i>` without one). N is the stage she holds in, and S has two decimals. Then, as before, `MOTH porter waits N held S s` when the hold ends. Its held total also takes in the time a long frame skipped (the `long frame skipped` lines above), which no `held by` line names. On leaving it logs `... overlaps K residents R`: the frames, held or not, in which the player (K) or a resident (R) stood within 0.45 m of her, or within 0.22 m of the ice she carries or of the cart wherever it is shown. A resident who walks into her from behind, or into the parked cart, still counts in R. A player who walks into her, or into the cart while it rolls or stands unparked, counts in K. Each engine frame counts once (`GFrameCounter`): `TendMoth` runs more than once in some frames (`Stream(true)` calls `FocusStock(true)` on top of the tick's own, and the spindle check's greeting test calls it twice), and before this each call counted the frame again, so K and R could count one frame two or three times. Her clock, the `held by` times and the residents' steps aside need no such guard, since each moves on by the wall-clock time since its last call, and a second call in one frame adds only the moments between the two. The line is written only when she leaves, so a reseating (the block leaving LOD 2, or the phase turning) drops an unfinished walk's count. None of this has been run. The only check is a throwaway Python re-implementation of the rule (not kept in the repository). It used her path from the code's own schedule at 0.3, 1.11 and 3.34 m/s and 20 and 60 frames a second, with a player standing still at every point of a 5 cm grid over the walk, the cart's places and the counter side. It found no approach closer than 0.55 m by her and none closer than 0.34 m by the cart or the ice (sampled between frames, turns included, against the 0.22 m padding). It found no parking nearer than 0.45 m, and no seating or midday showing onto the player. A moving player, and residents, were not modelled. Still below the brief: the cart has no suspension or wheel turn.

#### The scripted block test

`-SpindleCheck -PorterBlockTest[=list] -MarketPhase=Morning` ([`PorterBlock.inl`](../Source/Torrid/PorterBlock.inl)) stands the player still at each point of a list and lets her run her morning. The list is comma separated: `X:Y` in pitch-local metres on the Moth pitch (along the row, across it, the same frame as her own `FarX` and `WalkY`), `Known` (the default: the eight still-player points the gate has named, (-15.15, 3.1), (-3.65, -1.25), (-3.3, 3.1), (-3.3, 1.85), (-3.334, 1.54), (-26.45, 2.2), (-28.25, 2.47) and (-10, 2.47)), `Grid` (0.25 m over the walk band, X -29.5 to -0.5 by Y 1.25 to 3.5: 1,170 points) or `Grid:X0:X1:Y0:Y1:Step`. `-PorterBlockFrom=N -PorterBlockCount=M` runs a piece of a list, `-PorterBlockTimeout=` (240 s) and `-PorterBlockStuck=` (30 s) bound each point. For each point the Moth block is retired and built again, as the phase turn does, so every point is a fresh morning with no parked cart; the player is put at the point before she is seated. Each frame the test tends the market and records the nearest her centre (swept along her step), the ice she carries and the cart she pulls (swept through poses 0.02 m and 2 degrees apart) come to the player, and fails the run if anything moves the player. A point ends when she has left and the cart has parked (or two seconds after she left), when she has held without a break for the stuck time, when her seat stays taken that long, or at the timeout. It logs `PORTERBLOCK point i=.. x=.. y=.. stand seated stage waits held left parked end body cart ice overlaps residents secs`, with her own overlap count, and her own leave line when she left. Then, with the cart where it ended, it searches 0.1 m steps along the world's axes that `Allowed()` lets the player take (as `Step` slides) to the edge of a window 6 m round the point and the cart's parked place, and walks the player out by `Step` itself to the nearest edge cell of each side reached (`PORTERBLOCK exit`). `PORTERBLOCK trap` compares the sides reached at the start of the morning with those at the end: a point is trapped when some side was reachable and none is. [`Tools/porter_block.py`](../Tools/porter_block.py) runs it from the editor launcher or a packaged edition, parses every `PORTERBLOCK` line strictly (fixed keys in a fixed order) and writes `Docs/Spindle/Logs/<Run>/PorterBlock.json` beside the log, with each point's verdicts against her 0.45 m overlap radius and the player's 0.22 m padding. The game logs the commit it was built from (`sha=` on the begin line, from a header `Torrid.Build.cs` writes from git); the driver records the tree it ran on and whether they match.

What it does not cover: a moving player, a resident in her way (residents are counted, not placed), the evening and midday cart, and the narrow gaps the player's movement may find hard to use (the search takes any 0.1 m step `Allowed()` accepts). A still player on her line holds her for good, so such a point ends stuck and only the part of the walk before the hold is tested; the grid's points on or close beside her line end that way. The search for the ways out at the start of a morning runs in the frame she is seated, so her first step spans the time it takes (her hold and the test's distances are both swept over a step of any length). At about a minute a point, the whole grid takes most of a day and is meant to be run in pieces. None of it has been compiled or run yet.

#### The market-day run

`-SpindleCheck -MarketDayTest [-MarketDaySeconds=600]`, with no `-MarketPhase` ([`MarketDay.inl`](../Source/Torrid/MarketDay.inl)), is the unswitched day CH-11 and SY-06 ask for. The player rides to Old Chimes and is put on the Tram 02 approach (`TramApproach`), sixteen metres up the row from Orso's counter: near enough that the charter blocks stay at full detail and he stays seated, too far from any counter for anyone to be his customer. They stand still there on the free clock until the given time (at least 500 s, 600 by default) after the market opened, through both turns. The run fails (`MARKETDAY fail <why>`) if the clock is fixed, the world pauses, the Moth pitch is lost or anything moves the player. A pause or a menu would stop the walking page's tick and the test with it, so the longest wall-clock gap between its frames is logged. Its lines are `MARKETDAY <kind> key=value ...` with fixed keys in a fixed order: `begin` (the build's commit, the time asked for, the clock, whether unattended), `stand`, `turn` (the phase, seconds since the opening, and the story's marks and harbour clock just before and after the frame of the turn, and the checkpoints written so far), `work` (each cut of Orso's reel: the segment it had reached, the action it was cut to, and whether for a customer), `phase` (for the phase just ended, the picks per action 0 to 4, the greetings and the rigs seated again) and `complete`. Orso's reel is cut only in `TendMoth`; the test sees a cut as a change of the reel's position across one `FocusStock`, so the picks logged for a phase are the actions his routine drew on, without the test touching `TendMoth`. Checkpoints are counted from the pawn's `SaveFlash`, which each one sets to 2. The run is unattended, so the evening stays daylit (`NightLight`).

[`Tools/market_day.py`](../Tools/market_day.py) runs it from the editor launcher (or `--windows=<Edition>` for a packaged edition), with `-DisablePlugins=XInputDevice,ModelContextProtocol` like the other runners and no fixed timestep, since the day runs on the wall clock. It refuses to start on a dirty tree, with files under `Source/` or `Config/` that git does not track, or with a game input whose bytes on disk are not its bytes at `HEAD` (a checkout made with `core.autocrlf=true`, which `git status` reads as clean), since such a run could not be bound to its commit. It parses every `MARKETDAY` and `MOTH market` line strictly and checks: the command line is logged and holds no `-MarketPhase` or `-MarketNight`; the day opens at midday and turns to evening and to morning, each `MOTH market <phase>` line engine-stamped at least 239 s after the one before, and each turn less than 2 s after 240 s and 480 s from the opening; at each turn exactly the three charter keys are retired, all built, and the stream builds three and drops none; Orso's picks in each phase come only from that phase's row of `TendMoth`'s `Work` table, read from `Moth.inl`, and the set differs from the phase before; the marks and harbour clock are unchanged across each turn, no checkpoint is written and no `.sav` file under `Saved/SaveGames` or the run's user folder changes; the frame gap is within `--gap` (10 s); the game exits cleanly, logs no errors and was built from `HEAD` (the `begin` line's commit). It writes `Docs/Spindle/Logs/<Run>/MarketDay.log` and `MarketDay.json` (every check with its result, the turns, retires and picks) and `run.json`, with the binding fields below. Not run yet: no market-day log exists.

### Decals and the approach camera

The brine rings and salt crust are projected decals now: two 2K masks drawn locally by [`Tools/moth_masks.py`](../Tools/moth_masks.py) (ring and spill noise, crust speckle), imported and built into `M_Brine_Decal` and `M_Salt_Decal` by [`Tools/moth_decals.py`](../Tools/moth_decals.py) as deferred decals with a mask-driven opacity, a dark wet colour at low roughness and a pale dry one at high roughness. Four decal components cover the counter top and the paving behind it, with no triangles added. The Tram 02 approach camera stands 4.2 m up with a 13-degree pitch, so the crowns clear the frame and no passer-by fills the foreground.

The four decals as `DressDecals` lays them, in pitch-local metres (the counter top is 0.938 m up):

| Decal | Material | Centre (along, across, height) | Footprint | Projection depth | Yaw | Sort order |
| --- | --- | --- | --- | ---: | ---: | ---: |
| Counter, brine | `M_Brine_Decal` | 0, 0, 0.958 | 2.5 × 1.02 m | 0.2 m | 0° | 10 |
| Counter, salt | `M_Salt_Decal` | 0, 0.02, 0.958 | 2.5 × 1.02 m | 0.2 m | 180° | 11 |
| Paving, brine | `M_Brine_Decal` | 0.3, 0.95, 0.19 | 1.7 × 0.8 m | 0.1 m | 37° | 10 |
| Paving, salt | `M_Salt_Decal` | −0.2, 1.05, 0.19 | 3.2 × 0.6 m | 0.1 m | 205° | 11 |

Each one fades out below a screen size of 0.002 and is removed with the Moth block in `RetireMoth`. If either material fails to load, no decal is placed and `MOTH decals missing` is logged.

Not verified: decals under the night sun, decal cost on the GPU (not measured), the packaged game. Still below the brief: the masks are procedural noise, not photographed salt; one ring pattern repeats on counter and paving.

### Route audio

The Old Chimes market plays installed ElevenLabs masters, never regenerated, and one loop made in code (the helper's, below) as looping emitters through the game's own spatial path from the spatial-audio pass: `UTideAudio::LoopOn`, a small public entry added for this, makes a mono point-source loop on a component and sends it through `Emit`, so each loop takes the machine attenuation space (inner and outer radii, the custom falloff, the low-pass with distance, occlusion traces on the visibility channel and the reverb send) or the wide passing space for the bed. The porters' works sit on the ice cart and sound while it rolls, and the still-hour bed sits over the counter; the trade, wind, sweep and dew loops are masters too. The brine helper's drum has a loop of its own, `HelperDrum`, which sounds only while the drum turns on its schedule (below). Old Chimes has its own reverb room, a sixth area in the location table (cloth canopies over stone paving, 0.94 s decay) that the visitor enters inside the charter parcels and leaves beyond them; the street room returns outside. The tap keeps its existing cue. [`MarketAudio.inl`](../Source/Torrid/MarketAudio.inl) holds the market side; the engine side is in `TideAudio.cpp`.

**The helper's own sound.** Until this pass the helper played `WorksMole`, the mole's gear rasp and regulator hum. Service job 3 (the mole automaton in `ServiceRun.inl`) cues the same master, so the helper had no sound of its own. No installed master is free: every non-dialogue clip listed in `Assets.json` is already played by some system. The helper's loop is therefore made in code, from no master and with no paid generation. `UTideAudio::MakeBrineDrum` builds it once (`TidePcm::BrineDrum`, about 50 ms of work) and keeps it in the clip cache under the name `MarketAudio.inl` passes. `LoopOn` then plays it on the same spatial machine path as the other loops, at the same .58 level. No other code names it. The loop is one turn of the salt drum (two turns of the 12-tooth pinion) at the morning's shaft speed, on `TurnHelper`'s law (1.15 rad/s, 26 % faster and slower as the load comes round), so it lasts 11.3 s. In it the 24 wheel teeth tick (lower at the four spokes), the eight oxide staves knock and shed brine back into the tray, and the laden side thuds once a pinion turn. Under these run the shaft's rumble, a slosh that swells after each stave and a trickle through the valve. It is levelled like the works cues: -29 dBFS RMS, soft peak at .29, about -13 dBFS peak. The seam is folded over 0.25 s. `LevelMole` still gates it on `HelperTurning`, and the bench hush still silences it. The service mole keeps `WorksMole`. Not verified: the loop by ear or in a game build (it was rendered only by a desktop copy of the same code), and the same loop plays at midday and in the evening, though the shaft runs slower at midday and backwards in the evening. The bench records and logs committed before this pass still show `WorksMole` on the helper; they come from earlier builds.

**Dependency.** From this pass on, the Old Chimes branch depends on the spatial-audio branch (`claude/spatial-audio-tide`, commit 22f0dc0, merged in from main): the market loops call its `Emit` path and its area table.

The benchmark logs each emitter's distance, state and the current room at every stop, and meters the main submix while each stop holds (RMS left and right), in the same record as the route. The engine mutes an unfocused game by default; the benchmark harness passes `-ini:Engine:[Audio]:UnfocusedVolumeMultiplier=1.0` for its own unattended run, and the spatial-audio test shot sets the same multiplier inside `MeasureSpatial`. The shipped game keeps the default mute. The SpatialAudio test shot on this machine's output reads left 12.716 / 0.000, right 0.000 / 12.716, distant 0.000 / 1.013, PASS (fix on `claude/spatial-audio-fix`, f1e97c1).

| Phase | Loops started | At Orso's counter | At the Tram approach |
| --- | ---: | --- | --- |
| Morning | 3 | WardLoom 3.0m on 0.34; WorksPorter 4.6m on 0.00; StillHour 2.6m on 0.16; room Old Chimes | WardLoom 15.9m on 0.34; WorksPorter 20.1m on 0.00; StillHour 16.9m on 0.16; room Old Chimes |
| Midday | 3 | WardLoom 3.0m on 0.34; WorksPorter 4.6m on 0.00; StillHour 2.6m on 0.16; room Old Chimes | WardLoom 15.9m on 0.34; WorksPorter 20.1m on 0.00; StillHour 16.9m on 0.16; room Old Chimes |
| Evening | 2 | WardLoom 3.0m on 0.34; StillHour 2.6m on 0.16; room Old Chimes | WardLoom 15.9m on 0.34; StillHour 16.9m on 0.16; room Old Chimes |

Not verified: the mix by ear (the films are captured on the null mixer, which drives the emitters without a device), occlusion in practice (near street blocks now carry a hidden copy of their surfaces more than 0.3 m above the ground that blocks only the visibility channel, on a separate actor because the trace ignores the sound's owner, and switched off indoors, but no meter reading with and without an occluder has been taken), the packaged game. Still below the brief: no mixer recording, no per-trade voices, three loops for a whole market, and the area switch restarts the street song at the market boundary because the area table ties music to room.

### The packaged build

`Tools/PackageInlay.ps1 -Edition Chimes` cooked and staged a Windows development build of this branch (full cook, 4.1 GB staged). `Tools/moth_package_dedupe.py` hard-links files that are byte-identical with the Westgate stage so the two editions share them; the project archives differ, so only the engine-side files were shared. The benchmark route ran on the packaged executable in all three phases (`moth_bench.py --windows=Chimes`), and `moth_bench_compare.py` decoded the same frame of each stop from the packaged and the editor films.

Worst mean RGB difference 2.31 of 255 against a threshold of 4: pass. Every packaged stop kept its prompt, receipts and residency as in the editor runs.

| Phase | Stop | Mean RGB difference | Capture ms editor / packaged |
| --- | --- | ---: | ---: |
| Morning | Tram 02 approach | 2.31 | 113.7 / 96.7 |
| Morning | Market row | 1.82 | 98.3 / 95.4 |
| Morning | Orso's counter | 1.93 | 97.5 / 95.0 |
| Morning | Ice cart | 1.59 | 96.9 / 95.0 |
| Morning | Pear house | 1.70 | 98.0 / 95.2 |
| Morning | Pottery | 1.71 | 98.5 / 95.8 |
| Morning | Instruments | 1.60 | 98.0 / 95.3 |
| Morning | Public tap | 1.45 | 92.8 / 89.5 |
| Morning | Skyline | 0.48 | 88.5 / 85.0 |
| Midday | Tram 02 approach | 2.29 | 128.7 / 95.6 |
| Midday | Market row | 1.82 | 101.0 / 95.0 |
| Midday | Orso's counter | 1.97 | 98.6 / 95.3 |
| Midday | Ice cart | 1.62 | 98.5 / 94.7 |
| Midday | Pear house | 1.70 | 98.8 / 95.6 |
| Midday | Pottery | 1.70 | 99.4 / 95.8 |
| Midday | Instruments | 1.60 | 99.9 / 98.1 |
| Midday | Public tap | 1.44 | 102.7 / 90.2 |
| Midday | Skyline | 0.48 | 91.4 / 85.5 |
| Evening | Tram 02 approach | 1.60 | 111.6 / 95.4 |
| Evening | Market row | 1.81 | 99.7 / 95.0 |
| Evening | Orso's counter | 2.01 | 100.1 / 95.2 |
| Evening | Ice cart | 1.61 | 98.1 / 94.1 |
| Evening | Pear house | 1.69 | 97.2 / 95.4 |
| Evening | Pottery | 1.70 | 97.8 / 95.5 |
| Evening | Instruments | 1.60 | 98.2 / 96.0 |
| Evening | Public tap | 1.44 | 92.9 / 89.6 |
| Evening | Skyline | 0.50 | 88.5 / 85.1 |

### Vendor heads

The row had two faces. `Tools/vendor_heads.py` derives more from the Sef and Mara cast sculpts in background Blender: one smooth deformation of the head (skull width, jaw depth, nose, brow ridge, cheek fullness, chin) applied to the rest mesh and carried onto the face bones, so lids, lips and teeth travel with the flesh. Weights, UVs, materials and the rest of the body are untouched. The recipes live in `Art/Vendors/recipes.json`; each export is digested into `Art/Vendors/cuts.json`.

It took three rounds, judged on matched Workbench portraits (`Tools/vendor_portraits.py`, front and three-quarter, same camera for every head) and on two figures: the mean head shift from the source in millimetres (distinctness at 2.5 m) and whether the mouth stayed closed.

| Round | Recipes | Mean shift | Result |
|---|---|---|---|
| 1 | subtle (skull .92 to 1.09, nose .8 to 1.35) | 0.4 to 1.4 mm | too close to the source at the counter distance |
| 2 | amplified (skull .82 to 1.2, nose .55 to 1.95, chin −1.6 to 2.2) | 0.9 to 3.1 mm | V2, V3 and V5 split the mouth where the jaw ramp crossed the lips |
| 3 | round 2 with the lips held and the jaw ramp started under them | 0.15 to 2.6 mm | mouths intact on all twelve; kept |

Eight heads ship (`Art/Vendors/chosen.json`): V1, V2, V4 and V5 of each actor, the four with the largest shift that read as different people side by side. V3 and V6 are kept as rejects with their scores in `Art/Vendors/climb.json`. `Tools/import_vendor_heads.py` imports them on the street skeletons with the cast materials, `Tools/vendor_lods.py` gives them the same screen-size LODs as the source rigs, and `Vendors.inl` picks one per pitch by seed and place in the row; a derived Sef wears the sculpt's own coat, so the loom garments stay off him. A missing head keeps the source rig.

### Crown styles and trade entrances

The four tower trades had one crown each, so a street view with twenty towers repeated crowns three to eleven times (round 1: three builds per trade chosen by seed still left 3 to 11 duplicates per view). Round 2 reads a style from the lot's place on a 45 m lattice: index = column + 10 × row, mod 96. The nearest two lots that repeat a style stand 452 m apart, past the 420 m a view takes in, so the only way two crowns in one view can match is two tall lots inside one 45 m cell. The style splits into the build (three per trade), a height step (0.86 to 1.17), a radius step (0.9 to 1.12) and a brass-or-green trim. Each tall lot also shows its trade at the door: condensers a wet-stone gauge porch, pressure heads a riveted valve house, stores a loading dock with a hoist eye, bell houses a stepped portico with the municipal red.

| Check | Round 1 | Round 2 |
|---|---|---|
| Duplicate crowns per view (all shots, four captures) | 3 to 11 | 0 |
| Kinds in the Red Instruments view (21 towers) | 10 | 21 |
| Geometry over the plain-tower control | +0.11% | +0.12% (6,405,285 to 6,413,052) |

### Porter avoidance

Wes Claywyn's hold and the residents' giving way are described under the ice porter above. Measured on the PC Morning bench: the combined tip (1ed8ce9) held her once for 0.5 s, overlaps 0, residents 0; round 5 (9a9833f), with the cart and ice sweep, held her 3 times for 11.0 s, overlaps 0, residents 8, and she left 70.3 s after she was seated against 59.8 s on the combined tip. The residents' giving way (after 4c741cd) built clean on the PC at 146fd82 but has not been run.

### Score duck and loop density

Six more positioned loops sit at the stalls through the installed cue path: coin at the nearest pear house, wood at the pottery, chime at the instrument pitch, wind over the canopy, the sweep at the swept walk and the fan hum. The street song no longer restarts at the Old Chimes room switch: when both areas share a track, the audio moves only the reverb and remixes. The benchmark reads the duck at Orso's counter from the main submix; through round 4 and on 9a9833f it hushed the loops and read 2 s of bench time with the score and whatever the hush left on, then 2 s with the loops back, and took the loops as the difference. From the commit after c227ab2 it takes [the interleaved duck reading](#the-interleaved-duck-reading).

| Round | Duck in the market | Counter loops | Margin, loops over score (dB) |
|---|---|---|---|
| 1 | 0.35 | .34 / .16 / .24 / .12 | 2.9 / −0.5 / −3.6 |
| 2 | 0.12 | .42 / .22 / .30 / .16 | 1.8 / 4.9 / 5.0 |
| 3 | 0.07 | .48 / .26 / .34 / .18 | 4.7 / 4.9 / 4.0 |
| 4 | 0.07 | .58 / .31 / .41 / .22 | 7.1 / 5.5 / 5.4 (combined tip; the Contended runs of the same build read 5.1 / 8.5 / 7.4; the porter build 9a9833f, same audio, read Morning 4.9) |
| 5 | .045 at the counter, .07 across the parcels | .58 / .31 / .41 / .22 | not yet measured; on the old windows predicted 9.7 / 8.3 / 7.4 from the combined tip, 6.9 Morning from 9a9833f; on the interleaved reading expected 10 to 12 in each phase (see below) |

The target is 6 dB in all three phases. Rounds 3 and 4 assumed that the score-only reading had a floor near 0.011 that the duck no longer moved. The round 4 benches do not bear that out. The score is a 2D loop, so it reads the same everywhere. At the Public tap and the Skyline, with the market loops 60 to 90 m off, the mixer reads 0.0090 at .07, and in the Chimes edition bench (Docs/Spindle/BenchMiddayChimes.json, round 1 loop levels) the Public tap, then in the street room with the score undipped, read 0.127. 0.0090 / 0.127 is 0.071, so most of each score-only reading is the ducked score itself. The rest, 0.001 to 0.008, is what the hush leaves on: the bell strikes and hoist lift cues, which run on the wall clock and fall in the 2 s windows by chance. The helper's schedule and those strikes also move the loops reading from run to run (0.0187 to 0.0240 on one build), and that is why the margins swing by 3 dB between runs of the same phase. Raising the counter loops again would make the market louder everywhere, so round 5 moves the score instead, and only where the market's voices crowd.

The mix intent: inside the charter parcels the market leads and the score stays under it as a bed. Across the parcels the score sits at .07 (-23 dB from the street mix). Round Orso's stall it goes to .045 (-27 dB), about 11 dB under the counter loops. The helper, the sweep, the still-hour bed, the wind and the nearest trades all play there. A smoothstep from 6 to 24 m, held to four steps of about 1 dB, eases it back, each step a 0.9 s S-curve: .045 to 10 m, .05125 to 13.5 m, .0575 to 16.5 m, .06375 to 20 m and .07 beyond. A step holds until the visitor is 1 m past its edge, so standing on an edge does not flap. The duck under dialogue is unchanged: while a line plays, the score takes a further .33. The far stops (Instruments, Public tap, Skyline) keep .07 and their mixer readings. `MARKET duck` logs each step with the distance from the counter.

The prediction for round 5 takes each round 4 bench, keeps its loops and its non-score remainder (the square root of score-only squared minus 0.0090 squared), and scales the score part to 0.0090 x .045 / .07 = 0.0058:

| Round 4 run | Score only | Remainder | Loops | Margin now | Score only at .045 | Predicted margin |
|---|---|---|---|---|---|---|
| Morning | 0.01029 | 0.00499 | 0.02320 | 7.1 | 0.00764 | 9.7 |
| Midday | 0.00995 | 0.00424 | 0.01870 | 5.5 | 0.00717 | 8.3 |
| Evening | 0.01146 | 0.00709 | 0.02137 | 5.4 | 0.00915 | 7.4 |
| Contended Morning | 0.01223 | 0.00828 | 0.02188 | 5.1 | 0.01010 | 6.7 |
| Contended Midday | 0.00907 | 0.00112 | 0.02400 | 8.5 | 0.00589 | 12.2 |
| Contended Evening | 0.00983 | 0.00395 | 0.02313 | 7.4 | 0.00701 | 10.4 |

These are predictions, not measurements. The 0.0090 at the far stops also holds the tap, the fan hum and any strikes there, so the ducked score is at most 0.0090; at 0.0085 the predictions fall by 0.2 to 0.4 dB (Contended Morning 6.5). What the hush leaves on still limits the margin: a run that combines the lowest loops seen (0.0187) with the largest remainder seen (0.0083) would read 5.3 dB even at .045. With no score at all, that run would read 7.1 dB, so no duck depth can guarantee 6 dB while those sounds stay on in the score window. Until the interleaved reading, `BENCH duck depth` logged the depth at the counter and the bell strikes struck in each window. The count is a clue, not an excuse: a peal struck just before the window rings into it, and the hoist lift cues and the porter's cart (whose level the hush does not touch) are not counted. Every run is reported as measured.

#### Why the 9a9833f Morning moved

The porter build 9a9833f (Docs/Spindle/Logs/Round5) changed only `Porter.inl`; the audio code and the duck (.07) are the combined tip's. Its Morning read score 0.01158, loops 0.02047, margin 4.9 dB, against 0.01029, 0.02320 and 7.1 dB on the combined tip. The porter's hold did not put her in the windows. She held 11.0 s at the Tram 02 approach, so stage 3 came at frame 294 instead of 203, the exchange finished at frame 396 instead of 312 and she left at frame 615 instead of 531. All of that is before the bench reached the counter at frame 697, and the windows ran from frame 847 to 895. Her cart loop was at 0 in both runs, and no exchange line played in either window.

The windows were fixed in bench frames, but every sound that changed between the runs keeps wall time. The helper turns 8 s and rests 1.5 s in the morning on `FPlatformTime`. The bells ring 6 strikes 1.9 s apart every 120 s from the market clock, the hoist cues every 96 s, and the wind and the score passage run on as well. Where those fall in the windows depends on the launch time and on every frame time before the counter. At frame 697 the 9a9833f run had the helper resting (WorksMole 0.00) where the combined tip had it turning (0.58). Both runs struck their 6 strikes during the counter stop, but these builds do not log in which window. The non-score part of the score-only reading rose from 0.00499 to 0.00729 (each the square root of score-only squared minus 0.0090 squared). The loops fell by 1.1 dB, which fits a helper rest falling in the 2.4 s with-loops window. The logs fit this, but they cannot prove which strike or rest fell where. The window was also 2.4 s of audio at the usual 100 ms a frame and up to 4.5 s in the Contended runs, so its length followed the frame time. A long enough hold would also have put the cart (which the old hush left on, so it counted as score) and the exchange lines (which duck the score by .33 in one window and not the other) in the windows.

On the 9a9833f levels the .045 duck clears 6 dB with little room left. Using the same model as the prediction above, the score part becomes 0.0090 x .045 / .07 = 0.00579 and the rest stays at 0.00729. The score-only reading becomes sqrt(0.00579^2 + 0.00729^2) = 0.00930, and the margin is 20 log10(0.02047 / 0.00930) = 6.9 dB. With the ducked score at 0.0085 instead, it is 6.6 dB. Midday and Evening have no 9a9833f run. The porter walks only in the morning, so the combined tip's 8.3 and 7.4 dB predictions still stand, with the same 3 dB swing from run to run. The worst case above (5.3 dB) shows that no duck depth can make the two-window reading safe, so the next commit changes the reading rather than the depth.

#### The interleaved duck reading

Once the camera has stood at Orso's counter for 8 s (12.5 s of bench time after arriving), the duck reading runs for 24 s of wall time, or less if the stop would end first. It works in 1.2 s slices. Each slice puts the counter in one of four mixes:

| Mix | Market loops | Score | What it holds |
|---|---|---|---|
| 0 rest | hushed | muted | bells, hoist lift cues, lines, footsteps, weather |
| 1 score | hushed | on | the score and the rest |
| 2 loops | on | muted | the loops and the rest |
| 3 all | on | on | everything a player at the counter hears |

The hush now includes the porter's cart (`LevelCart`). The score is muted with `UTideAudio::BenchScoreGain`, a gain on the score component that takes effect at once and leaves the duck itself (`DuckScore`, .045 here) alone. The mixes take turns in a golden-ratio order (`BenchMixOf`), so each mix samples the whole span: the same score passages, the helper's duty cycle and whatever bells, cues, lines or porter fall in it. A fixed rotation could lock onto the helper's 12 s midday cycle. The meter adds a buffer to a mix only after the slice's first two frames and its first 0.25 s, once the change has reached the mixer. Each mix gets roughly 4 to 6 s of audio. The span is bench time as well as wall time: the stop leaves 26 s of bench time (312 frames) after the reading starts, so at frames faster than 77 ms the reading ends early, and the seconds per mix in the log show it. Levels are on the scale of the two-window reading and the `BENCH mixer` lines (each buffer's sum over 512, as if it held 256 frames; the PC's mixer hands over 1024-frame buffers, 46.9 a second, so the scale is twice the per-channel RMS). The far-stop 0.0090 and the levels below are on that scale. The stop's own `BENCH mixer 2` reading pauses during the duck reading and then resumes.

The reading separates the score and the loops from the rest:

- score = sqrt(mix1^2 - mix0^2)
- loops = sqrt(mix2^2 - mix0^2)
- margin = 20 log10(loops / score)

That margin is the loops over the score: how far the market's beds stand above the music at the counter. The 6 dB target applies to it. Sounds that are neither, such as a bell peal, no longer count as score in one window and as loops in the next, but they are taken away only on average. A peal is six strikes 1.9 s apart, so its strikes fall in a handful of slices, and if more of them fall in the rest mix than in the score mix, the score reads low and the margin high (by up to about 4 dB for a rest of 0.006 against 0.004). The log warns `BENCH duck uneven` whenever the rest, score and loops mixes caught different numbers of strikes and lift cues; such a run is reported as measured and repeated. The same log also gives the margin over score and rest, 20 log10(loops / mix1), which treats every non-loop sound as score, as the old windows did. It is reported every run and never dropped. The log lines are:

```
BENCH duck score <score> with <mix3> loops <loops> margin <dB> dB
BENCH duck rest <mix0> margin over score and rest <dB> dB span <s> s seconds <mix0> <mix1> <mix2> <mix3>
BENCH duck depth <depth> strikes <per mix 0..3> lifts <per mix 0..3> speech <frames> porter <frames> frames
```

`BENCH duck short: mix <m> heard <s> s` is a warning that any mix got less than 2 s of audio, and `BENCH duck uneven: strikes and lift cues <rest> <score> <loops> in the rest, score and loops mixes` the warning above. `Tools/moth_bench.py` records all of it in the duck block (`scoreOnly` is now the isolated score and `withLoops` is mix 3). Interleaved readings cannot be compared one for one with the two-window readings in the table.

What to expect at .045 is a forecast, not a measurement. The score alone is at most 0.0090 x .045 / .07 = 0.0058. The loops read from 0.0187 to 0.0240 in the windows so far. Averaged over the span, they should sit near the helper-on value in the morning (it turns 84 % of the time) and lower at midday (25 %). That gives a margin of 20 log10(0.0187 / 0.0058) = 10.2 dB at the lowest loops seen, 11.0 dB at the 9a9833f Morning loops and 12.4 dB at the highest, with 6 dB reached only if the loops fall to 0.0116. The margin over score and rest depends on how much bell and cue energy the 24 s holds. With the 9a9833f Morning rest of 0.0073 it is 6.9 dB, with 0.0050 it is 8.6 dB, and with the worst rest and lowest loops seen it is 5.3 dB.

### Live mechanisms

Near the market the tall lots move. The store hoist lowers and raises its load on a 96 s cycle from the market clock with a lift cue at each start; the bell house rings the market hour (six strikes, twelve at midday) from a damped pendulum driven by strike impulses, each strike a positioned iron or full toll; the municipal red cloth hangs in eight strips that lean with a gust made of three sines. The pieces are procedural, hung on the block mesh at anchors the façade records, and retire with the block. The benchmark logs live pieces, strikes, hoist cycles and the wind value at every stop.

### The counter exchange

Two Fish Audio takes from the catalog (no new designs): the porter's "Morning ice, Orso. Four blocks, signed for." on the Woman voice 57d4a7fa and Orso's "Four. My tally says six left the yard." on the Old man voice 3d40669a, model s2.1-pro, 43 and 38 credits, 4.57 s and 5.28 s. The second pair of lines was quoted (96 credits) and not booked. Briefs are in Art/Moth; the ledgers with task IDs stay local.

When she reaches the counter in the Morning phase her line plays at her head, then his at his, once per morning, through the positioned speech path. Orso's jaw, lips and press follow the recording's mouth pose; the porter's jaw opens on a poseable copy of her pose. The line shows as the notice with the speaker's name. The log records each line's played length against its source and the side it came from.

### The contract

`Docs/Spindle/Contract.json` freezes these criteria as testable properties; `Tools/old_chimes_contract.py` reads the delivered logs, films and files of one module digest and writes `ContractVerdicts.json`. A verdict is proved only for an exact predicate on the delivered data (duplicates, geometry growth, overlaps, head count, film digests); the duck margin, the looks and the frame times are measurements and stay "tested".

### Coverage and limits

The [survey](../Tools/spindle_survey.py) builds a headless C++ harness from the production placement functions. It runs over the same parcel indices as the city census. It checks stall bounds, route endpoints, the gaps to streets and the separation of water canopies. The first design placed markets in all 13,033 garden parcels. The final rule gives a neighborhood one potential licensed parcel per 64 survey addresses. Only a garden can use that permit. Old Chimes has a separate three-parcel charter with the ice porters entering from the western frontage.

| Survey result | Count |
| --- | ---: |
| Gardens with markets | 231 |
| Markets with all four trades | 231 |
| Distinct signed pitches | 1,353 |
| Public shade stations | 2,643 |
| Pedestrian route endpoints checked | 5,412 |

The figures describe generated locations. The street streams nearby parcels as the player moves. The atlas shows market parcels, public shade stations, garden radii, kerb boundaries and assigned paths. The smooth polygon corners are the source boundaries before the road builder rounds them. Unmarked areas include the rest of the city. Each sign is unique across the market list. Physical shop components repeat by trade.

The Windows test visits Old Chimes and checks 1,972 walk positions around its 34 concessions, confirms the 34 counter centers block entry, checks four docket readings and their duplicates, a turn away from the counter, the final deduction and the working tap. Its scripted camera and interaction calls run offscreen, with no audio device or manual input. It does not test a full save reload or prove a frame rate. The bare garden switch retains the survey for matching cameras and removes the stalls, water stations and new seats from that control. Resident placements can differ between passes. At the same crossing as the older Carillon build, the first layout left the ice porters' side empty. The last comparison uses the original view and west-gate layout.

### Run records

Each bench and capture run writes `Docs/Spindle/Logs/<Run>/run.json`. [`Tools/run_manifest.py`](../Tools/run_manifest.py) writes it, using only the Python standard library. `Tools/moth_bench.py` and `Tools/spindle_capture.py` take `--run=<Run>`. Without it the name is the UTC start time and the short commit, for example `20261218T101500Z-98b3d27a`. The bench copies its engine log and record into the folder as `Bench<Phase>[<Edition>].log` and `.json`. The capture copies `Run.log` and `Result.json` as `<Edition><Tag>.log` and `.json`. The review exports (`moth_review.py`, `spindle_review.py`, `moth_bench_compare.py`, `moth_films_manifest.py`, `moth_release.py`), the Orso import and any other command do not write one themselves. Run them through the wrapper to get one. Name the files it writes with `--keep` to copy them into the folder, or with `--wrote` to hash them where they are:

```powershell
python -B Tools/run_manifest.py run --run=<Run> --keep=Saved/Logs/MothImport.log -- powershell -NoProfile -ExecutionPolicy Bypass -File Tools/ImportMoth.ps1
```

One folder holds one commit. A runner refuses to start, before it launches anything, in three cases: `run.json` records a different commit from `HEAD`; the folder holds a file that no `run.json` entry lists; or a file it would copy already exists there. So the logs from before this record, in `Logs/CombinedTip` and `Logs/Round2Baseline`, have no `run.json` and nothing can be added to them. They stay unbound to a commit. `*.log` is ignored by git, so add a run folder with `git add -f`.

`run.json` holds `format` (1), `run`, `commit`, and `dirty` and `contended` (each true if any invocation was, null if one could not tell). It also holds `invocations`, one entry for each runner call, appended in order. Each entry records:

| Field | Meaning |
| --- | --- |
| `commit`, `commitAtEnd` | `git rev-parse HEAD` when the runner started, and again when it ended |
| `dirty`, `dirtyPaths` | whether `git status --porcelain --untracked-files=all` listed anything at the start, and every path it listed (ignored files such as `Saved/`, `Binaries/` and `*.log` are not listed) |
| `dirtyOutsideDocs`, `dirtyOutsideDocsAtEnd` | the listed paths outside `Docs/`, at the start and at the end. Earlier runs in the same session make `Docs/Spindle` dirty, and `Docs/` does not reach the binary |
| `diffSha256`, `diffOutsideDocsSha256` | sha256 of `git diff HEAD --binary`, for the whole tree and for the tree outside `Docs/`. This covers tracked changes; untracked files are listed but not hashed |
| `module` | the project binary the run executed (`Binaries/Win64/UnrealEditor-Torrid.dll` for the editor launcher, else the packaged `Torrid.exe`): its path, `sha256` and size; `stamps`, every build stamp for that digest; `builtFrom`, the commits of the stamps whose commit and tree outside `Docs/` did not change while they built; `builtClean`, those of them built with nothing dirty outside `Docs/`; `matchesHead`, whether `commit` is among `builtFrom`; `cleanAtHead`, whether `commit` is among `builtClean`. A stamp from a dirty build still counts for `matchesHead`, so a binary built from this commit with uncommitted source changes is bound to it only by `cleanAtHead` |
| `config`, `configSource` | the build configuration: from the stamps if they agree (`stamp`), else from UBT's file naming (`file name`: no suffix is Development) |
| `engine` | the installed engine's `Engine/Build/Build.version` under `UE_ROOT` (null if unreadable) |
| `logged` | from the first kept engine log: `Engine Version`, `Build Configuration` (the engine's, for the editor launcher), `ExecutableName`, `Command Line` |
| `start`, `end` | UTC, ISO 8601, to the second |
| `command`, `child`, `cwd` | the runner's own command line, the engine or game command line it launched, and the working folder |
| `launched` | false for `spindle_capture.py --read`, which re-reads an earlier log. That entry's times and contention describe the re-read, not the game run |
| `contended`, `contention` | whether any `UnrealEditor*` or `blender*` process that this run did not start was seen. Python samples the process table at the start, every 5 s, and at the end (Toolhelp on Windows, `ps` elsewhere). The run's own processes and their descendants are left out. `others` lists each process seen with its pid and first and last sample. `contended` is null if no sample could be read. Shader workers and other processes are not watched. A process that lived between two samples can be missed |
| `status`, `error`, `exitCode` | `ok` or `failed`, with the exception or the child's exit code. A failed run still writes its record and keeps its log |
| `outputs` | every file the run kept or wrote: `file` (the copy in this folder) or `path` (where it was written in the repository), `source`, `sha256` and `bytes`. The digest is taken when the file is written. Entries are `missing` if the file did not exist, or `stale` (hashed, not copied) if it was last written before the invocation started |

A runner whose log is evidence for the gate's game checks (only `Tools/market_day.py` so far) calls `bind('editor'|'packaged')`, and `run.json` then also carries the fields `Tools/aaa_gate.py` binds a run folder by: `build`; `files`, every game input in the commit's tree (all of `Source/` and `Config/`, `Torrid.uproject` and `Assets.json`) with its git blob id, written only when every one of them has the same bytes on disk and no untracked file lies under `Source/` or `Config/` (`gameInputs` records the count and any that differ); and `outputs`, each file kept in the folder with the git blob id of the copy. `run.json` is written with LF line ends on every platform. The gate compares blob ids of the bytes as they are, so add a run folder with `git -c core.autocrlf=false add -f`.

The bench lists its record `Docs/Spindle/Bench<Phase>.json` and the per-stop stills as written. The film's digest stays in the record (`filmSha`).

The commit a binary was built from comes from a build stamp, not from `HEAD` at run time. `Tools/Build.ps1`, `Tools/BuildWorkshop.ps1` and `Tools/PackageInlay.ps1` (unless `-SkipBuild`) call `run_manifest.py begin` before the build and `run_manifest.py stamp` after a successful one. The stamp goes to `Saved/BuildStamps/<sha256 of the module>.json` and is appended to any earlier stamp for the same digest: UBT leaves a module unchanged when nothing it compiles changed. Each stamp records the script, target, config, module path, UTC start and end, the commit and the dirty state before the build, `commitAtEnd`, `consistent` and the installed engine. A run looks its module up by digest, so a stamp cannot be attached to a different binary. A binary with no stamp shows `stamps: []` and `builtFrom: []`. That covers anything built in the editor, by Live Coding or before this record. Python must be on `PATH` for a build to be stamped; without it the build runs unstamped. A module that a run hashes is not proven to be the only code it loaded: engine and plugin binaries are not hashed.

### Rebuild

Restore the [runtime archives](../README.md) first. Use fresh output directories for a capture session. Keep the original Carillon comparison in Docs. Use an MSVC developer shell, or the project's Windows SDK and compiler layout. Run these from the repository root.

```powershell
python -B Tools/spindle_survey.py
./Tools/BuildWorkshop.ps1
./Tools/PackageInlay.ps1 -Edition Westgate
python -B Tools/spindle_capture.py Control --plain --westgate --run=<Run>
python -B Tools/spindle_capture.py Live --westgate --run=<Run>
python -B Tools/spindle_capture.py MothControl --plain --westgate --editor --run=<Run>
python -B Tools/spindle_capture.py MothLive --westgate --editor --run=<Run>
python -B Tools/moth_review.py --westgate --editor
python -B Tools/carillon_capture.py Westgate --westgate
python -B Tools/spindle_review.py --westgate
python -B -m unittest discover -s .agents/skills/unreal-import-fidelity/scripts
```

The local Westgate package used the same cooked content as Spindle. Its changes are in the game module. A fresh checkout should cook the content as shown above.
