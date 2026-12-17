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

When the player stands at his counter, the reel cuts to the greeting on the next shared rest between actions. Away from a customer the greeting is skipped two times in three. The salt fish stock and the docket are unchanged. His skin and apron maps are requested at full resolution within 24 m, with the same refresh rule as the stock. There is no daily routine yet; the game exposes no clock to drive one.

The Windows test adds a thirteenth camera at conversation distance, 2.5 m from the street side at eye height, and checks that the proprietor exists on the current block, that the counter prompt reaches him, that a forced cut lands on the greeting segment, and that every observed skin and oilskin map is fully resident. The [Blender studies](../Saved/Studio/Moth/Blender) came from `Tools/moth_tailor.py` and `Tools/moth_look.py`; the import receipt is `Art/Moth/imported.json`.

| Check (editor launcher, 1280 × 720) | Result |
| --- | ---: |
| Rig bound on the counter | 64 bones, 38 morphs, 6 garment layers, 15.00 s reel |
| Old Chimes counters and walk samples | 34 counters, 1,972 positions |
| Docket readings and tap | 4 / 4 receipts, tap reply |
| Forced cut to the greeting | lands at 9.01 s |
| Texture uses at the counter camera | 29 / 29 full chain, 29 distinct maps |
| Counter camera, Control against Live | mean RGB difference 32.1 |

Not verified: the packaged game, controller input at his counter, his look at night, how distinct his face reads in the street next to Brine. Still below the brief: no ice porter, no delivery discrepancy, no dressed counter around him, no clockwork helper, and no morning, midday or evening phases.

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

### Rebuild

Restore the [runtime archives](../README.md) first. Use fresh output directories for a capture session. Keep the original Carillon comparison in Docs. Use an MSVC developer shell, or the project's Windows SDK and compiler layout. Run these from the repository root.

```powershell
python -B Tools/spindle_survey.py
./Tools/BuildWorkshop.ps1
./Tools/PackageInlay.ps1 -Edition Westgate
python -B Tools/spindle_capture.py Control --plain --westgate
python -B Tools/spindle_capture.py Live --westgate
python -B Tools/spindle_capture.py MothControl --plain --westgate --editor
python -B Tools/spindle_capture.py MothLive --westgate --editor
python -B Tools/moth_review.py --westgate --editor
python -B Tools/carillon_capture.py Westgate --westgate
python -B Tools/spindle_review.py --westgate
python -B -m unittest discover -s .agents/skills/unreal-import-fidelity/scripts
```

The local Westgate package used the same cooked content as Spindle. Its changes are in the game module. A fresh checkout should cook the content as shown above.
