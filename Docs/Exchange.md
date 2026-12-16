# Torrid · Salt Exchange production guide

[Review the street, floor plans and performances](Exchange.html) · [Windows reel](../Previews/Exchange/Exchange.mp4) · [Measured plans](../Art/Exchange/Plans.json) · [Performance timings](../Art/Motion/Editions/Atelier/Takes.json)

## Visit the work

The independent Windows development stage is in **Builds/Exchange/Windows** in the full project. Run **Explore Exchange.cmd** for the architectural review. Use the mouse to turn, WASD to move, E and Q to rise and descend, Shift to travel quickly, Home to reset and Escape to exit. The camera flies through walls so the artist can inspect any room. Review placement is separate from the persistent world. The normal city retains its existing plots and saves.

Run **Visit Ash Stairs.cmd** in that same stage to play the Nine Reeds exchange. Press Y outdoors and use E to enter and ask Sef for a test. Leave with C. Visit Orr & Finch with 6, collect the claim at the scale, then go back to Sef. Ask again after the phial changes hands to hear the final response. Sef's three performances follow the claim state at the start of the interaction. The response uses the existing game dialogue bus.

The production kit is a source and review archive. Extract its directories together. The game executable, Epic engine, project SDK, credential store and private service links are excluded. Tool commands below run from the complete Torrid project root in PowerShell 7. Both workflows use Blender 5.3, Python, NumPy, Pillow and the existing Unreal 5.9 Python editor setup. Set UE_ROOT or pass -Blender for alternate installations. The film step uses the project's FFmpeg resolver.

## The buildings

At 64.03 m across, this test street is short enough to inspect a shop at eye level and see how six different rooflines work together. The water clock should be readable past the market roofs. Reserve the broadest setbacks for service alleys. Treat 35 cm gaps between buildings as seams.

| Property | Programme and silhouette | Floors |
| --- | --- | --- |
| The Split Keel | Fish auction with recessed entrance, counter, ice trays, arch stones and a roof cistern | 3 |
| Rue’s Sail Loft | Narrow shuttered sailmaker with cloth bolts, projecting sign and sawtooth roof | 4 |
| Fenn & Sons | Tea room with lanterns, striped fabric, balconies and a domed lookout | 3 |
| Penny Coil | Repair counter with test vessels, pipes, louvres and stacked workshop windows | 5 |
| Lark House | Lodging, reception, arcades, canopy and raised water storage | 4 |
| House of Hours | Meter hall with a colonnade, raised clock, pressure dials and archive | 3 |

[Brief.json](../Art/Exchange/Brief.json) defines one record per property. Use a stable, distinct ID and sign. Provide a district label, occupation, 2–7 bays of 292 cm, 2–8 storeys of 350 cm, depth of 830–1500 cm, upper frontage, roof, palette and available local TrueType font stem. The seed chooses the door and spacing. Change the actual programme, massing and elevation to differentiate neighbours. A seed alone does not design a new architectural family.

* The supported trades are fish, cloth, tea, repair, lodging and water. Fittings derive from the trade. Replace the prop generator in exchange_mesh.py to create a different trade.
* Fronts use arcade, shutters, balcony, iron or tower. Crowns use terrace, saw, belvedere or tower. Palettes use marine, ochre, rust, jade or ivory.
* All floor plates and roofs are editable Blender objects. The hidden **Individual modules** collection keeps the 19 separate module meshes at their local pivots. Toggle one at a time. Individual FBX files are under Art/Exchange/Native. Building FBXs combine that property's levels. The paving and backdrop are a separate mesh.
* Coordinates in the plan are centimetres from the left front corner with positive Y going into the shop. The Unreal placement reverses Y. The windows use opaque panes. The stair returns through a cut in the next slab. Room partitions have a 128 cm opening. The main entrance has an unobstructed opening between the door leaves.
* The street uses 16 finishes built from the project's existing Sirocco texture sets. UV repeats are in physical units. The shader scales the sampled colour by its measured mean, then applies the authored tint, metallic response, roughness, normal, occlusion and local emissive values. Verify hue and reflection under actual street lights.

### Produce a new block, selection or one property

```powershell
.\Tools\BuildExchange.ps1 -Stage Check
.\Tools\BuildExchange.ps1 -Stage Plan -Edition Basin01 -Brief Art/Exchange/Brief.json
.\Tools\BuildExchange.ps1 -Stage Build -Edition Basin01 -Brief Art/Exchange/Brief.json
.\Tools\BuildExchange.ps1 -Stage Build -Edition Quay02 -Select quay
.\Tools\BuildExchange.ps1 -Stage Build -Edition Hall02 -Select Court
.\Tools\BuildExchange.ps1 -Stage Check -Edition Quay02
.\Tools\BuildExchange.ps1 -Stage Import -Edition Quay02
```

Use a fresh edition for each approved change. Build includes planning. If you edited the edition's local brief, pass that file explicitly with -Brief. The output goes to Art/Exchange/Editions/Name and the optional import goes to /Game/Workshop/Exchange/Editions/Name. Individual module exports accompany each build. An edition does not replace gameplay lots automatically. To add a site to the persistent district, agree the parcel transform, collision, story doors, navmesh and streaming budget before changing placement.

