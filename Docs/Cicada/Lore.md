# What the city already says about the cicadas

A study of Torrid's own writing, made on 24 December 2026 to guide the redesign. "In the game" means it is in the game's guides or book now. "Proposed" means nobody has approved it yet.

## In the game

- **Who owns them.** The Office of the Water Mains. The fitters send them out along the pipes above the tram lines. ([field guide](../StormFlight.html))
- **Why they exist.** Fitters used to press an ear to a rail to hear a leak. Then the third tram line opened, and its bells drowned the sound.
- **How they listen.** They have reeds in their throats. A thread of escaping steam changes a reed's pitch.
- **Who reads the result.** Clerks keep the tune of each street on a roll of punched paper. At Kettle Mile one roll has carried the same extra note for seventeen years. It comes from a pipe that was removed the day the rain stopped.
- **What people say.** "If the brass starts singing, put a cup under the joint."
- **The flock.** Two wardens, 80 mm across, fly first. Ten smaller scouts follow in pairs. They are back within ten seconds, then rest 51 to 98 seconds.
- **Where they live.** On a pressure roost, a 1.57 m brass nest with a pressure gauge, in the tram halls at Kettle Mile, Crane Orchard, Westing Yard and Tern Gardens.
- **They have a smuggler cousin.** The salt widow is a tiny clockwork cicada with see-through mica wings. Couriers use it to carry scraps of secret letters. ([illustrated book](../Rainbook/README.md))

## Proposed in the story bible

- A cicada tests the gap between two strokes of a pipe. Pilots call its double click an omen. Its regulator has a small window with a ring of cartilage inside that tightens on the second stroke. ([world records](../VeyStory/World.md), record `brass`)
- "Keep mechanical cicadas legible as machines. A cicada clicking twice near a pipe may simply be doing its job." ([The Second Throat](../VeyStory/README.md))

## Charged brine is the wrong fuel

The first proposal for replacing the spring was a thimble of charged brine. The lore argues against it. Charged brine gives its heat once, cannot be recharged, and is the city's scarcest thing. Spending it every minute on a pipe inspection would make no sense in Vey.

The roost already offers a better answer. It is called a pressure roost and has a gauge on it. A real cicada feeds by pushing its beak into a plant and drinking. So the new proposal is that the cicada **drinks from the steam main through its needle**. It fills its glass abdomen with hot water under pressure, flies its ten seconds on that, and comes back for more. Real fireless locomotives worked this way, running on a tank of hot water filled at the depot.

## What this changes in the design

| Part | Decision | Reason |
| --- | --- | --- |
| Metal | Old brass, not black iron | The saying is about brass singing. The guide calls the wardens brass. |
| Abdomen | Glass tank of hot water | It is the fuel tank. The level falls during a flight. |
| Eyes | Lantern Lens and Shutter, with some of Tide | dyl's mix. The water still works as a gauge. |
| Needle | Hollow, fits a valve on the roost | It is how the insect drinks. |
| Throat | Working vocal folds | dyl's choice. It began as five steel reeds. See the [voice study](Voice.md). |
| Wing mechanism | Drum Back | Steam pressure drives a bellows, with no spring or gears. |
| Wings | Leaded glass | Kept from Leadlight. The clear mica look belongs to the salt widow. |
| Sizes | One design at two sizes | Wardens and scouts already differ by size. |

The double click can come from the back plate, once as it snaps down and once as it snaps up. Real cicadas sing by buckling a ribbed plate in much the same way.

The picture `Concepts/stage1c/l1_mains_warden.jpg` shows all of this together. Still to fix in the concept art: the throat reeds are too small, the needle is almost missing in flight, and the float in each eye looks too much like a cartoon pupil.

## What would have to change elsewhere

Nothing here has been changed yet. If dyl accepts the design, these no longer match it:

- The field guide and `Docs/StormFlight.md` describe winding, a 24-tooth gear, a 16-tooth gear and a crosshead. The loupe asks the player to watch a brass wheel turn.
- `Source/Torrid/ClockDrive.inl` and `ClockGeometry.inl` run and draw that clockwork, and `Tools/test_storm.py` checks it.
- The illustrated book has four pages on it: Count in pairs, One tooth picked out, Two millimetres of flight, and Time enough for a tram. Newer edits to the book sit on a separate branch, so agree any change there first.
- The story bible's playable reading stops a cicada by holding its key. Lifting its needle off the pipe could do the same job.
