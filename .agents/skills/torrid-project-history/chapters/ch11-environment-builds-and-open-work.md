# Chapter 11: Late Environment Builds and Open Work

## Core Idea
With characters ahead of their surroundings, the last stretch of the session turned to streets, interiors, windows and markets, one named build at a time, each judged through the dashboard's matched-camera loop. This chapter also collects everything still open.

## Build Sequence
| Build | Focus | Notable |
|---|---|---|
| Street pass (Walk Vey launcher) | Paving, infrastructure | 2K weathered paving with dust in joints; copper mains, drains, tram fittings. Fittings floated, lowered 19 mm. Preview-to-game difference 0.63/255 |
| Merchants & Trades | Trade-specific interiors | Medical college dispensary, ironmongery and pump works, lantern theatre, night bazaar. Mirrored cabinets replaced with a sterilising station. Narrow brass strips protecting the lower edge of painted timber |
| Interior identities | Three landmark rooms | Fay's Suites (salt-caravan bearing instrument), Dunborne Cooperative (water-allocation instrument, nine lights), Rain Exchange (pneumatic receipts). Glare cut from 4.09% to 0.064% near-white |
| **Nine Wells** | Allocation instrument | Rolled copper rims, enamel face; nine diamond marks are the nine well leases. Shared fix: round surfaces restarted UVs per face and some metal got travertine |
| **Sluice** | Working machinery | Pressure meter with 26:13 gears, crank, piston, handwheel, water columns, damped needle. E to operate. "Fine" launchers with revised streaming |
| **Canopy** | Tram exchange roofs | Printed fabric on curved iron; four block prints: storm cicada, cistern, high sun, salt bloom. Diagonal supports ending in mid-air were rebuilt |
| **Mercer** | 3D shop-window merchandise | First attempt added up to 21.81% geometry, rejected; distance-dependent detail brought it to 2.79% |
| **Inlay** | Eight interior floor/wall finishes | Per-business motifs (collection cups, compass roses, rain seals, moths and crescents). Medical tiles re-laid after crosses were cut in half |
| **Lamplit Row** (release Oriel) | Occupied upper windows | Eight miniature Blender interiors as two parallax layers in a 4096² atlas with a custom glass material |
| **Relay** | Hands, Cistern Listener, Sef ambient lines | See ch06, ch10 |
| Nacre, Glint, Gesso | Hands and import skill | See ch10 |
| Carillon | Clockwork hoopoe | See ch06 |
| **Westgate** (`f3453c3`) | Old Chimes market | Below; the follow-up district pass is ch12 |

Interiors are organised around eight recurring building types: cooperative, bookshop (Fleetborne's Tide Almanacs), ironmongery (Harborne & Sons), rain exchange (Branmere's), medical college (Redborne's), theatre (Ula's Grand Palace), night bazaar (Dunby & Sons), hotel (Fay's Suites).

## Westgate — Markets and the Dew Fan
The empty square behind the Carillon at Old Chimes became a market of four trades:
| Trade | Look |
|---|---|
| Salt fish merchants | Low turquoise canopies, zinc trays |
| Pear houses | Pointed red awnings, glazed jugs, pear-shaped weights |
| Potters | Ochre cloth, green enamel, winged bronze basins |
| Instrument makers | Curved crimson roofs, clockwork bells |

**Dew Fan:** fluted copper canopies that collect night moisture and give day shade, feeding an enamel reservoir in the pillar, with gauge, working tap, benches and brass-inlaid paving. The collection itself is lore only.

**Citywide placement** (generated, streamed): 13,033 garden parcels surveyed, 231 designated markets, 1,353 uniquely named stalls, 2,643 water stations, zero duplicate names. The first rule put a market in every eligible garden; it was revised to limit commercial permits and keep quiet gardens. A searchable market atlas uses the game's placement functions.

**The Water Dockets:** merchants at Old Chimes are short of water; read four wax-sealed dockets (G) in any order and deduce where the water goes. Ends in a deduction with no branching yet.

**Texture residency fix:** at first close inspection only 3 of 36 texture observations were at full resolution; targeted streaming reached 32; the packaged game reached 36/36. Nearby merchandise textures are requested, retried and resolved on arrival. Added to the import skill.

## Recurring Critiques Caught by the Loop
Floating fittings; mirrored room layouts; glare; ghosting from camera history between rooms; overlapping HUD readout; unsupported struts; geometry bloat; cut-off tile motifs; windows too similar, too blue, too bright; atlas bleed at low resolution.

## What the Agent Says Is Still Below AAA
**Environment**
- Distant towers: repeated window patterns, rectangular profiles, uniform rooflines.
- Large clean wall surfaces; corners and foundations need wear and dust.
- Floor plans and circulation repeat; tower lobbies flagged for redesign.
- Oversized empty plazas; markets need permanent vendors, carts, refuse, repairs.
- Window interiors do not correspond to the rooms behind them.
- Lighting: indirect light, contact shadows, sunlight washing out detail.
- Canopy fabric has no wind deformation; new machinery is mostly static.

**Characters**
- Background residents have simplified faces, hair and bodies.
- Only Brine, Marl and partly Sef use the new pipelines.
- Lip sync, hair dynamics, upper-garment cloth, starts/stops/turns/stairs.
- Sef's new ambient lines lack facial animation.

**Systems**
- Story game and development city are not merged; character selection, wardrobe and several investigations do not persist.
- Fountain, till, tap and service interactions do not affect economy or inventory.
- Cicada leak detection, breakdowns and a simulated water network are unbuilt.
- Old-city limits from ch03 remain (six-minute loop, no boarding animations, gangs not simulated).

**Verification gaps the agent named**
- Physical controller feel and long-session stability.
- Sustained frame rate, GPU memory and 4K performance across the city, in motion and in crowds.
- Install on a second computer.
- Save and reload of the Water Dockets investigation.
- Full in-game audio mix (captures run with sound off; films use separately mixed sound).

## Next Priorities as Last Stated
1. NPC quality through the verified import process.
2. Architectural repetition: modular detailed façades, entrances, windows, roofs.
3. Environmental storytelling and street life in markets and plazas.
Then: more hand refinement, more automata with jobs, ElevenLabs ambience and Fish Audio performances.

## Key Takeaways
1. Start from Westgate; compare against the same cameras before accepting any change.
2. Budget geometry per district and reject bloat early.
3. Ornament should encode history (nine marks for nine well leases).
4. The largest structural debt is merging the two game tracks.

## Connects To
- **ch05**: earlier city passes.
- **ch09**: dashboard and GitHub routine.
- **ch10**: texture residency checks.
