# Every sound Torrid needs

Written by `Tools/soundbank/listing.py`. 167 new sounds in 622 takes. The game code names 51 of them, all behind `-NewSounds`; the other 116 are made and wait for a place to play.
Which one is good is for a person to say: nobody had listened to them when they were chosen. The recordings, prompts and settings are listed in `Tools/soundbank/bank.json`.

## What the game already had

| Sounds | Where they come from | With the new bank |
|---|---|---|
| Both guns, 216 files | ElevenLabs, 23 December, free plan | Kept. They have no commercial licence, so they must be made again before a sale. |
| Baker's lines, 61 | ElevenLabs, 23 December, free plan | Kept. The same licence problem. |
| Dryhands' voice and winding, 25 `DH_` files | ElevenLabs, 24 December, paid plan | Kept. The bank adds their step, joint, fall and hit. |
| Rain score | The Measure of Rain | Kept. |
| Player's step on city streets: 1 cue for every floor | Made from code | Replaced by a sole for the floor, a coat, and now and then a buckle or leather. |
| `Lift`: one cue for doors, rides, lifts and buying | Made from code | Replaced by separate door, shop bell, lift, tram and coin sounds in Greater Vey. |
| City air in Greater Vey | None | Seven of the fourteen places, one low layer under them, and sixteen far sounds. |
| Citizens' steps by outfit, bells, trials, wards, works | Made from code, 106 files | Kept. Dryhands get their own step. |

## The new bank

Level is the loudest tenth of a second in dBFS before distance; loops are given by their average.

### Footsteps

One set for each floor, with separate runs, stairs and sneaking. Sneaking has no low end.

| Sound | What it is | Takes | Level | In the game |
|---|---|---|---|---|
| `FT_Cobble` | footsteps in boots on stone | 10 | -26 | with `-NewSounds` |
| `FT_CobbleRun` | running footsteps on stone | 10 | -23 | with `-NewSounds` |
| `FT_CobbleWet` | footsteps on wet stone | 10 | -26 | with `-NewSounds` |
| `FT_Flag` | footsteps in hard shoes on a stone floor | 10 | -26 | with `-NewSounds` |
| `FT_FlagRun` | running footsteps on a stone floor | 10 | -23 | with `-NewSounds` |
| `FT_Iron` | footsteps on a metal grating | 9 | -26 | not yet |
| `FT_IronRun` | running footsteps on metal | 10 | -22 | not yet |
| `FT_LandHard` | a heavy body thud landing on the ground | 5 | -18 | not yet |
| `FT_LandSoft` | a person jumping and landing on the ground | 5 | -24 | not yet |
| `FT_Rug` | soft footsteps on carpet | 10 | -26 | not yet |
| `FT_Salt` | footsteps crunching on gravel or snow | 10 | -26 | not yet |
| `FT_Scuff` | shoes scuffing and scraping on gritty ground | 6 | -34 | not yet |
| `FT_SneakStone` | quiet slow footsteps | 8 | -38 | not yet |
| `FT_SneakWood` | quiet slow footsteps on a creaking wooden floor | 10 | -37 | not yet |
| `FT_StairDown` | footsteps going down stairs | 10 | -26 | not yet |
| `FT_StairUp` | footsteps climbing stairs | 8 | -26 | not yet |
| `FT_Water` | footsteps splashing in shallow water | 8 | -26 | not yet |
| `FT_Wood` | footsteps on wooden floorboards | 10 | -26 | with `-NewSounds` |
| `FT_WoodRun` | running footsteps on wood | 10 | -23 | with `-NewSounds` |

### The player's coat and gear

Close and dry, as if recorded against the body. The game lays these over each step.

| Sound | What it is | Takes | Level | In the game |
|---|---|---|---|---|
| `FO_Buckle` | small metal buckles and keys jingling | 6 | -40 | with `-NewSounds` |
| `FO_Coat` | rustling of heavy cloth | 4 | -36 | with `-NewSounds` |
| `FO_CoatRun` | cloth flapping | 4 | -33 | with `-NewSounds` |
| `FO_Crouch` | heavy clothing rustling | 3 | -36 | not yet |
| `FO_Leather` | leather creaking | 3 | -40 | with `-NewSounds` |
| `FO_MaskClose` | a small metal mechanism snapping shut | 3 | -26 | not yet |
| `FO_MaskOpen` | a small metal mechanism sliding open with clicks | 3 | -26 | not yet |
| `FO_Pickup` | picking up an object from a wooden table | 6 | -26 | not yet |
| `FO_Reach` | cloth and glove rustling | 6 | -36 | not yet |

### Blade

Oakum's folding sword: drawing, swinging and what it strikes.

