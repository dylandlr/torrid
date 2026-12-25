# TORRID · The Last Rain

## Restoring the Tessera project

This checkout includes the Unreal C++ project, Blender scripts and the [asset manifest](Assets.json). The runtime content and artist-supplied right hand use [the Mercer base](https://github.com/dylandlr/torrid/releases/tag/mercer-1), [the Rill hand update](https://github.com/dylandlr/torrid/releases/tag/rill-1), [the Inlay surfaces](https://github.com/dylandlr/torrid/releases/tag/inlay-1), [the Oriel windows](https://github.com/dylandlr/torrid/releases/tag/oriel-1), [the Nine Reeds courier and voices](https://github.com/dylandlr/torrid/releases/tag/velum-1), [the Nacre hand materials and mesh](https://github.com/dylandlr/torrid/releases/tag/nacre-1), [the Tessera sleeves and pace gauge](https://github.com/dylandlr/torrid/releases/tag/tessera-1) and [the Carillon crossing bird](https://github.com/dylandlr/torrid/releases/tag/carillon-1). Use Python 3.11 or later from the project root.

```powershell
python -B Tools/restore_runtime.py
python -B Tools/restore_runtime.py --verify
```

The first command fetches missing archives and checks SHA-256 hashes before installing files. It stops on a local edit. The second checks all 1,320 files offline. Add `--hand-only` to either command for just the hand. If you downloaded the archives manually, pass `--archives "D:\TorridAssets"` to use that directory. Downloaded ZIPs are cached under `Saved/Restore`.

For Windows development use Unreal Engine 5.9 and a compatible C++ toolchain. If the project-local SDK is available, `Tools/BuildWorkshop.ps1` builds the editor module. Open `Torrid.uproject` after restoring the assets. The local play shortcuts in historical project notes expect their respective packaged builds.

[Old Chimes market](Previews/Studio/Spindle.html) | [Spindle notes](Docs/Spindle.md) | [The crossing hoopoe](Previews/Studio/Carillon.html) | [Carillon notes](Docs/Carillon.md) | [Wrist animation](Previews/Studio/Folio.html) | [Inspection notes](Docs/Folio.md) | [Cuff and hand comparison](Previews/Studio/Tessera.html) | [Sleeve and mechanism notes](Docs/Tessera.md) | [Hand import comparison](Previews/Studio/Nacre.html) | [Hand authoring and QA](Docs/Nacre.md) | [Reusable import skill](.agents/skills/unreal-import-fidelity/SKILL.md) | [First-person comparison and Listener walk](Previews/Studio/Velum.html) | [Relay notes](Docs/Velum.md) | [The Lamplit Row](Previews/Studio/Oriel.html) | [Window notes](Docs/Oriel.md) | [Eight floors of Vey](Previews/Studio/Inlay.html) | [Interior notes](Docs/Inlay.md) | [Compare the hands in Unreal](Previews/Studio/Rill.html) | [Rill build notes](Docs/Rill.md) | [Hand study](Docs/HandR.md) · [Shop window study](Docs/Mercer.md) · [Production dashboard](Previews/Studio/index.html)

The optional [Mercer review ZIP](https://github.com/dylandlr/torrid/releases/download/mercer-1/Torrid-Mercer-Review.zip) holds the new Blender hand scene, shop film and matched camera captures. Check its [archive hash](Docs/MercerReview.json), then unpack at the project root in a fresh checkout for the [interactive comparison](Previews/Studio/Mercer.html). To view new local activity, run `Previews/Studio/Open.cmd`. The watcher operates locally. Historical working files, private provider records, generated caches, personal saves and packaged builds stay on the production machine.

[Automata art review](Docs/Automata.html) · [Working automata](Docs/ServiceRounds.md) · [Watch the four rounds](Previews/City/Service.mp4) · [Clockwork study](Previews/City/Clockwork.mp4) · [District production plan](Docs/CityProduction.md)

[Illustrated field guide](Docs/StormFlight.html) · [Watch the storm cicadas](Previews/City/Flight.mp4) · [Play the dry season on Windows](Builds/AshStairs/Windows/Play%20Ash%20Stairs.cmd) · [Material library](Docs/Sirocco.html) · [Street meetings](Previews/City/Meetings.mp4) · [Greater Vey · Compare 38 city views](Docs/Districts.html) · [Walk the water line](Previews/City/Walk.mp4) · [One litre short · Windows visit](Docs/AshWindows.md) · [Workers in motion](Docs/Reeds.html) · [Compare the original GLBs with the packaged game](Docs/SurfaceReview.html)

![The Six Wards of Vey in the playable game](Previews/Wards.png)

Seventeen years ago the great clock of Vey caught a storm in the act of falling. Today the hospital and the public gardens have tied for the last rain. You have a brass horse, a summons and the deciding vote.

[Original story build](Play%20Torrid.cmd) · [Working Vey](Previews/WorkingVey.mp4) · [Character performances](Previews/Performances.mp4) · [Six Wards film](Previews/TheSixWards.mp4) · [Trailer](Previews/Torrid.mp4) · [Continuous gameplay](Previews/FirstVisit.mp4) · [Music](Previews/Torrid-Score.m4a) · [Field guide](Docs/FieldGuide.html) · [City companion](Docs/Vey.html) · [Credits](Docs/Credits.md)

## The dry season

[Read the production notes](Docs/Sirocco.md). Find the cicada over the rails in Kettle Mile, the enamel kite at White Steps and the aqueduct under the blue roof of Glass Hill. Outside the tram halls, look for terraced rooflines, screens, vents and deliveries along the shopfronts.

## Along the water line

[Play the current Windows build](Builds/AshStairs/Windows/Play%20Ash%20Stairs.cmd) and press **U** on foot to stand under the pressure gauge in Kettle Mile. Use **J**, the arrow keys and **E** to travel. Press **U** at the next stop to face its hall. The open salt shelf is the end of the line. [Browse 38 before-and-after views of stations, streets, interiors and quest shops](Docs/Districts.html).

![Kettle Mile under the gauge](Previews/City/Hall00.png)

## Ash Stairs · Five readings on Windows

[Compare the previous and current surfaces](Docs/SurfaceReview.html) · [Blender to Unreal checks](Docs/SurfacePipeline.md)

Hold the right mouse button on foot to inspect an object. The twelve commissioned display pieces use their original UVs and 2K textures. The short film shows the earlier surfaces.

[Play Ash Stairs on this PC](Builds/AshStairs/Windows/Play%20Ash%20Stairs.cmd) · [Windows ZIP](Builds/Torrid-Ash-Stairs-Windows.zip) · [Offline field guide](Builds/AshStairs/Windows/Five%20Readings.html) · [Watch the street film](Previews/AshWalk.mp4) · [Build checks](Docs/AshWindows.md)

In the extracted Torrid folder run **Play Ash Stairs.cmd**. Visit the three shops and their nine levels, then follow the trail to four more landmarks. Press **1** through **5** outdoors to travel. Hold **Q** at each stop. The readings last for this visit. Launch **Torrid.exe** for the main story with its original art and separate saves.

[Project field guide](Docs/AshStairs.html) · [Editor launch](Play%20Ash%20Stairs.cmd) · [Art and cost notes](Docs/AshStairs.md)

## Artist workshop

[Open the workshop](Docs/Workshop.html) · [Watch the Unreal street visit](Previews/HandCamera.mp4) · [Review the production plan](Docs/ArtDirection.md) · [First two art briefs and inputs](Previews/FirstCommissions.zip)

Run [Play Hands Workshop](Play%20Hands%20Workshop.cmd) with Unreal 5.9 on this PC for a separate first-person study in Kettle Mile. Walk forward about seven metres and look down to the right. Hold Q to listen or tap H to inspect the pear pip. [Controls and technical limits](Docs/HandCamera.md) cover the other poses, camera checks and the difference between the editor and portable builds. The three shops from Blender now appear in the separate Ash Stairs launch above. This visit does not advance the Eighteen Cups case.

## Greater Vey

[Visit Kettle Mile](Play%20Greater%20Vey.cmd) starts a temporary visit on Windows. Press **M** to leave the visit for the title screen. To keep your progress, [launch the story](Play%20Torrid.cmd), choose your trade, then press **M** in the Exchange or on a street in the Six Wards.

![A covered cut in Greater Vey](Previews/GreaterVey.jpg)

Use **J** for the tram and local street plan, **F** to hail or park a cab and **E** at a shop or lift. The final tram stop is the Salt Apron. Start **Eighteen Cups** at the drain cover beneath your feet on arrival at Kettle Mile. The blue lamps lead down to the old mine. The amber lamps lead back up.

[City build and coverage](Docs/GreaterVey.md) · [Underground photographs](Previews/EighteenCups.jpg) · [Shop windows and counters](Previews/Shopfronts.jpg)

## The cast of Vey

[Watch the 26-second performance reel](Previews/Performances.mp4) with optional [English captions](Previews/Performances.srt). The camera follows Iona, Sef, Mara, the bell clerk, Osric and the Keeper in the running Unreal scene. It uses the game’s voice masters and a separate audio mix. The [Working Vey](Previews/WorkingVey.mp4) film follows residents on their rounds. Both reels predate the six new neighbours.

Look for the swinging bell over the foundry and watch the small wind wheels over the northern crossing. In the Seed Exchange, count the specimens. At the inn, look for the child’s chair facing the street. The [illustrated atlas](Docs/Atlas.html) shows all 18 ground floors and 19 upstairs rooms.

## The Six Wards

Choose a trade, enter the Exchange and press **C** or **D-pad left** while walking to take the city lift. Follow Bell Street north. The first crossing is Fare Street. Turn left for Pilots’ Row, right for Salt Court, or keep going towards the clock monument.

**The Empty Seat** begins with a blue zero in a house record. The Six Wards contain 18 street addresses. Read one record in each ward, then check your map for the connection. Face one of the 22 residents and press **E**, click or use controller **A** to speak. A discovery or decision can give you another question to ask.

| Action | Keyboard | Controller |
| --- | --- | --- |
| Open the street map | J | Y |
| Track the next unread record | R | D-pad right |
| Listen for nearby places | Hold Q | Hold LB |
| Raise the camera for a postcard | P | Press right stick |
| Save a postcard | E | A |
| Call a house lift near the entrance or upstairs | L | D-pad up |
| Return from upstairs to the ground floor | C | D-pad left |
| Return to the Exchange from street level | C | D-pad left |
| Take the island ferry from the Exchange or wards | B | D-pad down |
| Open the island chart | J | Y |
| Cycle island contacts | R | D-pad right |
| Start a Brassworks trial upstairs | V | View |
| Change Oakum’s headgear: brass helmet or the Blacktide mask (needs the mask’s files) | F4 | - |

On Bell Street, open the map with **J** or **Y**, then press **Tab** or **Y** to open the directory. Pick Della with **S** or the D-pad and press **Enter** or **A**. Close the map with **J** or **B** to follow her to the hospital. Your route updates as she moves. Select her again to stop tracking, or use **R** or **D-pad right** for house records.

Choose the reply at the bottom of a record to add the discovery to your story. The street map numbers each building and marks its door. City postcards are saved separately from the four story photographs.

### Upstairs in Vey

Fourteen house lifts serve 19 upper rooms. Look for a brass button just inside the front door. Lower the camera, press **L** or **D-pad up** and choose a room by name. Upstairs, hold **Q** or **LB** to find an object. Choose **Leave it as you found it** to keep your discovery. The lift menu works anywhere on that floor. Press **C** or **D-pad left** to go straight down.

For six optional cases, look for Nessa, Pavi, Corin, Elva, Rusk and Sela in the residents directory. Try asking Nessa where she keeps her receipts. You can find the evidence before you meet the person who needs it. Each decision has two outcomes. Return later and ask how things turned out.

Open the [offline atlas](Docs/Atlas.html) to trace a route from the lift, zoom in on a ground-floor plan or browse photographs of the upper rooms. Choose **Follow a resident** to play a circuit at four times normal speed or jump to one of 95 stops. Six rooms link to the routes of the people who can tell you about them.

The [city companion](Docs/Vey.html) covers Vey’s history, characters, institutions and seven rulings. Choose a building on its map to read the record inside. It includes spoilers. The [field guide](Docs/FieldGuide.html) keeps solutions behind optional hints.

### Bridges above the wards

Choose **Bridge** in a house lift to walk between the Bell Foundry and Night Dispensary, Roll School and Orchard Kitchen, or Reed House and the Clock Inspector’s House. Face the far doors and press **E** or controller **A** to use the lift at the other end.

## The Six Islands

[Plan an island walk and listen to the six workers](Docs/Islands.html) · [See all six districts](Previews/TheSixIslands.jpg) · [Cabs and canal boats](Previews/CanalTraffic.jpg) · [Meet the six workers](Previews/HarbourFaces.jpg) · [Walk the upper bridges](Previews/UpperBridges.jpg)

Lower the camera in the Exchange or wards and press keyboard **B** or **D-pad down** to reach Net Wharf. Seven footbridges connect the six islands. On foot outside, use that shortcut again or **C** / **D-pad left** to return to Bell Street.

**Plan a route.** Open **J** or **Y**. Use **A / D** or **Tab** to switch between Islands, Addresses, People and Favours. Browse with **W / S** and press **Enter** to track. On a controller use the **D-pad** and confirm with **A**. The chart follows 22 residents through six-minute evening routines, including work, conversations and meetings between the two crews.

**Explore an address.** Follow one of 24 numbered markers to its brass post. Face it and press **E** or controller **A**. Keyboard **L** marks the nearest address or opens it when close. An entrance transfers you to a furnished room. Read the counter record and choose **Keep a copy in the journal**. Open **J** or **Y** for the floor plan. **C** or **D-pad left** returns you outside. Distant skyline buildings remain scenery.

**Drive or sail.** While on foot outdoors, press **F** or **D-pad up** to dispatch a steam cab. Press **H** or **View** for a canal launch. You take the controls at the road or waterway. Travel to another district and press **E** or controller **A** to disembark.

| Action | Keyboard | Controller |
| --- | --- | --- |
| Accelerate or reverse | W / S | RT / LT |
| Steer | A / D | Left stick |
| Brake | Space | RB |
| Switch view | P | Press right stick |
| Look to either side | Left / right arrows | Right stick |
| Horn or whistle | Q | LB |

Your first arrival at each new district pays one copper for each vehicle type. Twelve counters sell one-time goods and services, including cab brakes at the Freight Store and trim fins at Deep Water Gallery.

**Meet the crews.** Find Vale and gather three names for the tram depot hearing from Iven, Dita, Sol, Rue and Brack. Those five and Vale each have a separate case. Track a witness, copy the record and return to make a decision. Two favours for the same crew unlock a vehicle part at its headquarters. For **The Blue Score**, ask Ludo about music lessons and take his request to Viri.

## The Ninth Bell

Choose **The Ninth Bell** at the title for practice or press **V** or **D-pad up** while walking in the Exchange for a story reward. [See the arena](Previews/Bell.png) or skip to 0:32 in the trailer. Three flights of clock moths guard the bell seal.

The Brassworks has three optional trials. Take the house lift at **07 Bell Foundry**, **08 Apprentice Hall** or **09 Clock Inspector’s House**. On any upper floor there, lower the camera and press **V** or controller **View**. Press the same button to leave. Each win grants a different advantage in the Exchange trial. See the [field guide](Docs/FieldGuide.md#the-ninth-bell) for controls and rewards.

## Cast, sound and accessibility

[Choose a trade](Previews/Origin.png) · [Talk to Iona](Previews/Iona.png) · [Mara](Previews/Mara.png) · [Sef](Previews/Sef.png) · [Keeper](Previews/KeeperFace.png)

[Listen to the four principal characters](Previews/Cast.m4a). The 32 speaking roles have 210 dialogue tracks, with 42 for the principal cast, 100 for the ward residents and 68 for the harbour stories. A 50 Hz animation track drives mouth movements for each recording. The 322 WAV files include dialogue, five additional trial cues, music, ambience and effects. Supertonic 3 rendered the voices locally with variations in speed and pitch. See the [ward cast](Art/SixWardCast.json), [island cast](Art/IslandCast.json) and [authoring tool](Tools/ward_cast.py).

Conversation text remains on screen until you respond or leave. In **Settings**, choose **Head movement → Still** to reduce movement, adjust the field of view and sensitivity, invert vertical look, mute audio or skip automatic films. **Navigation** offers full guidance, compass only or minimal guidance. Hold **Q** or **LB** to bring back the compass and nearby points after the initial prompts fade.

The opening canal shot uses the clear section of the memory film. [Water cut](Tools/water_cut.py) assembles the new opening and ferry sequences from that footage and the Unreal camera passes. The edited masters in Art/Film/Edits take priority in Tools/movies.py.

The four principal character models in [Figures.blend](Art/Figures.blend) use a second UV channel with per-vertex coverage. Rebuild with `python -B Tools/figures_export.py` before running the Unreal figure material commandlet and cooking. Each .face file belongs to the .tide mesh generated in the same pass. Use `python -B Tools/proof_faces.py --body --angle` to inspect oblique albedo renders in Saved/Logs.

## Begin in the Exchange

Launch **Play Torrid.cmd** from this folder or extract **Builds/Torrid-Windows.zip** and open **Torrid.exe**. Keep the two directories beside the executable. This Win64 development build targets DirectX 12 and a writable local folder. The packaged game runs offline without an editor, Python, fal or a login.

Choose a story file and a trade. Hold **Q** to find your way. Walk with **WASD**, look with the mouse and press **E** to interact. **J** opens your journal and map. **I** opens your personal effects. **R** changes your tracked quest in the Exchange. Try **P** for the glass-plate camera, then **J** for the album. Begin with Iona, or seek a warrant through your own profession. The city lift, the market lift and the cistern lift are available from the start.

Collect all four prints for a clue to the ferry contract. The camera saves a local PNG per subject per story file. Retaking a photograph replaces that subject’s print. Your unlocked endings are kept separately in **Story files → Collected endings**.

The Exchange, Dry Quay, Undercroft, Little Mercy, Six Wards and Six Islands form a first-person narrative RPG. There are three backgrounds, three independent saves, exploration, investigation, environmental puzzles, stealth, a small copper economy and seven endings. The Ninth Bell adds an optional arena fight. The field guide separates first steps from puzzle solutions. Use **Return to the last decision** after an ending to try another course with your discoveries intact.

## Project

Open [Torrid.uproject](Torrid.uproject) in UE 5.9 and press Play. The Entry map starts empty. ATideMode creates the world when play starts. [Court.cpp](Source/Torrid/Court.cpp) builds the procedural mesh sections and lights. The custom first-person movement, branching dialogue and saves live in [Tide.cpp](Source/Torrid/Tide.cpp). [Market.cpp](Source/Torrid/Market.cpp) and [Vault.cpp](Source/Torrid/Vault.cpp) handle the two lifts. [Streets.cpp](Source/Torrid/Streets.cpp) and [Citizens.cpp](Source/Torrid/Citizens.cpp) handle travel, indoor movement and the residents’ routes. [UpperRooms.cpp](Source/Torrid/UpperRooms.cpp) handles house lifts, bridges and case tracking. [Waterfront geometry](Tools/water_city.py) and the [tram depot story](Tools/water_story.py) are authored locally. [Harbour rooms](Tools/harbour_rooms.py) place the 24 interiors and their threshold markers. Run `python -B Tools/shop_counter.py` after generating the city to update the matching counters, records and stock. [Traffic](Source/Torrid/Traffic.cpp) handles steering, fares and arrivals. [Harbour life](Source/Torrid/HarbourLife.cpp) runs the evening schedules. The eight story files in Content/Story contain 435 nodes and 1,065 authored choices. The orrery can add a further choice at runtime.

[Art/Vey.blend](Art/Vey.blend) contains the architecture and mechanical assemblies. [Art/Figures.blend](Art/Figures.blend) contains the textured cast and sculptures. [Streets.blend](Art/Streets.blend) contains the city and [Citizens.blend](Art/Citizens.blend) contains the street cast. [City generation](Tools/city.py), [citizen generation](Tools/citizens.py) and [street sound](Tools/street_audio.py) use local assets. The generators are the source of truth for rebuilding these files. Save hand edits separately. Tools/court.py writes Vey.tide and the movement and light manifests. Tools/figures_export.py converts the original GLBs. Tools/materials.py and Tools/figure_materials.py produce the Unreal materials. All runtime assets are already built.

### Rebuild on Windows

Use PowerShell 7, the UE 5.9 build tools, MSVC and a Windows SDK. Set UE_ROOT for any custom engine path. The machine-local .deps/AutoSDK is detected when present.

```powershell
python -B Tools/toolchain.py --check
.\Tools\Build.ps1 -Target TorridEditor
.\Tools\Package.ps1
.\Tools\Check.ps1 -Standalone -Width 1920 -Shots Title,Wards,Neighbor,StreetMap,Walk,Play,Bell
```

Package stages to Builds/Windows. Back up player saves from Builds/Windows/Torrid/Saved/SaveGames and photos from Builds/Windows/Torrid/Saved/Screenshots before restaging. The command above runs a short set of captures. See [QA](Docs/QA.md) for the complete player journeys and release checks. The test launcher uses separate automation files. The release script omits Saved directories and checks the ZIP before extracting a temporary test copy.

```powershell
python -B Tools/test_story.py
python -B Tools/test_quay.py
python -B Tools/test_vault.py
python -B Tools/test_navigation.py --exported
python -B Tools/test_wards.py
python -B Tools/rounds.py --check
python -B Tools/test_rounds.py
python -B Tools/test_upstairs.py
python -B Tools/test_harbour_rooms.py
python -B Tools/test_cast.py
```

### Viewing the game

[First Visit](Previews/FirstVisit.mp4) is an uncut, scripted 89-second recording using the actual in-game view and interactions with the opening films skipped. The game audio masters were mixed separately against the frame timings. The editor capture is reproducible with Tools/Reel.ps1 -Walkthrough followed by python Tools/visit.py. The trailer uses a separate camera rig and edit.

The six elevated lane crossings are drawn by [ward_lanes.py](Tools/ward_lanes.py). [The signs, lesson and rainwater collector](Tools/roof_tales.py) and [workplaces](Tools/possessions.py) carry references to the residents’ stories. Rebuild the city before baking the walking paths with `python -B Tools/rounds.py`. Rebuild the residents with `python -B Tools/citizens.py`. Their garments, headwear and working objects are authored in [ward_coats.py](Tools/ward_coats.py), [ward_hats.py](Tools/ward_hats.py) and [ward_trades.py](Tools/ward_trades.py).

[Working Vey](Previews/WorkingVey.mp4) follows the original street cast in the Windows build. Run `.\Tools\Rounds.ps1` and `python -B Tools/rounds_film.py` to capture the eight views and mix the score, work sounds and footsteps against the Unreal event log. The [simulation](Source/Torrid/Rounds.cpp) uses the same working routes as the offline atlas. The older street tour and performance edit predate the clothing and schedule changes.

For the atlas, run `python -B Tools/survey.py` to draw the ground floors and `python -B Tools/traces_view.py` for the object studies. After packaging the same city, run `.\Tools\Frontages.ps1` and `.\Tools\UpperTour.ps1` to capture the entrances and upper rooms. Run `python -B Tools/atlas.py` to assemble the atlas, then `python -B Tools/test_atlas.py` to check it in a local Chromium browser. The ten shots in the street tour use `.\Tools\Reel.ps1 -StreetTour` and `python -B Tools/street_film.py`.

The [offline guide](Docs/FieldGuide.html) embeds its artwork, fonts and game screenshots. Build it again with python Tools/guide.py using mistune, beautifulsoup4 and imageio-ffmpeg after rendering the game previews. [Markdown source](Docs/FieldGuide.md) is also available. Use `python -B Tools/lore.py` to rebuild the [illustrated book](Docs/Vey.html) from [Vey.md](Docs/Vey.md), house records, the street plan, local films and dialogue.

### Production sources

- [Voice casting and fal setup](Art/Voices.md) and [63 request receipts](Art/Usage.json)
- [Portrait prompts](Art/Portraits.md), [model references](Art/Figures.md), [illustrations](Art/StoryArt.md) and [application emblem](Art/Emblem.md)
- [Shot prompts](Art/Shots.json), original film masters in Art/Film and the [offline reel converter](Tools/movies.py)
- [Original trailer score](Art/Trailer.wav) and [editing script](Tools/trailer.py). Run Tools/Reel.ps1 from a built editor to capture the camera takes before running the edit. The trailer intercuts staged Unreal footage with the game's pre-rendered films. English captions sit beside it in [Torrid.srt](Previews/Torrid.srt).
- [The chaptered soundtrack](Previews/Torrid-Score.m4a) combines seven cues in 9 minutes 47 seconds. Tools/album.py assembles it from the original PCM masters. The music and effects scripts use Python, NumPy and SciPy. The film tools use FFmpeg through imageio-ffmpeg. Blender generation requires the bpy module. Playing the packaged game requires none of these authoring dependencies.

[Build verification and known limitations](Docs/BuildReport.md)

### Scope

This is a playable vertical slice. The four principal characters have procedural posture, cloth, finger, head and mouth animation. Their performances use acoustic estimates with the recorded dialogue. The Keeper’s hands stay braced against the glass. Each of the 22 residents repeats an authored circuit with timed stops, tools and gestures. Their progress is saved, and conversation pauses the person you are speaking to. The Six Wards and the harbour each run their own schedules while active. Their dialogue reacts to specific story flags. The game has a bounded city, one optional arena with four trial variants and seven endings. The trailer includes cinematic footage with different detail and lighting from the live game. The package is an unsigned development build.
