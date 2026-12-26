# Street design system

The shared parts and rules for Vey's streets. The generator and the hand-made streets use the same parts, so the city behind a composed street does not look like another game.

Status: used on [Hall Lane](FirstStreet.md), filmed in Unreal, and in the [twelve blocks round it](Rows.md), not filmed yet. Both are off by default. Numbers are starting values, not findings. This extends [ArtDirection.md](../ArtDirection.md) and [CityKits.md](../CityKits.md). Where they disagree with this page, they win until dyl says otherwise.

## What stays, what changes, what goes

| Already in the project | Verdict | Why |
|---|---|---|
| "Tight lots share party walls", "corner lots", "signage above the first floor" (`ArtDirection.md`) | **Keep, and finally do** | The generator does not follow it |
| Street graph, survey seeds, lot numbers and doors stay put (`ArtDirection.md`) | **Keep** for named shops, halls, trams and story places. **Change** for ordinary lots, behind a switch | A closed corner cannot be made without moving some lots |
| Adjacent addresses never share a silhouette, canopy, bay and sign (`ArtDirection.md`) | **Keep, and test it** | No test exists today |
| District signatures (`CityProduction.md`) | **Keep** | They are good and unused in the colours |
| Limits: 1.6 M block triangles, 2.4 M with machines, p95 under 16.7 ms, p99 under 33.3 ms (`CityProduction.md`) | **Keep** | |
| Ash Stairs: three authored façades on 32.4 m | **Keep as the standard of finish** | Best fronts in the city, on a road too wide to prove a closed street |
| Returns kit: jamb, lintel, coping, shade bracket, drain elbow, column foot (`CityProduction.md`) | **Keep** as this system's "pieces" | |
| `FC_07` display module (`CityKits.md`) | **Reuse** in the first shop | |
| Window scenes (`Docs/Oriel`) | **Change** where the room can be entered | The window must not lie |
| Four tower families | **Keep, but rare** | A landmark needs quiet around it |
| Green cross, red cross, zebra crossing, roller shutters | **Retire** | Modern tells |

## The five structural rules

These make a street Vey's in plain grey, before any sign or colour. They are tested that way.

| Rule | Starting value |
|---|---|
| **Shade is bought** | Arcade 2.6 m deep on the sunny side in rich wards, awnings 1.2 to 1.8 m in ordinary ones, patched cloth in poor ones |
| **The water line can be followed** | Condenser on the roof, one pipe down the front, tank or tap at the bottom, on at least every third building |
| **Upper rooms bridge the Cuts** | One bridge room per 40 m of Cut, underside at 3.4 m or higher |
| **Scoops face one wind** | One bearing for the whole city, 10 degrees of spread |
| **The block's middle belongs to the tap** | A walled court with one locked tap and one way in |

## The style slot

Colour and surface style are **not** set here. The lore book thread is choosing Vey's art style. Until then these have a job and no value, and streets are judged in today's materials.

| Token | Job |
|---|---|
| `style.wall.{light,mid,dark}` | Three wall values per district that separate at 50 m |
| `style.trim` | Openings and edges, always apart from the wall in value |
| `style.accent.regime` | Valve authority only, nowhere else |
| `style.lamp`, `style.edge`, `style.wear` | Lamp colour by district; how edges and age are drawn |

## Measurements that are set

| Token | Starting value |
|---|---|
| `storey` | 3.6 m as now; ground floor 4.2 m for shops, 5.0 m for civic |
| `front.width` | 6 to 12 m on Rows and Markets, against 10 to 30 m today, so doors come about twice as often |
| `bay` | 1.8 to 3.2 m, one value per building, different next door |
| `line.setback` | 0.24 to 0.7 m |
| `gap.party` / `gap.passage` | 0 / 1.6 to 2.6 m, at most one per side of a block, always leading somewhere |
| `height.lane / street / market / avenue` | 3 to 4, 3 to 5, 4 to 6, 4 to 7 storeys, if dyl agrees to lower Kettle Mile |
| `landmark` | One per view; tall buildings spaced by a rule, not by luck |

Kinds of dirt have causes: `wear.salt` (tide lines), `wear.hand` (queue rails, door edges), `wear.steam` (streaks below vents), `wear.patch` (repair). No random grunge, and no puddles: damp belongs beside a tap, a vent or a leak.

