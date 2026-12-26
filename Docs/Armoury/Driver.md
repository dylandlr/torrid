# The Driver, Oakum's revolver

Chosen by dyl on 26 Dec 2026 ("this wheel based one is solid, let's go with that"). It is the worked example for the [gun design workflow](../../.agents/skills/torrid-gun-design/SKILL.md). The name is a working name.

## The card
| Line | |
| --- | --- |
| Rule | Seven chambers stand like spokes in an upright wheel. Only the front one is heated. The steam left in the barrel after a shot turns the wheel, but only if the shot was strong |
| Cycle | The front charge heats for up to .6 s. The trigger rolls a nut that lets the rivet go. Leftover steam runs back through the copper pipe under the barrel and a drilled way in the frame to a small cylinder, whose piston swings a rocker, whose pawl pushes the wheel round by one spoke. The piston goes home and the pawl lifts clear |
| Choice | How long to let the front spoke heat. From .4 s the leftover steam turns the wheel and the next pull is short and light; at .6 s the shot is at its hardest. Sooner than .4 s the wheel stalls partway and the finger has to haul it round with a long heavy pull |
| Price | Heat comes one spoke at a time, so seven strong shots can't be hurried. A cold or dry front spoke stops the gun |
| Tell | The gauge by the rear sight climbs with the front spoke's pressure. The window over a spent spoke is empty. The reed settles into its note when the shot is full |
| Reload | The fired spoke always stops at the brass funnel, up and forward. The other hand drops in one charge (a copper rivet on a cup of water) at any moment, and a thumb rolls the wheel back for the next |
| Nearest guns | Orbea's gas-piston revolver of 1863 (gas turned a normal cylinder, and there was no choice in it); the Porter turret rifle (upright wheel turned by hand); the Protector palm pistol. The measuring tool puts all of them .73 or further away |

## Numbers (`Tools/armoury/driver_steam.py`)
| Wait | Pressure | Speed | Energy | The wheel |
| --- | --- | --- | --- | --- |
| .25 s | 21 bar | 41 m/s | 11 J | moves 5° and stalls |
| .30 s | 31 bar | 51 m/s | 16 J | 16° |
| .35 s | 43 bar | 60 m/s | 23 J | 37° |
| **.40 s** | 58 bar | 69 m/s | 30 J | the first shot that turns it, in 60 ms |
| .50 s | 101 bar | 86 m/s | 46 J | turns in 34 ms |
| **.60 s** | 165 bar | 104 m/s | 67 J | turns in 24 ms; no gain from waiting longer |

These are for the 5 inch barrel dyl asked for (127 mm from the wheel to the muzzle) and a 10.5 mm drive piston; the first version's barrel was 17 mm shorter.

So there are two good rhythms. *Just enough* (.40 s, about 2.1 shots a second) for anything soft, such as a cicada; *full* (.60 s, about 1.6 a second, and 67 J a hit) for anything in armour. Full shots also do the most damage a second, so the short rhythm only pays when 30 J is enough. That is the thing to test first in the game. Anything quicker than .40 s is a mistake or an emergency. For scale, the Black Lacquer gives about 58 J from a lighter, faster ball.

Heating asks about .8 kW of the reed and .45 g of water a shot. The piston travels 9.55 mm. The wheel's step pulls the muzzle down half a degree, which is too little to build a feature on.

