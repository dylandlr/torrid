# Sirocco · Greater Vey in the dry season

[Compare 38 views](Districts.html) · [Inspect the eight materials](Sirocco.html) · [Walk five streets](../Previews/City/Walk.mp4) · [Watch four street meetings](../Previews/City/Meetings.mp4) · [Play the Windows build](AshWindows.md)

## Reading the street

Start at Kettle Mile. Press **U** outdoors on foot and look up. Two brass wardens guard a pressure roost on the roof truss. Wait nearby to see them release ten scouts, fly a circuit and return. These are timed inspections. The game does not simulate a change in weather. [Watch the flight](../Previews/City/Flight.mp4) or [inspect the rig](StormFlight.md).

Use **J**, the arrow keys and **E** to travel. Look for the same lines and colours from the opposite end of each hall. The dry season makes the price of shade visible. A shop can afford woven blinds, an infirmary can afford tiled privacy screens and a hotel can afford a planted court.

| Landmark | Where to look |
| --- | --- |
| Cast cicada | Kettle Mile, Crane Orchard, Westing Yard, Tern Gardens |
| White kite | High Narrows, White Steps |
| Aqueduct | Glass Hill, Blue Hospital |
| Spiral fossil | Cold Foundry, Kiln Bank |
| Three spires | Tower Exchange, Toll End |

![The storm warning under the Kettle Mile roof](../Previews/City/Hall00.png)

## At the scale of a person

Look above the shop lettering for shutters, cedar screens and fan housings. Above those, the mass of the next storey can recede to leave space for a reservoir or flue. The [frontage generator](../Source/Torrid/BoroughFacades.inl) and [upper floors](../Source/Torrid/BoroughScreens.inl) share the existing lot identities. The same shop can be located after an update. The generator uses six sign shapes. Distant blocks retain simplified façades.

Inside, staggered commercial bays break up the old line of paired doorways. Follow the office tubes or look down at the turbine grate in the works. The market has scales and produce. The infirmary has a stretcher, the playhouse has velvet and an eclipse motif, and the hotel has a dry garden under a spiral of lights. Apartments and guest rooms have small personal belongings. Fittings are scenery. A save in an older commercial room may reopen by the entrance when its position is now occupied.

![The arcade and its open bays](../Previews/City/Hall17.png)

Four pairs of existing residents now meet on the pavement. Della and Ossa compare linen, Kelm and Sela weigh samples, Viri brings Elva a dye swatch, and Tess checks Nessa's apothecary delivery. Watch Elva's hand at the eight-second cut. The letters on the [printing block](../Tools/ward_trades.py) run backwards so the impression reads VEY. Each pair shares a route and pauses with 1.54 metres between partners. The remaining fourteen residents look for nearby counters, carts or shop windows on their individual errands. These are silent loops. There is no transaction in the player's inventory. The [camera](../Source/Torrid/BoroughCameraTest.inl) advances the local clock to record each meeting. The two short films use 1600 × 900 game frames at 24 fps. They are scripted captures and do not measure real-time performance.

## Art sources and import

The [fal generation record](../Art/Sirocco/Receipts.json) stores the prompts, settings, output references and IDs. Thirteen 2048 × 2048 images from Google Nano Banana 3 provided eight tile sources, four enamel designs and one [casting study](../Art/Sirocco/Keeper.png). Rodin v2.5 used the casting study to produce the [50,000-triangle cicada](../Art/Sirocco/Cicada.glb). Using the image estimate of about $0.0634 per generation and $0.38 for the mesh gives about **$1.20** for this batch. Actual billing may differ. The offline tools reuse these files without making paid requests.

* [Bake the eight surfaces](../Tools/bake_sirocco.py) from painted lime, oxidised copper, travertine, cedar, sailcloth, moth brocade, basalt setts and sandstone flags. The bake joins the tile edges and estimates relief and material response from local contrast. The normal, occlusion and roughness data are approximations. The packed blue channel scales each surface's authored metal value.
* [Import and verify](../Tools/ImportSirocco.ps1) the eight tile sets and four enamel designs. Use the **-Verify** switch on the second run. The regional material array has 15 entries, including three existing finishes. The original Court keeps its own material array.
* [Prepare the sculpt in Blender](../Tools/exhibit_native.py) with **--cicada**, then run [ImportNative.ps1](../Tools/ImportNative.ps1) with **-Cicada** and again with **-Cicada -Verify**. Source UVs and all three embedded 2K maps stay with the mesh. The editor readback matched all 80 sampled position, normal and UV tuples. It found no suspect tangents among 50,879 render vertices. The pair of casts share one mesh.
* [Check the source files, hashes and wrap](../Tools/test_sirocco.py) after import. [Run the city test](../Tools/test_halls.py) on a Windows stage, then [record the walk](../Tools/street_motion.py) and repeat with **--trades**. The game test checks all 16 stop arrivals, one example of each of the eight building uses and four cross streets. The Salt Apron stays open. These checks do not visit every address or establish pedestrian clearance at every counter.

[Check the finished release](../Tools/test_sirocco_release.py) after the clean-copy tests and both prop comparisons. This checks the local archive hash, the two exported films, the embedded gallery, the direct source links and the twelve matching captures in each run. The studio gallery refreshes from the extraction and can show pedestrians in slightly different positions from the gallery shipped inside the ZIP.

[Prior Windows ZIP](../Builds/Archive/WaterLine/Torrid-Ash-Stairs-Windows.zip) · [Prior checksum](../Builds/Archive/WaterLine/Torrid-Ash-Stairs-Windows.sha256) · [Current coverage and performance](AshWindows.md) · [Native prop checks](SurfacePipeline.md)
