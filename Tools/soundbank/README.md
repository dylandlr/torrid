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

The tape was compared with the WAVs by matching waveforms, with the old tape as the control. The tram hall's air, the street's air and the player's footsteps were in the new tape and not in the old. The far sounds could not be found. By the code about five were played, but 4 to 19 dB down for distance and another 5 dB down and cut above 2.4 kHz behind houses, though the recordings are far off already. No Dryhand could be heard because none was there: that test folder had no `Models/Winders.tide`, so the streets stayed human (`TORRID WINDERS missing` in the log). The city's air lay 11 to 20 dB under the music. So, only with `-NewSounds`: far sounds keep their direction, lose the extra distance and muffling, and start 2 to 4 dB lower, the city's air is 5 to 6 dB louder (the Works 4, storm 3), and the music is 8 dB quieter.

## What the second tape showed (26 December, 0bd851a)

Each `TORRID BANK play` line was looked up in the tape at its own time, take and pitch, with the old tape as the control. All 60 of the player's steps, all 84 cloth and gear sounds and all 5 far sounds that began on the tape are in it. The city's air sits 2 to 6 dB under the whole mix, instead of 11 or more. The tape is about 4 dB quieter than the old game, because the music gives way. Passing the mouth of a side street changed the air for under a second, so a new air now has to hold for two seconds. The streets had people again, so the Dryhands' steps are still untested.

## Recording the game's own mix

`python -B Tools/OakumMotion/PlaySpeed.py --runs now+tape+newsounds,now+tape` walks the same 60 seconds of Greater Vey twice, with the new sounds and with the old, and writes `Game/.../CityTape.wav` for each run into `Saved/OakumMotion/<time>-speed`. `Speed.json` gives each run's errors, any sound that is not installed (`missing_sounds`) and the tape's length and peak (`tape`). `bank_sounds` counts every sound the bank was asked for, and `Torrid.log` has one line for each (`TORRID BANK play ...`, with volume, pitch and distance). A run with `+tape` is not a timing. The walk stays outdoors, so doors, lifts, trams and fights are not on the tape.
