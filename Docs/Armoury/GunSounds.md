# Gun sounds

Every part of the Black Lacquer and the Capstan that would make a noise has its own sound, at the time its clip moves it and on its own bone: 69 cues, 192 files. The guns' event list (`GunEvents.json`, written by `Tools/armoury/events.py`) sets the times.

- **Recordings.** 21 ElevenLabs takes, listed with prompts and settings in `Tools/armoury/gunsound/takes.json`. They were made on the free plan, so they are not licensed for sale, and upgrading later does not change that. Make them again on a paid plan before Torrid is sold.
- **Build.** `Tools/armoury/gunsound/build.py bank` cuts the takes and layers them. The edge, the roar and the thump of a shot, the 180 Hz reeds and the rhythm of the ratchets come from the gun solver. Masters are 48 kHz 24-bit; game files are 48 kHz 16-bit, mono, and stereo only for the echo off the street. Shots peak at -1 dBTP at most. No take plays twice running.
- **Order of loudness.** The shot comes first, then the slide, barrels and latches, then glass, brine and steam, then cloth. A shot drops away after 20 ms so that the works are heard inside it. `build.py mix` prints how far each part stands above the rest.
- **In the game.** `SteamSound.h` decides what plays and when; it has no engine types and `Tools/test_gunsound.py` checks it. `UTideAudio::GunCue` places each cue on its bone with Unreal's 3D audio, early and with exact silence in front, so a click does not move with the frame rate. A new shot cuts the last one's works in 20 ms, and a reload given up stops in 40 ms. The echo drops 3 dB while the player speaks.
- **Without the files** the older single takes (`LacquerShot1` and so on) play as before.

Install: copy `game/*.wav` into `Content/AudioSource`. Audio stays out of git. After a clip is retimed, run `build.py table`.

The study references were published talks and articles about Dishonored, BioShock and Fallout. None of their audio was used.
