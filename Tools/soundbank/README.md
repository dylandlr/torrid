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

Each `TORRID BANK play` line was looked up in the tape at its own time, take and pitch, with the old tape as the control. All 60 of the player's steps, all 84 cloth and gear sounds and all 5 far sounds that began on the tape are in it. The city's air sits 2 to 6 dB under the whole mix, instead of 11 or more. The tape is about 4 dB quieter than the old game, because the music gives way. Passing the mouth of a side street changed the air for under a second, so a new air now has to hold for two seconds. The streets had people again, so the Dryhands' steps are still untested.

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

**Headphones and speakers.** The game asks Windows every three seconds what it plays through (`SoundOut.cpp`). On headphones or a headset each new sound also reaches the far ear a little later, with Unreal's own "Simple ITD" plugin. On anything else it is panned, which suits both. What is behind the player is duller than what is in front, on both. Windows can't always tell: headphones in a speaker jack often count as speakers, and a stream to another computer (Sunshine, Steam) shows only a stand-in device. Then the game pans, and the Audio row in the preferences offers On (finds out by itself), Headphones, Speakers and Off. `-SoundOut=Headphones` or `-SoundOut=Speakers` settles it for a test. The guns stay panned, as approved. Loops already playing keep their mode until they start again.

Test it: `python -B Tools/OakumMotion/PlaySpeed.py --runs now+soundwalk+speakers,now+soundwalk+headphones`, then `python Tools/soundbank/walk.py CityTape.wav Torrid.log`. The player is taken past a test noise, turned round, walked away and put behind a corner and a house, with the physics on and off.
