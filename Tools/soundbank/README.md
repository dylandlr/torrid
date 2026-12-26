# Sound bank

Turns recordings from ElevenLabs into the game's WAVs. The recordings and the WAVs are not in git: the licence doesn't allow loose sound files in public, and they are about 330 MB. They are in the project's shared folder, `sound-bank/raw.zip` and `sound-bank/SoundBank.zip`.

| File | What it does |
|---|---|
| `bank.json` | Every prompt, setting and recording, and which part of which recording is a take |
| `recipe.py` | Takes, cuts, filters, and how loud each sound is in the game |
| `build.py RAW OUT` | Cuts, cleans and levels the WAVs and writes `SoundBankTable.inl` (45 s). `--table` writes only the table |
| `check.py [OUT]` | Checks the table, the names used in the game code, and with OUT the WAVs: format, level, clicks, loop seams, late hits, copies |
| `scene.py OUT scene.wav` | Mixes 78 seconds of the city by the game's rules |
| `page.py OUT scene.wav PAGE [tapes.json]` | Makes the listening page, with recordings from the game if tapes.json names them |
| `path_test.cpp` | Checks `SoundPath.h`, the sums behind the sound physics |
| `ear_test.cpp` | Checks `EarModel.h`, what a head does to a sound, all the way round |
| `walk.py TAPE LOG` | Measures the test walk: direction, distance, walls, delay, pitch, echo. `--self-test` checks the measuring |
| `listing.py` | Writes `Docs/Sound/List.md` |

Needs numpy, scipy and ffmpeg.

To hear it in the game: unpack `SoundBank.zip` into `Content/AudioSource` and start with `-NewSounds`. Without the switch, or without the files, the game sounds as before.

## Making more

Model `eleven_text_to_sound_v3`, prompt influence .5 (.45 for loops).

- Short dry sounds (steps, blows, cloth): ask for "Twelve separate ... silence between each" in about 20 seconds. One clip gives 20 to 60 takes.
- Bells, steam, insects, doors, powers: ask for one event in 3 to 10 seconds and run it several times. In a series they smear together.
- Loops: name things that can be heard. "Steady" and mood words give flat noise.
- Plain words work better than Torrid's own names.

## What the first tape showed (25 December)

The tape was compared with the WAVs by matching waveforms, with the old tape as the control. The tram hall's air, the street's air and the player's footsteps were in the new tape and not in the old. The far sounds could not be found. By the code about five were played, but 4 to 19 dB down for distance, though the recordings are far off already. (An earlier version of this page also blamed muffling behind houses. That was wrong: the city's houses have no collision, so Unreal's own muffling never found them.) No Dryhand could be heard because none was there: that test folder had no `Models/Winders.tide`, so the streets stayed human (`TORRID WINDERS missing` in the log). The city's air lay 11 to 20 dB under the music. So, only with `-NewSounds`: far sounds keep their direction, lose the extra distance, and start 2 to 4 dB lower, the city's air is 5 to 6 dB louder (the Works 4, storm 3), and the music is 8 dB quieter.

## What the second tape showed (26 December, 0bd851a)

Each `TORRID BANK play` line was looked up in the tape at its own time, take and pitch, with the old tape as the control. All 60 of the player's steps, all 84 cloth and gear sounds and all 5 far sounds that began on the tape are in it. The city's air sits 2 to 6 dB under the whole mix, instead of 11 or more. The tape is about 4 dB quieter than the old game, because the music gives way. Passing the mouth of a side street changed the air for under a second, so a new air now has to hold for two seconds. The streets had people again, so the Dryhands' steps had to wait for the third.

## What the third run showed (26 December, 03a2202)

**Speakers** (the clean repeat): 21 of 21 checks pass.

| | wanted | speakers | headphones |
|---|---|---|---|
| Source to the side | one side louder | 60 dB | **1.8 dB, only above 6 kHz: too little** |
| Far ear later | .66 ms, a real head | - | **1.00 ms: too much** |
| 8, 12, 20 m against 4 m | -2.6, -5.6, -14.6 dB | -3.2, -6.4, -16.1 | the same |
| Round a corner | -9.6 dB, treble more | -6.6, treble -12.0 | -9.6, treble -15.0 |
| Behind a house | -20.2 dB, treble more | -18.0, treble -29.4 | -20.4, treble -32.3 |
| Heard from the corner | yes | yes | by time only, not by level |
| Passing at 15 m/s, 1000 Hz | 1046 and 958 at most | 1044 and 960 | 1044 and 963 |
| Click from 20 m | 58 ms late | 58 | 58 |
| Echo, narrow against wide place | stronger | 6.4 dB | 6.3 dB |

So on headphones a direction was only a delay.

**City tape:** of the Dryhands' steps, 34 of 37 within 6.5 m were found at their own time, take and pitch, and 3 of 24 beyond: a step faded out at 8 m, and a Dryhand across the street was silent. They carry to 16 m since cf30edb. Their joints (18 played, 1 found) are quieter than the city round them. All 5 far sounds were found.

