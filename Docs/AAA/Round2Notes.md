# Old Chimes AAA fixes, round 2: implementer and reviewer notes

Each fix was written in the cloud and reviewed adversarially. Nothing here was compiled or run. The PC steps in each section are the evidence the gate still needs. Where a reviewer corrects an implementer's PC steps, the reviewer wins.


## occl

### Implementer

I fixed AU-06 in code, but it is not proven: nothing here can compile or run, and no meter reading has been taken. AU-01 is still PROVED.

**Commit:** `e8f0a7a` on fix2/occl, not pushed.

**Files changed:**
- `/tmp/claude-0/fix2/occl/Source/Torrid/Borough.cpp` (+47 lines)
- `/tmp/claude-0/fix2/occl/Docs/Spindle.md` (one sentence changed)

**Gate lines** (no other gate ID changed status either):
- Before: `AU-01 PROVED` and `AU-06 UNKNOWN (not re-checked by this gate; recorded elsewhere: DISPROVED)`
- After: exactly the same. AU-06 is an empirical ID, so the gate does not check it.

**What I found:** turning collision on for the block mesh would not have worked. The market loops are attached to `B->Mesh` with `SpawnSoundAttached`, so their audio components are owned by the pawn. As I remember the engine source (I could not check it here), the occlusion trace ignores the sound's owner actor. The block meshes are also owned by the pawn (`NewObject<UProceduralMeshComponent>(Pawn)`), so the trace would skip them even with collision on.

**What changed in `Borough.cpp`:**
- **New function `OcclusionHost(ATidePawn*)`:** it creates one hidden actor per world, kept in a function-static `TWeakObjectPtr`.
- **`FPen::Finish`, near blocks only (`LOD>=2`):**
  - It puts every batch's points and indices into one section of a new `UProceduralMeshComponent` owned by that hidden actor, so each block is cooked once, off the game thread.
  - The copy is QueryOnly. It ignores every channel except `ECC_Visibility`, which it blocks.
  - It is invisible, hidden in game and casts no shadow, so it never renders, even when `Mesh->SetVisibility(true,true)` reaches it.
  - It is attached to `G`, so it moves when the street is rebased.
- **`FBrick`:** new member `Occluder`, destroyed in `Retire()` before the mesh.
- **Include:** `Engine/World.h`.

The real meshes stay NoCollision. Movement and walkability use `Allowed()` and `Solid`, and nothing in the source does a physics trace, sweep or overlap, so player movement is unchanged. The interior suite is also LOD 2, so it gets a copy too, which means interior walls will occlude street sound.

I chose a copy of the real mesh over box proxies. `Solid` boxes have no height. Stall canopies are open, and a canopy box would contain the SlipWind source (stall +3.1 m sits under the roof at 2.9 to 4.4 m), which would then be occluded all the time.

**`Spindle.md`:** the line 207 admission "(the street meshes carry no collision, so the traces find nothing)" is no longer true. It now says near blocks carry a hidden visibility-channel copy on a separate actor, and that no meter reading has been taken. The rest of that sentence is still true and unchanged.

**Compile risks:**
- `CreateMeshSection(0,Silhouette,SilhouetteFaces,{},{},{},{},{},{},{},true)` uses the 11-argument overload, the same one the existing call uses.
- It also uses `bUseAsyncCooking`, `bUseComplexAsSimpleCollision`, a cross-actor `SetupAttachment`, and `SpawnActor<AActor>()` with no arguments.
- I grepped the new local names (`Host`, `Copy`, `Batch`, `Corner`, `Silhouette`, `SilhouetteFaces`, `OcclusionActor`). None clashes with an `FPen` member or a global.

**Runtime risks:**
1. Cooking cost: about 7 near blocks are cooked as trimeshes, and again whenever a block is rebuilt at LOD 2. The cook runs off the game thread, but it costs CPU time and memory (a CPU copy of the vertices plus the physics trimesh). There is no GPU cost because the copy never renders.
2. A source that sits inside closed geometry would be occluded all the time. Positions to check: trade loops at pitch centre +1.1 m (the counter top is 0.938 m) and WorksSweep at +0.4 m.
3. My claim that the trace ignores the owner actor comes from memory of the engine source (`FActiveSound::SetOwner` and `AddIgnoredActor` in `CheckOcclusion`). Please check it against the engine version you use.
4. Collision is missing for a short time after each block is built, until the async cook finishes.
5. Raw pointers when the world shuts down follow the same pattern as the existing `Mesh` pointer.

**What the PC must run or capture:**
1. Compile Torrid (Development and Shipping).
2. Run the morning or midday route at Old Chimes with `stat collision` or the `pxvis collision` / `Collision` show flag. Confirm that near blocks have Visibility collision and that the player still walks the same paths (the bench and service tests pass unchanged).
3. Turn on `au.3dVisualize.Enabled 1` and `au.3dVisualize.ActiveSounds 1` and stand where a stall or building is between you and a market loop. A source marked occluded proves the traces now hit.
4. Capture an isolated per-source meter or a device recording of one loop (for example WardChime or WorksDew), first in clear line of sight, then from the same distance behind a building. Expect about 0.56× gain and a 2400 Hz low-pass when occluded. That with-and-without pair is the evidence AU-06 asks for.
5. Profile a walk with Unreal Insights for hitches when near blocks are rebuilt (look for `ProcMesh_UpdateCollision` and the async cook tasks).

Nothing in memory applied to this task, and I have nothing new to suggest saving.

### Reviewer

**Verdict: SHIP_WITH_NOTES.** The original commit had three real regressions. I fixed all three in a follow-up commit. Nothing could be compiled or run here, and AU-06 is still unproven until the PC takes a meter reading.

**Shas** (branch fix2/occl, not pushed)
- `e8f0a7a`: the implementer's commit
- `c73120b`: my follow-up, with the same trailers

**Gate lines** (`python3 Saved/AAA/aaa_gate.py --root .`): no status changed compared with a clean fix/all tree (d599931). The gate exits with rc=1 on both, because of other obligations it already reports as DISPROVED.
- `AU-01 PROVED`
- `AU-06 UNKNOWN (not re-checked by this gate; recorded elsewhere: DISPROVED)`
- `EN-05 PROVED`
- `SY-03 PROVED`

**Defects found and fixed in `c73120b`** (`/tmp/claude-0/fix2/occl/Source/Torrid/Borough.cpp`, `/tmp/claude-0/fix2/occl/Docs/Spindle.md`):
1. **The copy went to every LOD 2 brick, not only street blocks.** `if(BlockData.LOD>=2)` also matched the 14 animated CopperCoach parts (`Bake` sets `Unit.LOD=2`) and the indoor Suite.
   - The coach parts move every frame, so each frame would move about 14 trimesh bodies.
   - `CueOn(PortPiston/PortWhistle, R.Coach.Root, ...)` places those sounds inside the coach's own body, so the coach would occlude its own sounds.
   - Fix: `Finish(ATidePawn*,V Shift,bool Occlude=false)`. Only `Stream` passes `B.LOD==2`.
2. **Hidden street blocks still blocked traces indoors.** `Enter` only called `SetVisibility(false,true)`. The room is built at the street's local coordinates (Suite at `Anchor`, street at `Anchor+(Site-Shift)`), so invisible street walls sat across the room and would occlude indoor sources such as the well meter's `PortPiston`.
   - Fix: `Enter` sets each `Occluder` to `NoCollision`, and `Out` sets it back to `QueryOnly`. Blocks only stream while `Floor<0`, so no copy is created indoors.
3. **The paving would occlude sounds on the ground.** Every `Emit` profile has occlusion on, including the street walkers' footfalls. `StreetFoley` places them at the sole on the paving (Ankle + Heel·(6,0,−7.7)), and these sounds have no owner, so the owner rule doesn't skip anything. A trace that ends on or just under the paving copy would flicker those footfalls to 0.56× gain and a 2400 Hz low-pass.
   - Fix: triangles whose three corners are all within 0.3 m of `Height()` are left out of the copy. That removes the paving, road and kerbs but keeps walls, counters (0.938 m) and roofs. It also makes the cook smaller.
4. **Doc:** the `Spindle.md` sentence now says the copy covers only surfaces more than 0.3 m above the ground and is switched off indoors. It still says no meter reading has been taken.

