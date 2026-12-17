# TORRID Cheatsheet — Decide Like the Owner Would

All figures are as reported in the source conversation and unreconciled against billing or the repo.

## Provider Routing
| Need | Use | Never |
|---|---|---|
| Any voice, dialogue, audition, lip-sync audio | Fish Audio | fal speech (legacy commands were disabled) |
| Sound effects, Foley, ambience | ElevenLabs | Fish Audio |
| Concepts, textures, image-to-3D | fal | — |
| Geometry, rigs, blending, animation | Blender, locally | Paying to generate what can be modelled |
| Final judgement of quality | Packaged Unreal build | Blender studio renders alone |

## Decision Rules
- **When an import looks worse than its source**, stop making assets and trace source → Blender → export → Unreal → packaged game, because the owner made this a blocker twice.
- **When about to spend credits**, quote first, buy reusable close-up assets, log the request, because "they should come off like hand crafted".
- **When adding a district, machine or quest**, give it an in-world reason, ideally about water, because creativity must be "grounded by some logic".
- **When scaling the city**, check theme before scale; generic modern architecture was rejected.
- **When a generated element looks physically wrong** (the bead-like rain), cut it.
- **When disk space is short**, ask before deleting; offer options; never touch saves, source art or movies. Last answer: keep all packages.
- **When work is verified**, commit and push to `dylandlr/torrid`; large binaries go to a GitHub Release with checksums.
- **When a time limit is given** ("stop in 1 hour", five-hour cap), stop on time, save, and report state as paused.
- **When reporting**, list what is still below AAA and what was not verified.
- **When choosing what to improve next**, finish Old Chimes first (merchant → counter and market life → skyline → five-minute benchmark from Tram 02), then roll out citywide (ch12).
- **When committing the Old Chimes work**, keep the Moth files apart from the unrelated uncommitted audio and story changes.
- **When a change adds heavy geometry**, add distance-based detail (Mercer storefronts: 21.81% increase rejected, reworked to 2.79%).

## Thresholds and Defaults
| Item | Value |
|---|---|
| Texture floor | 1024² minimum; hero assets 2K–4K |
| Editor vs packaged frame difference | mean RGB < 4 of 255 per matched frame |
| District arrival geometry review threshold | 2.4M triangles |
| Hero character texture memory | ≈213–288 MiB each |
| Body rig / facial controls (Brine, Marl) | 64 bones / 38 controls |
| First-person hand rig | 51 bones; 112,832 triangles for both hands |
| Full 4K texture residency | 13 of 13 mip levels |
| Cicada size | ≈3.76 cm body, 8 cm wingspan |
| Proposed NPC tiers | Principal 180–300K tris; named 80–160K; recurring 35–80K; background 8–35K |
| Revision reserve in budget estimator | 20% |
| GitHub release file limit | 2 GiB per file |

## Budget Ledger
| Pool | Authorised | Reported used | Notes |
|---|---|---|---|
| fal, first allocation | $50 | $50.00 | 63 requests; $46.40 on Veo 3.1 cinematics |
| fal, second allocation | $50 | ≈$12.6+ (summed from per-pass estimates) | Four TRELLIS.2 jobs and the Listener generation returned no charge figure; two discarded fal voice tests may have billed |
| Fish Audio | 1,000 credits | 756 | 244 left |
| ElevenLabs | free queue, no upgrade bought | 4,654 credits | Queue often busy; default four takes per effect, one take was offered instead |
| Git LFS | $0 | $0 | Disabled on purpose |

## Tells and Smells
- Brass looks like plastic → metallic/roughness maps lost or approximated.
- Unrelated pattern on a sculpt → wrong material substitution.
- Soft detail at first close-up → texture streaming holding low mips; preload and verify residency.
- Grey skin or eyes with textures "loaded" → shader compilation still deferred.
- Checkerboard material → fallback shader; add visible-pixel checks.
- Nails or fine detail vanish in an animation → camera or wrist pose; measure screen coverage.
- Supports ending in mid-air, fittings floating above paving → review renders at street height.
- Coat stretching between legs, accessories swinging with arms → clothing fused to the body rig.
- Identical corridors in different colours → interiors need trade-specific equipment.
- Comparison fails randomly → a pedestrian or prop entered frame; synchronise the test clock.

## Do Not Repeat
- Using fal for voices.
- Spending most of a budget on pre-rendered cinematics.
- Filling every eligible garden with a market (permits were capped; quiet gardens kept).
- Lush planting, glass towers, empty plazas.
- Calling anything "AAA", "1:1" or "finished" without the owner agreeing.
- Pasting API keys into chat. **The original fal key still needs rotating.**

## Two Game Tracks
| Track | Contains | Entry |
|---|---|---|
| Main story game (`Torrid.exe`) | The Last Rain, Six Wards, Six Islands, The Ninth Bell, vehicles, gangs | Choose a background; C for wards, B for waterfront, V for combat |
| Ash Stairs development city | Greater Vey tram districts, automata, Brine/Marl, hands, markets, recent quality work | Per-character launchers; U tram hall, J map, 6 Orr & Finch, Y Nine Reeds, F7 hands |
