# How guns work, and what steam changes

dyl, 26 Dec 2026: "study all the mechanisms that can go into a gun, all the different types of guns, [loading] types, firing types, and more, so we can get truly unique guns."

A gun does eleven jobs. Every gun ever made is one answer to each. This page lists the answers, what went wrong with the odd ones, and what changes when the push is steam. Step 2 of the [gun design workflow](../../.agents/skills/torrid-gun-design/SKILL.md) picks from it, and `Tools/armoury/mechanisms.py` measures how far a new pick is from 48 real guns.

A link means that the source was read for this study. ° means common knowledge that was not checked: look it up before a design leans on it. The steam column is our own reasoning, and any number in it comes from our own solver.

## What the study says
1. **Changing one answer gives a variant. Tying two together gives a new gun.** The odd guns that worked let one job pay for another: recoil turns the [Webley-Fosbery's](https://en.wikipedia.org/wiki/Webley%E2%80%93Fosbery_Automatic_Revolver) cylinder, and in the [Gast](https://en.wikipedia.org/wiki/Gast_gun) each barrel's kick loads the other. So ask what is left over after a shot, and what could live off it.
2. **Strange guns failed for few reasons:** dirt in open grooves, gas leaking at a joint, one shot setting off the next, a loaded chamber facing the owner, or slowness. Each is a ready-made weakness for the player to manage.
3. **Steam does things powder can't.** It can wait, be metered, be shut off halfway, turn back into water and *pull*, and be caught and used again. Powder does one thing, once. The best unused ground is there.
4. **Steam also has costs powder doesn't:** time to heat, water, and cold metal that eats the push. In Vey the water is the serious one.

## 1. Make the push
| Way | Real example | What went wrong or right | With steam in Vey |
| --- | --- | --- | --- |
| Powder in a case | Almost every modern gun | Simple and strong; one fixed strength | Not ours |
| Boiler and valve | [Holman Projector](https://en.wikipedia.org/wiki/Holman_Projector), steam version | Steam condensed in the pipes and it would not fire | The Black Lacquer's way. Keep the pipe short or hot |
| Water heated under pressure, then let go | [Perkins' steam gun, 1824](https://www.asme.org/topics-resources/content/jacob-perkins) | About 65 atmospheres and up to 1,000 balls a minute; turned down for its furnace, slow start and leaking tubes | The Driver's way: each shot carries its own water |
| Stored air | [Girardoni air rifle](https://en.wikipedia.org/wiki/Girardoni_air_rifle) | About 30 useful shots, each weaker than the last; some 1,500 pump strokes to refill | A flask of hot brine fades in the same way, and it can be felt |
| Spring and piston ° | Air rifles | Quiet; heavy to cock | Steam can do the cocking |
| Rocket | [Gyrojet](https://en.wikipedia.org/wiki/Gyrojet) | Weak at the muzzle, stronger further out | A flask of boiling water that flies on its own jet: harmless up close |
| Spinning wheel | [Winans' gun](https://en.wikipedia.org/wiki/Winans_Steam_Gun), [others](https://en.wikipedia.org/wiki/Centrifugal_gun) | No blast, poor aim | A turbine; the flywheel's twist fights the wrist |
| Several charges along the barrel | [V-3](https://en.wikipedia.org/wiki/V-3_cannon) | Timing was the whole problem | Valves can keep the time |
| Small strong chamber, large weak barrel | [High-low system](https://en.wikipedia.org/wiki/High%E2%80%93low_system) | Large shells from a light gun | Suits a grenade thrower |
| A heavy piston squeezing a light gas | [Light-gas gun](https://en.wikipedia.org/wiki/Light-gas_gun) | Extreme speed; one burst disc a shot | Too large for a hand |
| Dynamite shell pushed by air | [Dynamite gun](https://en.wikipedia.org/wiki/Dynamite_gun) | A gentle push for a touchy shell | Steam is gentle too: throw fragile things |
| Piston held inside | [OTs-38 revolver](https://en.wikipedia.org/wiki/OTs-38_Stechkin_silent_revolver) | No gas gets out, so almost no noise | Better than powder: trapped steam condenses and draws the piston back by itself |
| **The air's own weight** | Vacuum cannon ° (laboratory toy) | Weak in small bores; needs a cap on the muzzle | **Only steam can do this in a hand:** fill the barrel, chill it, and the vacuum pulls the shot in. The water comes back |

## 2. Hold the next shots
| Way | Real example | What went wrong or right |
| --- | --- | --- |
| Nothing: one at a time | [Falling, tilting, rolling and hinged blocks, break-open](https://en.wikipedia.org/wiki/Action_(firearms)) | Strong and simple; every shot is a decision |
| More barrels | [Volley, pepperbox, duckfoot, Nock](https://en.wikipedia.org/wiki/Multiple-barrel_firearm), [duckfoot](https://en.wikipedia.org/wiki/Duckfoot_pistol) | Heavy; the Nock's seven barrels kicked too hard ° |
| A second, different barrel | [LeMat](https://en.wikipedia.org/wiki/LeMat_Revolver) | Shot barrel in the middle of the cylinder: two guns on one axis |
| Turning cylinder | Colt ° | Leaks at the joint |
| Upright or flat wheel | [Turret guns](https://en.wikipedia.org/wiki/Turret_gun), [Porter rifle](https://historynet.com/the-porter-turret-rifle-ingenious-features-yet-inherently-flawed/), [Protector palm pistol](https://en.wikipedia.org/wiki/Protector_Palm_Pistol) | The Porter always had loaded chambers facing its user. The Protector was squeezed in the fist and sold well |
| Sliding bar | [Harmonica gun](https://en.wikipedia.org/wiki/Harmonica_gun) | Sticks out at the side and shifts its balance |
| Endless chain | [Treeby](https://www.forgottenweapons.com/rifles/treeby-chain-gun/), [Guycot](https://www.forgottenweapons.com/guycot-40-shot-chain-pistol-video/) | 14 chambers, or 25 to 40 shots in a pistol; fiddly |
| Stacked in one barrel | [Superposed loads](https://en.wikipedia.org/wiki/Superposed_load) | One could set off all the rest |
| Loose powder and ball in the stock | [Kalthoff](https://en.wikipedia.org/wiki/Kalthoff_repeater), [Cookson or Lorenzoni](https://en.wikipedia.org/wiki/Cookson_repeater) | Astonishingly fast for the 1600s; costly, and a leak could blow up the stock |
| Tube | [Volcanic](https://en.wikipedia.org/wiki/Volcanic_Repeating_Arms), lever rifles | The balance moves as it empties |
| Screw | [Evans](https://en.wikipedia.org/wiki/Evans_Repeating_Rifle), [helical magazines](https://en.wikipedia.org/wiki/Helical_magazine) | Up to 34 shots; failed its dust trial |
| Box, clip, drum, belt | [Magazines](https://en.wikipedia.org/wiki/Magazine_(firearms)) | The modern answers, and so the least surprising |

**Steam changes:** stacked loads can't set each other off, because water doesn't burn. A shot needs no case, only a ball and some water, so the two can be carried, spent and run out *separately*.

## 3. Move the next shot in
| What pays | Real example | Note |
| --- | --- | --- |
| The hand | [Bolt, lever, pump, screw plug](https://en.wikipedia.org/wiki/Action_(firearms)), [Ferguson](https://en.wikipedia.org/wiki/Ferguson_rifle) | The Ferguson loads lying down |
| The trigger finger | Double-action revolver ° | Long, heavy pull spoils the aim |
| Recoil | [Short, long, inertia](https://en.wikipedia.org/wiki/Recoil_operation), Webley-Fosbery | A limp wrist can stop it; the Fosbery's grooves jammed in mud |
| Gas | [Gas-operated](https://en.wikipedia.org/wiki/Gas-operated_reloading); the 1863 Orbea in [automatic revolvers](https://en.wikipedia.org/wiki/Automatic_revolver) | **The Orbea is the Driver's nearest ancestor:** gas on a piston turned a normal cylinder |
| The case pushing back | [Blowback and its delays](https://en.wikipedia.org/wiki/Blowback_(firearms)) | Needs weight or a trick to hold it shut for long enough |
| The barrel dragged forward | [Schwarzlose 1908](https://en.wikipedia.org/wiki/Schwarzlose_Model_1908) | Sharp kick; nearly the only one of its kind |
| The other barrel | [Gast gun](https://en.wikipedia.org/wiki/Gast_gun) | If one stops, both stop |
| Clockwork | Revolvers of 1841 and 1854, [same page](https://en.wikipedia.org/wiki/Automatic_revolver) | Wound beforehand; the spring is a second supply to run out |
| A motor | [Chain gun](https://en.wikipedia.org/wiki/Chain_gun), [revolver cannon](https://en.wikipedia.org/wiki/Revolver_cannon) | A dud is simply thrown out and firing goes on |

**Steam changes:** the push goes on after the shot has left, so there is time to do slow work with it. A weak shot leaves too little, and so the shot's strength decides whether the gun loads itself. The Driver is built on that.

## 4. Seal it
Brass case (it swells) °; cylinder that slides forward onto the barrel ([Nagant](https://en.wikipedia.org/wiki/Nagant_M1895), 15 to 45 m/s gained); screwed taper ([Puckle](https://en.wikipedia.org/wiki/Puckle_gun)); [open chamber closed by the frame](https://en.wikipedia.org/wiki/Dardick_tround); [caseless turning breech](https://en.wikipedia.org/wiki/Heckler_%26_Koch_G11); the wad itself; no seal at all. **Steam changes:** a leak is white and hisses. The player can see and hear how worn the gun is, and a leaking joint can scald.

## 5. Set it off
[Slow match, wheel lock, snaphaunce, flint, cap, needle, pin](https://nij.ojp.gov/nij-hosted-online-training-courses/firearms-examiner-training/module-03/ignition-systems). The wheel lock was wound like a clock, and a lost spanner meant a dead gun. **Steam changes:** nothing is lit. The trigger opens a valve or lets go of the shot, so there is always a *before*: heating, filling, waiting. That time is the player's to use or to cut short.

## 6. The trigger
[Single action, double action, both, set trigger, squeeze bar, thumb](https://en.wikipedia.org/wiki/Trigger_(firearms)); squeezed in the fist (Protector); cranked °. **Steam changes:** a trigger can be a tap. How far and how long you pull can decide how much leaves.

## 7. The barrel
Smooth, rifled °, choked °; [narrowing](https://en.wikipedia.org/wiki/Squeeze_bore), faster but soon worn out; several; none, as in the rocket. **Steam changes:** the barrel's heat matters. Cold iron eats the push of a boiler gun, and hot iron ruins a vacuum gun.

## 8. Take the kick
Into the hand; a sliding barrel or a floating action (sections 3 and G11); [as much thrown backward as forward](https://en.wikipedia.org/wiki/Recoilless_rifle). **Steam changes:** the thing thrown backward can be water. In Vey that means paying for a steady hand with somebody's drink.

## 9. Clear what is left
Case thrown out, all pushed out together, or [kept in the gun](https://en.wikipedia.org/wiki/Cartridge_trap). **Steam changes:** what is left is hot wet steam. It can be let out, give away the player, drive something, or be cooled and drunk.

## 10. Tell its state
Loaded-chamber pins °, open bolts °. Games: one unmistakable mark on each gun and clear reload beats ([VALORANT](https://playvalorant.com/en-us/news/dev/how-the-valorant-arsenal-was-built/)); no two guns with the same use ([seven suggestions](https://gamedeveloper.com/design/7-suggestions-for-having-interesting-weapons-in-shooters)); feel matters more than effect ([Killing feels](https://gamesradar.com/killing-feels-why-sensation-using-game-weapon-more-important-its-effect)). **Steam changes:** water glasses, gauges, sweat on cold brass, pitch of a reed.

## 11. Fail
Dud, double feed, dirt, leak, breakage. **Steam changes:** cold, dry, scaled up with salt, or stuck half open. Each is slow and can be seen coming, which is fairer to a player than a sudden jam.

## Ground nobody stands on
| Tie | Why powder can't | State |
| --- | --- | --- |
| Leftover push loads the next shot, and only if the shot was strong | A cartridge is always the same strength | **The Driver** |
| The shot is pulled by a vacuum, and the water returns | Burnt gas doesn't condense | Card: the Inhale |
| Several stacked shots, and the player taps off how many go | Powder sets off the rest | Card: the Stack |
| The kick is cancelled with water the player could have drunk | Nothing of value is thrown back | Card: the Counterpoise |
| The piston never leaves and draws itself home | Burnt gas stays gas | Card: the Ram |
| Ball and water run out separately | A cartridge holds both | Not tried |
| The flywheel's twist steers the gun | Not steam's own | Not tried |

The four cards, with their numbers and gates, are in [Cards.md](Cards.md).

## The measuring tool
`python Tools/armoury/mechanisms.py near "source=...,store=..."` gives a card's nearest guns from 0 (the same) to 1 (nothing in common). `draw 12` proposes odd but buildable combinations. The weights are our judgement, and the choices were coded by hand. **Far away is not good:** it only shows that an idea isn't a copy. The gates decide whether it is any good. For scale: the Black Lacquer scores .40 and the Driver .73.
