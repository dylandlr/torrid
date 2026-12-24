# Gun sounds

What each gun would sound like, worked out from its pressures, sizes, masses and speeds, and how the sounds in the game are made.
The first set was calculated from these sums. dyl turned it down as low quality: its shots were over in 40 ms and had no body. The game now uses ElevenLabs recordings that dyl approved. The sums still say which part moves when, and what it is made of.
`Tools/armoury/gunsound/physics.py` does the sums and prints them. "Computed" means from the formula named, not measured on a real thing.

## The thought experiment

**Firing.** There is no powder, so there is no fire and no long push of hot gas. What makes the noise is 35 bar of steam let go through a 10 mm hole.

1. The shot leaves like a cork. The steam behind it jumps out and shoves the air: one very short push, about .13 ms.
2. For under 2 ms the steam roars out near three times the speed of sound. A jet that small and that fast roars high, near 10 kHz. Shock cells in it add a faint tone that slides from 5 to 15 kHz as the pressure falls.
3. The barrel overshoots. The pressure inside drops .14 bar below the air outside, and cold air rushes back in. The tube then sounds like a stopped pipe until it dies away: 420 Hz for the pistol's 18 cm, 710 Hz for the Capstan's 10.5 cm. This is the note that tells the guns apart.
4. The hand feels the push, and it reaches the ear through the arm as a short thud.

So the shot is a snap, a push and a hollow note, all over in about 50 ms, and not a bang with a rumble. Air rifles, the nearest real thing, measure 117 to 134 dB at the shooter's ear and powder pistols 148 to 171. Our estimate is near 155, and high, because it leaves out what a strong pulse loses on the way.

**Projectile.** Both shots leave at half the speed of sound, so neither cracks. A ball this size sheds whirls about 3,000 times a second. It is flying away, so the shooter hears that a third lower, near 2 kHz, sinking as it slows. A 10 mm steel ball rings at about 270 kHz, far above hearing. All that can be heard of a hit is the click of the stop and whatever it strikes. It stays round, so it doesn't whine off a wall as a torn bullet does. The Capstan's capsule splits, slaps its brine on the stone and drops two bits of shell.

| | Black Lacquer | Capstan |
|---|---|---|
| Steam at the muzzle | 34.9 bar, 350 C | 36.1 bar, 350 C |
| Most of the steam is out in | 1.9 ms | 1.2 ms |
| Jet | Mach 2.7, 1,070 m/s | Mach 2.8, 1,080 m/s |
| Middle of the roar | 10.4 kHz | 9.8 kHz |
| Shock tone | 5.6 to 15 kHz in 1.7 ms | 5.2 to 15 kHz in 1.1 ms |
| Empty barrel | 420 Hz | 710 Hz |
| Shot | 166 m/s, Mach .49 | 168.5 m/s, Mach .50 |
| Flight note, at the shot and as heard | 2,990 and 2,000 Hz | 2,890 and 1,930 Hz |

**Moving parts.**

| Part | What happens | What it should sound like |
|---|---|---|
| Pistol slide | .42 kg comes home at .15 m/s: .005 J | a soft clack. The barrel tube bends at 2.1 and 5.9 kHz |
| Pistol spring | six turns of 1.2 mm wire | a faint twang at 720 Hz |
| Reeds | 66 mm steel | 180 and 189 Hz, nine beats a second, in step with the light |
| Ampoules | 5.5 mm glass, .35 mm wall | they ring near 35 kHz, so they tick and never chime. The steel rail under them pings at 2.5 kHz |
| Capstan barrels | .82 kg turned and stopped each shot: .64 J, 136 times the slide | eleven teeth in 36 ms, then the hardest knock on either gun. The shaft bends at 255 Hz, the gears ring at 9 kHz |
| Hopper | 1 mm glass, 49 mm wide, twenty steel shells | knocks near 1.1 kHz |
| Feed tube | glass full of thick brine | a tap with no ring |
| Refill | dry steam through a pinhole into the drum | a thin high hiss, 85 and 73 ms |
| Ooze and brine | slosh at 4 to 31 Hz | too slow to hear. Only the bubbles and the slap are heard |

In short, the pistol is a snap over a soft, humming machine. The Capstan is a shorter, higher snap over a machine that is nearly as loud as its shot.

## The four noises of each gun

| Noise | Files |
|---|---|
| Firing | `<Gun>Fire_muzzle_blast`, `_muzzle_tail` |
| Mechanism | the rest of `<Gun>Fire_`, and `<Gun>Dry_` |
| Reload | `<Gun>Reload_`, with drawing and putting away in `<Gun>Equip_` and `<Gun>Holster_` |
| Projectile | `<Gun>Shot_flight`, `_wall`, `_cicada`, four takes each |

75 cues, 216 files. The first 69 cues follow the clips through `GunEvents.json` and `SteamSoundTable.inl`. The projectile's are played by the shot itself (`Source/Torrid/ShotSound.cpp`), so they are in no clip's list. The drop in pitch is already in the flight files: the engine must not add its own. The travel time is not: the game adds it.

## How it is made