The shipped test set uses the unversioned Art/Exchange master. Its first import and a separate editor reload verified all six structures, the street and 19 modules. Meshes use high-precision UV and tangent settings and complex collision for queries. Tests calculate 38 planar routes with a 60 cm body on a 10 cm grid. They check each landing and rear doorway. They do not simulate a player climbing stairs, navigation through moving crowds or building-code compliance.

## Performance pipeline

The reviewed edition is **Atelier**. It uses the 61-bone Torrid skeletons from the character workflow. Its two masters contain editable actions, with FBX exports per animation and garment-corrected skeletal meshes. The corrected binding uses the existing character material slots. Markers in Takes.json have zero-based frame offsets. In the Blender masters the first sample is at frame 1.

| Motion | Authored layers | Runtime use |
| --- | --- | --- |
| Walk and hurry | Two-link leg solve, planted phase, swing clearance, pelvis shift, chest counter-rotation, arms and fingers | Loop in place. Drive distance at the per-take cm_s speed. |
| Indicate | Anticipation, shoulder and elbow lead, delayed wrist and finger motion, head accents, settling | Three-second one-shot available in the library |
| Sef0, Sef1, Sef2 | Voice envelope, timed closures, lip-to-teeth and rounding cues, blinks, breath, head and hand accents | Separate responses to no claim, claim held and phial issued |

The one-millimetre sole measurement is the lowest evaluated mesh vertex sampled every two frames in Blender. The separate ankle test evaluates every authored frame against the intended local target. Neither number measures foot sliding after compression, path turns or terrain warping. The garment pass separates fused sleeve faces, fits an inner lining and traces boot islands for Mara's hem. It is a weighted clothing solution. Review the underside of sleeves, belt accessories and heel intersections by eye.

### Author and test a new performance

1. Create Art/Motion/Editions/Name. Copy the [choreography](../Art/Motion/Editions/Atelier/Choreography.json) as a starting point. Set actors to existing Cast IDs with the matching hierarchy. Each actor needs a packed .blend and the original fit data for wardrobe changes.
2. Set stride in cm and an even cycle interval count at 60 Hz. Tune lift, cadence and individual strideFactor. The solver rejects unreachable ankles. Use the smock or skirt profile only where the cuff, waist and boot geometry fits that pattern. The body gestures and procedural locomotion are authored in Tools/motion_build.py.
3. Place one 16-bit PCM WAV per dialogue ID beside the new choreography. Use unique IDs. Supply beats, blinks and mouth cues in seconds. Review the recorded words and match the events again for each new voice. The mouth movement is guided by audio energy and hand-timed shapes. This is short of a full phonetic solver with a separately modelled mouth and teeth.
4. Build, review the poses, then import and verify. Each edition is immutable after import. The import maps the garment mesh and clips to the existing Cast skeleton. Hook new events into the game explicitly. The tested Nine Reeds branch binds the Atelier lines.

```powershell
.\Tools\BuildPerformance.ps1 -Stage Build -Edition NewTake01
.\Tools\BuildPerformance.ps1 -Stage Check -Edition NewTake01
.\Tools\BuildPerformance.ps1 -Stage Import -Edition NewTake01
.\Tools\BuildPerformance.ps1 -Stage Verify -Edition NewTake01
```

### Fish Audio

Fish Audio is configured in the installed Codex CLI. Tools/fish_catalog.py queries the local CLI's MCP tool catalog using the existing OAuth session. It does not start a model turn or store keys in this project. Tools/fish_batch.py reads a JSON brief with a voice ID, model and lines. It requests a free quote by default. A positive --spend argument enables generation up to the specified cumulative limit for that brief's ledger. Keep the local ledger beside the brief to avoid charging twice. Do not regenerate from a copied brief with a missing ledger. Inspect provider history after an interrupted request. Do not reuse one budget across multiple independent ledgers without accounting for all earlier reservations.

The three approved lines used Gritty Fixer with s2.1-pro and cost 88, 100 and 63 Fish Audio package credits. No other voices were purchased. Preserve attribution and check voice usage terms for distribution. The kit includes the finished WAVs. Ordinary animation builds work offline.

### Release checks

```powershell
.\Tools\BuildPerformance.ps1 -Stage Check
.\Tools\BuildExchange.ps1 -Stage Check
.\Tools\BuildExchange.ps1 -Stage Package
.\Tools\BuildExchange.ps1 -Stage Proof
python -B Tools/exchange_bundle.py
```

The proof checks the staged street and editor at seven camera positions, replays the shop exchange and captures a 383-frame performance reel. The camera test compares a central 1200 × 720 area with a mean absolute RGB limit of 8 out of 255. The reel uses the recorded dialogue and ambience mixed onto the real-time engine captures afterward. The quest test runs with audio output disabled and checks the matching line selection and clip duration.

For the next production pass, vary the floor plans beyond the shared rear service and stair layout, add secondary furnishing and street clutter, replace opaque shop glass, profile LODs and cloth, and test actual traversal and animation transitions on uneven ground. Keep the review street available for regression tests.