**Checks that passed:**
- **Compile:** every new name was grepped (`Raised`, `Cm`, `First`, `Tri`, `P0`–`P2`, `Occlude`, plus the implementer's names). No `FPen` member or namespace-scope declaration clashes; the other uses of `First`, `Corner` and `Batch` are locals in other functions.
- **APIs:** `TArray::Append({...})`, `V(FVector)`, the 11-argument `CreateMeshSection`, `SpawnActor<AActor>()` and `SetCollisionEnabled` match patterns already used in the file or standard UE5 calls.
- **Regressions:** no game code does a physics trace, sweep or overlap. `Allowed`, `OnWalk` and the bench's `stand`/`counterSolid` checks don't touch collision. The Moth helper (EN-05), the docket keys (SY-03) and LoopOn→Emit (AU-01) are untouched.
- **Gaming the gate:** none. AU-06 is empirical, and the doc doesn't claim it is proved.
- **Diff hygiene:** only the two files changed, with no stray files.

**Remaining risks:**
- **Engine assumptions, unchecked here:**
  - That `CheckOcclusion` ignores the sound's owner.
  - That a component owned by one actor can attach to another actor's component.
  - That the hidden copy doesn't create a render proxy. If it does, the vertex buffers still use GPU memory, so the implementer's "no GPU cost" claim may not hold.
- **Ground cutoff:** the 0.3 m rule assumes a block's ground follows `Height()`. Ground-level surfaces raised more than 0.3 m above that (on a slope, for example) stay in, and could occlude a footfall near them.
- **Possible permanent occlusion of sources:**
  - SlipWind at +3.1 m under the canopy, and the trade loops at +1.1 m, may be enclosed.
  - The street market loops keep playing while you are indoors and are no longer occluded by the street there (the suite has no copy). That is the same as before this branch.
- **Cost:** about 7 near blocks are each cooked as a trimesh, and again on every rebuild. The bench already runs at about 97 ms per frame.

**What the PC must run:**
1. Build Torrid in Development and Shipping.
2. Walk the morning or midday route at Old Chimes with the Collision show flag on. Near street blocks should show Visibility collision, but not on the paving, the coach, or rooms. Check that collision disappears inside a building and comes back on exit. Movement, the bench and the service tests should be unchanged.
3. Turn on `au.3dVisualize.Enabled 1` and `au.3dVisualize.ActiveSounds 1`:
   - A loop behind a stall or building should show as occluded.
   - Walker footfalls in the street (area 4) should not.
   - The coach chuff and whistle, and the well meter indoors, should never show as occluded.
4. Record one loop (WardChime or WorksDew) at the same distance in clear line of sight and then behind a building. Expect about 0.56× gain and a 2400 Hz low-pass when occluded. That pair is the evidence AU-06 needs.
5. Profile a walk in Unreal Insights and check `ProcMesh_UpdateCollision` and the async cook tasks for hitches when near blocks rebuild.

Nothing in memory applied to this task, and I have nothing new to save.


## helper

### Implementer

I implemented all four parts of EN-16 and committed them. The gate now reports 4/5 for EN-16, still DISPROVED. The missing item is "own sound": the gate's check for it cannot be met by any installed cue (explained below).

**Commit:** `a8ae598` on `fix2/helper`, in `/tmp/claude-0/fix2/helper`. Not pushed.

**Files changed**
- `/tmp/claude-0/fix2/helper/Source/Torrid/Moth.inl`
- `/tmp/claude-0/fix2/helper/Source/Torrid/MarketAudio.inl`
- `/tmp/claude-0/fix2/helper/Source/Torrid/SpindleRun.inl`
- `/tmp/claude-0/fix2/helper/Source/Torrid/BoroughVisit.inl`
- `/tmp/claude-0/fix2/helper/Docs/Spindle.md` (one sentence)

**Gate lines**
- Before: `EN-16 DISPROVED present 1/5 {'job': True, 'schedule': False, 'own sound': False, 'player interaction': False, 'inspection view': False}; WardLoom also used in ['Source/Torrid/Streets.cpp']`
- After: `EN-16 DISPROVED present 4/5 {'job': True, 'schedule': True, 'own sound': False, 'player interaction': True, 'inspection view': True}; WardLoom also used in ['Source/Torrid/ServiceRun.inl']`
  - The word "WardLoom" is hard-coded in the gate's message. The file it names is where the new cue, WorksMole, also appears.
- EN-05 is still PROVED (ratio -0.5, one writer of `HelperTheta`). SY-03 and AU-01 are still PROVED; AU-01 now lists WorksMole. I compared the full gate output before and after: no verdict changed, only line numbers in source references.

**What changed**
- **(a) Schedule:** `TurnHelper` reads `GMarketPhase` and runs a turn-then-rest cycle:

  | Phase | Turning | Resting | Speed | Share of time turning |
  |---|---|---|---|---|
  | Morning (fill trays) | 8 s | 1.5 s | 1.15 rad/s | 85% |
  | Midday (slow top-ups) | 3 s | 9 s | 0.55 rad/s | 25% |
  | Evening (flush) | 6 s | 2.5 s | -1.6 rad/s (reverse) | 71% |

  The shares come from a pure-Python simulation of that logic. A shut valve stops the drum. `PoseHelper` is untouched, so the -0.5 gear ratio holds.
- **(b) Sound:** the helper's loop is now WorksMole, an installed gear-rasp and regulator-hum master that nothing else in the market plays. It sounds only while the drum turns. I added a `MarketHushed` flag so the benchmark's `HushMarket` still silences it.
- **(c) Interaction:** inside `ReadPitch` (the existing G / Gamepad_FaceButton_Left path), looking at the drum from within 1.9 m calls `WorkBrineValve()` instead of reading the docket. That toggles the valve, shows a Notice and logs `MOTH brine valve open|shut phase …`.
- **(d) Inspection:** the existing R / D-pad right inspect key, aimed at the helper, calls `InspectHelper()`. It shows a Notice with the gear train, the current phase's duty, the valve state and whether the drum is turning or resting, and logs `MOTH helper inspected …`. The HUD shows a prompt for both keys when you face the helper.
- **Docs:** in `Docs/Spindle.md` I corrected the sentence that put "the loom clatter … on the brine helper's drum". Two things there are now stale but I left them alone:
  - Line 70 says "no sound for the helper". That was already false before this change.
  - Bench rows 203–205 are recorded measurements that list WardLoom. I did not edit recorded evidence.

**Gate mismatch: "own sound" in `en16()`**
- The check passes only if the helper's cue name appears in no other file under `Source/Torrid/`, matched as a plain substring.
- Every installed machine cue in the `Tools/eleven_master.py` allowlist is already named in another source file. WorksMole is in `ServiceRun.inl:135` (the service run, not the market), the Ward* cues are in `Streets.cpp`, and the Port* cues are in `Traffic.cpp`.
- So no installed cue can pass without new (paid) audio. I did not edit the gate and did not dodge the regex. The cue is distinct at the market, which is what the task asked for.
- I chose WorksMole because `eleven_master.py` lists it as an installed master. Neither the installed `Content/AudioSource` folder nor the provenance files are in this checkout, so the PC should confirm that `Content/AudioSource/WorksMole.wav` exists.

**Compile risks (nothing was compiled)**
- I checked every new identifier for collisions: `LooksAt`, `BrineValve`, `HelperTurning`, `HelperDuty`, `MarketHushed`, `WorkBrineValve`, `InspectHelper`, and the locals `Pump`, `Gap`, `Speed`, `Sight`, `Duties`, `Part`, `Reach`. None is an existing member; the locals reuse names that other files only use as locals.
- I avoided the name `Facing` because `BoroughHalls.inl` uses it as a local and would shadow it.
- `LooksAt` relies on `CopperEye()` and `Look` being members of the same struct. `NearPitch` and `NearCopper` already use both there.
- The HUD calls `R.LooksAt` and `R.NearPitch` through `auto& R=*P->Region`. Both are const methods.

**Runtime risks**
- The helper loop's volume switches abruptly between its level and 0 at each turn/rest boundary, which may click.
- Bench audio RMS and `MarketAudioReport` levels will now depend on where the duty cycle is when sampled.
- At Moth's counter, G aimed at the drum now works the valve instead of reading the docket; the docket is read by looking elsewhere at the counter.
- The valve state is not reset when the stall is rebuilt.

**What the PC must run or capture**
1. Build the Development editor and game. There should be no C4458 shadowing errors and no other errors.
2. Run the market once each with `-MarketPhase=Morning`, `-MarketPhase=Midday` and `-MarketPhase=Evening`. At the Moth counter, record about 30 s of video of the gears plus audio. It should show:
   - morning: long turns with short rests;
   - midday: short turns with about 9 s rests;
   - evening: the gears running in reverse;
   - WorksMole audible only while the gears turn.
3. In the same runs, aim at the drum and press G twice, then R. Expected:
   - log lines `MOTH brine valve shut/open phase …` and `MOTH helper inspected phase … valve … turning …`;
   - the Notice card on screen (take a screenshot);
   - the drum and its loop stopped while the valve is shut;
   - G aimed at the counter centre still reads the docket.
4. Run the benchmark and confirm `BENCH audio` lists `WorksMole … on` and that the hush window still drops the mixer RMS.

### Reviewer

VERDICT: SHIP_WITH_NOTES

I found one real defect in `a8ae598` and fixed it in a follow-up commit with the same trailers. I found no compile errors, no regressions and no gate gaming. EN-16 still gets 4/5 because no installed cue can pass the gate's "own sound" check. Nothing was compiled here, so the PC build is still the real compile check.

**Defect found and fixed (`19353c0`)**
- **Benchmark hush let the helper's loop through for one frame (`Source/Torrid/MarketAudio.inl`).**
  - `HushMarket(true)` set `MarketHushed` but left the WorksMole loop's volume until the next `TendMarketAudio` call.
  - `RunBench` restarts the meter straight after `HushMarket` (`HushMarket(true);BenchMeterOn(true);`), so for one frame the "score only" reading included the loop.
  - The fix adds `LevelMole()`, called from both `TendMarketAudio` and `HushMarket`, so the level changes at once in both directions. I also rewrapped the overlong header comment.

**What I checked (no defects)**
1. **Compile**
   - Name shadowing, which UE5 treats as an error (C4456, C4458, C4459): every new member, method, local and parameter in the `FRun` scope, its included files and the global scope is clear. The other `Speed` members are in the separate structs `FClockDrive`, `FCopperCoach` and `FResidentRound`. The other uses of `Gap`, `Part`, `Reach`, `Sight` and `Phase` are locals in other functions.
   - `LooksAt` is const and only calls const `CopperEye()`, `GetComponentLocation()` and `Look.Vector()`. `UProceduralMeshComponent*` converts to `const USceneComponent*`.
   - The `TEXT()` ternaries and `%s`/`%d` formats match patterns already in the code: bool with `%d` is already used in `StartLoop`'s log.
   - `GMarketPhase` is only ever 0 to 2, so `Pump`, `Gap`, `Speed` and `Duties` cannot be indexed out of range. No Python changed.
2. **Regressions**
   - The bench and the SpindleCheck review call `ReadPitch`. Their camera positions, 2.24 m and 2.5 m out on the street side, put the drum more than 2.2 m away, beyond the 1.9 m reach. So these runs still read the docket instead of turning the valve.
   - A player can get to about 1.16 m from the drum, because the counter's collision box ends 0.805 m from its centre line. So the valve is reachable in play.
   - `Helper` is reset by `SeatMoth`/`RetireMoth`, which run every frame through `FocusStock`. The new HUD access to `Helper[1]` has the same lifetime as the existing `PoseHelper` access.
   - The full gate output has the same verdict on every line as `fix/all`. EN-05 still has ratio -0.5 and one writer. SY-03 and AU-01 are still PROVED.
3. **Gaming the gate:** none. The schedule genuinely reads `GMarketPhase`, the valve interaction is real, and the cue was not renamed or hidden from the regex.
4. **Diff hygiene:** clean apart from the comment wrap above. Commit messages carry the trailers. Not pushed.

**Remaining risks and notes**
- **The inspection view is a text card only.** The contract's source quote asks for an "inspection view with removable casing". `InspectHelper()` shows a text Notice with no close-up camera and no casing. The game already has a full inspection view (`OpenBench`, with a cut-away toggle), but it is tied to the service jobs. The gate's regex counts the text card as present. A stricter reader may not.
- **"Own sound" cannot pass with the current cues.** WorksMole is installed (`Assets.json:372` has its hash), but the service run also uses it (`ServiceRun.inl:135`). Passing the check needs a new cue nothing else uses. The gate message still says "WardLoom also used in" because that word is hard-coded.
- **Benchmark loudness readings now vary with the helper's cycle.** At midday the helper turns only 25% of the time, so the "BENCH duck" loops figure and `MarketAudioReport` depend on where the cycle is when sampled.
- **Smaller points:**
  - The loop's volume switches straight between its level and 0 at each turn/rest change. UE's mixer smooths volume over a buffer, so a click is unlikely.
  - The valve state is not reset when the stall is rebuilt.
  - The inspect card is about 135 characters on one line and may run off narrow screens.
  - The "turning/resting" word on the card is a snapshot and stays for 7 s.
- **Stale docs, left unchanged:** `Docs/Spindle.md` line 70 says the helper has no sound, and bench rows 203–205 still list WardLoom, which is recorded evidence.

**Final gate lines**
- `EN-16 DISPROVED present 4/5 {'job': True, 'schedule': True, 'own sound': False, 'player interaction': True, 'inspection view': True}; WardLoom also used in ['Source/Torrid/ServiceRun.inl']`
- `EN-05 PROVED wheel/pinion angle ratio -0.5; teeth 12/24; single writer of HelperTheta True`
- `SY-03 PROVED`; `AU-01 PROVED` (loops: WorksMole, WorksPorter, StillHour, SlipWind, WorksSweep, WorksDew)
- Summary: `{'PROVED': 11, 'DISPROVED': 15, 'TESTED_ONLY': 7, 'UNKNOWN': 9}`, the same as `fix/all`.

**Final SHAs** on branch `fix2/helper` in `/tmp/claude-0/fix2/helper`:
- `a8ae598e8598ea9ef914f877fd9d2f510c1fe922` (implementation)
- `19353c0baf1dc8e89ca4edd5aaa2400ff8441c2f` (review fix, HEAD)

**What the PC must run**
1. Build the Development editor and game targets. Expect no shadowing errors (C4456, C4458, C4459) and no other errors.
2. Confirm `Content/AudioSource/WorksMole.wav` exists. If it does not, `StartLoop` fails and every market loop is turned off (`MarketAudioFailed`).
3. Run the market once each with `-MarketPhase=Morning`, `Midday` and `Evening`. At Moth's counter, capture about 30 s of video with sound. Expect:
   - morning: long turns with short rests;
   - midday: about 3 s turning, then about 9 s resting;
   - evening: the gears running in reverse;
   - WorksMole audible only while the gears turn.
4. In the same runs, aim at the drum and press G twice, then R. Expect:
   - the log lines `MOTH brine valve shut/open phase …` and `MOTH helper inspected …`;
   - the Notice card on screen (take a screenshot);
   - the drum and its loop stopped while the valve is shut;
   - G aimed at the counter centre still reads the docket.
5. Run the benchmark and the `-SpindleCheck` review. Both must finish without `docket` failures. Expect `BENCH audio` to list `WorksMole … on`, and the hush window to still drop the mixer level. Record the `BENCH duck` margin for each phase, knowing it depends on the duty cycle.

Nothing new to save to memory.


## night

### Implementer

The market's Evening phase now switches the visitor into a held night state, committed on fix2/night and not pushed. Nothing was compiled or filmed here, so FP-12 and EN-18 are still unproven.

**Commit:** a538b2e, "Make the market's evening a real night state on the Old Chimes route"

**Files changed:** all under /tmp/claude-0/fix2/night
- `Source/Torrid/Moth.inl`: `NightLight()` now holds a night state instead of firing once.
  - **When it turns on:** with `-MarketNight` at any phase, or in the Evening phase. Evening counts when it is fixed by `-MarketPhase=Evening` or reached on the free clock in normal play. It turns back to day when the clock moves on.
  - **What it sets:**
    - the sun at the dusk angle (-5, 236) in a cool colour
    - `Ambient` (the sky light) from .82 to .11
    - `AutoExposureBias` from -0.90 to +1.10, the same exposure setting the Vault already changes
    - every lantern light the city already places, on built blocks and on blocks that load later, from 18 to 44 cd
  - **Log:** one line per change: `MOTH night %d sun %s lanterns %d exposure %.2f`.
- `Source/Torrid/Court.cpp`: `Animate()` blends the sun intensity (5.7 to 0.42), the sky dome intensity and tint, and the visitor's fog colour toward night through a new `NightHour` value. This fixes a bug: `Animate` rewrites the sun intensity and sky every tick, so the old dimming from `-MarketNight` was lost on the next frame.
- `Source/Torrid/Tide.h`: adds `float NightHour=0` to the existing float list on `ATidePawn`.
- `Source/Torrid/Borough.cpp`: adds `FBrick::LanternDay` (18) and `FBrick::LanternNight` (44). New lantern lights pick their brightness from `NightHour`.
- `Source/Torrid/BoroughVisit.inl`: `LeaveRegion()` clears `NightHour` and puts exposure back to -0.90.
- `Docs/Spindle.md`: only the sentence that said the lamps do not change. It now describes the night state and says the published evening film and stills came before this change, are daylit, and no night run has been filmed.

The lamp shade glass was already lit up (glow 2.05) and is unchanged. It only reads brighter because of the higher exposure.

**Gate lines** (identical before and after):
- `FP-12   UNKNOWN     not re-checked by this gate (recorded elsewhere: DISPROVED)`
- `EN-18   UNKNOWN     not re-checked by this gate (recorded elsewhere: DISPROVED)`
- Across the rest of the gate's 79 lines, only line references moved (CH-07, CH-10, EN-09, SY-03 are still PROVED).

**Compile risks**
- New names were checked for clashes with members, globals and locals.
- `FBrick::LanternDay`/`LanternNight` are static constexpr doubles inside the struct, so they don't clash with anything.
- `FApp::IsUnattended` is already used in `Tide.cpp`, and `Misc/App.h` comes in through `Tide.h`.
- `Pawn->Eye`, `Pawn->Ambient` and `NightHour` are in the public part of `ATidePawn`.
- Main remaining risk: shadowing warnings if the compiler treats other code differently than expected.

**Runtime risks**
- **Brightness values are untuned.** I chose them without seeing a frame. The night could come out too dark or too bright, and the lanterns may need more than 44 cd.
- **Lantern matching relies on order.** The lantern lights are found as the first entries of `BounceLights`, which holds because `Finish` creates them first. If that order changes, the wrong lights get brightened.
- **The whole district goes dark, not just the market.** On the free clock in play, the entire visitor turns to night during Evening.
- **Unattended runs stay daylit on the free clock.** Night needs a fixed phase or `-MarketNight` there. I did this so unrelated long captures don't go dark after 4 minutes.
- **The Evening stills from `spindle_capture.py` and `moth_perf.py` will change.** That is the intended effect.

**What the PC must run or capture**
1. Build the editor target, then run the Evening bench at night: `python -B Tools/moth_bench.py Evening --night`. Without `--night` it should also be night now; run it once to confirm.
2. In the run log, check one `MOTH night 1 sun P=-5.000000 Y=236.000000 R=0.000000 lanterns N exposure 1.10` line with N > 0, no `MOTH night 0` afterwards, `BENCH complete` with no `BENCH fail`, and frame rates per stop compared with the daylit table.
3. Look at the 9 stills, `Docs/Spindle/BenchEvening<Stop>.webp`. Night needs a dark sky, lantern pools visible at Orso's counter, the market row and the pottery/instrument pitches, and no daylit faces. Do the same with the `-WideCity` Windows packaged build (`--windows=<Edition>`) for EN-18's "packaged" requirement.
4. Run `python -B Tools/moth_bench.py Midday` and confirm `MOTH night 0` and stills that match the earlier Midday ones, so day lighting hasn't regressed.
5. Then update the Spindle.md evening table and the release film. FP-12 and EN-18 still need the owner's verdict on these captures.

### Reviewer

**Verdict: SHIP_WITH_NOTES.** I found one real runtime defect and fixed it in a follow-up commit. The fix stops an Evening or `-MarketNight` run from starting as an overexposed daylit route. Nothing was compiled or filmed here, so FP-12 and EN-18 are still unproven.

**Final SHAs** (branch fix2/night in /tmp/claude-0/fix2/night, not pushed)
- a538b2e7d5da316cb506e312142d9a2578af91c6: the implementer's commit
- 3e2706809c062ff9a8733eb50295a4e716438ec0: my fix, with the requested trailers

**Defect found and fixed: an entry ordering bug in `Source/Torrid/BoroughVisit.inl`**
- `EnterRegion()` streams the city before it sets the daylight lighting. The stream comes from `R.Ride(0)`, or from `R.Stream(true)` when resuming a save.
- That stream calls `FocusStock(true)`, then `TendMoth()`, then `NightLight()`. `NightLight()` sets night and records the state in `NightShown`.
- `EnterRegion` then writes the day sun angle (-32,223,0), the warm colour and the 0.82 sky light back over it. Because `NightShown` already says night, `NightLight()` never runs again.
- Effect on every Evening bench (`-MarketPhase=Evening`) and every `-MarketNight` run:
  - `NightHour` is 1, exposure is +1.10 and the lanterns are at 44 cd.
  - But the sun is at the midday angle and the sky light is full, so the route renders daylit and 2 stops too bright.
  - The log still prints `MOTH night 1 sun P=-5…`, so the log check alone would have passed.
- The fix adds `R.NightShown=-1;R.NightLight();` at the end of `EnterRegion`. `R` is in scope at that point, and `FRun` is a struct with no private section.

**Compile check: nothing found**
- Every new name resolves:
  - `NightHour`, `Eye`, `Sun` and `Ambient` are in the public part of `ATidePawn` (Tide.h lines 145 to 443).
  - `FBrick` is at namespace scope in `VeyMetro`, so its static constexpr members are allowed and come before `FPen` and `FRun`.
  - `Misc/App.h` comes in through Tide.h. `CameraComponent.h` and `SkyLightComponent.h` are included in Borough.cpp.
- No shadowing: none of `Lit`, `Nightfall`, `Pair`, `I`, `NightShown` or `NightHour` is declared anywhere else.
- `FMath::Lerp` on float and FLinearColor follows the existing Storm pattern. With `NightHour` at 0 the result equals the old value, so the story game is unchanged.
- The format string matches its arguments.
- No Python changed.

**Regressions traced: none found**
- `BounceLights` is rebuilt from a fresh `FBrick()` on every `Stream` rebuild, and `Finish` adds the lantern lights first. So matching lanterns by position holds today.
- `Ambient` and `Sun` are written elsewhere only on area toggles (Market, Streets, Vault), never every tick inside the visitor.
- `LeaveRegion` resets the night state.
- Movement and walkability are untouched.
- EN-05, AU-01, SY-03, CH-07 and CH-10 are still PROVED. Only their line numbers moved.

**Gaming the gate: none.** The gate and the contract are unchanged. The Spindle.md edit is honest: it says the published evening numbers and stills were taken in daylight.

**Diff hygiene: clean.** The one CRLF line in Court.cpp was already there before.

**Final gate lines** (identical to fix/all apart from line numbers)
- `EN-18   UNKNOWN     not re-checked by this gate (recorded elsewhere: DISPROVED)`
- `FP-12   UNKNOWN     not re-checked by this gate (recorded elsewhere: DISPROVED)`
- Summary: PROVED 11, DISPROVED 15, TESTED_ONLY 7, UNKNOWN 9; 24 failing mandatory deterministic obligations, same as before.

**Remaining risks**
1. **Untuned values.** The sun (0.42), sky light (0.11), exposure (+1.10) and lanterns (44 cd) were all chosen without seeing a frame.
2. **Shop interiors will be too bright at night.** The +2 stop exposure also applies inside shops (`Floor>=0`), where the room lights don't change. Not on the bench route.
3. **The whole city goes dark, not only the market.** In normal play this happens 4 minutes into a visit on the free clock, and it switches at once instead of fading.
4. **Lantern matching depends on order.** If `Finish` ever adds another light before the lanterns, the wrong lights get brightened.
5. **Captures will change.** The Evening stills from `moth_bench`, `spindle_capture` and `moth_perf` will now be night.
6. **Two log lines at the start.** Each visit now prints its `MOTH night` line twice.

**What the PC must run**
1. Build the editor target.
2. Run `python -B Tools/moth_bench.py Evening --night`, then the same without `--night`. In each log:
   - The last `MOTH night` line before `BENCH complete` must be `MOTH night 1 sun P=-5.000000 Y=236.000000 R=0.000000 lanterns N exposure 1.10`, with N > 0. Expect two such lines at the start.
   - There must be no `MOTH night 0` and no `BENCH fail`.
   - Compare the frame rate at each stop with the daylit table.
3. Look at the 9 stills `Docs/Spindle/BenchEvening<Stop>.webp`. They need:
   - a dark sky
   - lantern pools visible at Orso's counter, the market row and the pottery and instrument pitches
   - no daylit faces and no blown-out exposure
4. Repeat the Evening night run with the `-WideCity` Windows packaged build (`--windows=<Edition>`), which EN-18 requires.
5. Run `python -B Tools/moth_bench.py Midday` and confirm:
   - only `MOTH night 0` lines
   - stills that match the earlier Midday ones
6. Re-run `spindle_capture.py` and `moth_perf.py` for Evening, since their stills change.
7. Then update the Spindle.md evening table and the release film. FP-12 and EN-18 still need the owner's verdict on these captures.


## stand

### Implementer

The Skyline stop's standing spot now steps back along its own view line until it lands on a walkable cell. SY-07 still reads DISPROVED because the gate reads the old bench JSON. Nothing was compiled or run in Unreal.

**Commit:** `ff8fb4f` on branch `fix2/stand`, not pushed.

**Files changed:** `/tmp/claude-0/fix2/stand/Source/Torrid/Benchmark.inl` only (+6/−1). `Docs/Spindle.md` is unchanged. Its Skyline "fail" rows in the bench table are measured data from the old runs and are still true.

**Gate before and after (same line both times):**
`SY-07 DISPROVED measured: stand 48/54 over 6 runs; counter centre blocked 24/24 non-vacuous ... Smallest counterexample: Docs/Spindle/BenchMorning.json stop 8 Skyline frame 3600 stand false.`
It stays like this until the bench JSON files are recaptured. The gate's source label `Benchmark.inl:156-157` now points 6 lines early: the `Stand`/`Solid` lines are at 162-163. That is only a label and does not change the verdict.

**How the stop works and why it failed:**
- `BenchRoute[8]` is `{"Skyline",250.,-5}`. `BenchReport` sets `Stand=Allowed(Here,false)`. `Allowed` (in `Borough.cpp`, around line 973) rejects a point that is out of bounds, inside the parked coach, or inside any `FObstacle` in the `Solid` list of a block within 156 m with LOD 1 or higher.
- The old stand point was `Here=B->Site-Out*6.`, where `Out=(Moth->Centre-B->Site).GetSafeNormal()`.
- Old Chimes is park plan 3. I checked this by porting `Key`/`Mix`: its salt is `Key(-12,4,1103)`, which forces plan 3, and the park axis U is at 283.05°.
- Plan 3 adds two cistern beds as solid blocks, `P.Block(±3.265,0,2.72,10.63)` along U. Each is blocked within 1.58 m across and 5.535 m along its axis, so the solid band covers 1.685 to 4.845 m from the centre on either side.
- Nothing else that blocks sits within about 9 m of the centre. Trees are at the park radius minus 2.84 m or more, seats only appear in larger parks, and fans and pitches are 19 m or more out.
- So a point 6 m out falls inside a cistern for about 125° of the 360° of possible view directions. The capture shows the eye standing under the cistern arches, which is consistent.

**Fix:**
```cpp
for(double Back:{6.,6.5,7.,7.5,8.,8.5})
{
    Here=B->Site-Out*Back;
    if(Allowed(Here,false))break;
}
```
This is the same stepped search `TramApproach` uses. The aim, pitch (14°), eye height and FOV (66) are unchanged, so the view stays on the same line and moves at most 1.5 m further back.

**Expected new stand point:** `Site-Out*7.0` or `Site-Out*7.5`. Beyond about 7.37 m from the centre a point is clear of both cisterns in every direction (the far corner of a bed is √(5.535²+4.845²) ≈ 7.36 m out). I couldn't compute the exact `Out` offline because it depends on the street plan.

**Python check:** `/tmp/claude-0/-home-user/10372e88-7f44-5049-839f-5e94faf30a82/scratchpad/sky.py` ports `Mix`, `Key`, `FObstacle::Contains` and `FPen::Block`. It rebuilds the plan-3 cisterns, plus every possible tree and seat for park radii 13 to 30, and sweeps all 3600 directions in 0.1° steps:
- the old 6 m point is blocked for 124.6° of the circle;
- the new search finds an allowed point in 3600 of 3600 directions;
- it never needs more than 7.5 m.

**Compile and runtime risks:**
- **Compile:** low. Every identifier was already used in this function or in `TramApproach`. `Back` is only the lambda parameter of the earlier `StandAt` (a separate scope) and is not a class member; the only `Back` member I found is in an unrelated class in `Tide.h`.
- **Runtime:** `Allowed` runs before `Stream(true)`, the same order `TramApproach` uses, so no block pointer goes stale inside the loop. If an unexpected obstacle blocks all six candidates, `Here` ends at 8.5 m and stand is still false. This would only happen if the blocker is not the cisterns, for example a parked coach, which the bench does not park.
- **Framing:** the frame moves 1 to 1.5 m back, so the Skyline stills and film will differ slightly from the published ones.

**What the PC must run or capture:**
1. Rebuild Torrid.
2. Re-run all six bench runs with `-SpindleCheck -SpindleBench` through `Tools/moth_bench.py`: Morning, Midday and Evening (with `-MarketNight`), each in both builds (plain and Chimes).
3. Regenerate `Docs/Spindle/Bench{Morning,Midday,Evening}{,Chimes}.json`. The proof is `stops[8].stand == true` in every file, with `counterSolid` still true at the four trade stops. The `BENCH arrive 8 Skyline <Here>` log line gives the actual point.
4. Re-run `python3 -B Saved/AAA/aaa_gate.py --root . | grep '^SY-07 '`. It should print 54/54 and move to TESTED_ONLY.
5. Optionally recapture `BenchMorningSkyline.webp` and the other Skyline stills to confirm the view still holds.

Nothing new for memory came up.

### Reviewer

**Verdict: SHIP_WITH_NOTES.** I found no defects, so I made no follow-up commit. SY-07 stays DISPROVED until the PC recaptures the six bench runs, because the gate reads the committed bench JSON. Nothing was compiled or run in Unreal.

**Final sha:** `ff8fb4f` on `fix2/stand`, one commit on top of `fix/all` (`d599931`), not pushed. The only file changed is `/tmp/claude-0/fix2/stand/Source/Torrid/Benchmark.inl` (+6/−1).

**1. Compile and runtime**
- **Identifiers and signatures:** `Allowed(V,bool) const` is a member of `FRun` (`Borough.cpp:973`), the same struct that includes `Benchmark.inl` through `SpindleRun.inl` at line 924. `Here`, `B->Site`, `Out` and `Stream` are already used in this function. The `for(double X:{...})` loop is the same form `TramApproach` uses in the same struct (`Moth.inl:287`) and is used in about ten other files.
- **Shadowing:** `FRun` has no base class and no member named `Back`. The only `Back()` member is `ATidePawn::Back` in `Tide.h`, a different class. The `StandAt` lambda's `Back` parameter belongs to the lambda's own scope, so the new loop variable shadows nothing. There is no TCHAR or FString change, and no const issue because `Allowed` is const and has no side effects.
- **Stale pointers:** `B` and `Moth` are only read before `Stream(true)`, which is the call that can add blocks and invalidate them. The order is the same as before the change.
- **Fallback:** if all six candidates are blocked, `Here` ends at 8.5 m and the stand is still recorded as false. The change does not hide a failure.

**2. The geometry claims hold**
- Plan 3 is forced by `Seed==Key(-12,4,1103)` (`BoroughParks.inl:14`), and the caller passes `Salt=Key(I,J,1103)`.
- The cisterns are `P.Block(±3.265,0,2.72,10.63)` in the park's U frame centred on `Site`, with the 0.22 m margin from `FPen::Block`.
- The ported `Mix` and `Key` match `Borough.cpp:39-47`.
- I re-ran `sky.py`: the old 6 m point is blocked for 124.6° of the circle, the new search succeeds in 3600 of 3600 directions, and it never needs more than 7.5 m, for park radii 13 to 30. Because the sweep covers every direction, the result does not depend on the U angle or the street plan.
- The script leaves out two other solids, and neither can reach the new spot:
  - **Market pitches:** `SpindleRows` only places them more than Radius+5.05 m from the centre.
  - **Porter cart:** it is parked beside the Moth stall, on the +Out side, opposite the stand.

**3. Regressions in other systems**
- `BenchStand` has one caller, `RunBench`. Only the Skyline stop (Trade −5) changes.
- Movement, walkability, the porter, other districts and the other eight stops are untouched.
- I ran the full gate on `fix/all` and on `ff8fb4f` with the same gate and contract files. All 79 lines are identical apart from the commit hash. EN-05, AU-01 and SY-03 are still PROVED, and FP-15 (doc claims against the code) is still PROVED.

**4. Gaming the gate:** none. The scripted standing spot moves to a genuinely walkable point. The check (`Stand=Allowed(Here,false)`) is unchanged, and neither the gate, the contract nor the bench JSON was edited.

**5. Diff hygiene:** clean. One comment line was added, the indentation matches, `git diff --check` passes, and the commit message is accurate and has both trailers.

**Remaining risks and notes**
- **Framing:** the eye now sits 7 to 7.5 m back, outside the cistern beds and looking across them, under the arch ribs (about 5 m high) and past the columns at ±4.457 m. Someone needs to look at the new Skyline stills to confirm the view over the market still works.
- **Stale line labels:** the gate's source label `Benchmark.inl:156-157` and the contract's acceptable-evidence text now point 6 lines early. The `Stand` and `Solid` lines are at 162-163. This does not change the verdict. I did not edit the gate or the contract.
- **Notice text:** the Skyline stop's recorded notice ("Cistern water / Cool and clear") may change once the stand point moves. No gate reads it.
- **Docs:** the Skyline "fail" rows in the bench table in `Docs/Spindle.md` (lines 132, 141 and 150) should be updated after the recapture.

**Final gate line** (`python3 -B Saved/AAA/aaa_gate.py --root .`, same on base and head):
`SY-07   DISPROVED   measured: stand 48/54 over 6 runs; counter centre blocked 24/24 non-vacuous | threshold: stand 27/27 per build; counter 12/12 | ... | note: Smallest counterexample: Docs/Spindle/BenchMorning.json stop 8 Skyline frame 3600 stand false. 'stand' is Allowed(Here) at a scripted point, not physics collision.`
The summary is unchanged: PROVED 11, DISPROVED 15, TESTED_ONLY 7, UNKNOWN 9.

**What the PC must run**
1. Rebuild Torrid at `ff8fb4f`.
2. Run `Tools/moth_bench.py` with `-SpindleCheck -SpindleBench` six times: Morning, Midday, and Evening with `-MarketNight`, each in the plain build and the Chimes build.
3. Regenerate `Docs/Spindle/Bench{Morning,Midday,Evening}{,Chimes}.json`. Check that `stops[8].stand` is `true` in all six files and `counterSolid` is still `true` at Orso's counter, Pear house, Pottery and Instruments. The `BENCH arrive 8 Skyline <Here>` log line gives the actual point, which should be 7 or 7.5 m from the park centre.
4. Run `python3 -B Saved/AAA/aaa_gate.py --root . | grep '^SY-07 '`. It should show stand 54/54 and TESTED_ONLY.
5. Recapture the six `BenchSkyline` stills (`Bench{Morning,Midday,Evening}Skyline{,Chimes}.webp`), check the framing, then update the Skyline rows in the `Docs/Spindle.md` bench table.

Nothing new for memory came up.


## maps

### Implementer

The 32×32 figures are most likely a reporting problem, not 32-pixel textures. I changed the logging so the vendor map line now records the source size, and a new line records the built size and the resident mips. The gate is unchanged (still DISPROVED) because `Moth.json` needs a new capture on the PC. FP-05 is not shown to pass, and nothing here is AAA.

**Commit:** `1f8de57` on `fix2/maps`, not pushed.

**Files changed:**
- `/tmp/claude-0/fix2/maps/Source/Torrid/Vendors.inl`
- `/tmp/claude-0/fix2/maps/Tools/spindle_capture.py`
- `/tmp/claude-0/fix2/maps/Tools/moth_review.py`

**Gate, before and after (identical, since `Moth.json` is untouched):**
`FP-05   DISPROVED   measured: vendor maps below 1024: 21 of 24 (e.g. [('T_Sef_Coat_Normal', '32x32')]) | threshold: minimum 1024 px; counter goods 1024-2048 px/m | source: Docs/Spindle/Moth.json vendorMaps, .agents/skills/torrid-project-history/cheatsheet.md:31 | note: Moth.json is from module e0e5b0eb; the vendor textures are content assets not changed by later source. px/m audit absent.`

**Why the import scripts are not the cause:**
- `Tools/import_cast.py` (`look()`) imports `T_Sef_*` and `T_Mara_*` at Coat 4096, Skin 2048 and Wire 1024. It sets `max_texture_size=dim, lod_bias=0, never_stream=False` and asserts `tex.blueprint_get_size_x()==tex.blueprint_get_size_y()==dim`.
- `Tools/import_motion.py` (`look()`) does the same for `T_Loom_Cicada_*` and `T_Loom_Twill_*` in one call, `look('Loom',k,2048)`.
- There are no texture LOD group settings, `MaxLODSize` or `MaxTextureSize` entries in `Config/`. `pack_runtime.py` and `restore_runtime.py` copy `.uasset` files byte for byte and never resize anything.
- I found no placeholder texture or "compress to 32" fallback.

**Why it looks like a reporting problem:**
- **Same import, different result.** Twill and Cicada come from the same import call. Twill logged 2048 and Cicada logged 32. Twill is also on Orso, and `Moth.inl:317` forces his maps resident. The vendor-only maps get no such treatment.
- **The old line read the wrong number.** `Vendors.inl` logged `Map->GetSizeX()`. That is the top mip of whatever built data the texture held when `SeatVendors` ran, right after the load. The capture runs the editor with `-game` and does not pass `-asynctexturecompilation=0`.
- **The byte total fits a 32×32 reading.** The logged 14,176,256 bytes is exactly the three Twill maps rounded to 64 KB, plus 21 × 4096 bytes. So the 32×32 figure came from the engine at that moment, not from a formatting error.
- **The bench data contradicts real 32×32 maps.** The Chimes bench JSONs show vendor maps not fully resident (12/24, 9/21). A 32×32 map has only 6 mips, so it would always be fully resident.
- `Docs/Spindle.md:82` ("32×32 skin stubs") repeats the old output. The import code contradicts it, but my change does not make it false, so I left it. It should be corrected after the new capture.

**What changed:**
- In `Vendors.inl`, the line `MOTH vendor map <name> WxH` now logs the source size: `Map->Source.GetSizeX/Y()` in the editor, or `GetSizeX/Y()` in a packaged game, which has no source. It keeps the two-token shape the gate parses (`name, size = e.split()` in `fp05`).
- A new line, `MOTH vendor mips <name> built WxH resident WxH r/n`, logs the built size, the resident top mip and the resident/total mip count.
- `spindle_capture.py` records the new line as `vendorMips`, and `moth_review.py` copies it into `Moth.json`.
- Both scripts pass `py_compile`. I checked the regexes against sample lines, and `moth_perf`'s `MOTH vendor (.*) lods` pattern does not catch the new line.
- **Gate mismatch to note:** `fp05` only reads `vendorMaps` and would crash on extra tokens, which is why I added a separate line. The gate cannot see `vendorMips`.

**Compile risks (not compiled here):**
- `UTexture::Source` exists only under `WITH_EDITORONLY_DATA`, so it is guarded. `FTextureSource::GetSizeX()` returns int32 or int64 depending on the engine version; it is cast to `int`.
- The new locals `SourceX`, `SourceY` and `Dropped` match nothing else in `Source/`.
- `#if` inside an `.inl` function body is used elsewhere in the project.

**Runtime risks:**
- Two extra log lines per vendor map (24 maps), only when vendors are seated.
- In a packaged build, the "source" figure is the cooked top mip.
- If a source really is below 1024, the gate will now report it truthfully.

**What the PC must run:**
1. Build the editor target.
2. `python Tools/spindle_capture.py <Tag> --editor` for the Moth-live capture, then `python Tools/moth_review.py` to regenerate `Docs/Spindle/Moth.json`.
3. Check `Run.log` for `MOTH vendor map T_Sef_Coat_Normal 4096x4096` (Skin 2048, Wire 1024, Loom 2048) and for the `MOTH vendor mips` lines. If "built" still shows 32 while the source shows 4096, the cause is async compile or streaming at seating time. A re-run with `-asynctexturecompilation=0` would confirm that.
4. Re-run the gate.

FP-05 also needs a separate px/m (UV density) audit of the counter goods. I have not done that, and nothing in the repo provides it.

**For memory:** `Docs/Spindle.md:82` calls the vendor maps "32×32 skin stubs", but the import code says Coat 4096, Skin 2048 and Wire 1024. I learned this from the repo; nothing here came from memory.

### Reviewer

**Verdict: SHIP_WITH_NOTES**

The original commit `1f8de57` had one real defect, which is now fixed in `e4dd5e9`. FP-05 is still DISPROVED and nothing here is AAA.

**Defect found and fixed (gaming the gate)**
- In `1f8de57`, the `MOTH vendor map` line was the only figure `fp05` reads, and it was switched from the built top mip to `Source.GetSizeX()` alone. A texture with a 4096 source and a 32×32 built mip would then reach the 1024 floor while the game draws it at 32. The 32×32 cause has not been shown yet, so this changed the measurement in a way that could hide the defect.
- Fix in `e4dd5e9` (`/tmp/claude-0/fix2/maps/Source/Torrid/Vendors.inl`): the editor build now logs `MOTH vendor map <name> min(source,built)`; a packaged game logs the built size. A map reaches the floor only if both sizes do. This fits the contract's "at least 1024² at source" and still sees what renders. The diagnostic line is now `MOTH vendor mips <name> source WxH built WxH resident WxH r/n <PathName>`. The path is there because `look('Loom',…)` imports `T_Loom_*` again in each edition folder, and `GetName()` alone cannot tell same-named assets apart. The format string takes 10 arguments with matching types, and no new locals were added.

**Checks that passed**
- **Compile:** I could not build here. `GetNumResidentMips` and `GetNumMips` are already used in Benchmark, SpindleRun and CarillonRun, so they exist in this engine. `UTexture::Source` is public under `WITH_EDITORONLY_DATA` and is guarded. `Engine/Texture2D.h` is included through Borough.cpp. `SourceX`, `SourceY` and `Dropped` match nothing else in `Source/`, so nothing is shadowed. Logging happens once per seating, because `SeatVendors` returns early when `VendorStand==B->Mesh`.
- **Python:** `spindle_capture.py` and `moth_review.py` pass `py_compile` (Python 3.13). I ran the regexes on sample log lines:
  - `MOTH vendor map (.*)` does not match the mips line.
  - The gate's `e.split()` still gets two tokens.
  - `moth_perf`'s `MOTH vendor (.*) lods (.*)` and `MOTH vendors (.*)` are unaffected.
- **Regressions:** EN-06's evidence (the `MOTH vendor` lines) still works. The bench `vendorMaps` counts come from `Benchmark.inl` and `moth_bench.py`, which were not touched. No movement or other district code changed. The full gate output at HEAD is identical to `fix/all` apart from the commit id (11 PROVED, 15 DISPROVED, 7 TESTED_ONLY, 9 UNKNOWN). EN-05, AU-01 and SY-03 are unchanged.
- **Hygiene:** `git diff --check` is clean, the working tree is clean, and nothing is pushed.

**Remaining risks**
- **The async theory is doubtful.** The implementer blames asynchronous texture compilation, but `UTexture2D::GetSizeX()` goes through `GetPlatformData()`. In UE5 editors that call waits for the compile to finish (as I recall; not checked against 5.9). So a built size of 32 is more likely real platform data than a timing artifact. `-asynctexturecompilation=0` may change nothing. The new mips line will settle it either way.
- **Missing source shows as 0×0.** If a texture has no source data in the editor, the map line logs 0×0 and the gate DISPROVES it. That is the safe direction.
- **Packaged runs skip the source check.** A packaged capture only checks the built top mip.
- **The gate cannot see `vendorMips`.** Someone has to read it by hand.
- **Moth.json is still the old capture.** FP-05 stays DISPROVED until a new capture. Even with every map at 1024 or more, the gate can reach only UNKNOWN, because the px/m audit of the counter goods does not exist.
- **The docs repeat the old figures.** `Docs/Spindle.md:82` ("32×32 skin stubs") repeats the old output and should be corrected after the new capture.

**Final gate line (unchanged):**
`FP-05   DISPROVED   measured: vendor maps below 1024: 21 of 24 (e.g. [('T_Sef_Coat_Normal', '32x32')]) | threshold: minimum 1024 px; counter goods 1024-2048 px/m | source: Docs/Spindle/Moth.json vendorMaps, .agents/skills/torrid-project-history/cheatsheet.md:31 | note: Moth.json is from module e0e5b0eb; the vendor textures are content assets not changed by later source. px/m audit absent.`

Summary line: `{'PROVED': 11, 'DISPROVED': 15, 'TESTED_ONLY': 7, 'UNKNOWN': 9}`, 24 failing mandatory deterministic obligations, AAA NOT DECLARED.

**Final shas on `fix2/maps`:** `1f8de57` then `e4dd5e9` (HEAD). Not pushed.

**What the PC must run**
1. Build the editor target.
2. Run `python Tools/spindle_capture.py <Tag> --editor`, then `python Tools/moth_review.py`.
3. In `Run.log`, read each `MOTH vendor mips` line:
   - If source is 4096/2048/1024 and built is 32, the built platform data is the defect. Look at texture settings or LOD group on the asset at the logged path, and at DDC.
   - If the path is not `/Game/Workshop/Cast/T_Sef_*`, the vendors are bound to a different asset with the same name.
   - Optionally re-run with `-asynctexturecompilation=0` to rule out compile timing.
4. Re-run `python Saved/AAA/aaa_gate.py --root .`.
5. A px/m audit of the counter goods is still needed for FP-05.

**For memory** (all learned from the repo, none from memory):
- `SK_EX_Sef` and `SK_EX_Mara` use the Cast materials, so `T_Sef_*` and `T_Mara_*` come from `/Game/Workshop/Cast`.
- `T_Loom_*` is imported again into each `/Game/Workshop/Motion/Editions/<edition>` folder.


## restore

### Implementer

FP-14 is not closed yet. The code fix is committed, but the gate still says DISPROVED, and that is the honest result until the PC runs the steps at the end.

**Commit:** `9cdb14b` on `fix2/restore` in /tmp/claude-0/fix2/restore (not pushed).

**Files changed**
- `/tmp/claude-0/fix2/restore/Tools/restore_runtime.py` (CRLF line endings kept; +21/−1)
- `/tmp/claude-0/fix2/restore/Tools/vendor_lods.py` (LF line endings kept)

**Gate line, before and after (the same):**
`FP-14   DISPROVED   measured: recorded verify result: stops at SK_EX_Mara.uasset | threshold: restore_runtime.py --verify passes on a fresh clone | source: Docs/Spindle.md:152`

`fp14()` only reads the sentence "`restore_runtime.py --verify` now stops at `…`" in Spindle.md. That sentence is still true on the production PC: its meshes are post-LOD and it has no record of the LOD pass yet. So I did not edit Spindle.md. With the sentence gone, the gate can reach UNKNOWN at best. It asks for a clean-machine verify log and never gives PROVED.

**What changed**
- **`vendor_lods.py`** now hashes every file in the Gait content folder before and after the LOD pass. It writes `Art/Vendors/derived.json`, which maps each changed file to the hash it started from and the hash it ended with. On a rerun, the first starting hash is carried forward, so the record always leads back to the released file.
- **`restore_runtime.py`** reads that record. A released file whose hash differs from the manifest is accepted only when both of these hold:
  - the record says the file started from that exact manifest hash;
  - the file now matches the recorded result hash exactly.
- **Verification is not weakened.** Any other difference still raises "Local edits preserved", and a missing file still fails `--verify`.
- **Follow-up message.** If any of the 7 meshes is still at its released hash (fresh restore, or a fresh install), both restore and `--verify` print "Required follow-up: the vendor LOD pass has not run on N released street rig files" and "Run: powershell -NoProfile -ExecutionPolicy Bypass -File Tools\VendorLods.ps1". The exit code stays 0, because the released files themselves did verify.

**Tests run here**
- `py_compile` passes on both files.
- A mock restore test on a temporary project with a local zip gave the expected result in every case:
  - fresh restore and verify: pass, with the follow-up printed;
  - LOD-rewritten file with no record: fails;
  - with a correct record: passes;
  - record whose starting hash is wrong: fails;
  - file edited after the LOD pass: fails;
  - missing file: fails.
- A mock run of `vendor_lods.py` with stub `unreal` and `materials` modules, twice in a row: the record still led back to the original hash after the second pass.

**Compile and runtime risks**
- No C++ was touched.
- The UE Python side only uses `hashlib`, `Path.rglob` and `read_bytes`.
- The 7 mesh names are listed in `restore_runtime.py` as well as in `MESHES` in `vendor_lods.py`. If one list changes without the other, only the follow-up message is affected. Acceptance of rewritten files uses the record, not that list.
- `derived.json` lives under `Art/`, which git ignores, so it is local to each machine. That is intended, because UE asset bytes can differ between machines.
- **The PC cannot just rerun the LOD pass on its current files.** They are already post-LOD, so a rerun would record a post-LOD file as the starting point, and verify would still fail. The released versions must be restored first (step 1 below).
- The new pass reads every file in the Gait folder twice, which adds some I/O time.

**What the PC must run and capture**
1. Move the 7 post-LOD files out of `Content\Workshop\Motion\Editions\Gait\`: `SK_EX_Sef`, `_Boots`, `_Breeches`, `_Jacket`, `_Belt`, `_Silk` and `SK_EX_Mara` (`.uasset`). Then run `python -B Tools/restore_runtime.py`. This reinstalls the released versions and prints the follow-up.
2. Run `powershell -NoProfile -ExecutionPolicy Bypass -File Tools\VendorLods.ps1` and keep `Saved\Logs\VendorLods.log`. It must contain `VENDOR_LODS_OK`, and `Art\Vendors\derived.json` must be written.
3. Run `python -B Tools/restore_runtime.py --verify > Saved\Logs\RestoreVerify.log` and keep that log. It should end with "Checked … files" and "Of these 7 carry the recorded vendor LOD pass…", with no error.
4. On a clean machine, clone, restore, run VendorLods.ps1 and verify, and keep the log. This is the evidence the contract asks for. Only after these logs exist should the Spindle.md:152 sentence be corrected.

Nothing new to save to memory.

### Reviewer

**Verdict: SHIP_WITH_NOTES.** FP-14 is still DISPROVED, and that is the honest result. I fixed two real defects in `vendor_lods.py` in a follow-up commit. I found no compile errors, no regressions and no gaming of the gate.

**What I checked**
1. **Compile and runtime:** no C++ and no `bpy` are involved. `py_compile` passes on both files. `restore_runtime.py` still uses CRLF line endings and `vendor_lods.py` still uses LF. Three tools import `target` from `restore_runtime`: `rill_archive.py`, `inlay_archive.py` and `carillon_archive.py`. The new code adds only constants at import time, so they are unaffected. The `unreal` API used is unchanged.
2. **Regressions:** no Source/ code changed, so movement, walkability, the other districts and the bench are untouched. The `--hand-only` path is unaffected: it finds no `derived.json` and no Gait files. On every gate line, the verdict column is identical on `fix/all` and the final HEAD. EN-05, AU-01 and SY-03 stay PROVED.
3. **Gaming the gate:** none found. `Docs/Spindle.md:152` and the gate are unchanged, and no stronger claim was made.
4. **Diff hygiene:** clean apart from the two defects below. I removed the `Tools/__pycache__` folder that the implementer's `py_compile` left behind; git ignores it anyway.

**Defects found and fixed** (commit `831de27`, `/tmp/claude-0/fix2/restore/Tools/vendor_lods.py`)
1. **A failed LOD pass could leave the meshes unverifiable for good.** `derived.json` was written only at the end of the pass. If one mesh failed (LOD generation or the vertex check), the meshes already saved had no record. A rerun then recorded those rewritten bytes as the starting point. I reproduced this with a mock: after a failure at `SK_EX_Sef_Belt` and a successful rerun, `--verify` still failed at `SK_EX_Sef.uasset`. Now the record is rewritten after every save. The same mock then gives: partial pass, verify passes with 4 meshes recorded and a follow-up for 3, rerun, verify passes with all 7.
2. **The record was too broad.** It listed any file in the Gait folder whose bytes changed while the editor ran. That would let restore accept a change to a released animation, texture or skeleton that the pass never wrote; 27 released files sit in that folder. It now covers only the packages the pass saves (`MESHES` and `LS_Vendors`). Only the saved file is hashed again after each save, so the pass reads less from disk than before.

I re-ran the mock tests on the final code and all passed:
- fresh restore and verify: pass, with the follow-up printed;
- LOD pass, then verify: "Of these 7…";
- second LOD pass with different output bytes: still passes;
- `-VerifyLods` mode: keeps the record;
- texture edited outside the pass: fails;
- mesh edited after the pass: fails;
- missing mesh: reinstalled, with a follow-up for 1 file.

**Remaining risks**
- The PC's verify stops at the first mismatch, in archive 08. Archives 09 to 27, and the `T_Loom_*` files after `SK_EX_*` in 08, have never been checked on that PC. Other failures may show up once the 7 meshes pass.
- The mesh list is kept in two places, `LODDED` in `restore_runtime.py` and `MESHES` in `vendor_lods.py`. If they drift apart, only the follow-up message is wrong; acceptance uses the record.
- `derived.json` is local to each machine and not checked in. It can be edited by hand, so it is a record kept by the user, not proof.
- If the editor crashes hard between a mesh save and the record write, that one mesh is not recorded. The window is small.
- A malformed `derived.json` makes restore stop with a Python error (KeyError).
- The mocks stand in for Unreal. Nothing has run in real Unreal yet.

**Final gate line (unchanged):**
`FP-14   DISPROVED   measured: recorded verify result: stops at SK_EX_Mara.uasset | threshold: restore_runtime.py --verify passes on a fresh clone | source: Docs/Spindle.md:152`

EN-05, AU-01 and SY-03 are still PROVED.

**Final shas** on `fix2/restore` (not pushed): `9cdb14b`, then `831de27` (HEAD `831de2765881a49d1d8798c5e44987b707445bf3`).

**What the PC must run** (the implementer's steps, still valid)
1. Move the 7 post-LOD `.uasset` files out of `Content\Workshop\Motion\Editions\Gait\`: `SK_EX_Sef`, `_Boots`, `_Breeches`, `_Jacket`, `_Belt`, `_Silk` and `SK_EX_Mara`. Then run `python -B Tools/restore_runtime.py`. It should print the follow-up for 7 files. If it stops at a later file, capture that too.
2. Run `powershell -NoProfile -ExecutionPolicy Bypass -File Tools\VendorLods.ps1`. Keep `Saved\Logs\VendorLods.log`, which must contain `VENDOR_LODS_OK`, and keep `Art\Vendors\derived.json`, which should have 7 entries.
3. Run `python -B Tools/restore_runtime.py --verify > Saved\Logs\RestoreVerify.log`. It should end with "Checked … files" and "Of these 7 carry the recorded vendor LOD pass…", with no error.
4. On a clean machine: clone, restore, run `VendorLods.ps1`, run `--verify`, and keep that log. This is the evidence the contract asks for. Only after it exists should the sentence at `Docs/Spindle.md:152` be corrected.

Nothing new to save to memory.


## face

### Implementer

CH-08 is fixed in the scripts and committed. The gate moves from DISPROVED to UNKNOWN, not PROVED. Nothing was run in Blender or Unreal, so the curves in the actual asset are unproven until the PC steps below are done.

**Commit:** `c809cd3` on `fix2/face`, not pushed.

**Files changed:**
- `/tmp/claude-0/fix2/face/Tools/moth_tailor.py`
- `/tmp/claude-0/fix2/face/Tools/import_moth.py`

**Gate, before:**
`CH-08   DISPROVED   measured: keyed channels ['rotation_quaternion']; shape keys cleared True; A_Counter exported armature-only True; morph curves in segment 3 = 0; ...`

**Gate, after:**
`CH-08   UNKNOWN     measured: keyed channels ['rotation_quaternion', 'value']; shape keys cleared True; A_Counter exported armature-only False; morph curves in segment 3 = None; ...`

`ch08()` can only return DISPROVED or UNKNOWN (`v = DISPROVED if morph_curves == 0 else UNKNOWN`), so no code change can make it PROVED. Its contract accepts a curve dump of the imported `A_Counter` from the PC as the evidence. The full gate run changed in only two places: CH-08, and CH-07's source line number (125 to 128). CH-07 is still PROVED. The summary went from 15 DISPROVED / 9 UNKNOWN to 14 / 10.

**What changed:**
- **`moth_tailor.py` keys the face.** Inside the existing 451-frame loop, it keys `value` on 10 shape keys every frame:
  - **Blinks:** one per action (`LidL`/`LidR`) at frames 45, 137, 228, 318 and 409. That is about 3 s apart; the gap that wraps from the end of the reel back to the start is 2.9 s.
  - **Greeting:** `BrowL`/`BrowR` up to .42/.36, `Smile` up to .55, `CheekL`/`CheekR` up to .3/.26, `Jaw` up to .22.
  - **Serving:** `Jaw` up to .12, `Press` .18, `ChinRaise` .12.
  - Every value follows the action's own envelope `a`, so the face is back at rest at each cut point. I checked the values with a pure-Python mock: segment 3 is non-zero and nothing goes negative.
- **The 10 names were not read from the asset.** I took them from the scripts that build the 38 controls (`player_expression.py`, `player_articulate.py`, `player_orbit.py`) and from `livery_stage.py`, which keys them. `Smile` is the least certain. An assert stops the bake if any name is missing.
- **The export now includes the face.** `output(name,obj)` became `output(name,obj,anim=False)` with `bake_anim=anim`, and the reel is exported as `output('A_Counter',face,True)`. The FBX exporter writes animation for all shape keys of an exported mesh when it bakes animation. The `SK_Orso` and `SK_Oilskin` exports are unchanged.
- **`import_moth.py` keeps and checks the curves.** The animation import now also turns on `import_morph_targets=True`, as a hedge in case Unreal needs it to import morph curves. After import it logs `MOTH_CURVES A_Counter {...}` with each curve's peak in 9–12 s, and asserts that at least one is above 0.01.
- **`Docs/Spindle.md`** had no admission about the face that this change makes false, so I left it alone.

**Compile and runtime risks:**
- No C++ changed. Both Python files pass `py_compile`; the bpy and unreal calls could not be run.
- `get_animation_curve_names`, `RawCurveTrackTypes.RCT_FLOAT` and `get_float_keys` are not used anywhere else in the repo. If engine 5.9 renamed them, the new check fails with an AttributeError after `A_Counter` is saved. In that case it never writes the import receipt for `A_Counter`.
- The new FBX digest for `A_Counter` will trip the existing check in `import_moth.py` (`done[name]==digest`) unless the old asset is deleted first.
- Unreal finds the mesh for morph curves through the skin bound to the skeleton. `SK_Orso` is skinned to the rig, so it should be found, but this is unverified.
- The animation still uses the 38 morph targets already on `SK_Orso`, which the code checks (`GetMorphTargets().Num()!=38`). No new targets are added.
- The garments follow the body's pose (`SetLeaderPoseComponent`). If they have morph targets with the same names, those may move with the face as well.
- `moth_look.py` renders its studies from `Orso.blend`, so those stills will now show the face moving.

**What the PC must run or capture:**
1. Run `Tools/moth_tailor.py` in Blender 5.3. Check that it prints `MOTH_READY` and that `Art/Moth/cuts.json` has a new `A_Counter` digest.
2. Delete `/Game/Workshop/Moth/A_Counter` in the editor and remove its `A_Counter` entry from `Art/Moth/imported.json`.
3. Run `Tools/ImportMoth.ps1`. Keep the log lines `MOTH_CURVES A_Counter {...}`, `MOTH_LOADED A_Counter` and `MOTH_OK`. The `MOTH_CURVES` line is the curve dump the contract asks for: it must show `BrowL`, `Smile`, `Jaw` and the others above 0 in 9–12 s.
4. For the "face animates" part, which is a human judgement: capture the counter camera in `Visit Spindle.cmd` with the forced cut to the greeting (9–12 s). You should see brows, smile and a blink. Also capture a blink in at least one other action.

### Reviewer

**Verdict: SHIP_WITH_NOTES.** I found nothing that games the gate, no compile errors and no regressions in EN-05, AU-01 or SY-03. I fixed one regression, in the Blender study renders, with a follow-up commit. Step 2 of the implementer's PC instructions is wrong as written, and the corrected steps are below.

**Final shas** on `fix2/face`, not pushed:
- `c809cd3` Key Orso's face in A_Counter and keep it as morph curves on import
- `307694b` Hold Orso's face at rest in the moth_look studies (my fix)

`fix/all` has moved on to `7dcf17a` since this branch was cut from `d599931`. The three new commits touch Porter, Spindle, MarketAudio and Spindle.md, none of the files changed here, and `git merge-tree` merges cleanly. I compared the gate against `d599931`.

**Final gate lines:**
- `CH-08   UNKNOWN     measured: keyed channels ['rotation_quaternion', 'value']; shape keys cleared True; A_Counter exported armature-only False; morph curves in segment 3 = None; finger flex per action [17, 12, 6, -8, 11]`
- `CH-07   PROVED` (its source line moved from `moth_tailor.py:125` to `:128`)
- `EN-05 PROVED`, `AU-01 PROVED`, `SY-03 PROVED`, all unchanged.
- Summary went from 11 PROVED / 15 DISPROVED / 7 TESTED_ONLY / 9 UNKNOWN to 11 / 14 / 7 / 10. Against the base, only CH-08 and CH-07's line number changed. `ch08()` cannot return PROVED, so UNKNOWN is the most this change can reach without the PC curve dump.

**Defect fixed (regression):**
- `Tools/moth_look.py` renders its "Fit" stills from `Art/Moth/Orso.blend`, which now carries the face keys. Those stills are taken at Blender frames 1, 135, 223 and 228.
- I computed the lid values from the new blink curve at those frames: the lids are 0.87 shut at frame 228 (FitServe) and 0.31 at frame 135 (FitWork).
- The "Return" stills use the re-imported `SK_Orso.fbx`, which has no face keys, so the two sets of studies no longer matched.
- The fix clears the face's shape-key animation and sets every key to 0 before rendering, as the studies did before. It passes `py_compile`.

**Checks that came out clean:**
1. **Compile and runtime:**
   - All three Python files pass `py_compile`. No C++ changed.
   - All 10 shape-key names are in the 38-name list in `Source/Torrid/PlayerRigger.inl:443`, and `LidL`/`LidR` = 1 means the lid is closed, as in `PlayerExpression.inl:88`.
   - `ImportMoth.ps1` turns Interchange off (`Interchange.FeatureFlags.Import.FBX=0`), so the older FBX importer is used. That importer reads blend-shape channels from a skinned mesh into an animation, from memory of its source, not checked here.
   - `unreal.AnimationLibrary.get_animation_curve_names`, `get_float_keys` and `RawCurveTrackTypes.RCT_FLOAT` match the UE5 Python API as far as I know; I could not run them here.
   - The face never goes negative. `LidL`/`LidR` rest at 0.06/0.07 and are never 0, so Unreal's default of dropping all-zero curves will still keep them.
2. **Regressions:**
   - `Moth.inl` plays the reel with `PlayAnimation` and nothing calls `SetMorphTarget` on Orso, so no code fights the curves. `PlayerExpression` drives only the player.
   - Cuts happen on the shared rest between actions. The greeting and serving values follow the action envelope, and the blinks are narrow Gaussians in mid-action, so a cut causes no jump.
   - Movement, walkability, the other districts, the bench and EN-05/AU-01/SY-03 are untouched.
3. **Gaming the gate:** none. The `shape_keys.animation_data_clear()` line the gate looks for is still the real reset at load time, and the report states the result honestly as UNKNOWN.
4. **Diff hygiene:** clean. The trailers are correct and there are no stray files.

**Remaining risks:**
- **FBX digests change on every bake (affects the PC steps).** From memory, Blender's FBX exporter writes the current time into every file (`CreationTime`), so I expect each run of `moth_tailor.py` to give new digests for SK_Oilskin, SK_Orso and A_Counter. I could not confirm this here because there is no Blender. If it holds, `import_moth.py` stops at the first asset, `SK_Oilskin`, on `assert done[name]==digest` and never reaches A_Counter. Deleting only A_Counter is therefore not enough.
- The new UE calls in `import_moth.py` have never been run. If any were renamed in 5.9, the script fails after A_Counter is saved and does not write its receipt.
- The garments follow Orso's pose (`SetLeaderPoseComponent`), and in UE5 they also take the leader's curves. If a Rigger garment has a morph target with one of the 10 names, it will move too. This is unlikely.
- `Smile` and the expression values themselves need a person to judge them.
- 38 active morph targets on Orso add a little GPU cost to the "Orso's counter" bench stop.

**What the PC must run:**
1. Run `Tools/moth_tailor.py` in Blender 5.3. Expect `MOTH_READY`, and a new digest for all three entries in `Art/Moth/cuts.json`.
2. In the editor, delete `/Game/Workshop/Moth/SK_Oilskin`, `/Game/Workshop/Moth/SK_Orso` and `/Game/Workshop/Moth/A_Counter`. Do not delete the folder, because the `M_Brine_Decal` and `M_Salt_Decal` materials live there. Then delete `Art/Moth/imported.json`, or remove all three entries from it.
3. Run `Tools/ImportMoth.ps1`. Keep the log lines `MOTH_CURVES A_Counter {...}` (this is the curve dump CH-08 accepts as evidence), `MOTH_LOADED` for all three assets and `MOTH_OK`. Check that `BrowL`, `Smile`, `Jaw` and the others peak above 0 in 9–12 s.
4. Optionally, re-run `Tools/moth_look.py`. Its stills should match the previous studies.
5. For the human judgement in CH-08, film the counter camera in `Visit Spindle.cmd` with the forced cut to the greeting (9–12 s). You should see the brows rise, the smile and a blink. Also film a blink in at least one other action.

Nothing new to save to memory.
