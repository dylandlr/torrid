# Torrid production room

Open **Open.cmd** to launch the local watcher and browser. **Stop.cmd** stops only the watcher. The pages still display the last published data after it stops. No desktop capture, microphone, login or web server is needed. All paths are relative to this project.

## Mercer

[Watch the eight shop windows](Mercer.mp4) · [Compare the same views in motion](Mercer.html) · [Play from the Green Market](../../Builds/Mercer/Windows/Walk%20the%20Shops.cmd) · [Read the findings](../../Docs/Mercer.md)

Mercer has its own executable and shop visit folder. It shares five cooked archives with Canopy via hard links. Editing a shared archive in place changes both builds.

## Canopy

[Watch the 20-second film](Exchanges.mp4), [drag across the moving comparison](Canopy.html?scene=walk) or [start a 1080p city visit](../../Builds/Canopy/Windows/Walk%20the%20Exchanges.cmd). While standing on the street, U faces the tram hall. Use J, the up and down arrows and E to change stations. This launcher keeps its own user folder. The character, valve and 4K launchers are also in [the Windows folder](../../Builds/Canopy/Windows).

Each of the five walks follows the same camera instructions in two packaged Windows builds, Sluice and Canopy. The comparison packs both versions in a single silent stream to keep the two halves together. The full-width edit uses the game's StreetSong score and existing ElevenLabs effects. Footsteps and the workshop cues were placed during the edit. The [cue sheet](../../Saved/Studio/Pavement/CanopyStudy/CueSheet.json) records that timing. The in-game mix is unchanged.

[Compare the Blender dyes](Canopy.html?scene=cloth). The [editable cloth workshop](../../Art/Canopy/PrintHall.blend) combines four 1024-square designs on one 2048-square print map with the existing 2048-square fal sailcloth and its normal map. The lighter print lets the linen show through the dark dye. In the game the weave follows physical coordinates while each image fits a single half-bay. The curved geometry is fixed. Variations in slack represent differences in tension between bolts.

[Check the construction at Crane Orchard](Canopy.html?scene=joint). The first in-game version exposed braces that stopped short of the arch. The revision connects the rib to the column, closes the gap at the textile hem and gives the joint a pierced brass ring. Cold Foundry keeps its open ironwork. The Salt Apron remains unroofed.

[Compare editor and game](Canopy.html?scene=match). Review covered 16 district positions, eight entry halls and four side streets. At each of the 15 built-up stops, the increase in visible block geometry stayed below 1.86 percent. This counts loaded block triangles at the test locations and does not measure frame time. Interior geometry and the 36 door approaches were checked against Sluice. The 28 still comparisons use the mean absolute RGB difference per frame. All were below 4 levels between preview and editor and between editor and Windows. [Image report](CanopyProof.json) and [audio archive report](CanopyAudio.json).

## Sluice

[Watch the six-second film](SluiceFine.mp4) or [inspect the mechanism](Valve.html). Both angles come from the packaged Windows development build. Each plays a three-second pressure release at 24 fps. The game recordings were silent. The edit places the existing ElevenLabs PortPiston cue at frame 9 of each angle. The [Blender bench](../../Art/Lathe/Sluice.blend) uses its own lighting and geometry.

[Start at Dunborne](../../Builds/Sluice/Windows/Test%20the%20Valve%20Fine.cmd) for a separate 1080p visit. Face the handwheel. Press E or the lower face button. C takes you to the street. The mechanical test affects only the selected meter. The two meters have separate states. The [interactive comparison](Valve.html?scene=hud) shows where the original reading overlapped the wheel, with a [1080p view](../../Saved/Studio/Pavement/InputSharp/Saved/Screenshots/Pressure029.png) of the revised placement.

[Compare the editor and Windows](Valve.html?scene=match) around frame 31. The earlier Windows capture showed grain on the enamel before it appeared in the editor. The first run and repeat peaked at 4.38 and 4.48 mean absolute RGB levels. Requesting all used textures peaked at 4.03. The Fine launchers retain normal streaming and the 1800 MB pool. They check every frame and allow 192 MB of temporary streaming memory. Their maximum differences were 2.66 and 1.64 across two runs, below the original limit of 4. The test covers one camera path at 720p. It does not measure sustained performance across the city or at 4K. The [full comparisons](SluiceChecks.json) retain the failing runs.