## Street types

These use the generator's existing four ranks, so no new road network is needed.

| Type | Rank, wall to wall | For | Must have | Never |
|---|---|---|---|---|
| **Cut** | 0, 10 m | Back way, service, trouble | A bridge room or pipe overhead, one door that matters, a bend or an end | A row of shopfronts, except beside a tram hall |
| **Row** | 1, 14 m | Homes, small trades | Steps, shared tap, cloth shade | A tower |
| **Market** | 2, 20 m | Shops, queues | Awning line, water point, signs readable at 25 m | 8 m of blank ground floor |
| **Main** | 3, 30 m | Tram, freight, authority | Something in the middle: rails, viaduct, main pipe, stalls | A long clear view with no end |
| **Yard** | park and market blocks | Work, water, assembly | Buildings on the edges round today's centrepieces | An open edge on more than one side |

The first street tests a Cut with a few shops at its hall end, an allowed exception because the tram brings customers. Market rules stay untested until the quarter.

**The ground follows use.** Paving changes at doors, drains and cart routes, not in a tile pattern. Every drain has a pipe that leads to it. Levels change by a step or ramp at least once per Market or Row.

## Fronts

![Five fronts, a street section and corners](Fronts.svg)

| | Shop | Dwelling | Workshop | Civic | Works |
|---|---|---|---|---|---|
| Width | 7 to 10 m | 6 to 8 m | 9 to 14 m | 10 to 16 m | 8 to 14 m |
| Base | 4.2 m, stall riser 0.6 m | 3.6 m, three steps | 4.8 m, cart door 3.2 m | 5.0 m, solid, barred | No base line |
| Share of openings, base / middle | 55% / 25% | 20% / 22% | 45% / 15% | 12% / 25% | 6% / 3% |
| Depth of window reveal | 0.25 m | 0.35 m | 0.15 m | 0.5 m | 0.3 m |
| Sticks out | Awning, blade sign | One balcony | Hoist, stack | Cornice 0.4 m | Ribs, pipes |
| Top | Scoop attic | Roof terrace with cloth | Saw-tooth lights, one stack | Heavy cornice, dial | Condenser fins |
| Right | Trade read from its goods with the sign hidden | You can tell which floor has water | The machine decided the door | Nothing for sale, nowhere to wait | Rhythm from ribs, not windows |
| Wrong | A generic glass box with a trade name | Same window on every floor | Decorative gears | Friendly | Two in a row |

**Rules for any front.** The middle zone has at most one odd bay in five. Only the top breaks the roofline. In any five fronts in a row, no trade and no roof form comes twice. No more than one window in six is lit.

**Corner front.** Two dressed faces and a cut corner with the door, a clock, a tap or a shrine. First version: an ordinary rectangular lot run out to the corner, plus a dressed side wall and a corner piece that is geometry only. A true wedge-shaped lot is for hand-made corners.

**Shop signs at three distances.** Painted wall or roof letters at 50 m, a blade at 25 m, a small name over the door at 5 m. No modern pictograms.

## The shortage layer

Every trace answers two questions: who put this here, and who pays? Two to five per side of a block, and wealth shows by having none.

| Exists already | Add |
|---|---|
| Capped take-offs, water points, chit office, meter bridges, ration towers | Seals with an owner's tag, queue wear, a shut notice, a blue zero, a cup measure cut in a doorpost, a dry trough put to another use |

## Rooms

![Plans of a shop, a dwelling, a workshop and a valve office](Rooms.svg)

- **Fit first.** The room is inside the building's own outline. If the plan does not fit, change the plan, not the walls.
- **Then the job.** One large object says what the room is for.
- **Then the route.** Goods, waste, water and people each have a way in and out. There is always a view into a second space.
- **Then one light,** on the object or the table. Edges go dark.
- **Then one trace of a person** and one of shortage: the gap on the shelf, the lock on the jar.
- **The window tells the truth.** If you can enter, the window shows the room, or it is curtained, shuttered or salted over. Otherwise today's window scenes stay.

## Keeping it alive

A new part needs a purpose, a line in this page and three places that use it. Changes land in the part first, then in streets. Old Chimes keeps its own district and may adopt parts when its thread chooses.