Nobody has listened to these tapes yet, and the detection has not been tried with real headphones.

## What the fourth run showed (26 December, cf30edb)

**Dryhand steps** now carry: 37 of 37 found within 6.5 m, 20 of 24 to 8 m, 11 of 17 to 10 m, 5 of 14 to 12 m, 3 of 26 beyond.

**Headphones** failed again. Giving Unreal's "Simple ITD" a level curve made everything lean to the right: +4.4 dB for a sound straight ahead, +11 dB on the right, nothing on the left at any strength. Its pan value has the middle at .5, its gain formula expects it at 0. It also takes the height of a sound for its distance in front, so the delay is full from 6.5 degrees off centre and a passing sound jumps from ear to ear. No setting mends that.

So the game has its own ears now: `EarModel.h` (the sums) and `EarPlugin.cpp` (hands them to Unreal's mixer as the plugin "Torrid Ears"). The far ear hears a sound up to .66 ms later (Woodworth's formula) and duller, the near ear a little brighter (after Brown and Duda, 1997). Straight ahead and behind nothing changes. At 90 degrees the ears differ by under 1 dB at 250 Hz, 10 dB at 2 kHz and 18 dB at 8 kHz. Sounds without `HRTF` in their attenuation, the guns among them, never pass through it.

## What the fifth run showed (26 December, cf68a29)

**Headphones with our own ears:** 26 of 26 checks pass, 0 errors. Straight ahead and behind both ears are equal (0.0 dB). At 30, 60 and 90 degrees the far ear is 6.9, 10.7 and 12.5 dB quieter and .33, .60 and .77 ms later, the same on the left and the right. A sound behind has 4.6 dB less treble than one ahead; that is the only thing that tells the two apart. Distance, corner, house, pitch, delay and echo pass as they do on speakers.

**The street start**, with the new sounds: the hall's air begins 3.4 s after the game is ready, then single far sounds follow. Read from the log, not recorded.

Not tested: real headphones being plugged in, and anybody's ears.

## Recording the game's own mix

`python -B Tools/OakumMotion/PlaySpeed.py --runs now+tape+newsounds,now+tape` walks the same 60 seconds of Greater Vey twice, with the new sounds and with the old, and writes `Game/.../CityTape.wav` for each run into `Saved/OakumMotion/<time>-speed`. `Speed.json` gives each run's errors, any sound that is not installed (`missing_sounds`) and the tape's length and peak (`tape`). `bank_sounds` counts every sound the bank was asked for, and `Torrid.log` has one line for each (`TORRID BANK play ...`, with volume, pitch and distance). A run with `+tape` is not a timing. The walk stays outdoors, so doors, lifts, trams and fights are not on the tape.

## How sound travels (`-NewSounds`, off with `-NoSoundPaths`)

Unreal's part: panning between the speakers, the fade with distance, the loss of treble with distance, and the reverb. Unreal's own muffling sends a ray against collision, and the city's houses have none, so it never does anything there. Our part (`SoundPath.h`, `SoundPaths.inl`) works on the city's house plans:

| What | How |
|---|---|
| Walls and corners | The shortest way round one or two house corners, or over the roofs. The sound is heard from that corner, and the longer the detour, the quieter and duller it is (Maekawa's barrier curve, softened because a street throws some of it back) |
| Travel time | A sound starts 2.9 ms later for each metre of its way |
| Movement | Whatever comes closer sounds higher, and lower as it goes: at 15 m/s 4.6 % up and 4.2 % down |
| Echo | Set from the distance to the walls all round: soon and strong in an alley, later and longer in a street, almost none in the open, long in the tunnels |

Not done: sound through walls and open doors, echoes from one particular wall, wind. Indoors there is only distance and delay. Far city sounds keep only their direction, because they were recorded far off. The guns' own sounds are not touched. 

**Headphones and speakers.** The game asks Windows every three seconds what it plays through (`SoundOut.cpp`). On headphones or a headset each new sound reaches the far ear a little later and duller, as a real head makes it (`EarModel.h`, `EarPlugin.cpp`). On anything else it is panned, which suits both. What is behind the player is duller than what is in front, on both. Windows can't always tell: headphones in a speaker jack often count as speakers, and a stream to another computer (Sunshine, Steam) shows only a stand-in device. Then the game pans, and the Audio row in the preferences offers On (finds out by itself), Headphones, Speakers and Off. `-SoundOut=Headphones` or `-SoundOut=Speakers` settles it for a test. The guns stay panned, as approved. Loops already playing keep their mode until they start again.

Test it: `python -B Tools/OakumMotion/PlaySpeed.py --runs now+soundwalk+speakers,now+soundwalk+headphones`, then `python Tools/soundbank/walk.py CityTape.wav Torrid.log`. The player is taken past a test noise, turned round, walked away and put behind a corner and a house, with the physics on and off.
