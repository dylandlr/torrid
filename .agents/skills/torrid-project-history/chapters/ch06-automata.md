# Chapter 6: Automata — Vey's Working Machines

## Core Idea
Mechanical ornaments became a living industrial ecosystem: each automaton has a municipal job, a routine, moving internal clockwork and residents who depend on it. The automata are also where the fal → Blender → Unreal pipeline was first proven at hero quality.

## Owner Direction
- "The storm cicada should also be an automata that can sometimes fly in swarms."
- "Add those other automata throughout the city, each with their own purpose, animations, routines and interactions with the people who depend on them … make sure the plan works to turn the whole city into triple A quality."
- "The cicadas should be actual cicada size and have real simulated moving parts like a real clockwork automata."
- Four fal images supplied (Nano Banana outputs): "you should be able to create 1:1 3D rigged models for each of these and the result should look just like these generated images in terms of texture resolution and quality. Make sure there are simulated internal clockworks and mechanisms."
- "Now use this same pipeline for the rest of the city … architecture, vehicles, street machinery and interiors … make sure everything looks just as good in game."

## The Roster
| Automaton | Job | Depends on it | Notes |
|---|---|---|---|
| **Storm cicada** | Storm warning; detects escaping steam by pitch | Office of the Water Mains | Roosts at Kettle Mile, Crane Orchard, Westing Yard, Tern Gardens |
| **Rain Heron** | Rooftop condensation engine feeding a street gauge | Osric, collecting water for the night ward | White enamel, turquoise copper; 15 placements |
| **Brass Gleaner** | Beetle-shaped street scavenger | Corin, recovering metal for pump repairs | Blue enamel, yellow stripe; 15 placements |
| **Parcel Owl** | Uniformed courier with parcel tray | Ludo, checking the clinic's cold-box | Red enamel, woven panniers; 15 placements |
| **Sluice Mole** | Underground maintenance, inspection lamp | Bero, inspecting the water bypass | Sewer, underground market, shelter, mine; 4 placements |
| **Cistern Listener** | Six-legged tester inside Nine Reeds | Sedge and the pressure-claim quest | 150,000 triangles, 19 bones, tripod gait |
| **Carillon** | Clockwork hoopoe monitoring crossing pressure; beak is the bell hammer | Street crossings at Old Chimes, Cold Foundry | 34,332 triangles, 17 bones; wind with G |
| **Crick** | Pressure inspector with a brass spoon | — | See ch04 |
| **Nib, Sedge** | Ticket clerk and lift porter | Orr & Finch, Nine Reeds | See ch05 |

## Cicada Detail
- **Size:** about 3.76 cm long, 8 cm wingspan; scouts 6.64–7.67 cm.
- **Swarm:** two groups of six per roost (two wardens and ten scouts in the first version). Wardens wake as the player nears, split in opposite directions, scouts follow in staggered groups, all return after about ten seconds; repeat every 51–98 seconds nearby.
- **Mechanism:** 24-tooth drive gear with a counter-rotating 16-tooth pinion, spring motor with inertia and winding between flights, eccentric crank, connecting rod, 2 mm piston stroke, pushrods to opposing wing hinges. Simulated in substeps up to 1/480 s. Gear contact and aerodynamics are simplified.
- **Inspection:** T opens a magnifying loupe without changing their size.
- **Pressure roost:** separate 50,000-triangle asset with a brass iris and enamel gauge.
- **Sound:** a ten-second wing effect was generated through fal's ElevenLabs endpoint before the provider rules were fixed; SFX now go through ElevenLabs directly (ch09).

**Lore.** Each scout carries a tuned reed; a leak changes its pitch. Municipal clerks keep the tune of every street on punched paper rolls. At Kettle Mile one roll has carried the same extra note for seventeen years, from a length of pipe removed the day the rain stopped. The leak-detection mechanic and investigation are not built.

## The Clockwork Foundry (four machines from the owner's images)
Each machine: about 98–101K triangles, 12–16 animated groups, three 4096² maps (colour, normal, metallic-roughness), and an internal assembly of winding shaft, input/output gears, rocker on an eccentric pin, connecting rod, crosshead, compression spring and four fitted mounting posts. Input:output gear teeth: Heron 20:20, Gleaner 27:18, Owl 18:36, Mole 36:18. Runtime integrates shaft speed, charge and load at up to 1/240 s. It is a kinematic simulation, not rigid-body gear contact.

Pipeline fixes made here:
| Problem | Correction |
|---|---|
| Brass looked like plastic | Rebuilt metallic and roughness by material region |
| Flat, washed-out paint | Recovered reference detail onto original UVs |
| Engraving and wear vanished | Added relief and revised tangent-space normals |
| Blur in Unreal | Full texture residency for nearby animated machines |
| Gaps at moving parts | Recessed liners and fitted joint surfaces |
| Internals floating | Measured mounting posts |
| Thin detail vanishing at angles | Real geometry (the Mole's intake grille) |

**On "1:1".** All 200,000 original painted triangles and UVs were kept. The references are 2048² single-angle images, so backs, hidden surfaces and interiors were interpreted, and 4K maps contain reconstructed detail. The agent declined to call them exact replicas.

Controls: K cycle automata, R inspect and remove casing, arrows orbit, G request priority service.

## The Copper Works (pipeline applied to the city)
- **Steam carriage:** fal-generated cabin on a hand-built undercarriage; rotating wheels, steering linkage, suspension, crank-driven pistons, fare meter, lights; 81,696 triangles; 177 mechanical poses passed.
- **Public water station:** numbered intake, pressure dispenser, drainage platform, at all 15 developed tram stops. G operates the stopcock.
- **Cast bronze sun grille** with a rotating impeller behind it.
- **Mechanical register:** red lacquer, individual keys, sliding coin drawer. G operates it.
- Six regional architectural traditions introduced. The Salt Apron stays undeveloped.
- Interactions are cosmetic: no effect on economy, inventory or survival.
- Scout meshes were reduced, recovering 425,290 triangles per swarm.

## Spend
Cicada pass ≈ $0.53; four automata concepts and Rodin reconstructions ≈ $1.77; Foundry $0; Copper Works ≈ $1.82.

## Limits the Agent Stated
- Flight follows authored paths; no obstacle avoidance or reactions to people and weather.
- Service routines run around the player; no persistent deliveries or city economy.
- Performance regressed when automata were added (3.05 → 4.08 ms median), later eased by reduced scouts.
- Listener's winding key and dial are fixed; Carillon lacks torque, backlash and a real hydraulic network.

## Ideas Logged, Not Built
Rooftop condensers and scavengers led to the four machines; still open are machine breakdowns, repair work, supply shortages and consequences that feed quests.

## Key Takeaways
1. An automaton needs a job, a routine, a dependent resident, a sound and an inspectable mechanism.
2. Real scale matters: the cicadas were rebuilt at insect size on request.
3. Reuse a paid sculpt for variants instead of regenerating.

## Connects To
- **ch05**: first cicada sculpture.
- **ch10**: Listener and Carillon used the import fidelity workflow.
- **ch09**: automata sounds replaced through ElevenLabs.
