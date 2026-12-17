# Chapter 3: City Expansion — The Six Wards and the Six Islands

## Core Idea
Vey grew from four locations into twelve districts with lore, residents on schedules, explorable interiors, drivable vehicles, two gangs and a stack of side investigations. This is the "original city" that still ships in the main game.

## Owner Direction
- After bug testing: "create a fully comprehensive lore, backstory, and history for the world, its characters, factions … refine the story to fit in the world and have a better story structure. also create the entire city map down to the detail of every alley, street, inside of buildings, all the way to items, rocks, and other textures on the ground."
- Delivery choice: **expand the playable Unreal city in 3D**, prioritising connected streets and explorable buildings (over an atlas-only answer).
- "Do not reuse too many prebuilt assets, it should feel like a living breathing city with unique areas, architecture, building plans."
- "Make every floor of every building explorable, and add more people with unique routines and questlines."
- "Make it more like how Dishonored builds cities, and somewhat like New York or Tokyo in terms of housing and business fronts."
- "Add different districts like ports/fishing, market districts … cars (steampunk) and canals, sculptures, stands, homeless people, advanced technology, red light district, the gangs district, city hall, aquariums and more!"
- "Make the cars and boats drivable, every building and business explorable, and give the gangs and civilians their own routines, relationships, and questlines."

## The Six Wards (press C from the Exchange)
| Ward | Buildings | Identity |
|---|---|---|
| High Ward | Charity Hospital, Night Dispensary, Undertaker's House | Medical colonnades, pale stone |
| Low Gardens | Seed Exchange, Grafting House, Orchard Kitchen | Trees, timber, planting beds |
| Brassworks | Bell Foundry, Apprentice Hall, Clock Inspector's House | Machinery, iron paving |
| Dyers' Close | Iri's Dyeworks, Roll School, Launderers' Court | Hanging textiles, vats |
| Pilots' Row | Reed House, Fare Office, Ferrymen's Inn | Maritime, unfinished hull |
| Salt Court | Salt Registry, Relief Bank, Petition Chapel | Civic, public scales |

About 6,391 m² walkable, 18 furnished interiors, six named alleys (Splint Lane, Pollen Cut, Pin Alley, Pip's Passage, Linn Lane, Notary's Cut), each with a landmark and a story. Later: 37 authored floors, 14 house lifts, 19 upper rooms, 22 scheduled residents with 95 stops, six extra investigation questlines and three upper-floor combat challenges.

## Lore and Story Structure
*Vey — The City That Sold the Rain*: an 11-chapter illustrated companion (≈6,600 words) covering the founding, ferries, water economy, the seventeen-year drought, institutions, characters, districts and all seven endings. Contains spoilers; the field guide keeps hints collapsed.

Four dramatic movements of the main story:
1. **A Tie on the Scales** — the auction and the player's authority.
2. **A Hand at the Glass** — what the storm holds; the player's missing mother.
3. **The Bargains Made Beforehand** — consequences of investigations.
4. **A Hand on the Spindle** — the final ruling.

New investigation **The Empty Seat**: a blue zero appears in records across the city; following it reveals part of the mother's life. Story size grew to 248 nodes / 625 choices, later 336 nodes / 825 choices, 32 speaking characters, 161 voiced lines.

## Working Vey (residents)
Sixteen street residents got names, trades, carried objects, 65 scheduled stops over 2.45 km of routes, pedestrian avoidance, working gestures and a resident directory (Tab in the map). Environmental storytelling examples worth preserving: hospital patients named the two rain drains Lark and Bass; Della carries painted sunsets to patients who can no longer hear rain; Hessa's twelve shirts; a child's chair facing the street at the inn.

## The Six Islands (press B)
| District | Contents |
|---|---|
| Net Wharf | Fishing boats, auction sheds, dockworkers |
| Saffron Market | Arcades, street food, lanterns |
| City Hall | Council chamber, records, last-rain monument |
| The Aquarium | Tanks, suspended whale sculpture, induction machinery |
| Velvet Quay | Red-light and entertainment: Black Iris cinema, Ruby Wake music hall |
| Freight Cut | Gang territory: Gilt Crows and Tide Hounds |

About 5,448 m² more walkable space, seven bridges, 24 businesses (four per district), 42 explorable addresses and 61 floors in total.

**Vehicles.** Six steam cabs and three canal launches became drivable: acceleration, braking, reversing, collision checks, horns, first- and third-person cameras, saved positions, paid passenger and cargo runs, crew-specific upgrades.

**Gangs.** *Gilt Crows* hold the day shift around the cranes and want trade and work for displaced labourers (reward: cab acceleration). *Tide Hounds* speak for night crews and flood-displaced people and want shelter and lifeboat access (reward: launch handling). Cross-faction relationship: Ludo (Crows ferryman) and Viri (Hounds dyer).

**Quests.** The Old Tram Depot (night shelter or repair workshop with rooms), The Cost of a Name (Iven), Thirty Yards (Dita), The Pit Roll (Vale), The Spare Coil (Sol), A Voice on the Water (Rue), First Lift (Brack), The Blue Score (Ludo and Viri).

## Problems Found and Fixed
- Two workers occupying one spot at the dyeworks after about four minutes.
- Startup crash from the eye-animation system reading an old character data layout.
- Editor compile error, stale vehicle notification, wrong driving-camera captures, hidden interior signage.
- **Disk space**: C: fell to ~0.5 GB mid-build and 433 MB at one final check. Portable installs shared large files with the staged game.

## Limits the Agent Stated
- Waterfront runs on a repeating six-minute evening loop, not a 24-hour simulation.
- Vehicles are dispatched to the player; no boarding animation, passengers or traffic.
- Several interiors share a recognisable layout; distant skyline is scenery.
- Gangs have presence and quests, not a simulated conflict.

## Key Takeaways
1. Twelve districts, their buildings, residents and quests already exist; check here before inventing new names.
2. Homeless and displaced residents are written as individuals with jobs and stakes, tied to a housing quest.
3. This older city predates the art-direction reset in ch04 and has not received the later quality passes.

## Connects To
- **ch04**: the owner's reaction to the next scale-up and the arid steampunk rules.
- **ch06**: steam carriage rebuilt at higher quality.
- **glossary**: all names above.