| Sound | What it is | Takes | Level | In the game |
|---|---|---|---|---|
| `BL_Brine` | liquid sloshing in a glass bottle | 6 | -30 | not yet |
| `BL_Draw` | a sword being drawn from its scabbard | 4 | -20 | not yet |
| `BL_HitBody` | a dull punch hitting a body | 6 | -20 | not yet |
| `BL_HitBrass` | a sword striking metal | 6 | -20 | not yet |
| `BL_HitStone` | metal scraping and chipping stone | 4 | -20 | not yet |
| `BL_HitWood` | an axe chopping wood | 6 | -20 | not yet |
| `BL_Parry` | swords clashing | 6 | -20 | not yet |
| `BL_ReedsRing` | a soft metallic hum ringing | 2 | -32 | not yet |
| `BL_Sheathe` | a sword being put into its scabbard | 6 | -20 | not yet |
| `BL_Swing` | a sword whooshing through the air | 6 | -25 | not yet |
| `BL_SwingHeavy` | a heavy whoosh through the air | 6 | -22 | not yet |

### Dryhands

A padded iron shoe with one gear tooth in it, so nobody takes them for a person.

| Sound | What it is | Takes | Level | In the game |
|---|---|---|---|---|
| `DH_Fall` | metal parts crashing to the ground | 3 | -21 | not yet |
| `DH_Hit` | a dull hit on metal with rattling springs | 3 | -20 | not yet |
| `DH_Joint` | a small geared motor or ratchet turning | 8 | -35 | with `-NewSounds` |
| `DH_Step` | mechanical robot footsteps with gear clicks | 10 | -27 | with `-NewSounds` |

### Cicadas

Wings, song, drinking and breaking.

| Sound | What it is | Takes | Level | In the game |
|---|---|---|---|---|
| `CI_Break` | glass and small metal parts shattering | 3 | -24 | not yet |
| `CI_Click` | a small metal clicker clicking | 3 | -24 | not yet |
| `CI_Drink` | steam hiss and gurgling water | 3 | -24 | not yet |
| `CI_Land` | an insect buzz stopping | 3 | -24 | not yet |
| `CI_Pass` | an insect buzzing past | 3 | -24 | not yet |
| `CI_Song` | a cicada or reed instrument singing | 3 | -28 | not yet |
| `CI_Takeoff` | an insect's wings starting to buzz | 3 | -24 | not yet |

### Vesper

The walnut and brass machine.

| Sound | What it is | Takes | Level | In the game |
|---|---|---|---|---|
| `VS_Blades` | metal blades sliding against each other | 3 | -25 | not yet |
| `VS_Joint` | a slow mechanical gear turning with wood creaking | 3 | -25 | not yet |
| `VS_Pot` | a puff of steam and a lid closing | 3 | -25 | not yet |
| `VS_Step` | mechanical footsteps of a wooden and metal machine | 8 | -25 | not yet |

### Power armour

Heavy, sealed and steam-driven.

| Sound | What it is | Takes | Level | In the game |
|---|---|---|---|---|
| `AR_Arm` | a hydraulic machine moving | 3 | -26 | not yet |
| `AR_Hit` | a loud clang on thick metal plate | 6 | -19 | not yet |
| `AR_Seal` | metal latches locking and an air hiss | 3 | -19 | not yet |
| `AR_Step` | giant heavy metal robot footsteps | 8 | -21 | not yet |
| `AR_Vent` | a blast of high pressure steam | 3 | -19 | not yet |

### Powers and health

Each power is made of a material: breath, leaves, ice, brine.

| Sound | What it is | Takes | Level | In the game |
|---|---|---|---|---|
| `PW_Brine` | liquid gushing with electric fizz | 3 | -23 | not yet |
| `PW_Flask` | a person drinking from a bottle | 3 | -18 | not yet |
| `PW_Hurt` | a man grunting as he is hit | 6 | -20 | not yet |
| `PW_ListenIn` | whispers and an inward breath of air | 3 | -29 | with `-NewSounds` |
| `PW_ListenOut` | ghostly whispers fading | 3 | -31 | not yet |
| `PW_Slip` | a supernatural whoosh of wind | 2 | -24 | not yet |
| `PW_Still` | ice cracking and a low hollow boom | 3 | -23 | not yet |

### Machines and trams

Weight and precision, never squeaks.