The [motion report](ValveProof.json) compares Unreal transforms with the saved Blender rig at all 72 poses. The gear test checks 181 positions in the plane of the teeth. The pressure model uses a damped response and drives rigid parts. No fluid solver or city water network is involved. Input tests inject E, gamepad, exit and re-entry through Unreal's input handler. Collision tests cover 36 door centres and both sides of each approach in eight sampled halls. The [audio report](SluiceAudio.json) checks the bytes extracted from the Windows archive.

## Nine Wells

[Inspect the moving comparison](Wells.html). Start at the left pipe and drag the divider across the dial. Use Play for the approach or the lower slider to hold one pose. The page decodes matching JPEG pairs together, so a slow disk can reduce the playback rate. The [comparison reel](NineWells.mp4) plays at 24 fps. All three seconds of each approach were captured in Unreal using the same 72 camera positions, moving at eye height along a clear aisle. These clips use a development camera. The dial is static.

Select **Entry halls** to inspect the shared changes across the eight entrances. Cylinders use a single planar projection on each cap and a wrap along the shaft. Their curved sides share normals. The smaller polygon nuts keep their hard edges. Only the two cooperative meters receive the new raised rims and painted plates. Together they add 9,960 triangles to the test lobby. Room geometry counts for the other seven entrances stayed fixed. The measured routes use a 5 cm grid against the game’s padded obstacles.

Select **Blender** to see the bench and the lighter oxide blend. The first 65% mix muted the copper too much and the initial camera approached from the opposite side. The second test corrected the camera handedness and reduced the mix to 34%. The game uses the same oxide family with a separate simulated wear pattern along the lip. Select [Blender and Windows](Wells.html?scene=transfer) to view the [complete assembly](../../Art/Lathe/NineWellsAssembly.blend) and the game. The Blender [plate](../../Art/Lathe/T_NineWells.png) is a direct 2048 × 2048 transfer. The editable [ceramic artwork](../../Art/Lathe/NineWells.blend) and [packed copper study](../../Saved/Studio/AquiferStudy/Chase.blend) are available locally. The renderers have different lighting, geometry and shading.

Select **Repeat check** to compare the initial and repeat runs. The preview and main game matched at every sampled entrance. In the moving comparison, the initial pair failed near the end with a peak frame mean error of 1.288 RGB levels. A fresh run of both builds at the same settings passed the original 0.25 threshold with a peak of 0.069. The first difference is unresolved. The [editor report](WellsProof.json) retains the first result. Its walk entries compare with the initial Kiln run, and repeat_delta compares the two repeat runs directly.

For the new standalone game, try [Play Marl Detail](../../Builds/NineWells/Windows/Play%20Marl%20Detail.cmd) or [Play Brine Detail](../../Builds/NineWells/Windows/Play%20Brine%20Detail.cmd). At 1080p these launchers request nearby detail earlier with r.Streaming.Boost at 2.5 and a full streaming update every two frames. They retain the original 1800 MB texture pool. The standard and 4K launchers are unchanged. The [texture comparison](Wells.html?scene=detail&frame=39) shows how the detail arrives. Higher demand may add GPU work. Long sessions across the city and 4K still need profiling.

The standard Windows run exceeded the target of 4 RGB levels for the worst moving frame. At frame 50 the dial grain had already arrived on Windows while it remained smooth in the editor. The peak difference was 4.86. Full residency brought that to 2.83 but keeps all used textures loaded. The Detail setting achieved 3.77 with ordinary streaming. The worst entrance view difference fell from 1.91 to 0.85. These measurements use the mean absolute channel difference per image. They measure agreement, not artistic quality.

The [Windows report](WellsWindows.json) covers the separate development package. The [sound readback](WellsAudio.json) compares the actual packaged file bytes with the masters and protected tracks. The [startup report](WellsLaunch.json) uses offscreen, muted runs with the launchers’ character flags and separate user folders. The two launchers live in Builds/NineWells/Windows. Use Play Marl.cmd or Play Brine.cmd. Tab opens the city map, W and S change the destination and E selects it. Dunborne was sampled near Kettle Mile.

### Recheck the evidence

Run from the project root before the next build. Each capture command needs an unused tag unless reading existing results. Keep the TowerLive baseline and each previous profile intact.

```powershell
python -B Tools/check_studio_towers.py
python -B Tools/check_nine_wells.py --windows
python -B Tools/check_studio_release.py
python -B Tools/check_wells_pak.py
python -B Tools/test_wells_launch.py --read
python -B Tools/test_wells_launch.py --detail --read
```

