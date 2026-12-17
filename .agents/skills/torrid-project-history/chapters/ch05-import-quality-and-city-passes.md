# Chapter 5: The First Import Fix and City-Wide Quality Passes

## Core Idea
The owner asked why models look far worse in the game than on their own. The answer was the conversion pipeline, and fixing it became a precondition for all further asset work. Two swarm-driven city passes followed.

## Owner Direction
- "Why does the 3D models when you put them into our game look so much worse than when you show them just by themselves? Fix this before continuing since we need a way to reliably create our assets for the game at triple A quality."
- "Start creating the new building designs, objects, items, and npcs and properly rig them so we're getting exactly the quality we paid for in game."
- "Imports still dont look quite like the 3D models before being imported."
- Second r/singularity link: "remember this is the quality i'm looking for in our game."
- "Continue working on bringing the entire city up to the quality of that reference. Focus on the architecture, streets, interiors, lighting and density. Use an agent swarm."
- "Keep it grounded in our arid steampunk aesthetic. Use fal to generate high quality textures, assets, and more."

## Why the Props Looked Worse (12 Ash Stairs models)
| Component | Old pipeline | Corrected |
|---|---|---|
| Geometry | Folded into city triangle batches | Native Unreal static meshes |
| Colour | Sampled per vertex | Original 2048² colour maps |
| UVs | Generic projection | Original UVs, full precision |
| Normal maps | Discarded | Original 2K normals |
| Metallic / roughness | Approximated | Original channels |
| Materials | Shared city materials | One dedicated material per model |
| QA | Mostly visual | Data validation plus matched cameras |

A visible symptom: diamond-plate steel pattern running across the sculpted feathers of the winged fountain. Results: 36/36 texture maps imported, 583,530 triangles kept, 960/960 sampled geometry/normal/UV matches. Two meshes had one bad tangent each, fixed from Blender's tangent data. Right mouse now zooms for inspection.

**Six-step acceptance standard:** source inspection → Blender preparation → native Unreal import → technical read-back → in-game photograph under district lighting → packaged-build repeat.

The agent paused paid generation until other asset categories had equally reliable workflows, so credits would not buy art that fails to reach the screen.

## Second Round ("still dont look quite like")
| Problem | Correction |
|---|---|
| Scenes shared a generic palette | Importer reads each scene's authored colour, metallic, roughness, emission |
| Unrelated industrial textures inherited | Substitutions removed |
| Sef's material failed to compile | Metallic channel fixed |
| Small lettering shaded badly | Lettering rebuilt, tangents and UVs preserved |
| Detail vanished outdoors | Local object-scaled fill light |
| Tests accepted grey placeholders | Tests check characteristic colours |

Limits that remain by nature: generated source models have smooth or incomplete areas; studio lighting flatters; the eight older figure models have only two maps each and no normals.

## The Reference Benchmark
The agent watched the Kevin Ngo video and recorded it in the art direction guide. What it took from it: (0:10) skyline scale with overlapping roofs and towers; (0:24–0:32) mechanical characters, bridge and first-person equipment sharing one material language; (0:55–1:08) a station with layered ribs, functional lighting, atmospheric depth and a monumental focal point. Idea logged: a government-owned condensate garden where the wealthy enjoy greenery while others buy water by the cup.

## One Litre Short (Kettle Mile)
Two buildings and a small fraud investigation:
- **Orr & Finch** — three-storey water claims exchange (copper dome, weighing station, assay room).
- **Nine Reeds** — five-storey pressure-testing works with a rooftop return tank.
- Characters: **Nib** (ticket clerk automaton, 24 bones), **Sedge** (lift porter automaton, 25 bones), **Sef Linn** (pressure examiner, 50 bones, re-rigged).
- Flow: collect a claim at Orr & Finch, take it to Nine Reeds, bring the pressure phial back to Nib. Keys 6 and Y travel there.

An automatic approval review blocked uploading an unpublished local portrait to fal; the work stayed local.

## City Pass 1 (three agents: architecture, interiors, streets)
Six rooftop profiles, stepped upper floors, windcatchers, covered tram exchanges at all 15 urban stops, infill buildings on vacant plots (18–62 per loaded region, 50 at Kettle Mile), trade-specific window displays, embedded rails, drains, pressure mains, warmer light with longer shadows, residents routed near the player at each stop. Districts named in this phase: Kettle Mile, The Rushes, Cold Foundry, The Nine Courts, Glass Hill, Crane Orchard. Travel: U for nearest tram hall, J for the regional map. Cost: 3.62 ms median.

## City Pass 2 — The Dry Season
fal-generated 2K material sets (24 baked maps): sun-baked lime render, oxidised copper, travertine, weathered cedar, heavy sailcloth, moth-pattern brocade, basalt setts, sandstone flags. Normal and roughness maps were derived locally, so relief is approximate. Architecture gained offset towers, hammered rooftop reservoirs, exhaust stacks, cedar screens, six sign profiles, district palettes and four enamel transit emblems. Four ambient pair encounters (Della and Ossa, Kelm and Sela, Viri and Elva, Tess and Nessa). The first **storm cicada** sculpture was commissioned (ch06). Estimated spend ≈ $1.20. A comparison once failed because a pedestrian walked into frame; the test clock was synchronised across builds.

## Anti-patterns
- **Converting art into procedural batches** to fit the city generator.
- **Accepting a test that passes on a grey placeholder.**
- **Buying more generated art before the import path is proven.**

## Key Takeaways
1. Detailed assets enter Unreal as native meshes with their own materials and original maps.
2. Editor-vs-package agreement does not prove agreement with Blender.
3. After these passes the props outclassed the surrounding buildings; environment quality became the gap.

## Connects To
- **ch10**: the full reusable import skill.
- **ch06**: cicadas and service automata.
- **ch11**: later environment builds.
