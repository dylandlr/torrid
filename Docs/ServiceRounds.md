# The Water Office · Service rounds

[Art review](Automata.html) · [Play on Windows](../Builds/AshStairs/Windows/Play%20Ash%20Stairs.cmd) · [Watch the four encounters](../Previews/City/Service.mp4) · [Inspect the cicadas](StormFlight.md) · [Visit the districts](Districts.html)

A clinic in the upper streets needs ice. The night ward needs clean flasks. The Water Office has only enough copper left to repair the old pumps if someone recovers the missing teeth. Down in the market a fourth machine follows a line the water clerks have left off the plans.

## A round on foot

Press **U** at Kettle Mile for the tram hall. **K** cycles through the local service machines and then switches off the bearing. Follow the direction and distance at the top left. It points directly towards the machine, even through a building. Walk around the block to reach its pavement.

Within 2.65 m use **G** to request priority. The machine and attendant speed up on approach, then spend the usual time on the exchange. Stay nearby for the receipt. The round runs without player intervention. A new request made after the midpoint of the exchange takes effect on the next round. On a controller use D-pad down and X.

| Machine | Resident and work | Round | What to watch |
| --- | --- | ---: | --- |
| [Rain heron](../Previews/City/Dew.png) | Osric flushes a condenser for the night ward | 14 s | Wind rotor on the shop canopy, brass downpipe, rising gauge at the tap |
| [Brass gleaner](../Previews/City/Sweep.png) | Corin sorts metal from the street sweepings for the pumps | 17 s | Counter-rotating brushes lower on the paving and lift on return |
| [Parcel owl](../Previews/City/Porter.png) | Ludo checks a cold box for the clinic | 19 s | Wheels follow travel distance and the front tray extends at the meeting |
| [Sluice mole](../Previews/City/Mole.png) | Bero checks the bypass under the nameless market | 21 s | Jointed searchlight sweeps pipe height. Other underground levels run unattended |

For the mole, find a street grate, descend with **E** and follow the blue lamp to the next level. The market is level 102. To see the smaller pressure patrols, press **T** near a [roost](StormFlight.html), hold right mouse to see the mechanism and press T again to leave.

### How much the city simulates

The machines work locally. Each district visit reserves up to three clear exterior routes, or a single underground route. The [route selector](../Source/Torrid/ServiceRoutes.inl) checks oriented footprints and pairs each machine with a resident. The [runtime](../Source/Torrid/ServiceRun.inl) shares one clock between the person and the [moving underframe](../Source/Torrid/ServiceChassis.inl). Leaving the area reassigns work. A selected bearing keeps its appointment while the player approaches. The same people serve different visits. They do not run a persistent economy offscreen.

Priority changes travel timing and records a service receipt for this visit. Supplies are narrative outcomes. No stock, inventory or quest changes persist in a save. The character gestures use existing work animations. Items remain attached to the fixtures or trays. Exact grips, independent deliveries through doors and traffic avoidance need another pass.

## Source and verification

Each of the four original [fal concepts and Rodin jobs](../Art/Service/Receipts.json) produced a 50,000-triangle body and three 2048 × 2048 maps. The estimated cost of this batch was approximately $1.77. Billing can differ. Local Blender scripts, generated foley and offline verification require no paid calls.

[Source checks](../Tools/test_service_assets.py) compare GLB, FBX and texture digests, review 80 Unreal mesh samples per body and check the four sound files. [The route test](../Tools/test_service.py) visits all 15 tram halls and four underground levels, checks joints, resident positions, priority completion and the return to daylight. It samples the service cycle. The [film](../Previews/City/Service.mp4) shows four-second excerpts from the Windows game with the in-game cues synchronized separately.

```powershell
& 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe' -b --factory-startup --disable-autoexec --python-exit-code 1 -P Tools/exhibit_native.py -- --service
.\Tools\ImportNative.ps1 -Service
.\Tools\ImportNative.ps1 -Service -Verify
python -B Tools/service_audio.py --verify
python -B Tools/test_service_assets.py
python -B Tools/test_service.py --strict
python -B Tools/test_service.py --film
python -B Tools/test_storm.py
python -B Tools/test_storm.py --film
python -B Tools/city_budget.py --strict
python -B Tools/city_budget.py --strict --check
python -B Tools/automata_review.py
```

See [production priorities](CityProduction.md) and the [live measurements](../Previews/City/Production.md) before adding another street set.
