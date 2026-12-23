# Gun events

The times come from the numbers that build the clips (steam.py, capstan_mech.py, lacquer.py, capstan.py) and from
SteamPistol.h. Sound, voice, effects and the camera all take their cues from the file this writes, by event name, so a
clip can be retimed without touching what hangs on it: python Tools/armoury/events.py

Seconds. In 'fire', 0 is the shot itself: the game hits and flashes at once, and the clip starts lead s in, at the shot.
In 'dry' 0 is the trigger. In 'reload' 0 is the start of the reload clip; the left hand sets off before it, so those are negative.
'at' names the bone that carries the sound or effect. 'to' is the end of a movement or a held sound.

Written by `Tools/armoury/events.py`. `GunEvents.json` beside it has the same rows for programs.

## Black Lacquer

Weapon slot 0, key 1. 6 shots, one every 0.215 s while firing. The Fire clip starts at 0.05 s, the moment of the shot.

| Bone | Part |
|---|---|
| `muzzle` | open end of the barrel |
| `slide` | barrel, reeds and ampoule rail, one sliding piece |
| `striker` | rear of the drum |
| `clip` | ampoule rail |
| `fill_0` | first of six brine ampoules, front to back, to fill_5 |
| `reed_top` | upper reed |
| `reed_low` | lower reed |
| `trigger` | trigger |
| `spring` | recoil spring |
| `frame` | lacquered body, drum and grip |

### Fire

| Event | From | To | On | What happens |
|---|---|---|---|---|
| `striker_falls` | -0.014 |  | `striker` | steel pin on the valve seat, dry tick |
| `muzzle_blast` | 0.000 | 0.025 | `muzzle` | dry steam leaves at 35 bar; crack, then a short roar; no powder flame |
| `ampoule_spends` | 0.000 | 0.145 | `fill_n` | the n-th ampoule empties as its heat goes into the drum; glass creaks, light drains from it |
| `pulse` | 0.000 | 0.145 | `frame` | the heat runs from the ampoule through the gold seams to the drum |
| `reeds_ring` | 0.001 | 0.500 | `reed_top` | both reeds ring at 180 Hz and die away with a time constant of .22 s |
| `slide_back` | 0.000 | 0.010 | `slide` | barrel slides back 9.0 mm on its spring |
| `slide_home` | 0.034 |  | `slide` | steel on the brass post ring; the loudest mechanical sound of the shot |
| `drum_refills` | 0.012 | 0.097 | `frame` | hiss of steam climbing back to pressure |
| `striker_cocks` | 0.150 | 0.250 | `striker` | pin drawn back, soft double click at the end |
| `trigger_resets` | 0.110 | 0.190 | `trigger` | small click |

### Dry

| Event | From | To | On | What happens |
|---|---|---|---|---|
| `trigger_pulled` | 0.000 | 0.035 | `trigger` | take-up |
| `striker_falls` | 0.050 |  | `striker` | hollow tick, no steam |
| `striker_cocks` | 0.160 | 0.260 | `striker` | pin drawn back |

### Reload

| Event | From | To | On | What happens |
|---|---|---|---|---|
| `hand_sets_off` | -0.250 | 0.130 | `hand_L` | sleeve and leather; the gun rolls to show its left side |
| `latch_opens` | 0.040 | 0.100 | `clip` | latch lets go and the rail springs out 14 mm |
| `hand_takes_rail` | 0.130 |  | `clip` | finger and thumb close on the tab |
| `rail_draws_clear` | 0.150 | 0.450 | `clip` | steel rail slides out of the lugs, six glasses chatter |
| `old_rail_away` | 0.400 | 0.900 | `clip` | carried down and out of sight; dropped in the pouch at .90 |
| `new_rail_up` | 1.000 | 1.350 | `clip` | full glasses clink, brine sloshes, glow comes up into view |
| `rail_slides_in` | 1.100 | 1.440 | `clip` | rail back along the lugs |
| `hand_lets_go` | 1.460 | 1.800 | `hand_L` | fingers open, sleeve |
| `latch_shuts` | 1.470 | 1.550 | `clip` | latch pulls the rail home the last 14 mm: solid double clack at 1.55 |
| `reeds_wake` | 1.550 | 1.900 | `reed_top` | the clack sets both reeds humming |
| `seams_light` | 1.550 | 1.900 | `frame` | glow runs from the full rail back along the seams |
| `gun_returns` | 1.580 | 1.900 | `frame` | back to the aim; ready to fire at 1.90 |

### Equip (planned, times may move)

| Event | From | To | On | What happens |
|---|---|---|---|---|
| `gun_rises` | 0.000 | 0.300 | `frame` | cloth and leather, up from below right |
| `striker_cocks` | 0.220 | 0.300 | `striker` | double click |
| `reeds_wake` | 0.300 | 0.750 | `reed_top` | low hum swells and settles |
| `seams_light` | 0.300 | 0.750 | `frame` | glow runs from the ampoules to the drum |
| `ready` | 0.300 |  | `frame` | may fire from here |

### Holster (planned, times may move)

| Event | From | To | On | What happens |
|---|---|---|---|---|
| `gun_drops` | 0.000 | 0.200 | `frame` | cloth |

## Capstan

