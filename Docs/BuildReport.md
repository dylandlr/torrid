# TORRID · The Last Rain

## Windows build report · Greater Vey · December 15, 2026

The staged UE 5.9 Win64 development build includes five offline references. [Greater Vey](GreaterVey.html) charts the 16 regional tram stops and their immediate streets. The [field guide](FieldGuide.html) covers play and the [atlas](Atlas.html) shows routes, floor plans and interior views. The [ferry chart](Islands.html) plots walks between island centres and shows 24 furnished rooms with floor plans, six evidence trails and eight local speakers. [Vey](Vey.html) contains spoilers. Extract the complete [Windows archive](../Builds/Torrid-Windows.zip) to a writable directory. The [verification status](#verification-status) distinguishes results from the staged executable and those from the packaged ZIP.

| Item | Result |
| --- | --- |
| ZIP | 51 entries, 2,068,224,124 bytes |
| [SHA-256](../Builds/Torrid-Windows.sha256) | `805fb972f54175a1865e5fa9c4103cd8844fc288f7b9b165434a349e35e9ed42` |
| Main world | 2,055,560 environment triangles in 101 sections, plus eight figures and sculptures |
| Streets, upper rooms, bridges and islands | 2,718,267 triangles in 393 sections across 71 meshes |
| Ward residents | 931,520 triangles in 892 sections across 528 articulated parts |
| Waterfront cast | 249,746 triangles in 260 sections across 144 articulated parts |
| Story | Eight files, 435 nodes, 1,065 authored choices and one extra seed choice in code |
| Dialogue | 210 recorded lines across 32 speaking characters, plus five separate trial calls |
| Cinematics | 15 local films, each 192 frames at 24 fps |
| Audio | 322 stereo 16-bit PCM files at 44.1 kHz |
| Saves | Three independent story files and a shared collection of endings |

The staged game passed three standalone harbour runs covering vehicle controls, 24 addresses, six personal cases, the elevated bridges and the tram hearing. The [test record](QA.md) describes the scripted checks and the separate input journeys.

### Greater Vey

[Visitor shortcut](../Play%20Greater%20Vey.cmd) · [Controls and limits](GreaterVey.md) · [Street photographs](../Previews/AcrossVey.jpg) · [Eighteen Cups](../Previews/EighteenCups.jpg)

The [runtime tour](../Saved/Logs/BoroughTour.log) captured 25 views. It exercised a tram transfer, driving, a street circuit, two shops, a floor 65 reload, four underground routes and a saved market ruling. The separate census counted 4,527,404 generated buildings and 831,165 distinct retail names within a 68 × 54 km travel rectangle that includes desert. Only nearby blocks and the active floor are built at close range. The branches of the drain network lead to a shared case. These counts describe the generator, and the tour is a sample.

### The Price of Rain

[Watch the 72-second trailer](../Previews/ThePriceOfRain.mp4) · [English subtitles](../Previews/ThePriceOfRain.srt) · [Edit and sound mix](../Tools/price_of_rain.py)

The earlier cut combines the cast and street captures with original pre-rendered films and the recorded Ninth Bell encounter. The picture is edited, the sound is mixed separately and the camera takes are scripted. The trial begins at 00:32. A complete decode returned 1,728 frames at 1920 × 1080 and 24 fps, with 48 kHz stereo audio. The measured peak was −1.1 dBFS.

## The Six Wards

[Working Vey](../Previews/WorkingVey.mp4) · [Earlier forty-second tour](../Previews/TheSixWards.mp4) · [Street map](../Previews/StreetMap.png) · [Conversation](../Previews/Neighbor.png) · [Blender streets](../Art/Streets.blend) · [Blender citizens](../Art/Citizens.blend)

While walking in the Exchange, use **C** or **D-pad left** to reach Bell Street. Open the map with **J** or **Y**, then switch to residents with **Tab** or **Y**. The [offline atlas](Atlas.html) pairs each approach with a ground-floor plan, a personal object and photographs of the available upper rooms.

[Eighteen entrances](../Previews/StreetDoors.jpg) · [Personal belongings in Blender](../Previews/InteriorDetails.jpg) · [Dialogue portraits](../Previews/Company.jpg) · [Upstairs](../Previews/UpperRooms.jpg) · [Floor survey](../Previews/LoftSurvey.png)

Three cross streets link six wards, each with three open buildings and a public court. The ground survey covers six named lanes, two perimeter walks, 483 obstacles and 72 local lights. The 10 cm walkability grid measured 6,391.38 square metres connected to the lift. The 19 upper rooms add 145 wall and furniture footprints and 57 lights. The distant skyline is scenery.

| District | Ground floors | Public court |
| --- | --- | --- |
| Pilots’ Row | Reed House, Fare Office, Ferrymen’s Inn | Half-built hull on timber stocks |
| Salt Court | Salt Registry, Relief Bank, Petition Chapel | Public scales on a sun mosaic |
| Brassworks | Bell Foundry, Apprentice Hall, Clock Inspector’s House | Steam batteries with iron paving |
| Dyers’ Close | Iri’s Dyeworks, Roll School, Launderers’ Court | Vats, hanging cloth and drains |
| High Ward | Charity Hospital, Night Dispensary, Undertaker’s House | Beds under a colonnade |
| Low Gardens | Seed Exchange, Grafting House, Orchard Kitchen | Potted fruit trees and seed beds |

[Six Blender studies](../Previews/LanesOfVey.jpg) show the landmarks above the six lanes. The hospital’s gallery, orchard trellis, belt drive, cloth loft, inverted ferry hull and salt scales span the thoroughfares overhead. The school lesson is reversed on the laundry glass. Lark and Bass drain the hospital’s white collector. The nine apprentice moths are arranged in three flights of two, three and four.

[Working Vey](../Previews/WorkingVey.mp4) follows the earlier street cast through eight scenes over 32 seconds. It contains 768 frames from the staged executable. The mix uses frame events for 28 footfalls and 10 work sounds. The current [atlas](Atlas.html) covers 22 schedules and 95 stops. In the game each person pauses for conversation and moves aside to pass.

The Empty Seat begins with a record in each ward. The original 16 residents have 64 spoken passages. Six more neighbours bring 36 lines and six optional enquiries. Evidence can turn up before a request. Each enquiry permits deferral, two outcomes and a follow-up conversation. The [directory](../Previews/Enquiries.png) can resume an open case.

Fourteen house lifts serve 19 upper rooms. Three walkable bridges connect pairs of lifts in both directions. The Night Shift links the Bell Foundry and Night Dispensary, Pear Walk links Roll School and Orchard Kitchen, and The Short Hour links Reed House and the Clock Inspector’s House. These bridges are separate from the six decorative lane spans.

The earlier tour uses ten scripted camera moves in the live game environment. The score and six district sounds were mixed separately. The footage decoded to 960 frames at 1920 × 1080 and 24 fps with stereo AAC.

## The Six Islands

[Interactive ferry chart](Islands.html) · [Island views](../Previews/TheSixIslands.jpg) · [Harbour conversations](../Previews/HarbourFaces.jpg) · [Elevated crossings](../Previews/UpperBridges.jpg) · [At the wheel](../Previews/AtTheWheel.jpg) · [Inside the businesses](../Previews/InsideVey.jpg) · [Harbour chart](../Previews/Watch.jpg) · [Island chart](../Previews/IslandChart.png) · [Waterfront simulation](../Source/Torrid/Waterfront.cpp)

Press **B** or **D-pad down** in the Exchange or the wards to reach Net Wharf. Seven canal bridges connect the wharf to Saffron Market, City Hall, the Aquarium, Velvet Quay and Freight Cut. The survey measured 5,423.07 m² of connected ground, 360 collision rectangles and 39 local lights. The ferry returns to Bell Street.

### Driving and trade

On foot outside, lower the camera and press **F** or **D-pad up** for a steam cab, **H** or **View** for a launch. Use **W/S** to accelerate or reverse, **A/D** to steer and **Space** to brake. Press **E** to park or moor and step out. The six cabs and three launches operate on the islands’ road and canal network. Arriving from a different district earns one copper for each new destination per vehicle type. Twelve counters sell a one-time purchase for a copper each.

### Rooms and residents

Open the chart with **J** or **Y**. Use **A/D** or **Tab** to change pages, **W/S** to browse and **Enter** to track an address, person or favour. On foot, **L** marks the nearest address or enters it when close. Each island has four numbered brass signs. Using a sign takes you into a separate furnished room. Inspect the counter for a discovery and press **C** to return to the street. The 24 rooms add 1,238.44 m² of connected floor. The distant skyline remains scenery.

Sixteen ward residents join six local workers on 22 harbour circuits with 146 stops and 17 paired meetings. Eight featured speakers share 68 harbour recordings. Iven, Dita, Vale, Sol, Rue and Brack each have a personal case. The Blue Score links Ludo of the Gilt Crows and Viri of the Tide Hounds. Support a crew twice to unlock its benefit. The Crows improve cab acceleration and the Hounds tighten launch turns. At the tram depot, three signatures from five eligible people open a hearing with two local outcomes. The seven principal endings remain available.

## The Ninth Bell

[Action clip](../Previews/NinthBell.mp4) · [Earlier trailer](../Previews/Torrid.mp4) · [Blender scene](../Art/NinthBell.blend)

The Ninth Bell and the three Brassworks trials share 62,664 triangles of original Blender meshes. The four pieces of equipment float in the first-person view. Time, impact, recoil, flapping, flight, dodges, item use and attack arcs are animated by game code. The trailer uses scripted movement and input from 0:32 to 0:44. It runs the encounter simulation and uses its recorded [event times](../Art/NinthTiming.txt) to synchronize effects with the separately mixed audio. The upper floors of the Bell Foundry, Apprentice Hall and Clock Inspector’s House offer Counterpoint, The spindle and Lost seconds. Each win adds a distinct benefit to the Exchange trial.

## Street detail and navigation

The six structures on Bell Street mark successive crossings. Timber frames support an upturned hull at the ferry steps. The assay scales hang under a stone pediment. The bell and clapper pivot separately on the foundry yoke. The Roll School hangs dye samples over the lane. Two small wind wheels turn above the winter garden. A pointed arch marks the High Ward approach.

The ground floors carry details from the testimony. Della hangs sunsets beside the beds, one specimen compartment stands empty at the exchange, and Hessa keeps twelve shirts. Pilots’ Row now has projecting iron walks, sailcloth, mail signals and hanging lanterns. Across the street, the registry, bank and chapel use brass scales, a folded pay packet and a stained-glass rose.

### On the street

The six wards use arches, projecting lintels and pitched entries. Each address has its own carving, sign and window pattern. Through the foundry’s split rails you see the outline of a flywheel. A run of nine chimes hangs in the clock inspector’s window. The Roll School has diamond lights and the inn has paired portholes. The awning ribs clear the walking path. In the cross streets, wind bends the 120 hanging flags below their pinned upper hems.

At street level, twelve drain covers carry six cast patterns. Grates, chipped stones and clusters of trade materials sit along the edges. The downstairs records remain interactive. Upstairs, a separate discovery in each room can be examined and reread in the journal.

## Interface and character revision

[Performance reel](../Previews/Performances.mp4) · [English captions](../Previews/Performances.srt) · [Actor bindings](../Tools/principal_rig.py) · [Street faces](../Tools/ward_faces.py) · [Speech analysis](../Tools/articulation.py)

The performance edit uses 624 frames from the updated Windows executable over 26 seconds, synchronised to excerpts of the recorded dialogue. Both the performance edit and the street tour decoded completely at 1080p and 24 fps with stereo audio. The earlier main trailer and the continuous visit predate these model revisions.

The conversation camera measures its distance from the speaker, checks the short camera path against mapped city obstacles and focuses the lens on eye height. A pair of soft lights follows the active speaker. Each principal has two curved eye surfaces fitted to their own facial triangles, with animated gaze, glints and blink response. The resulting 1,666 vertices per pair share the head motion. The three human principals have reconstructed hands, separate thumbs, tailored cuffs and three hinges per digit. The Keeper’s fingers follow the existing sculpt with small controlled movements around the glass. The hand data includes a wrist and fifteen finger pivots on each side. Blender stores the joint groups and centres. Unreal applies the rotations to the bound vertices at runtime. The exchange speakers stay at their stations.

The 22 ward residents have individual faces, layered eyelids, separate teeth and articulated fingers. Each character carries a trade object, moves through a work cycle and plants the feet with independent heel and toe motion. The 95 stops span all 18 ground floors. The circuits total 2,936.5 metres including shared pavement. Tracking and progress are saved with the active story. The street cast has a more stylized finish than the principal portraits.

The [comparison sheet](../Previews/Before-After.jpg) pairs the earlier cut on the left with the revised trailer on the right. The first two rows crop the same timecodes for a closer look at Iona and the Keeper. The last three show the conversation, closing title and opening canal in full.

The four principal figures use a second UV layer registered in Blender to facial landmarks, costume seams and accessories. Front-facing coverage fades into the source atlas across folds and around the sides. The same coordinates and blend weights drive Unreal. The audit checks the vertex counts, texture bounds, front coverage and staged files. The jaw now turns with the head. The conversation camera frames each speaker directly. The 210 recordings drive 97,776 samples of jaw opening, lip spread, closure and tooth exposure at 50 Hz. The system estimates speech gestures using the audio and written lines. The timing is approximate. Upper teeth follow the opening of the mouth, and eye movements, lid closure and brow movement accompany the head turns.

The menus use typography, whitespace and restrained highlights. The opening uses a clear portion of the original canal shot. Two Unreal shots replace the ferry’s oversized droplets. The [cast reel](../Previews/Cast.m4a) presents one take per principal speaker. The latest 49 island lines were produced locally with Supertonic 3. This pass used no additional fal credits.

## Verification status

| Release check | Current result |
| --- | --- |
| [DriverTour](../Saved/Logs/DriverTour.log) | Passed with six cars and three boats, including braking, steering, reversing, collision and resume. Four captures. |
| [CityTour](../Saved/Logs/CityTour.log) | Passed 24 room returns, six cases, two crew benefits, two purchases and three chart views. 27 captures. |
| [WaterTour](../Saved/Logs/WaterTour.log) | Passed six traversals of three elevated bridges, six island visits, six speakers, five signatures and both depot rulings. 27 captures. |
| [Packaged scenarios](../Tools/audit_release.py) | 58 scenarios passed at 1920 × 1080, including 16 refreshed city scenarios. Four more viewport sizes, 18 frontages, 19 upper rooms and 26 portraits passed separately. |
| [Player journeys](QA.md#player-journeys) | Passed all 301 input steps across six runs. The last 186 steps visit all 18 ward addresses. |
| [Portable archive](../Tools/release.py) | All 51 entries passed CRC and matched their source files. All eight [temporary installation checks](../Saved/Logs/ReleaseRegion.log) and the [final audit](../Saved/Logs/AuditRegion.log) passed. The temporary installation used hard links for verified large runtime files. |

The first WaterTour stopped early while other tests were running. It passed on a separate run and again during the final concurrent tests. The cause of the first interruption is unconfirmed.

All 58 staged scenarios, six input journeys, three harbour tours, upper-room, frontage and portrait series ran against the Greater Vey build. The new Blender street export includes changes to quay structures, roof hardware, galleries and UV precision. A [UV audit](../Tools/test_street_uv.py) still found 24 faces with collapsed half-precision UVs among 2,718,267 street triangles. The 24 cooked environment maps measure 2,048 pixels wide with heights of 1,971 to 2,075 pixels. These measurements cover shared materials. They establish neither individual asset quality nor full texture residency.

## Scenario reference

The following links index the scenario suite and existing captures. Most scenarios set story conditions directly, check runtime state and capture a frame. The separate input journeys start from isolated profiles. The City input journey covers the 18 ward ground floors. CityTour covers the 24 island rooms.

- **At work** · [Directory](../Previews/WardPeople.png) · [Follow Della](../Previews/WardFollow.png) · [Viri](../Previews/WardWork.png)
- **Six Wards** · [Bell Street](../Previews/Wards.png) · [Residents](../Previews/Residents.png) · [Leni](../Previews/Neighbor.png) · [Map](../Previews/StreetMap.png) · [Hospital](../Previews/Infirmary.png) · [Arch](../Previews/Avenue.png) · [East](../Previews/WardEast.png) · [Clock](../Previews/WardEntry.png) · [Dyeworks](../Previews/WardDye.png) · [West](../Previews/WardWest.png) · [Discharge book](../Previews/WardBook.png) · [Orchard](../Previews/CourtYard.png) · [Chapel](../Previews/WardHall.png)
- **Character materials** · [Iona](../Previews/Actor.png) · [Mara](../Previews/Mara.png) · [Sef](../Previews/Sef.png) · [Keeper](../Previews/KeeperFace.png)
- **[The Ninth Bell](../Previews/Bell.png)** · The deterministic encounter check simulates defeat, restart, healing, charge recovery, switching gear, clearing three flights, and receiving the seal and pump mark. It exercises the encounter logic directly. It does not establish human difficulty or controller feel.
- **Menu and preferences** · [Title](../Previews/Title.png) · [Origin](../Previews/Origin.png) · [Settings](../Previews/Settings.png) · [Files](../Previews/Files.png) · [Play](../Previews/Play.png)
- **Exchange** · [Walk](../Previews/Walk.png) · [Iona](../Previews/Iona.png) · [Book](../Previews/Book.png) · [Seed](../Previews/Seed.png) · [Lens](../Previews/Lens.png) · [Movie](../Previews/Movie.png)
- **Ferry and photographs** · [Deck](../Previews/Deck.png) · [Finder](../Previews/Finder.png) · [Album](../Previews/Album.png) · [Mercy](../Previews/Mercy.png)
- **Undercroft** · [Vault](../Previews/Vault.png) · [Gate](../Previews/Gate.png) · [Crossing](../Previews/Crossing.png) · [VaultBook](../Previews/VaultBook.png) · [Sanctum](../Previews/Sanctum.png) · [Character](../Previews/Character.png) · [VaultEnd](../Previews/VaultEnd.png)
- **Quay** · [Quay](../Previews/Quay.png) · [Market](../Previews/Market.png) · [Airship](../Previews/Airship.png) · [QuayBook](../Previews/QuayBook.png) · [Alarm](../Previews/Alarm.png) · [Copper](../Previews/Copper.png)
- **Epilogues and playback** · [End](../Previews/End.png) · [Letter](../Previews/Letter.png) · [Archive](../Previews/Archive.png) · [Festival](../Previews/Festival.png)

Festival checks sequential playback of all 15 reels. Album photographs four subjects, reloads progress and reads back each picture. Archive checks 12 variants across seven endings in an isolated save. The street map passed all 361 ordered pairs of the lift and 18 reading positions, including each point paired with itself.

## Additional display checks

[Aspect.ps1](../Tools/Aspect.ps1) exercises four further viewport sizes. These display checks are separate from the 1080p suite.

| Screen | Capture |
| --- | --- |
| Iona dialogue | [1280 × 720](../Previews/Iona-1280.png) |
| Trade selection | [1024 × 768](../Previews/Origin-1024.png) |
| Walking display | [2560 × 1080](../Previews/Walk-2560.png) |
| Settings | [2560 × 1440](../Previews/Settings-2560.png) |

## Harbour data checks

- [Driving clearance](../Tools/test_transit.py) sampled 49,522 road poses and 23,202 launch poses along paths for all 30 ordered district pairs per mode. The survey models empty routes. In-game traffic, controls and fares use separate checks.
- [Room survey](../Tools/test_harbour_rooms.py) checked 24 entrances, 48 interior walks and both side bays of every room. The signs and interiors comprise 263,202 triangles in 25 meshes.
- [Routines](../Tools/test_island_routines.py) checked three variants of the six-minute harbour circuit at 17, 24, 30, 60 and 120 Hz. Across 271,080 frames and 1,458 combinations of choices, all planned appointments remained possible. The closest pair of foot positions was 50 cm apart.
- [Case logic](../Tools/test_neighborhood.py) checked 144 case paths, all 720 closing orders, 64 combinations of crew support and the 172 choices across 68 harbour conversations.

## Offline story and navigation checks

- [Story graph](../Tools/test_story.py) explored 124,812 reachable states and 300,366 transitions in the main story and ferry.
- [Cistern](../Tools/test_vault.py) explored 10,144 subsystem states covering gate and wheel combinations, both Keeper outcomes and the return lift.
- [Dry Quay](../Tools/test_quay.py) explored 167,590 states across professions and prior discoveries, including all three filings and shrine responses.
- [Navigation](../Tools/test_navigation.py) checked all 29 station IDs, bridge states, both ramps, service bypass and three return points against the exported world.
- [Ward validation](../Tools/test_wards.py) checked 18 entrances and desks, two mesh files and 100 recorded resident passages. [Street schedules](../Tools/test_rounds.py) covered 240 seconds at 30 Hz. The in-game directory checked 41,038 positions on 22 routes.
- [Upper rooms](../Tools/test_upstairs.py) checked the 14 lift approaches, 19 routes, 52 sight lines, lit targets, early evidence, deferral and both outcomes in every enquiry.
- [Waterfront](../Tools/test_waterfront.py) checked 12 avenues, seven canal bridges, 1,441 traffic samples, the six waterfront characters and their recordings. The story test covered 32 signer subsets, 326 signing orders and 600 ruling checks with repeat visits.
- [Island chart controls](../Tools/test_islands.py) passed at 390 and 1,300 pixels wide. The browser measured all 36 walks between island centres, checked 12 exterior views, 24 interior photographs and plans, decoded eight local voice clips and verified six case shortcuts and 14 offers.
- [Atlas controls](../Tools/test_atlas.py) passed at 390 and 1,300 pixels wide. The browser exercised all 55 images, 18 routes and plans, 19 upper rooms, six linked cases, 22 residents and 95 stops. The [reader test](../Tools/test_books.py) separately checks guide navigation and narrow layouts.
- The trailer and continuous visit decoded to 2,016 and 2,136 frames at 1080p respectively. The [score](../Previews/Torrid-Score.m4a) decoded to 9 minutes 47 seconds with seven chapter markers.
- The [fal cost record](../Art/Usage.json) covers 63 distinct jobs. The local rate calculation used the billable units returned for each request. The total was $50.00.

## Limits of verification

The tests use offscreen windows on one computer. During earlier editor photography, a temporary project cache resolved texture errors caused by low disk space. The packaged tests use cooked assets. They cover selected paths and abstract story states. Physical controller feel, audio heard on speakers, alternate GPUs, long sessions, installation and signing remain outside the checks.

This is a single-player narrative vertical slice. One optional arena hosts four trial variants. The actors use procedural gestures, estimated mouth motion and synthetic dialogue. Residents repeat authored circuits while their district is active. The city has defined boundaries and no full-day population simulation. The pre-rendered films have different visual detail from the live game. The continuous recording follows a scripted route with game audio mixed separately.