## Built like a real revolver
dyl, 26 Dec: "try to combine the driver design with a real revolver design as a base or at least constantly comparing its form factor so that it still comes out looking like a manufactured product." The first model was a wheel with parts hung round it. It is now laid out as a solid-frame service revolver, and `driver_compare.py` lays it over the Webley in [US patent 688,217](https://patentimages.storage.googleapis.com/pdfs/US688217.pdf) (1901) at one scale after each change.

| | Driver | Real guns |
| --- | --- | --- |
| Length | 268 mm | 273 mm, S&W 1917 with a 5.5 in barrel; 287 mm, Webley Mk VI with 6 in |
| Barrel | 127 mm (5 in) | 102 to 152 mm |
| Frame thickness | 16 mm | not found in a source |
| Wheel or cylinder | 69 mm | 43.4 mm, S&W N-frame |
| Height, without the ring | about 160 mm | 137 mm, S&W 1917; 150 mm, Colt New Service |

- **Taken from them:** one forged frame with a flat top strap, notch and blade on that strap, an octagon barrel screwed into a shouldered root, a tube under the barrel, a side plate held by slotted screws, a flat strap guard, a hump above the hand, bone that meets the frame on one arc.
- **Different because of the rule:** the window is round and the frame is taller, because a wheel stands in it. The front of the frame slopes so that the loading port sits square to the spoke it feeds.
- **Price:** both sights stand on the strap, 50 mm apart, as on a snub-nosed gun. The bore runs through the middle of the wheel, so a sight on the muzzle would need a mast 45 mm tall. That mast was the least believable part of the first model.
- **Blind judges**, fresh eyes each time: 5.5 of 10, then 6, then 6. Fixed from their lists: the forging is thickest at the wheel and rounds off towards the back and the strap; one octagon lug carries the barrel; the drive cylinder has a flat screwed cap and stays inside the frame's outline, clear of the thumb; the guard is a thicker strap with a proper root; screws are flush and slotted; the engraving sits in bordered panels. The final shape has not been judged. Refused: a front sight at the muzzle, for the reason above.

## Safe to hold
At rest two loaded spokes point roughly back at the shooter, 26° above and below straight back (the first pictures were described to dyl as having one; it is two), and spokes pass through straight back while the wheel steps. This is the fault that sank the Porter rifle. Here the solid iron frame closes the whole way round the wheel, with openings only at the barrel and the loading port, and a chamber behind it has its steam port shut, so it sits near 120 °C and 2 bar; even a weak shot needs ten times that.

## Checked and not checked
- `driver.py --check` moves every working part through the turn, the piston's return, the trigger pull and the loading, against everything near it: **no part passes through another** (26 Dec, again after the rebuild below). It caught four faults that the still pictures hid: a trigger that swung forward, a ratchet cut backward, a crosshead hitting its guide and a rim rubbing the slides.
- The sights line up over the wheel in the player's view.
- 219 parts, 88,000 triangles, moving parts on named bones.
- Not checked: Oakum's real hand on the grip, the game's lighting, the light and heavy trigger in play. The film shows no hands.

`driver_film.py` renders the cycle: two shots at real speed, one 40 times slower, then three charges loaded.

## Two forms inside a Webley's outline

dyl, 26 December, on the rebuilt gun beside the Webley: "doesnt look enough like the revolver." `Tools/armoury/driver_form.py` therefore starts from the drawing's own outline (barrel on top, window, hinge, hammer, guard, grip) and fits the wheel into it:

- `side`: a fluted seven-shot cylinder sits in the Webley's window. The seven-spoked wheel, its rod and its piston sit on the left of the frame and turn that cylinder.
- `under`: the wheel stands in the window below the barrel, with its chambers along the rim. The frame has to be deeper to hold it.

`under` stayed a shape study. `side` was chosen and is described next.

## The shape climbed from form A
dyl, 26 Dec: "good now do a hill climb loop to produce a better form factor for this design", and then chose form A on the card. `driver_climb.py` ran 13 rounds. Each changed one or two parts four ways; two judges, new each round, scored the shuffled shapes against the Webley out of 40, on real, line, one piece and own. The best average led the next round. All genes, scores and faults: `Concepts/Sevenpenny/driver_climb.json`; the final shape is its `winner`.

- **Won:** tapered eight-sided barrel with a long lug; wheel sunk into a ringed well; shorter grip; bigger wheel with the piston in its own trough; a frame back that follows the wheel; bone panels let into one frame that runs down to the cap; upswept hammer and a fuller trigger; one long curve from hammer to grip.
- **Lost:** a crisp Webley heel (rounds 9 and 12), larger bone (9), heavier hammer (10 and 12), narrower butt (12 and 13), one forged shell (2). The climb stopped because the judges still asked for these. Differences under about 1 point are noise.
- **Start against winner, judged blind again:** 21.75 against 29.5. Both judges also said that the start is nearer to the Webley at the heel: its sharp prawl and straight barrel are service-revolver marks the winner gave up for the round back.
- **How it works:** one stroke of the piston and its return turns the small wheel once and moves the cylinder on by one chamber. Barrel and cylinder tip down on the hinge to load. The hammer cocks 33 degrees, the trigger moves 9.5.
- **Checked:** turning, shooting, opening and ejecting; no part passes through another.
- **Not done for this shape:** detail levels, baked 4K maps, rig for Unreal, Oakum's hand on the grip.

### dyl's marks on the schematic, 26 December
"make the radius smaller", "add a steam gauge", "keep the barrel more straight" (with a level line drawn from mid-barrel to the muzzle). The result is `shape` in `driver_climb.json`, and the scripts build that; `winner` keeps what the judges chose.
- **Wheel:** 24.8 mm across instead of 33.2, with its well and the back of the frame drawn in after it. Crank and piston are unchanged.
- **Barrel:** no taper. The top edge is level from frame to muzzle; the lower edge is parallel. The climb had preferred a taper; dyl's word goes first.
- **Gauge:** on the shield's left, between latch and wheel, its face leaning back and up so that the player can read it. It reads the top chamber, 0 to 200 bar in 240 degrees: the charge's base presses on a sealed capsule behind the heating ring, and a thin tube carries that pressure round to the dial, so no steam joint is needed at a cylinder that turns. The red mark at 58 bar is the least that turns the cylinder. Bone `needle`.

### Its schematic (`Tools/armoury/driver_schematic.py`)
![The Driver's patent-style plate](Concepts/Sevenpenny/Driver_schematic.png)

Outlines and sawn metal come from the 3D model. The lock, reed, steam ways, ejector and click were designed on this sheet and are not in the 3D model yet.
- **Heat:** cocking the hammer pushes the mainspring's strut down, its hook lets go of the reed, and the reed rings while the hammer is up. A copper bar carries the ampoule's heat to the top chamber only. When the hammer falls the hook stills the reed.
- **Shot:** the hammer strikes a safety bar, which only the trigger raises; the striker pushes a rod through the charge and the ball out of its crimp.
- **Drive:** a vent 39 mm behind the muzzle leads leftover steam down through the hollow hinge pin to the 9 mm cylinder. The wheel's shaft carries a cam pin that lifts a hand, as in any revolver, against the cylinder's star.
- **Strokes:** the trigger's arm moves 5.7 mm and the hammer's toe needs 5.0; the hand lifts 6.7 and a tooth is 6.6 (tight: the click has to finish the turn). Thinnest wall 1.9 mm, at the front of the grip's hollow.
- **Fault it found:** the small steam cylinder was too short for its 10 mm stroke. It is 3 mm longer now; turning, shooting and opening were checked again without a collision.
- **Open:** the steam numbers assume the vent sees only the pressure at the ball's exit. The vent is uncovered while the ball still has 39 mm to go, so the wheel gets its push slightly earlier and the ball loses a little.

### Its numbers (`Tools/armoury/driver_form_steam.py`)
Only the chamber in line with the barrel heats. Steam left in the barrel blows into a 9 mm cylinder; the piston pushes for 160 degrees of the small wheel, which moves the seven-shot cylinder on by one chamber, and the wheel's swing carries the piston home.

| Wait | Pressure | Speed | Energy | Next chamber up | Piston home |
| --- | --- | --- | --- | --- | --- |
| .30 s | 31 bar | 53 m/s | 17 J | stalls at 21 of 51 degrees | |
| .35 s | 43 bar | 62 m/s | 24 J | stalls at 49 degrees | |
| **.40 s** | 58 bar | 72 m/s | 32 J | 27 ms | 42 ms |
| .50 s | 101 bar | 90 m/s | 50 J | 17 ms | 24 ms |
| **.60 s** | 165 bar | 108 m/s | 73 J | 13 ms | 18 ms |

The smaller wheel is lighter and would turn the cylinder from .35 s already, so the click spring is stiffer (.050 Nm, was .030) to keep .40 s as the least. .35 s now nearly makes it.

The armored gun has two pistons of 6.5 mm in place of one of 9 mm and keeps the same limits: [DriverClimbAAA.md](DriverClimbAAA.md).

So the rule dyl chose the gun for survives: a shot of .40 s or more loads the next chamber by itself, a hastier one stalls and the trigger must finish the turn. Friction, the vent's speed and the heating are assumptions, stated in the file. The wheel's crank had to be moved for this: as first drawn, the piston could push for only a third of its stroke.

`driver_form_film.py` renders the cycle with the photographed metals; the slow shot uses this curve.

Its surfaces, engraving and wear: [DriverCare.md](DriverCare.md).