Weapon slot 4, key 5. 20 shots, one every 0.17 s while firing. The Fire clip starts at 0.034 s, the moment of the shot.

| Bone | Part |
|---|---|
| `muzzle` | lowest barrel, the one that fires; it does not turn |
| `barrels` | five barrels and their gears |
| `feed` | feed gear under the hopper |
| `pump` | sight bar and upper ram |
| `ram` | index ram and pawl, below |
| `wheel` | brass counter-wheel under the frame |
| `counter` | rear gear |
| `hopper` | glass hopper |
| `cap_00` | first of twenty capsules, to cap_19 |
| `charge` | capsule in the feed tube |
| `medium` | green tank in the frame, seen through the window |
| `relief` | relief valve |
| `lever` | winding lever |
| `needle_a` | boiler dial |
| `needle_b` | tank dial |
| `buffer` | buffer spring |
| `trigger` | trigger |
| `frame` | body and boiler |

### Fire

| Event | From | To | On | What happens |
|---|---|---|---|---|
| `striker_falls` | -0.004 |  | `trigger` | light tick, covered by the shot |
| `muzzle_blast` | 0.000 | 0.022 | `muzzle` | steam leaves at 36 bar; shorter and drier than the pistol |
| `ram_back` | 0.000 | 0.012 | `pump` | sight bar thrown back 4 mm |
| `ram_home` | 0.030 | 0.110 | `pump` | and returns |
| `medium_surges` | 0.000 | 0.125 | `medium` | green fluid is pushed down, froths and rises again |
| `barrels_turn` | 0.011 | 0.047 | `barrels` | a fifth of a turn; eleven ring teeth pass the pinion, quickest half way |
| `barrels_lock` | 0.047 |  | `barrels` | escapement drops in: the hard clank of each shot |
| `wheel_spins` | 0.000 | 0.132 | `wheel` | one full turn, slowing to a stop |
| `capsule_drops` | 0.026 | 0.106 | `hopper` | one capsule falls through the neck; the pile settles |
| `capsule_seats` | 0.106 |  | `feed` | glassy tap in the feed tube |
| `pawl_resets` | 0.096 | 0.126 | `ram` | small ratchet click |
| `boiler_refills` | 0.008 | 0.081 | `frame` | hiss; both needles dip and climb |
| `trigger_resets` | 0.056 | 0.116 | `trigger` | small click |

### Dry

| Event | From | To | On | What happens |
|---|---|---|---|---|
| `trigger_pulled` | 0.000 | 0.030 | `trigger` | take-up |
| `ram_knocks` | 0.034 | 0.050 | `pump` | dull knock with a breath of steam |
| `ram_home` | 0.070 | 0.130 | `pump` | returns |
| `trigger_resets` | 0.120 | 0.200 | `trigger` | small click |

### Reload

| Event | From | To | On | What happens |
|---|---|---|---|---|
| `hand_sets_off` | -0.250 | 0.040 | `hand_L` | sleeve; the gun drops and rolls left; the fingers close round the glass from the open hand |
| `hand_takes_hopper` | 0.040 |  | `hopper` | palm on glass |
| `hopper_unlocks` | 0.050 | 0.160 | `hopper` | a sixth of a turn, then it springs up 12 mm |
| `relief_opens` | 0.080 | 0.340 | `relief` | valve unscrews; steam bleeds off and both needles fall |
| `lever_out` | 0.120 | 0.420 | `lever` | lever swings out, stop at .42 |
| `hopper_lifts` | 0.340 | 0.960 | `hopper` | lifted off and carried down; loose capsules rattle if any are left |
| `new_hopper_up` | 1.020 | 1.360 | `hopper` | twenty capsules rattle, bright green |
| `hopper_sets_down` | 1.120 | 1.520 | `hopper` | glass and steel on the neck, contact at 1.52 |
| `hopper_locks` | 1.700 | 1.840 | `hopper` | twist and catch at 1.84 |
| `relief_shuts` | 1.720 | 2.000 | `relief` | valve screws shut, hiss stops |
| `medium_fills` | 1.720 | 2.120 | `medium` | green rises in the window |
| `lever_winds` | 1.860 | 2.120 | `lever` | fourteen ratchet clicks, wheel makes a full turn, hard stop at 2.12 |
| `hand_lets_go` | 1.860 | 2.150 | `hand_L` | fingers open, sleeve |
| `pressure_up` | 1.900 | 2.200 | `frame` | needles climb |
| `gun_returns` | 1.900 | 2.250 | `frame` | back to the aim; ready to fire at 2.30 |

### Equip (planned, times may move)

| Event | From | To | On | What happens |
|---|---|---|---|---|
| `gun_rises` | 0.000 | 0.380 | `frame` | heavier; capsules rattle in the hopper |
| `barrels_spin_up` | 0.160 | 0.550 | `barrels` | one full free turn, ratchet slowing |
| `barrels_lock` | 0.550 |  | `barrels` | clank |
| `ready` | 0.420 |  | `frame` | may fire from here; a shot cuts the spin short |

### Holster (planned, times may move)

| Event | From | To | On | What happens |
|---|---|---|---|---|
| `gun_drops` | 0.000 | 0.240 | `frame` | cloth and a rattle |