The next comparison should measure frame timing and texture memory on a longer route. Repeat cold and warm runs separately. Keep both sets and compare the same poses, including the last 18 frames. A single good repeat cannot establish stability across every cold start.

## Tower lobbies

Open [Tower lobbies](Towers.html) to compare the three new entrances with the prior interiors. The last two views compare a plain bezel with the stepped copper Blender study. The cooperative in Unreal uses its own geometry with the same recessed ring, raised pointer and nine witness lamps. The luggage, meter and receipt sorter are fixed scenery.

The initial fittings left a bare luggage plinth. The next test filled it with fluted trim but blew out the white stone at Dunborne. In the same crop the near-white area fell from 4.09% to 0.064% after lowering the lamp. TowerFit remains in the comparison as a rejected test. It also reported a listener conflict.

The old route carried faint details from one room into the next. Compare GuildGame with TowerGame in Hall17 for the original failure. TowerControl repeats the original rooms with camera history cleared on entry and exit. TowerCut uses the selected fittings with the same reset. TowerLive repeats the latter in the main game. All eight interior images match the chosen preview pixel for pixel. In the five unchanged rooms, no pixel moved more than eight levels in any channel between TowerControl and TowerLive. The [measurements](TowersProof.json) also include the 36 door checks on the sampled entrance floors. The remaining rooms and transitions in motion still need review.

Keep both compiled modules, room sources and capture receipts together before changing the game again. The previous GuildGame proof uses the saved copies in Saved/Studio/Pavement/GuildGame/Baseline. The main game runs locally through [Walk Vey](Walk%20Vey.cmd). Existing Windows packages retain their previous content.

## Effects release

[Sound review](listen.html) pairs the 106 originals with the new ElevenLabs masters and their recorded Unreal mix. **Latest 18** filters the last two reels. [Echo](../../Saved/Studio/Mixer/Saved/BouncedWavFiles/Echo.wav) contains the regional pulses and moth. [Resonance](../../Saved/Studio/Mixer/Saved/BouncedWavFiles/Resonance.wav) contains the last 13 arrangements. The full set uses 157 recordings, with 27 effects layered locally from those recordings. The [release report](SoundRelease.json) links each measurement to its recording test. Four early comparisons used mono, the others measured both channels. A mixer check confirms playback in the test scene. Balance over all dialogue and music still needs a playthrough.

## Merchants and trades

[Inspect the merchant study](Guild.html) with the previous game, first fittings and approved preview against the main project. Start in the medical college and switch to First fittings. The matching cabinets made the ward feel staged. The second version puts folded linen and an enamel vessel opposite the dispensing lamp. Look for a hand punch and ticket rolls at the lantern theatre and a pressure gauge opposite salvaged fittings in the ironmongery. Brass shoe and fastener studies appear at the end of the list.

[Verification report](GuildProof.json) covers 28 fixed views across four runs. The two most recent runs log Unreal's padded collision boxes. A 5 cm grid flood fill checks both sides of 36 suite doorways and routes to the exits and lifts. This covers the eight sampled entrance floors. It does not measure playthrough time or access to every other floor. Recheck with `python -B Tools/check_guild.py`. Archive the compiled modules and measurements before the next project build.


## Streets of Vey

Open [City streets](Streets.html) to inspect the game from 16 districts, eight interiors and four side streets. The final two choices are Blender material studies. Drag the divider or press Before and After. At Cold Foundry, compare the first fitting to see the lower edge. Use Dust only to isolate the geometry changes. The Salt Apron and the interiors are control views. These cover the tested cameras, with no claim of complete walking access or performance across the map.

Run [Walk Vey.cmd](Walk%20Vey.cmd) for local editor gameplay from the current project with Marl, at 1920 × 1080. Pass 4K for 3840 × 2160. This uses a separate user directory under Saved/Studio/Pavement/Player. Keep the project, engine and local shader cache available. The first load can take several minutes.

[Street report](StreetsProof.json) compares four preview runs and the main game. Run `python -B Tools/check_studio_streets.py` to recheck saved frames and the archived paving modules against their receipts. This compares the mean absolute difference in RGB values per frame. It does not measure frame time. The two stone materials use the existing 2048 px lime texture, in world space, plus each material’s occlusion map. The shader suppresses some normal detail under dust and increases roughness. The copper feed, straps and rail beds use mesh detail. Earlier sources and materials are in Saved/Studio/Pavement/Original.

## Opal preview

