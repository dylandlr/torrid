# Torrid · The Measure of Rain

**Game master · 8:04 · Four movements**

The first piano call is D, E-flat, A. In the Undercroft, the last note sinks to A-flat. A bassoon calls into the empty cistern and gets an answer from the other wall. Listen for the same three notes when the organ opens up about a minute and a quarter into the third movement.

| Album time | Music | Duration | LUFS-I | True peak |
| --- | --- | --- | --- | --- |
| 0:00.0 | [I. The Measure of Rain](01%20The%20Measure%20of%20Rain.ogg) | 2:10.9 | −16.7 | −2.0 dBTP |
| 2:10.9 | [II. The Counterweight](02%20The%20Counterweight.ogg) | 1:47.2 | −15.9 | −2.1 dBTP |
| 3:58.1 | [III. No Water Below](03%20No%20Water%20Below.ogg) | 2:09.0 | −17.8 | −2.1 dBTP |
| 6:07.1 | [IV. A Cup Between Us](04%20A%20Cup%20Between%20Us.ogg) | 1:57.0 | −18.3 | −2.0 dBTP |

The [game master release](https://github.com/dylandlr/torrid/releases/tag/the-measure-of-rain-game-v3) includes the chaptered 320 kbps MP3, stereo WAVs, lossless stems, a music-only demonstration of the game transitions and the Unreal music bank. The [earlier orchestral edition](../Orchestral/README.md) is still available.

## In the game

| Event | What to listen for |
| --- | --- |
| Exchange, ferry, quay and streets | A single performance continues across these locations. The ferry lifts the winds and percussion. The quay brings the piano forward. |
| Ninth Bell | The short strings and drums enter on a pickup. The second and third flights open out the brass and long bows. Announcements duck the ensemble. Pausing the trial holds the music. |
| Conversation or vision | The rhythm recedes. Clarinet and piano enter over a little of the location’s string sound. Spoken lines lower the music further. Reading the book or opening settings only lowers the current music. |
| Undercroft | The bowed wire, bassoon, deep organ and two competing rhythms take over. The low pulse stays under conversations here. |
| Ending | The last sweep of the strings plays once, then gives way to the rain where the scene calls for it. |

In the demonstration the player starts at the Exchange, talks at 0:15, leaves at 0:26, enters combat at 0:33, clears it at 1:00.5 and enters the Undercroft at 1:07. Listen for the second conversation at 1:28.4 and the ending at 1:43. The demonstration uses the game mixer with scripted events. It leaves the speech and effects out so the level changes are audible.

## Mixing and rebuilding

Each movement has five stereo 24-bit FLAC files at 44.1 kHz. Align long strings, short strings, brass and winds, piano and wire, and percussion and sub at frame zero. Keep their faders at unity and disable normalization and stretching. The five parts sum exactly to the corresponding 24-bit WAV, including room tails and mastering. Mute the WAV when listening to the stems.

To install the game bank in a source checkout, extract the runtime archive at the project root. The file belongs at `Content/AudioSource/Orchestra/RainScore.bank`, alongside `Credits.txt`. Repackage the game after installation. `AudioSource` is staged as UFS. A missing or damaged bank falls back to the previous location music. `-LegacyScore` selects that music explicitly. In development builds `-ScoreTrace` logs state and source frame positions.

With Python, NumPy, SciPy, SoundFile and FFmpeg available, run these commands from the project root. The first command downloads missing instrument recordings and renders all four movements. With the masters and stems already extracted here, start at the second command.

```text
python Tools/concert_score.py --game-master --fetch
python Tools/concert_score.py --game-master --verify
python Tools/rain_bank.py
```

The bank builder uses the performed tempo maps to cut loops across all five stems, blends the outgoing tails into each pickup and dithers to 16-bit stereo for playback. The mixer reads one shared source cursor per cue. It interpolates the gain of each stem between game events. The full bank is held in memory during play to keep disk reads off the audio thread.

Compile `Tools/rain_audition.cpp` as C++20 for a standalone check. Pass the bank path and an empty output directory. It renders the demonstration, interrupted fades and each loop boundary as headerless signed 16-bit little-endian stereo at 44.1 kHz.

On Windows, build `TorridEditor` with `Tools/Build.ps1`. Run `Tools/CheckRainScore.ps1` to exercise the actual Unreal audio callback, trial, conversations, ending and Undercroft using an isolated save. `Tools/PackageRainScore.ps1` stages a separate Development game in `Builds/RainScore/Windows` with the music credits beside the executable. Use `Tools/CheckRainScore.ps1 -Package Builds/RainScore/Windows` to repeat those checks against the package.

## Instrument credits

**Salamander Grand Piano V3** by Alexander Holm. [Original piano recordings](https://archive.org/details/SalamanderGrandPianoV3) and [FLAC remap by kinwie](https://sfzinstruments.github.io/pianos/salamander/), [Creative Commons Attribution 3.0 Unported](https://creativecommons.org/licenses/by/3.0/). Selected notes were resampled, retuned, edited, equalized, spatialized and mixed with the ensemble for this score.

Additional recordings from Versilian Studios’ [VSCO 2 Community Edition](https://versilian-studios.com/vsco-community/) and [Versilian Community Sample Library](https://versilian-studios.com/vcsl/) under [CC0](https://creativecommons.org/publicdomain/zero/1.0/). These credits describe the source recordings and do not imply endorsement.