- ElevenLabs SFX v3 made one finished recording each for the shot, the mechanism, the hit and the reload of each gun, from the detailed prompts in `takes.json` (names starting `v3`). dyl approved those eight. Two fly-bys, one for each shot in the air, were made the same way afterwards.
- `build.py bank` cuts them at the clip's own times. The files of one reload, played by the game, add up to the approved recording again. The Capstan's recording is quicker than its clip, so it is laid down in four runs. The whole mechanism recording is heard as each gun is drawn; a shot plays its knocks alone.
- Small movements the recordings leave out (cloth, needles, a sip of steam) are short cuts of single takes, kept quiet.
- The first take of each file is the recording as approved. The others shift by a few cents and tenths of a dB, so a burst never repeats.
- Everything was made on the free plan, so it is not licensed for sale, and upgrading later does not change that. Make it again on a paid plan before Torrid is sold.
- Masters are 48 kHz 24-bit. Game files are 48 kHz 16-bit, mono, and stereo only for the shot's echo.
- `build.py mix` puts the sounds on a film and prints how far each part stands above the rest.
- `python Tools/test_gunsound.py --bank OUT` measures the finished files: format, levels, how long a shot lasts, and that each knock lands on its event.

## In the game

`-TideTest=Bell -LacquerShots [-Capstan] -GunTape`, without `-UseFixedTimeStep` and `-NoSound`, runs the gun film against the wall clock and writes the game's own mix to `Saved/Screenshots/GunTape.wav` instead of pictures. It starts with the film's first picture (`Source/Torrid/GunTape.h`).

`python Tools/test_gunsound.py --bank BANK --tape DIR --voice DIR` checks that mix. The shot joins its echo as in the approved recordings, within 2 dB. It stands against Baker's voice as in the trial7 films, within 1 dB. The reload's clear knocks land with the hands, within 40 ms: the engine starts sounds in blocks of 21 ms and the game steps every 17 ms. On a tape Baker always says a reload line, so there is a voice to measure against. The tape folder holds `BlackLacquer_tape.wav` and `Capstan_tape.wav`; the voice folder holds Baker's game files.

The first tapes (trial8, 23 December) failed the first two checks. The shot was at the same level for both guns, but 6 dB too weak beside its own echo, and too weak beside Baker by 5.4 dB with the pistol and 4.2 dB with the Capstan. There were two causes, both fixed in `TideAudio.cpp`:

- A shot is one recording cut into a mono blast and a stereo echo. Unreal splits a mono sound between the speakers so that the gains add up to 1, so each side had half the blast and all of the echo. `GunCue` now plays mono gun sounds at twice the level of the echo. `build.py mix` had the same fault, so films made before 24 December have it too.
- Every `VO_` file went through the speaking tube, an effect for the town's brass horns. It made Baker's lines 2 to 3 dB louder and added its colour and echoes. `VO_Baker_` files now play as they were mastered.

The game plays everything 3 dB lower than the files, all sounds alike. Films made with `build.py mix` are raised or lowered as a whole to a peak of -1 dB, so compare the shot with the voice, not one film's shot with another's.

`SteamSound.h` decides what plays and when, with no engine types. `UTideAudio::GunCue` places each cue on its bone with Unreal's 3D audio, early and with exact silence in front, so a click does not move with the frame rate. A new shot cuts the last one's works in 20 ms, and a reload given up stops in 40 ms. The echo drops 3 dB while the player speaks. Without the files the older single takes play as before.

Install: copy `game/*.wav` into `Content/AudioSource`. Audio stays out of git. After a clip is retimed, run `build.py table`.

## Not settled

- The shock tone is known from steady jets. Whether one forms in a jet 2 ms long, and how loud, was not found.
- The capsule's wobble, 38 turns a second, is a guess. So is the .06 used for the side force on the ball, which was measured on a larger sphere in faster flow.
- Parts are treated as plain bars, rings and discs, free of what they are bolted to. Real notes would be lower and duller.
- Walls are always stone. Metal, wood and glass would each need their own hit.

## Sources

- Screech and convection speed: Mercier, Castelain and Bailly, [JFM 2017](https://acoustique.ec-lyon.fr/publi/mercier_jfm17.pdf), eq. 1.1.
- Shedding from a ball, Strouhal number .18: Norman and McKeon, [Experiments in Fluids 2011](https://authors.library.caltech.edu/records/x4tex-ztr68). Side force: [Norman's thesis](https://doi.org/10.7907/sed1-5250).
- Small balls click and do not ring, and contact time: Chadwick, Zheng and James, [2012](https://www.cs.cornell.edu/projects/Sound/impact/PrecomputedAccelerationNoise2012.pdf), eq. 7.
- Air rifles at the ear: Lankford and others, [2016](https://pmc.ncbi.nlm.nih.gov/articles/PMC4896309/). Firearms: Meinke and others, [2017](https://pmc.ncbi.nlm.nih.gov/articles/PMC5634813/).
- From memory, not looked up for this: the roar's Strouhal number of .2, the share of a jet's power that becomes sound, bubble pitch (Minnaert), and the notes of bars, rings and discs.

The first version leaned on published talks and articles about Dishonored, BioShock and Fallout. None of their audio was used.
