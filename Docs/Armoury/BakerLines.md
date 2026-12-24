# The main character's gun lines

Thirty-two short lines in 61 recordings for the Black Lacquer and the Capstan, in the ElevenLabs voice "Baker" (see [voice cast](../TorridVoiceCast.md)). Words, lengths, levels, prompts and settings are in [BakerLines.json](BakerLines.json). The WAV files are not in git.

He talks to himself, quietly. He notices who made a thing and who has to live near it. He never boasts, never explains a mystery and never names himself.

## When he speaks

[BakerVoice.h](../../Source/Torrid/BakerVoice.h) decides. It has no engine types. The game tells it what happened with `Say` and `Shot`, calls `Tick` once a frame and plays the file it names.

| Event | Group | Chance |
| --- | --- | --- |
| `Draw`, a gun's first time in hand | LacquerDraw, CapstanDraw | once a visit |
| `Reload`, asked for or automatic | LacquerReload, CapstanReload | 1 in 3; otherwise the Capstan sometimes gets a grunt |
| `Dry`, a reload caused by an empty click | LacquerDry, CapstanDry | 1 in 3 |
| `LastShot`, pistol down to one | LastShot | 1 in 3, at most once a minute |
| `LongBurst`, ten or more shots and then a pause | LongBurst | 1 in 2 |
| `Kill` | Kill | 1 in 4 |
| `Miss` | Miss | 1 in 5 |
| `Clear`, all targets down | Effort | 1 in 3 |

- Eight seconds or more between spoken lines, and never two at once.
- Nothing starts within 0.35 s of a shot, while he is being hit, or once the result is showing.
- A reload line always ends before the gun is back at the aim.
- A group is heard right through before any line returns.
- Each line has two takes, A and B, and one is picked at random. A line that comes back uses the take not heard last time three times in four. The three effort sounds have one take each.

Send `Dry` or `Reload` for one reload, not both. `Speaking` is true while the steam and gun tails should drop 3 dB. The shot and the clicks never drop.

`python Tools/test_baker.py` plays 1,000 ten-minute fights and checks these rules. Add `--audio FOLDER` to check the files.

## Files

- `VO_Baker_<Group>_<NN>.wav` is take A and `VO_Baker_<Group>_<NN>B.wav` is take B. For the game: 44.1 kHz, 16 bit, both channels the same, for `Content/AudioSource`. Play it with `Cue` in first person. `MakeWave` leaves the speaking tube effect off these files. In third person place the mono version at the head.
- Masters: 48 kHz, 24 bit, mono. ElevenLabs delivered 128 kbit/s MP3, so these hold no more detail than that.
- Words are at -20 LUFS. "Got you" is a whisper at -23, the sigh with "Alright" is at -24, breath and effort are at -29. True peaks stay below -3 dB.
- `Tools/baker/master.py RAW OUT` cuts and masters. Five reload recordings that ran past the reload were shortened: in their pauses where there was room, and four of them were also sped up by 1 to 6% at the same pitch. `table.py` then writes the JSON and the table in the header.

dyl listened to the lines on 23 December 2026 and asked for all of them, in both takes. Two takes were not on that listening page: `Kill_07B` and `CapstanReload_05B`.

## Licence

These were made on ElevenLabs' free plan, which gives no commercial licence. They must be made again on a paid plan before Torrid is sold. The prompts are kept for that.
