# The Driver, Oakum's revolver

Chosen by dyl on 26 Dec 2026 ("this wheel based one is solid, let's go with that"). It is the worked example for the [gun design workflow](../../.agents/skills/torrid-gun-design/SKILL.md). The name is a working name.

## The card
| Line | |
| --- | --- |
| Rule | Seven chambers stand like spokes in an upright wheel. Only the front one is heated. The steam left in the barrel after a shot turns the wheel, but only if the shot was strong |
| Cycle | The front charge heats for up to .6 s. The trigger rolls a nut that lets the rivet go. Leftover steam runs down the copper pipe to a small cylinder, whose piston swings a rocker, whose pawl pushes the wheel round by one spoke. The piston goes home and the pawl lifts clear |
| Choice | How long to let the front spoke heat. From .4 s the leftover steam turns the wheel and the next pull is short and light; at .6 s the shot is at its hardest. Sooner than .4 s the wheel stalls partway and the finger has to haul it round with a long heavy pull |
| Price | Heat comes one spoke at a time, so seven strong shots can't be hurried. A cold or dry front spoke stops the gun |
| Tell | The gauge by the rear sight climbs with the front spoke's pressure. The window over a spent spoke is empty. The reed settles into its note when the shot is full |
| Reload | The fired spoke always stops at the brass funnel, up and forward. The other hand drops in one charge (a copper rivet on a cup of water) at any moment, and a thumb rolls the wheel back for the next |
| Nearest guns | Orbea's gas-piston revolver of 1863 (gas turned a normal cylinder, and there was no choice in it); the Porter turret rifle (upright wheel turned by hand); the Protector palm pistol. The measuring tool puts all of them .73 or further away |

## Numbers (`Tools/armoury/driver_steam.py`)
| Wait | Pressure | Speed | Energy | The wheel |
| --- | --- | --- | --- | --- |
| .25 s | 21 bar | 40 m/s | 10 J | moves 5° and stalls |
| .30 s | 31 bar | 49 m/s | 15 J | 16° |
| .35 s | 43 bar | 57 m/s | 20 J | 34° |
| **.40 s** | 58 bar | 65 m/s | 27 J | the first shot that turns it, in 75 ms |
| .50 s | 101 bar | 82 m/s | 42 J | turns in 37 ms |
| **.60 s** | 165 bar | 99 m/s | 61 J | turns in 26 ms; no gain from waiting longer |

So there are two good rhythms. *Just enough* (.40 s, about 2.1 shots a second) for anything soft, such as a cicada; *full* (.60 s, about 1.6 a second, and 61 J a hit) for anything in armour. Full shots also do the most damage a second, so the short rhythm only pays when 27 J is enough. That is the thing to test first in the game. Anything quicker than .40 s is a mistake or an emergency. For scale, the Black Lacquer gives about 58 J from a lighter, faster ball.

Heating asks about .8 kW of the reed and .45 g of water a shot. The piston travels 9.55 mm. The wheel's step pulls the muzzle down half a degree, which is too little to build a feature on.

## Safe to hold
At rest two loaded spokes point roughly back at the shooter, 26° above and below straight back (the first pictures were described to dyl as having one; it is two), and spokes pass through straight back while the wheel steps. This is the fault that sank the Porter rifle. Here a solid iron cradle covers 138° to 322° of the wheel, and a chamber behind it has its steam port shut, so it sits near 120 °C and 2 bar; even a weak shot needs ten times that. The front sight's mast folds back along the barrel for the holster.

## Checked and not checked
- `driver.py --check` moves every working part through the turn, the piston's return, the trigger pull and the loading, against everything near it: **no part passes through another** (26 Dec). It caught four faults that the still pictures hid: a trigger that swung forward, a ratchet cut backward, a crosshead hitting its guide and a rim rubbing the slides.
- The sights line up over the wheel in the player's view.
- 183 parts, 82,000 triangles, moving parts on named bones.
- Not checked: Oakum's real hand on the grip, the game's lighting, the light and heavy trigger in play. The film shows no hands.

`driver_film.py` renders the cycle: two shots at real speed, one 40 times slower, then three charges loaded.
