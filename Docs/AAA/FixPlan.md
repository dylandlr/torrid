# Old Chimes AAA fix plan (from the 74-obligation contract, verdicts at e83e53a)

Goal: Old Chimes passes the AAA gate. Only dyl declares AAA.

## Measuring stick
- The gate was reverted on main by dyl, so do NOT commit it to a branch headed for main.
- Copy these files from origin/claude/project-thread-6h31ix into the gitignored Saved\AAA\ for local use:
  - Tools/aaa_gate.py
  - Tools/test_aaa_gate.py
  - Docs/AAA/OldChimesContract.json
  - Docs/AAA/OldChimesVerdicts.json
- Run the gate from the repo root after each fix.
- When a fix changes code that a check reads by shape, update that check so it verifies the new code. Never loosen a threshold, and never delete a check to make it pass. Log every gate edit, with its reason, in Saved\AAA\gate_changes.md.
- Done means:
  - The gate exits 0. Every deterministic obligation is PROVED, or TESTED_ONLY with a stated reason.
  - Every empirical obligation has a recorded measurement.
  - The 17 human-judgment items have matched packaged captures ready for dyl.

## Code fixes
1. Porter (CH-12, FP-11, SY-09, FP-10)
   - Porter.inl:136 `Carry=(CartX+1.35)/PorterSpeed*1.2` comes out at -2.108 s, which makes her teleport 1.95 m and 4.3 m. Make every stage time positive and the motion continuous.
   - Make the porter and the cart avoid or block the player.
   - Time the delivery so the Morning film shows it at the Ice cart stop.
2. AU-03: the market reverb room is a 70 m radius, and the Instruments counter on block (-12,4) reports `room street`. Make room membership follow the charter blocks or the market footprint.
3. AU-08: crossing from area 4 to area 5 restarts StreetSong (TideAudio.cpp:408/439). Add a same-track guard.
4. AU-06: there is no occlusion, because the block mesh has NoCollision (Borough.cpp:264/323). Give the occlusion trace something to hit, enable occlusion on the market emitters, and measure the attenuation.
5. CH-15: Orso Moth and the porter (Wes Claywyn) must be nameable in game, through a sign, docket or prompt.
6. EN-07: give same-trade pitches distinct stock plans.
7. EN-08: give fish a concrete, water-themed link to the potters and to the instrument makers.
8. EN-16: the brine helper needs a phase schedule, its own positioned sound, an interaction and an inspection view.
9. Towers (EN-09, EN-10)
   - Give each family a distinct window rhythm and tier count. Pressure and Bell currently both have 2 tiers.
   - Add a neighbour pass so that no two adjacent tall lots share a family and a crown.
   - Vary the lower floors.
10. SY-07: the Skyline bench stop (index 8) fails its stand check in all 6 runs. Fix the standing spot.
11. FP-12 / EN-18: Evening must be true night, with lamps on and night exposure.
12. CH-11 / SY-06: log an unswitched run that shows the 720 s clock turn and that only the 3 charter blocks rebuild.

## Asset fixes (Blender on DylPC, zero paid generation without dyl)
13. CH-02a: Orso binds Brine's SkinBase, StromaBase, StrandMasks and VeilBase. Make Orso-unique 4096^2 skin colour, iris and hair maps, and hair geometry. Bind them in import_moth.py.
14. CH-08: A_Counter has 0 morph curves. Key the 38 facial controls, at least for greeting frames 270-359, and keep them on export.
15. CH-04: SK_EX_Mara is used for 8 vendors and the porter and is a single mesh. Split its clothing into separate skinned garments driven by leader pose.
16. FP-05: 21 of the 24 vendor maps are 32x32. Find the cause (likely import downscale or MaxTextureSize) and bring every map to at least 1024.
17. CH-14 / FP-07 / FP-08
    - Vendor LOD1 averages 96,892 triangles against a 35,000 band. Rebuild it inside the band.
    - Write review records in Docs/Spindle.md for the 6.41M arrival total and the 4.19M vendor total.

## Evidence
18. FP-21: build a fresh package. Run the bench in all 3 phases, in the editor and packaged. Regenerate Moth.json and Street.json from that build, stamped with the commit.
19. FP-14: `restore_runtime --verify` must pass on a fresh checkout. Fold VendorLods into it.
20. FP-15: fix the PORTER_TABLE placeholder and the 8 contradictions between Spindle.md and the code.
21. FP-01: capture four-stage matched sets for every new asset.
22. Make matched packaged captures for dyl's judgment:
    - Orso and Brine at the same camera
    - apron and cuffs
    - proportions
    - routine
    - skyline
    - night
    - a market mix recorded on a real output device
