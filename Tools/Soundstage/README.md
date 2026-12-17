# Torrid audio production

Run these from the project root using Python 3.11, NumPy and SciPy. The commands work offline. No generation request, overwrite of live audio or editor launch occurs.

```powershell
python -B Tools/Soundstage/stage.py --audit
python -B Tools/Soundstage/test_stage.py -v
python -B Tools/Soundstage/stage.py --build Tools/Soundstage/Quay.json
```

The build prints its own directory in `Saved/Soundstage`. Open `Listen.html` there in a desktop browser with headphones. Turn the listener as the cicadas cross overhead from 8 to 18 seconds. Close the shutter during the whistle, switch from Quay to Undercroft and compare the tail. Solo a bus by lowering the other two. `TwoKnocks.wav` is a fixed stereo reference using fractional ear delays, head shadow, a distance filter and a room response. The HTML player uses the browser's HRTF panner. Neither is a recording of the game.

Use the printed directory for the file check and a fresh development run with `-TideTest=SpatialAudio` for the mixer check. Keep the game audible on a stereo output. Capture each platform mode in its own log. The check expects a complete probe run with the moving emitter, fixed emitter, each attenuation profile and left, right and distant energy measurements.

```powershell
python -B Tools/Soundstage/stage.py --verify Saved/Soundstage/review-EXAMPLE
python -B Tools/Soundstage/stage.py --engine Saved/TorridQA-SpatialAudio/Offscreen.log
```

## Prepare the sources

**Effects.** Specify the action, materials, energy, perspective, duration, contact frame and release. For a ferry valve, ask for one close dry brass latch, a short pressure release and a distinct sprung return, without speech, music or room reflections. Record a softer and a harder performance for repeated actions. Check existing generation IDs in Art/ElevenEffects, the session inventory and provider history before requesting a missing recording from ElevenLabs. Recover any charged or pending job by ID. Never resubmit it. Retain source takes, timing, trims and generation metadata in Art/ElevenEffects. Use the project's ElevenLabs mastering and review workflow. Run `python -B Tools/eleven_master.py --verify` for QA. Use only verify modes of older synthesis scripts.

This tool expects the local `Saved/Studio/sound/Masters/Provenance.json`, the matching installed effects and their original MP3s. It checks SHA-256 digests and rejects music, dialogue, unknown effects and excessive cancellation in mono. A layer is [seconds, installed effect, relative dB]. Design for contact, moving body and release. Leave room for other action. Put alternating performances in separate entries. The private manifest carries the source IDs, layer offsets, gains and original contact lists. Keep provider records local.

**Dialogue.** Use Fish Audio for every voice, including scratch takes. Record the speaker, listener, action, emotional turn, pronunciation and line ID before audition. Use an existing cast brief under Art as the format. Read the reservation count from the audit, then run `python -B Tools/fish_batch.py Art/Folder/Brief.json` without a spend argument for a dry quote through the authenticated Fish MCP. Count all project ledger reservations against 1,000 credits and use only an approved amount. Recover incomplete bookings rather than requesting duplicates. If unavailable, leave the slot empty and remove its audition event. An explicitly requested but missing or changed take fails the build.

The brief and ledger must match the selected 48 kHz mono source. The build keeps lead-in and duration, removes low rumble, resamples, levels and derives four 50 Hz face channels from the final PCM using the existing articulation code. Review plosives, lip closure, silence and interruptions in the game. These curves approximate visible articulation. Keep the text, provider, model, voice ID and source hash local with the approved take.

**Music.** Copy Quay.json and change the bank ID. Set beats per minute in beat and the length in four-beat bars. Score entries use [beat, MIDI pitch, duration in beats, gain]. Choose bow, felt or toy. Set repeatBeats to a divisor of the phrase. Seeds are per instrument. Tails wrap over the loop seam. At least one part must remain permanent. Parts with dynamic enabled follow the intensity curve of [seconds, amount] pairs. Listen to several full wraps before approval. Calm and Pursuit share one clock, one gain and the same permanent parts. In a runtime music controller, start both on the same sample, keep both running and blend linearly by threat level. A constant-power blend would boost their correlated parts. Check mono, low volume and speech over maximum intensity.

## Place the sounds

Events contain [start seconds, cue, space, gain dB, path]. A path uses [seconds since start, forward metres, right metres, up metres, optional obstruction from 0 to 1]. Start at zero and increase time. Paths in this review are listener-relative. An overhead path needs positive height. Runtime coordinates are Unreal centimetres in world or component space. The tool reads the current TideAudio.cpp and TideAudio.h range, room and attenuation tables. It requires the spatial version of those files and the local audio library. If the tables change, rebuild and compare again.

| Source | Unreal routing |
| --- | --- |
| One-shot fixed object | CueAt with a world position |
| Moving object or speaker | CueOn with the actual source component and a local offset near its outlet or mouth |
| Street contacts | StreetFoley at foot or tool contact |
| Clockwork swarm | StormCall on the moving leader |
| Score and interface | Keep stereo and outside the positional path |

Profiles in the recipe describe the intended audition. The game selects its own profiles by call site and cue name. Review mapping for new effects, particularly bells and swarms. Match the real occluders on the visibility channel. A browser shutter is a manual simulation. Test behind, above, below, in a doorway, during a save restore and while entering and leaving dialogue. Check for stale voices on mute and travel. Test loud and quiet playback on headphones and speakers. Include an accessible caption for essential directional information.

## Delivery and release

- Private review files include isolated cues, four pre-master buses, the stereo mix, captions in the HTML player and a manifest. The stereo reference targets −19 LUFS with a −1.5 dB oversampled peak ceiling. Cue targets are −23 LUFS for composite actions and −20 LUFS for speech, limited by headroom. Short cues use a padded 400 ms meter window. Fourfold oversampling gives a peak estimate. Final approval requires listening.
- The Unreal subdirectory contains canonical 44.1 kHz stereo PCM16 with a 44-byte header. Point sources have identical left and right channels for TideAudio's mono fold. No panning, room return or distance filter is printed into them. Music stays stereo. The two loop files share their exact frame count. The routing file records clip names, checksums, node keys and suggested profiles.
- Stage only reviewed cues to Content/AudioSource through a separate game change. Register the story node and merge the lines of speech.patch.json by node after checking for collisions. Preserve all existing tracks. Never replace the complete articulation file with this patch. Recheck with `python -B Tools/articulation.py --check` once all narrative nodes exist. The preview does not install the bank, bind story events, replace TideAudio's current score or enable an HRTF plugin in Unreal.
- Recheck the cooked game on each output mode. Investigate any failed spatial logs individually. Listen to overlapping emitters under combat load, check voice stealing and frame cost, and compare the device recording against the dry master. Keep the build output and private metadata out of public source control.
