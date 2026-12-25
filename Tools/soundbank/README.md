# Sound bank

Turns recordings from ElevenLabs into the game's WAVs. The recordings and the WAVs are not in git: the licence doesn't allow loose sound files in public, and they are about 330 MB. They are in the project's shared folder, `sound-bank/raw.zip` and `sound-bank/SoundBank.zip`.

| File | What it does |
|---|---|
| `bank.json` | Every prompt, setting and recording, and which part of which recording is a take |
| `recipe.py` | Takes, cuts, filters, and how loud each sound is in the game |
| `build.py RAW OUT` | Cuts, cleans and levels the WAVs and writes `SoundBankTable.inl` (45 s). `--table` writes only the table |
| `check.py [OUT]` | Checks the table, the names used in the game code, and with OUT the WAVs: format, level, clicks, loop seams, late hits, copies |
| `scene.py OUT scene.wav` | Mixes 78 seconds of the city by the game's rules |
| `page.py OUT scene.wav PAGE` | Makes the listening page |
| `listing.py` | Writes `Docs/Sound/List.md` |

Needs numpy, scipy and ffmpeg.

To hear it in the game: unpack `SoundBank.zip` into `Content/AudioSource` and start with `-NewSounds`. Without the switch, or without the files, the game sounds as before.

## Making more

Model `eleven_text_to_sound_v3`, prompt influence .5 (.45 for loops).

- Short dry sounds (steps, blows, cloth): ask for "Twelve separate ... silence between each" in about 20 seconds. One clip gives 20 to 60 takes.
- Bells, steam, insects, doors, powers: ask for one event in 3 to 10 seconds and run it several times. In a series they smear together.
- Loops: name things that can be heard. "Steady" and mood words give flat noise.
- Plain words work better than Torrid's own names.
