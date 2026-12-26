# How the Dryhands sound

dyl, 24 December 2026: a robotic voice made with ElevenLabs, with Dishonored's sound design as the reference.
Nothing from that game is copied. What was taken from its designers' interviews is a way of working:
real mechanisms, several takes of everything, small sounds kept out of the way of footsteps, and nothing loud for its own sake.

## The voice

A Dryhand has no throat. A bellows pushes air over eleven tuned brass reeds and a small horn, so it can only hold a note or change to another one.

1. ElevenLabs voice design (`eleven_ttv_v4`): "Dryhand B", voice id `Gy1YlaWfRgtSF1TKCfGR`. Two others are kept: A `34HFpdmBq7xx3KFCXCIN`, C `kWCdVnvt0EHfAGX9Wz4Q`.
   Asked for: an old clockwork automaton speaking through brass reeds and a small horn, male, low and hollow, dry, courteous, clipped British servant diction, evenly timed syllables, reedy buzz, wax-cylinder grain, never a modern vocoder.
2. Speech with `eleven_v4`, one take a line, each beginning `[flat, mechanical, evenly timed]`.
3. `Tools/winder_voice.py` turns the take into an instrument: every syllable is moved to the nearest of the eleven reeds and held there, an octave below is added, quiet syllables are lifted, and it passes through a brass horn with leaking bellows and a ticking train.
   The lines for running down lose speed and pitch together.

| Name | Line |
|---|---|
| Hello1 | Good morning. Mind the step. |
| Hello2 | This hand carries one parcel. It is not permitted to be late. |
| Hello3 | I have held this place in the queue since Tuesday. |
| Hello4 | Please do not touch the key. The key is for the Turnkey. |
| Hello5 | Spring at one half. Four thousand steps remain. |
| Hello6 | The weather is wet. I am not permitted an opinion. |
| Hello7 | You are walking on the left. I have made a note. |
| Hello8 | I was built before the pressure came. I am told it shows. |
| Hello9 | Do not mind the noise. The noise is how you know I am well. |
| Stop1 | This hand is stopping. Do not be alarmed. |
| Stop2 | Spring low. I shall wait here. |
| Stop3 | One moment. Or several. |
| Wake1 | Wound. Thank you. Where was I? |
| Wake2 | How long was I stopped? No. Do not tell me. |
| Wake3 | Five strokes. Six would have been correct. |
| Wake4 | Spring at full. The parcel is now late. |

## The works

Made with `eleven_text_to_sound_v3`, then cut into single teeth and set again on the exact moments in `WinderSpring.h`, so a click in the ear is a click in the key.

- Winding, 4 takes: "Large brass winding key turned half a turn by hand, heavy ratchet with six slow deep clicks, thick steel mainspring tightening under tension, close-mic, dry"
- Running down, 3 takes: "Life-size clockwork machine running down, gear ticking slows and drops in pitch, mainspring unwinds with a low groan, last two ticks, then a soft heavy metal clunk as the joints lock, close-mic, dry"
- Waking, 3 takes: "Life-size clockwork machine starting up, a catch releases with a clack, flywheel spins up, small gears begin ticking faster until steady, a warm glass filament hum swells, brass reeds take one breath, close-mic, dry"

## In the game

- 25 files named `DH_*.wav` in `Content/AudioSource`, which is not in git. Without them the Dryhands are silent and their jaws stay shut.
- They play from the walker's own head or key plate through Unreal's spatial audio (`WinderCue` in `TideAudio.cpp`), and stay quiet while a story line is spoken.
- The jaw follows the loudness of the recording at that moment (`ClipPose`).

## Checked

Speech recognition (Whisper small.en) reads 13 of the 16 finished lines word for word. The other three differ in one or two words: Stop2 and Stop3, which slow down on purpose, and "full" in Wake4.