| Sound | What it is | Takes | Level | In the game |
|---|---|---|---|---|
| `MC_Burst` | a burst of steam from a valve | 3 | -22 | not yet |
| `MC_Carriage` | an old steam car or cart passing by | 2 | -26 | not yet |
| `MC_Chuff` | a steam engine chuffing | 6 | -20 | not yet |
| `MC_Drip` | water dripping into a metal pan | 6 | -36 | not yet |
| `MC_Hoist` | a chain hoist rattling | 2 | -27 | not yet |
| `MC_Hoopoe` | a clockwork toy bird | 3 | -26 | not yet |
| `MC_Lever` | a heavy metal lever clunking | 3 | -20 | not yet |
| `MC_LiftGate` | a metal lattice gate sliding shut | 3 | -20 | not yet |
| `MC_LiftStart` | an old elevator starting | 3 | -20 | with `-NewSounds` |
| `MC_LiftStop` | an old elevator stopping with a clunk | 3 | -20 | with `-NewSounds` |
| `MC_TowerBell` | a large church bell tolling | 1 | -17 | not yet |
| `MC_TramArrive` | a train arriving and braking at a station | 2 | -26 | with `-NewSounds` |
| `MC_TramDepart` | a steam train departing | 2 | -25 | not yet |
| `MC_TramDoors` | train doors opening with a pneumatic hiss | 3 | -23 | not yet |
| `MC_TramGong` | a tram bell ringing | 3 | -20 | not yet |
| `MC_Valve` | a squeaky metal valve wheel turning | 3 | -20 | with `-NewSounds` |

### Doors and objects

What hands touch in the city.

| Sound | What it is | Takes | Level | In the game |
|---|---|---|---|---|
| `OB_Awning` | canvas flapping in the wind | 2 | -28 | not yet |
| `OB_Bottle` | a glass bottle breaking | 3 | -19 | not yet |
| `OB_Coin` | a coin dropping and spinning on wood | 4 | -22 | with `-NewSounds` |
| `OB_Crate` | a wooden crate dropped | 4 | -22 | not yet |
| `OB_Cup` | a ceramic cup set down | 6 | -29 | not yet |
| `OB_DoorClose` | a wooden door closing | 4 | -22 | with `-NewSounds` |
| `OB_DoorOpen` | a wooden door opening | 3 | -22 | with `-NewSounds` |
| `OB_Drawer` | a wooden drawer sliding open | 4 | -22 | not yet |
| `OB_Glass` | glass bottles clinking | 6 | -29 | not yet |
| `OB_IronDoorClose` | a heavy metal door slamming shut | 3 | -22 | not yet |
| `OB_IronDoorOpen` | a heavy metal door opening | 3 | -22 | with `-NewSounds` |
| `OB_LampLight` | a gas flame igniting | 4 | -22 | not yet |
| `OB_Letter` | unfolding paper | 4 | -31 | not yet |
| `OB_Lock` | a key turning in a lock | 5 | -22 | not yet |
| `OB_Page` | turning the pages of a book | 3 | -31 | with `-NewSounds` |
| `OB_ShopBell` | a small shop door bell ringing | 2 | -22 | with `-NewSounds` |
| `OB_Shutter` | a metal roller shutter closing | 4 | -22 | not yet |
| `OB_Sign` | a creaking hanging sign | 3 | -28 | not yet |
| `OB_Stamp` | a rubber stamp thump on paper | 3 | -22 | not yet |
| `OB_Tap` | a squeaky water tap turned on | 4 | -22 | with `-NewSounds` |
| `OB_Tool` | a metal tool dropped on a floor | 4 | -22 | not yet |

### Menus and signals

Clockwork, paper and glass.

| Sound | What it is | Takes | Level | In the game |
|---|---|---|---|---|
| `UI_Back` | a soft small latch click | 3 | -29 | not yet |
| `UI_Close` | closing a heavy book | 3 | -25 | with `-NewSounds` |
| `UI_Confirm` | a soft button click | 3 | -25 | not yet |
| `UI_Done` | a cello and glass harmonica playing a warm note | 1 | -24 | not yet |
| `UI_Fail` | a clock spring unwinding with a low bell | 1 | -19 | not yet |
| `UI_Find` | a magical glass bell chime | 2 | -19 | not yet |
| `UI_Map` | unfolding a large paper map | 3 | -25 | with `-NewSounds` |
| `UI_Move` | tiny clock ticks | 6 | -32 | not yet |
| `UI_Open` | opening a leather book | 3 | -25 | not yet |
| `UI_Shutter` | a camera shutter | 3 | -25 | not yet |

### Far sounds

Single sounds from somewhere out of sight. None could be mistaken for somebody close by.