Open [Eyes in 4K](compare.html) for Marl and Brine or [Sound review](listen.html) for all 106 installed effects. The [Marl](../../Saved/Studio/Opal/Inspect%20Marl.cmd) and [Brine](../../Saved/Studio/Opal/Inspect%20Brine.cmd) preview launchers run the isolated Unreal 5.9 project. Pass 4K to start at 3840 × 2160. All existing standalone packages are unchanged.

### What to look for

Compare the iris edge and the reflection above the pupil in Quiet and Jaw. Switch to Blink and inspect the lash roots from the front and both sides. Pearl uses the Sienna iris in both packed Blender projects, a darker iris rim and revised window reflections. Only LidL and LidR changed among the 38 facial controls. In Blender, the 558 poses for each character produced no inverted triangles in the checked eye regions. The 126 projections of closed eyes showed no openings. Lash grain is still visible in Unreal.

Amber left a grey reflection over the pupil. Lake was too dark. Dusk accidentally used the Lake pigment preset. Pearl records its actual input values and material hashes. The first launch after the Pearl import lost the glints in both eyes of Marl on the first captured frame. [First launch](../../Saved/Studio/Opal/Pearl/Matched/Marl/FirstCompilePortrait/Saved/Screenshots/Bell0001.png) and [repeat launch](../../Saved/Studio/Opal/Pearl/Matched/Marl/FitPortrait/Saved/Screenshots/Bell0001.png) are preserved. Only the repeat and remaining five cameras passed. See the forced cold tests below for the fix in the Opal launchers. The interactive smoke tests confirm startup and the selected character, while the image tests check reflections in four frontal poses per character.

[Visual report](OpalVisualProof.json) covers 84 stills and 3,348 simulation frames. The packed art is under Art/Player/Opal. The original scripts run from Saved/Studio/Opal and Saved/Studio/LidMotion. Copies in the art archive document the inputs.

### Cold start and sampling

[Inspect the first frame](compare.html?study=Quartz) with the original failed import on the left. In the isolated project the JobCacheDDC setting now requests full shader maps at load, alongside synchronous compilation. The first scene compile can take several minutes. Subsequent starts can reuse those maps. The force-miss debug option belongs only in the validation script. The interactive launchers never invalidate the cache.

The original attempt called Clay recovered the visible reflection but also logged editor connection failures. Its frames were excluded from the passing results. The clean repeat, Quartz, requested the eye material without any cached shader map, completed the compile and confirmed both glints at frames 1, 12, 60 and 75. Both [150%](compare.html?study=Flint) and [200%](compare.html?study=Kiln) captures repeated the forced miss for both heads. These are 3840 × 2160 game screenshots at different internal sampling settings. See the [sampling report](SamplingProof.json). The uncertainty in the pixel counts includes changes in strand coverage. Check the rendered eyelids directly before judging the result.

In the Blender test, grouping tips changed coverage error by less than 1%. The same change failed to justify editing the groom. Higher in-engine sampling reduced isolated bright and dark pixels on Marl, but the improvement did not carry over consistently to Brine. The preview uses 100% for both characters. Grain on fast blinks is still visible.

### Listening

The [installed sound inventory](SoundInventory.json) covers the backed-up originals, source takes, replacements and protected speech and music across the main project and both preview copies. The [service automata recording](../../Saved/Studio/Mixer/Saved/BouncedWavFiles/Foundry.wav) plays the roof condenser, inspection mole and cargo porter in sequence. The porter uses the same recorded clamp as the source for a short resonant metal response on the step contacts. Both channels were checked separately. See [submix measurements](FoundryProof.json).

The first 33 replacements include 14 contact variations layered locally from ElevenLabs recordings. Switch between archived and installed sources, or jump to the offset in the master submix. The mix check uses a separate test scene. Step uses the same bytes under a neutral cue name to avoid pitch randomization. Crick uses procedural PCM. Rain plays through the finale weather fade, with two steady seconds measured. [Mix verification](OpalAudioProof.json) uses the engine's rounded 16.16 interpolation step. The five seconds of recorded rain do not cover its whole loop.

## Reading the feed

The production room polls every two seconds. A green connection indicates a running watcher. Each of the four jobs has its own status and update time. The viewer receives Blender renders, Unreal screenshots and numeric frame counts. It does not stream the desktop or estimate completion from a timer. Pause freezes the display while work continues. Select a history item to pin a pair. Click a picture for its native resolution. **Latest renders** returns to live updates.

