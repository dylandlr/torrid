# TORRID · End-to-end checks

The eight input journeys use the Win64 game, a redirected Unreal user directory and simulated player-controller events. They exercise the regular menu, film, dialogue, save, movement, encounter and sound code. The journey driver leaves story flags, player pose and enemy health to gameplay. Other camera tests use automation slots and can set up story states directly. See [release verification status](BuildReport.md#verification-status) for the current scenario, journey and portable archive results.

## Five readings

[Play and verification notes](AshStairs.md) · [Visual review](AshStairs.html) · [17-second camera pass](../Previews/AshWalk.mp4)

The [latest editor checks](../Tools/test_ash_camera.py) cover three entrances and nine levels. Simulated keyboard events visited Old Chimes, Glass Hill, Cold Foundry, the Salt Apron and Ash Stairs, with a Q reading at each. All five registered. The saved review screenshots include three separate shop counters, five outdoor sites and eleven poses. [Source and cost validation](../Tools/test_ash_guide.py) checks the local files, links and estimate. The portable archive predates these source changes.

## Kettle Mile editor study

The [review pass](HandCamera.md) recorded 750.6 cm of travel and all 11 poses including the hold and release, inspected the 29 groups of the street machine and decoded 276 frames of game footage. [Motion record](../Saved/Logs/HandMotionResult.log) · [Movie with a separate sound mix](../Previews/HandCamera.mp4).

The independent [still camera test](../Tools/test_hand_camera.py) also passed all eleven screenshots at 1600 × 900 under `--audio` with Unreal's non-realtime mixer. This tests device startup and the visual path. It does not measure speaker output, gesture collision, sustained performance or story integration. The [offline workshop](Workshop.html) passed its linked media and browser checks at 390 and 1440 pixels wide. The two brief comparisons passed local image selection, wipe, reset, low resolution and invalid image checks. Budget examples covered exact cents, fractional quotes, missing prices, a zero cap and order of selection. The [two-brief archive](../Previews/FirstCommissions.zip) was rebuilt and checked against the five original JPEGs. None of these studies are included in the portable game.

## Greater Vey

[The independent tram atlas](GreaterVey.html) and the [regional build notes](GreaterVey.md) cover the procedural footprint and traversal limits. The current [Win64 run](../Saved/Logs/BoroughTour.log) captured 25 views. It used a redirected automation save, selected station arrivals and storefronts, and followed the normal movement and room collision routines between targets. The route finder searched the four underground floors in 10 cm increments, then replayed the discovered paths with the same movement code as the player.

The census is a separate mode of the same test. It checks computed addresses and string uniqueness. The camera run inspects selected doorways and floor transitions. The case test checks the private repair-order ruling. The public register branch still needs its own playthrough.

## Current harbour checks

The staged Win64 game passed each of the following scripted tours on its own. The first WaterTour stopped before completion during a concurrent run. The standalone repeat passed. No cause has been established. Run the tours one at a time.

| Tour | Captures | Confirmed in the game log |
| --- | --- | --- |
| [DriverTour](../Saved/Logs/DriverTour.log) | 4 | Six cars and three boats, braking, steering, reverse, collision and resume |
| [CityTour](../Saved/Logs/CityTour.log) | 27 | Return from each of 24 interiors, six personal cases, both crew benefits, two purchases and three chart views |
| [WaterTour](../Saved/Logs/WaterTour.log) | 27 | Three elevated bridges in both directions, six islands, six speakers, five signatures and two rulings |

These tours can position the player directly. CityTour checks island rooms. The City input journey follows regular movement and interaction through the wards. The two purchases in CityTour sample the twelve available offers.

## Reproduce the checks

From the project directory, with the current game staged under `Builds/Windows`, run these in PowerShell. The release audit rejects screenshots or logs older than the staged executable. Run the final archive check only after publishing the matching guide and ZIP.

```powershell
python -B Tools/test_story.py
.\Tools\BoroughTour.ps1 -Census
python -B Tools/test_borough_rooms.py
python -B Tools/test_street_uv.py --after
python -B Tools/region_views.py
python -B Tools/test_quay.py
python -B Tools/test_vault.py
python -B Tools/test_navigation.py --exported
python -B Tools/test_wards.py
python -B Tools/test_upstairs.py
python -B Tools/test_harbour_rooms.py
python -B Tools/test_neighborhood.py
python -B Tools/test_island_routines.py --stress
python -B Tools/test_transit.py
python -B Tools/test_waterfront.py
python -B Tools/rounds.py --check
python -B Tools/test_rounds.py
python -B Tools/test_cast.py
python -B Tools/articulation.py --check
python -B Tools/performances.py --check
.\Tools\Frontages.ps1
.\Tools\Portraits.ps1
.\Tools\UpperTour.ps1
.\Tools\HarbourTour.ps1 -Test DriverTour
.\Tools\HarbourTour.ps1 -Test CityTour
.\Tools\WaterTour.ps1
.\Tools\Journey.ps1
.\Tools\Check.ps1 -Shots WardPeople,WardFollow,WardWork,Neighbor,Wards,Residents,Infirmary,StreetMap,Avenue,WardEast,WardEntry,WardDye,WardWest,WardBook,CourtYard,WardHall,Bell,Title,Origin,Settings,Files,Iona,Character,Walk,Play,Book,Seed,Archive,Album,Vault,Market,End,Letter,Actor,Mara,Sef,KeeperFace,Finder,Mercy,VaultEnd,Alarm,Copper,Movie,Lens,Deck,Sanctum,Gate,Crossing,VaultBook,Quay,Airship,QuayBook,Gallery,Detail,Vista,Pump,Pool,Festival -Width 1920 -Standalone
.\Tools\Aspect.ps1
python -B Tools/audit_release.py --runtime-only
```

## Player journeys

The release audit checks the eight step sequences in order, including four steps for Streets, 47 for Start, one for StreetsKept, 40 for Finish, four for Guard, seven for Meet, 17 for Directory and 186 for City. The completion markers are in `Saved/Logs/Journey-<name>.log`.

**Streets** is a first launch with no file: the player must be on the street at once, able to walk, with the story saved. **StreetsKept** launches on a copy of the file Start leaves in the auction hall: the player must be on the street with nothing lost.

1. **Start** uses a fresh installation, changes look sensitivity, toggles mute, enters practice, changes gear, pauses, uses a power and a consumable, leaves, and verifies no trial gear or save remains. It selects the second profile, starts a story, checks that it opens on the street as a rigger with no film, goes to the auction hall with M, takes a photograph, flips album pages, tracks a side quest, inspects the horse, enters the story trial and defeats nine moths. It then walks to Iona, checks her speech signal, obtains a warrant and returns to the title screen.
2. **Finish** restarts the process. It checks the active slot and preferences, restores defaults, cancels a restart, continues the save, checks the photograph and trial reward, walks around the orrery to the lens, boards the ferry, saves and loads there, returns to the Exchange and reaches White Linen. It rewinds the decision, checks the outcome flag is gone and replays the ending from the archive.
3. **Guard** changes the serialized marks field in an isolated copy to simulate an incompatible save. It verifies the file is marked unavailable, requires confirmation for a restart, cancels and verifies the file hash.
4. **Meet** walks from the Exchange to Leni on Bell Street. It waits for her recorded voice to move the articulation signal, asks the fare question, takes the leave option and verifies the meeting is remembered on returning to the Exchange.
5. **Directory** enters the wards, opens the street map, switches to residents, wraps the selection in both directions and follows Della. It saves and restores her schedule, turns tracking off and returns to record navigation. The 17 steps include keyboard and gamepad events.
6. **City** follows 186 keyboard and controller events and waypoint checks. It opens the map, changes the tracked address, walks from the lift along Bell Street and the three cross streets, enters every ground floor through its door, reads each document and reloads inside each building. At the end it checks both counters and returns by the D-pad shortcut.

## Targeted scenarios

The suite requests 58 captures at 1920 × 1080, covering the original districts, Six Wards, trial, menus and film playback. Separate camera runs cover house lifts, bridges and islands. In earlier runs, **Neighbor** entered and left all 22 ward residents’ conversations. **StreetMap** verified 361 directed paths between the lift and the 18 desks, including each point paired with itself. Each shortened segment is checked against the expanded walls. The atlas independently sampled its 18 walks from Bell Street at intervals of 5 cm or less.

**Bell** directly exercises defeat, restart state, delays between waves, power costs and effects, pause, tonic and dew, switching all four pieces of equipment, clearing waves, receiving a story reward, reloading it and hiding combat geometry after leaving.

## Wards, upper rooms and islands

The table lists coverage of the exported city and the matching camera and browser checks. The camera drivers call game functions directly, position the player for individual scenes and exercise the collision and save logic. They do not replace the six input journeys.

| Check | Observed coverage |
| --- | --- |
| [Ward layout](../Tools/test_wards.py) | 18 entrances and desks, 6,391.38 m² of connected ground, 483 obstacles, 100 ward recordings and 12 enquiry outcomes |
| [Upper floors](../Tools/test_upstairs.py) | 14 approaches, 19 upstairs routes, 52 sight lines and illuminated targets in the exported geometry. All six cases covered both outcomes, deferral, early evidence and return visits |
| [UpperTour](../Tools/UpperTour.ps1) | All 14 lifts and 19 rooms, including arrival, reload, discovery and return. Both decisions for each case and all three Brassworks trials passed |
| [Waterfront survey](../Tools/test_waterfront.py) | Six islands, 5,423.07 m² connected, 360 obstacles, 39 lights, seven canal bridges and 12 clear avenues. Six illuminated lift controls link three separate elevated bridges |
| [WaterTour](../Tools/WaterTour.ps1) | Three upper bridges in both directions, six island visits with save and reload, six speaker portraits, five signatures, both depot rulings and a ferry return to Bell Street |
| [Ferry chart](../Tools/test_islands.py) | All 36 start and destination pairs at 390 and 1,300 pixels. All 12 street views, 24 room plans and photographs, 14 offers, six evidence shortcuts and eight local voice clips passed. |
| [Offline atlas](../Tools/test_atlas.py) | At 390 and 1,300 pixels wide, all 55 photographs, 18 plans and routes, 19 upstairs rooms, six story links, 22 schedules and 95 stops passed |

UpperTour recorded 19 room images, the [floor survey](../Previews/LoftSurvey.png) and the [enquiry directory](../Previews/Enquiries.png). WaterTour produced 27 captures, including the [island chart](../Previews/IslandChart.png). In `WaterTour.log`, the count of six bridges means **six directed traversals** of the three elevated walkways. The separate 10 cm geometry survey checks all seven crossings between the islands, with 23 cm clearance around obstacles and 24 cm inside the outer boundary.

The waterfront test also checked independent pivots for six steam cars, three boats and 12 fish. It sampled vessel spacing, the canal lane and overhead clearance at 1,441 points. These samples check ambient traffic. DriverTour separately checks player control of cabs and launches. The fish are scenery. The tram depot requires any three of five eligible signers. The offline story test exercised all 32 subsets, 326 ways of ordering the signatures including partial lists, and 600 ruling checks with repeat visits. Those are test paths through two outcomes.

## Current island data checks

- [Driving routes](../Tools/test_transit.py) sampled 49,522 road poses and 23,202 launch poses. It tested every ordered pair of different island districts using empty lanes, slow turns and the exported vehicle dimensions. This geometric survey excludes passing pedestrians, input timing and the feel of the controls.
- [Rooms](../Tools/test_harbour_rooms.py) verified the 24 street approaches, visible controls, 48 interior walks and both side bays of every room. At 5 cm resolution, the rooms have 1,238.44 m² of connected floor. Their 25 meshes include the signs and contain 263,202 triangles. Each numbered entrance triggers a transition to a separate interior.
- [Harbour routines](../Tools/test_island_routines.py) checked 22 circuits, 146 stops, 17 paired meetings and 19 distinct trips between districts. The three variants ran for a combined 271,080 frames at 17, 24, 30, 60 and 120 Hz. All 1,458 combinations of six case states and duet completion preserved the required appointments. The closest foot positions were 50 cm apart. Clothing and tools can extend beyond those positions.
- [Cases and crews](../Tools/test_neighborhood.py) exercised 144 case paths, varying proof timing, deferral, both verdicts and witness reactions. It checked all 720 closing orders, 64 support combinations for the Gilt Crows and Tide Hounds, The Blue Score, and all 172 choices across 68 harbour conversations. It also checked the 68 recordings for eight roles against casting data and jaw tracks.

## Character checks

The character audit verified all 30 finger joint intervals on each principal, the wrist data, same-finger triangle assignment on reconstructed gloves and the texture boundaries between glove panels. The 22 ward residents and six island contacts have 24 motion controls per person. The waterfront test separately decoded all 144 parts of the island cast, including head, mouth, teeth, hand and trade objects.

The cast has 32 speaking characters and 210 recordings, including 42 principal lines, 100 ward lines and 68 island lines. The current timing audit recorded 97,776 samples at 50 Hz, including 11,097 silent samples. The source set contains 322 stereo 16-bit PCM files at 44.1 kHz.

Rebuild the four principal actors with `python -B Tools/figures_export.py`, ward residents with `python -B Tools/citizens.py`, island contacts with `python -B Tools/citizens.py --dock` and city with `python -B Tools/city.py`. The geometry generators overwrite their own Blender documents and runtime exports. Keep a separate copy of hand edits. Recalculate speech timing after changing dialogue masters with `python -B Tools/articulation.py`.

The portrait pass recorded the four principals and 22 ward residents through the conversation camera, with checks on the speaker and four pairs of fitted eyes. WaterTour covered the other six speakers. The frontage pass captured all 18 ground-floor entrances. These checks use separate automation directories.

To reproduce the performance shots, use the packaged Development game.

```powershell
.\Tools\Perform.ps1
python -B Tools/performances.py
```

After refreshing the performances and Working Vey, use `python -B Tools/price_of_rain.py` to build the 72-second trailer and English subtitle track. It also reads the earlier trailer and the local 84-second score master. The script performs a full audio and video decode and requires 1,728 frames before replacing the preview.

## Regressions covered

- Adding a seventh gesture cache to each principal caused an out-of-bounds read in the eye fitting code at startup. The fitter now reads positions and registration coordinates from the same procedural mesh section as its indices. It checks the bounds of each corner before use. A packaged launch and the portrait test exercise the corrected path.
- The fanlights on several façades used the doorway centre twice. The curved moulding now uses each window’s centre. The street camera test and atlas show the two sides of the entrance.
- Independent compilation exposed missing path declarations in the story loader and the trial test. Both targets were built without shared precompiled headers.


- A wrist influence moved part of the lower skirt when Mara lifted her arm. Sleeve weights now use distance from the cuff and stop above the hem. The separate glove retains its own influence.
- The colour atlas could bleed between glove panels. Separate UV boundaries keep each triangle inside its material swatch.


- Trial meshes could reappear after leaving because the region update made them visible. It now leaves visibility of tagged equipment and enemies to the encounter.
- Returning from Settings could select practice. Focus now returns to Settings with and without Continue.
- An unreadable file could lose overwrite protection. Slot occupancy and eligibility for Continue are checked separately.
- Toll could consume charge before a wave. It now waits for visible targets. Pausing freezes combat effects and pauses trial audio. The encounter respects the player's camera preferences.
- Device changes, journal instructions, the spent cistern seal label and save warnings now reflect the actual controls and state.
- The ferry photograph test now uses a position outside the mast’s collision radius.
- The first city test cut across a block between streets. A second attempt drifted into a street fixture. The final driver stays on Bell Street between crossings and corrects its heading over short distances. Collision and movement use the game’s ordinary code in all six journeys.
- A settings return sometimes selected a different row and the journal opened once during a straight walk with no matching test event. Unattended input journeys now suppress desktop events at the viewport and ignore mouse hover in menu drawing. Simulated inputs still enter the regular player controller. Ordinary play retains mouse, keyboard and controller support.
- The original compass pointed at desks through buildings. It now guides the player around obstacles, with a route on the street map and a contextual action prompt.

## Working Vey

WardPeople and WardFollow trace the 22 routes at tenth-second intervals. An earlier run logged 41,038 samples, 95 stops and 18 interiors. The check covers route closure, movement speed and held items. The exported paths total 2,936.5 metres including shared pavement. WardWork captures Iri’s Dyeworks. Sixteen of the ward residents also appear on the islands in the evening. The route totals apply to their ward schedules.

In an earlier build, Ossa and Viri stopped in the same place after 226.93 seconds. Ossa now works by the vat and at the laundry rinse trough. An earlier four-minute crowd simulation at 30 Hz checked 2,729 adjusted positions against 483 walls. Viri and Elva came closest, 50.00 cm apart at 77.833 seconds. The closest stationary pair was 134.09 cm apart. These are distances between foot positions in plan view. Garments or tools can still touch. Use `--fps 24` or `--fps 60` for additional sample rates.

`.\Tools\Rounds.ps1` records 768 images from the Development game and logs the time, direction and distance of nearby sounds. `python -B Tools/rounds_film.py` produces and decodes the complete 32-second edit. These are staged camera shots with a separate mix.

## Photograph the canal traffic

After building the current editor module and running WaterTour, run `python -B Tools/port_photography.py` to capture seven views. The editor follows a steam car and canal launch and then looks down on the waterfront from three angles. The earlier [traffic sheet](../Previews/CanalTraffic.jpg) uses four editor shots. The [current driving views](../Previews/AtTheWheel.jpg) use the final standalone game. The [six district views](../Previews/TheSixIslands.jpg) come from the packaged WaterTour run.

The first capture exposed missing textures in the editor when the default cache rejected writes for lack of disk space. This script gives the capture session its own temporary writable cache, waits for the cache server to release its lock and checks the log for texture errors. It does not change the game or global cache settings. Use `--sheets-only` to assemble an existing set of photographs without starting Unreal.

## Inspect the release

Generate the cutaways from the exported mesh after the matching Frontages and UpperTour runs. The atlas builder checks image freshness against Streets.tide. The browser checks exercise each room and the links from the six enquiry residents.

The archive command tests CRC, writes a SHA-256 file and extracts a temporary copy for DriverTour, CityTour, WaterTour, UpperTour, Copper, StreetMap and WardPeople. With `--compact`, it verifies the hash of every archive member and hard-links large matching runtime files from the stage into the test directory. Record which mode was used alongside the archive size, entry count and digest in the [build report](BuildReport.md). The final audit compares the archive to the staged executable and content containers.

```powershell
python -B Tools/survey.py
python -B Tools/traces_view.py
python -B Tools/atlas.py
python -B Tools/test_atlas.py
python -B Tools/fleet_views.py
python -B Tools/islands.py
python -B Tools/test_islands.py
python -B Tools/guide.py
python -B Tools/lore.py
python -B Tools/test_books.py
python -B Tools/release.py --smoke
python -B Tools/audit_release.py
```

The December 14 package used `python -B Tools/release.py --compact --smoke` to fit the available disk space. The temporary install compared all 50 files against the ZIP with SHA-256. It extracted the documents and small files and hard-linked the matching large runtime files from the stage. [All seven checks](../Saved/Logs/ReleaseLife.log) passed, including the vehicle, counter, ferry and upper room tours. A full extraction on a second computer remains untested.

## Limits

These are hidden-window checks on one Windows computer. They do not measure physical mouse capture, hardware-controller latency, audible speaker output, every possible combination of outcomes or long-session stability. Reachability tests explore abstract rules. They complement the input runs and collision checks. Audio source peaks do not predict the final mix at every combination of simultaneous cues.