| Sound | What it is | Takes | Level | In the game |
|---|---|---|---|---|
| `SP_BellFar` | a distant bell tolling | 2 | -24 | with `-NewSounds` |
| `SP_BirdBig` | a large bird calling | 4 | -24 | with `-NewSounds` |
| `SP_BirdSmall` | small birds chirping | 4 | -24 | with `-NewSounds` |
| `SP_Cough` | people coughing | 4 | -29 | with `-NewSounds` |
| `SP_DoorFar` | a door slamming in the distance | 4 | -24 | with `-NewSounds` |
| `SP_Gust` | a gust of wind | 4 | -29 | with `-NewSounds` |
| `SP_HammerFar` | a distant hammer on an anvil | 4 | -24 | with `-NewSounds` |
| `SP_HornFar` | a distant ship horn | 2 | -29 | with `-NewSounds` |
| `SP_Hum` | a person humming | 4 | -31 | with `-NewSounds` |
| `SP_IronGroan` | metal groaning | 3 | -31 | with `-NewSounds` |
| `SP_Laugh` | muffled people laughing | 4 | -30 | with `-NewSounds` |
| `SP_PipeKnock` | knocking on metal pipes | 4 | -24 | with `-NewSounds` |
| `SP_ShoutFar` | people shouting in the distance | 4 | -24 | with `-NewSounds` |
| `SP_Speaker` | a distant loudspeaker announcement | 3 | -24 | with `-NewSounds` |
| `SP_SteamFar` | distant steam release | 3 | -29 | with `-NewSounds` |
| `SP_Thunder` | distant thunder | 3 | -21 | not yet |
| `SP_TramFar` | a distant train passing | 2 | -31 | with `-NewSounds` |

### Places

The air of each place. These loop.

| Sound | What it is | Takes | Level | In the game |
|---|---|---|---|---|
| `AM_BackStreet` | a quiet empty alley | loop | -39 | with `-NewSounds` |
| `AM_Clock` | creaking metal in a large hollow building | loop | -38 | not yet |
| `AM_Hotel` | a quiet room with a ticking clock | loop | -42 | with `-NewSounds` |
| `AM_Market` | a crowd of people talking in a market | loop | -38 | with `-NewSounds` |
| `AM_Playhouse` | a theatre audience murmuring | loop | -38 | not yet |
| `AM_Quay` | water lapping at a dock | loop | -38 | not yet |
| `AM_Roof` | wind blowing over a roof | loop | -38 | not yet |
| `AM_Salt` | wind blowing in a desert | loop | -38 | not yet |
| `AM_Street` | a quiet city street with distant people | loop | -38 | with `-NewSounds` |
| `AM_TeaShop` | inside a small cafe with a kettle simmering | loop | -38 | not yet |
| `AM_TramHall` | a large reverberant train station hall | loop | -38 | with `-NewSounds` |
| `AM_Tunnel` | low rumble and hum of pipes in a tunnel | loop | -38 | with `-NewSounds` |
| `AM_Undercroft` | water dripping in a cave | loop | -38 | with `-NewSounds` |
| `AM_Works` | a factory with steam engines running | loop | -32 | not yet |

### Weather

These loop.

| Sound | What it is | Takes | Level | In the game |
|---|---|---|---|---|
| `WX_RainHood` | rain pattering on a hood | loop | -34 | not yet |
| `WX_RainRoof` | rain on a roof heard from inside | loop | -34 | not yet |
| `WX_RainStreet` | rain falling on a street | loop | -34 | not yet |
| `WX_Storm` | a howling storm wind | loop | -28 | not yet |

### Unease

Low layers laid under a place. These loop.

| Sound | What it is | Takes | Level | In the game |
|---|---|---|---|---|
| `DR_Deep` | a dark deep drone | loop | -44 | with `-NewSounds` |
| `DR_Glass` | an airy glass drone | loop | -44 | not yet |
| `DR_Tense` | a tense scraping drone | loop | -44 | not yet |

### Machines and body, running

Loops that belong to one thing or to the player.

| Sound | What it is | Takes | Level | In the game |
|---|---|---|---|---|
| `LP_ArmorIdle` | a heavy machine humming | loop | -32 | not yet |
| `LP_CicadaFlock` | a swarm of insects buzzing | loop | -32 | not yet |
| `LP_CicadaWings` | an insect's wings buzzing | loop | -32 | not yet |
| `LP_DryhandIdle` | a slow clock ticking | loop | -38 | not yet |
| `LP_GasLamp` | a gas flame burning | loop | -32 | not yet |
| `LP_GearsLarge` | large heavy gears turning | loop | -32 | not yet |
| `LP_GearsSmall` | a clockwork mechanism ticking | loop | -32 | not yet |
| `LP_Hiss` | steam hissing steadily | loop | -32 | not yet |
| `LP_Launch` | a small boat engine | loop | -32 | not yet |
| `LP_Lift` | an elevator motor running | loop | -32 | not yet |
| `LP_Listen` | a slow heartbeat underwater | loop | -26 | not yet |
| `LP_LowLife` | a heavy heartbeat | loop | -24 | not yet |
| `LP_MaskBreath` | breathing through a mask | loop | -32 | not yet |
| `LP_Tap` | water running from a tap | loop | -32 | not yet |
| `LP_TramRide` | inside a moving train | loop | -32 | not yet |
| `LP_VesperPot` | water simmering in a pot | loop | -32 | not yet |