Use [Hair and jaw](compare.html?study=final) to examine the left and right fits on one camera. Choose a character, camera and pose, then drag or use the arrow keys on the slider. The two sides use matched Unreal game frames. The previous fit comes from Saved/Ochre/Fit. The right side comes from Saved/Studio/Final. The project and the Saved captures must stay together.

Open [Brine](../../Saved/Studio/Final/Inspect%20Brine.cmd) or [Marl](../../Saved/Studio/Final/Inspect%20Marl.cmd) from Explorer to launch the separate Ash Row preview. Both use the installed Unreal 5.9 editor and local assets. Pass 4K as the first argument for 3840 × 2160. All previously packaged builds are separate. Do not run two Unreal tests at once since the editor can claim a shared local port.

## Earlier review decisions

| Area | Starting point | Evidence and decision |
| --- | --- | --- |
| Marl geometry | The front plait flattened at the crown and ended abruptly at the temple. | Tried six arrangements after the control. Wider was flat, Woven left gaps, Close held the crossing, Soft and Twist weakened it, and moving it forward failed to improve the profile. Kept Close and stopped the shape search. |
| Marl surface | The Close silhouette held in the street but light spread evenly across each lock. | Compared three fibre settings. Fiber and Glint looked metallic. Copper gave quieter variation. There is a fine opening at the crest against the bright window and some crossings still look rigid. The profile keeps the curve down to the ear. |
| Brine | The lower beard read as a straight edge above the collar. | First taper was too narrow. Silver spread highlights across the jaw and restored more weight. A lining fold in an intermediate pose required a correction. Rechecked 100 jaw fractions and six combinations. |
| Material transfer | Moving an intermediate Blender file broke ten relative image paths for Brine. | Both editable archives now contain their image data. Reopened and matched the geometry, shape keys, UVs, colour attributes and embedded texture hashes. |
| Audio | Local synthesized selection switch and three bell patterns. | One brass switch selection and a bronze bell recording supply four masters. The original signal rhythm is preserved. The reply is 2.434 seconds into BellCall. The full replacement library is now installed. |

The production archives are in Art/Player/Studio. The selected study scripts are Saved/Studio/Brine/study.py and Saved/Studio/Braid/copper.py. The unchanged heads, original materials and older captures remain available for comparison. Use the isolated preview when judging these heads. The game on disk still uses the previous head edition outside this preview.

## Checks from the project root

```powershell
python -B Tools/test_studio.py
python -B Tools/check_studio_visual.py
python -B Tools/eleven_master.py --verify --require-all
python -B Tools/check_studio_release.py
python -B Tools/check_studio_towers.py
python -B Tools/check_guild.py
python -B Tools/check_studio_audio.py
python -B Tools/check_opal_visual.py
python -B Tools/check_opal_audio.py
python -B Tools/studio_reel.py Foundry --verify
python -B Tools/listen_studio.py
python -B Tools/audit_studio_sound.py
python -B Tools/check_studio_sampling.py
```

The watcher test isolates its own events, drops a partial image, checks duplicate startup and stop, then resumes on the same history. The visual check validates the launcher logs, exact FBX and Unreal identities, three cameras per head, frame logs, materials and 4K stills. Use the stored Study.json records for the texture checks. The audio proof matches the actual Unreal master submix against the current four files at their expected offsets. It checks an isolated copy of TideAudio and excludes unrelated game sounds.

## Future effects

Use ElevenLabs for effects and Fish Audio for speech. Keep music separate. Art/ElevenEffects/Plan.json holds the previously prepared sound nodes and their prompts. Consult local manifests and ElevenLabs history before submitting anything. A cost estimate is not a new generation. Stop on provider limits, reconcile jobs already started, and never resubmit a charged generation as a retry.

After receiving new original takes, save the MP3s under Art/ElevenEffects/Originals and metadata alongside the existing manifests. Run the following offline steps and audition the result before using --apply with a list of approved effect names. The installer defaults to a dry run, backs up changed bytes and checks the unaffected speech and music inventory. Use --require-all on the mastering verifier only for the full 106-effect release.

```powershell
python -B Tools/eleven_master.py
python -B Tools/eleven_master.py --verify --require-all
python -B Tools/check_studio_release.py
python -B Tools/check_studio_towers.py
python -B Tools/check_guild.py
python -B Tools/eleven_install.py Select BellCall BellThree BellMiss
```

Use unique render filenames in Saved/Studio/frames/Blender and Saved/Studio/frames/Unreal. Publish job and review data through Tools/studio.py. The monitor never initiates a render, purchase, generation or installation.
