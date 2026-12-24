# PR 23 in-game checks, claude/oakum-pr (85627f3 code; HEAD 735500d only adds Saved/ files), 2026-12-23 01:47–02:28Z

The unreal lock was claimed at 01:47Z and released at 02:28Z (both confirmed on the board). The editor binary was built at 17:13 local from 85627f3; no rebuild was needed.

| check | result | evidence |
|---|---|---|
| test_player_assets.py (PR 23 copy, run against the main checkout's Art data, read-only) | PASS for Rigger (12 meshes, 8 performances) and Oakum (14 meshes, 10 performances). OakumLeather has no Art/Player source (Codex imported it outside this pipeline) | console |
| Codex recorder, sweep, 60 fps fixed, helmet, -AtelierHands=Sef | PASS: live ready, recorder 3, 960/960 frames, Verify audit of 49,920 panel pairs and 17,280 sight rays all clear | Saved/OakumMotion/20261222-201547-sweep-helmet |
| same with -AtelierHands=Mara | PASS: same counts, all clear | Saved/OakumMotion/20261222-201759-sweep-helmet |
| Panels.py on the Sef run | PASS: 5,760 panel poses, no crossings | console |
| Closest.py on the Sef run (min cm) | PASS (all positive): Inner/Shell 0.84, Nape/Inner 0.36, Nape/Shell 0.86, Nape/Pads 1.71, TrimSling/TrimChain 2.16, Nape/MantleCollar ≥ 5 | console |
| F3 reach (recorder presses) | PASS at the peaks: frame 120 wrist 0.021 / fingers 0.940; 330 0.007 / 0.981; 780 0.007 / 0.981; 930 0.005 / 0.986. The wrist returns as the gesture weight fades after the reach (e.g. 630: 0.974 / 0.974), as designed | Torrid.log ATELIER lines |
| F7 inspect | PASS: wrist and fingers 0.000 (frames 90, 270, 420, 450) | same |
| Hair: OakComb default | loads: 11,555 strands, 1,752 guides, sim 0 (still) | Sef run log |
| Hair: -WardenSimLocks | runs: sim 1, solver StableSpringsSystem active, 960 frames, audit clear. The launcher's -WardenStillLocks overrides it, so it was removed for this run | Saved/OakumMotion/20261222-202536-sweep-bare |
| first person | NOT RUN: the recorder only uses views 2 and 3 (360 and 600 frames). A first-person F3/F7 check needs a manual session | — |
| visible-hair still | NOT AVAILABLE: Codex's helmet stays on even with OakumFit=bare in this recorder | — |

Notes:
- The first attempt hit a cold shader cache in the new worktree (25 min engine init) and was stopped. Main's Saved/HandPreviewCache was then copied into this worktree's cache (main only read); after that the runs took about 2 min each.
- These runs show Codex's helmet in game. The rebuilt helmet in Saved/OakumHelmet is not imported into Unreal yet.
