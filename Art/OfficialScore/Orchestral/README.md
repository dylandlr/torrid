# Torrid • The Measure of Rain

**Orchestral edition · 5:55.1 · Three instrumental movements**

The piano asks a three-note question, D–E♭–A. The first two notes rub together. A plucked psaltery catches the last note just behind the piano hammer. That little delay grows into the sound of the lift in the second movement. Near the end of the suite, the clarinet changes the question to D–E–A and the piano answers in D major.

| Start | Movement | Duration | Listening notes |
| --- | --- | --- | --- |
| 0:00.0 | I. The Measure of Rain | 2:11.1 | The horn passes the theme to the cellos. At 1:25 the full orchestra brings it back over a falling bass line. |
| 2:11.1 | II. The Counterweight | 1:47.3 | Short bows and drums group eight pulses into three, three and two. The lift stalls 43 seconds in. Listen for the pause just before the machinery catches again. |
| 3:58.4 | III. A Cup Between Us | 1:56.7 | A clarinet slows the call into triple time. The cello answers, the strings open out in D major, and the piano gets the last word. |

## Listening and mixing

The [release](https://github.com/dylandlr/torrid/releases/tag/the-measure-of-rain-orchestral-v2) includes the chaptered 320 kbps MP3, the three stereo 24-bit 44.1 kHz WAV masters and 15 lossless FLAC stems. The Ogg files here are individual listening copies. The [first edition](https://github.com/dylandlr/torrid/releases/tag/the-measure-of-rain-score-v1) remains available separately. These cues have composed endings and room tails. They are standalone music assets.

For each movement, align all five stereo files at sample zero in a 44.1 kHz session. Keep the channels at unity gain, with normalization and time stretching off. The room sound and master gain are printed into each part. The five files together reproduce the WAV master sample for sample. Mute the master when playing the stems.

- **Piano and wire** carries the close piano, plucked strings and bowed metal.
- **Brass and winds** carries the horn call and the clarinet solo. Try dipping this fader under speech.
- **Long strings** holds the sustained harmony and the cello lines.
- **Short strings** carries the repeated bows and pizzicato figures.
- **Percussion and sub** carries the impacts, small metal strikes and centered low end.

## Rebuilding the edition

The arrangement uses the original Torrid themes in `Tools/official_score.py`. The performances are programmed with CC0 recordings from Versilian Studios' [VSCO 2 Community Edition](https://versilian-studios.com/vsco-community/) and [Community Sample Library](https://github.com/sgossner/VCSL). The recording revisions and sample selection are in `Tools/measure_of_rain/library.py`.

From the project root, use Python 3.11 with NumPy, SciPy, SoundFile with MP3 support, and FFmpeg with libvorbis and libmp3lame on PATH.

```sh
python Tools/concert_score.py --fetch
python Tools/concert_score.py --verify
```

The first command downloads missing recordings to `.deps/versilian`, checks them against the pinned library revisions, and renders the suite. Subsequent offline renders can omit `--fetch`. Use `--track 2` to print just the second movement, then `--album-only` to update the MP3. Verification checks the channel layout, file lengths, master levels and exact stem sums.
