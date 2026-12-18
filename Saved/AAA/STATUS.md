# AAA status (2026-12-18)

Braid: the seam at Marl's braid head came from the mass shrink pulling the shell in under the plait. hair.py gains
`plait.shield_cm`, which keeps the shrink off shell vertices within that distance of the braid's centre paths, and
`plait.front`, a front fan, off by default. Both act after plait(), so plait parity stays 0.0. Hill-climb on the
four-view braid-region score against Ochre (lower is closer): base 10.62; shield 0.8 / 1.2 / 1.8 / 2.5 cm scored
9.72 / 9.52 / 9.17 / 8.71; front fan 10.64 alone and 9.55 with the 1.2 cm shield. Marl ships at 1.8 cm (crown 2.69,
profile 1.28, front 4.43, rear 0.77): 10,513 vertices shielded, 2,807 still pulled, no silhouette gained, and the seam
is closed in the front view. 2.5 cm was rejected because it wins only by switching most of the shrink off, which the
score rewards since Ochre has no shrink.

Hands: the Atelier clips carry the finger curl (digit1_1_L 11.0 deg at frame 90, the same as the Cast source). The
earlier flat renders came from re-importing the FBX onto Rigger.blend; captures now read the keyed rig the retarget
saves (A_Rigger_Atelier_<Who>.blend). digit*_0 hangs from its metacarpal rest. The "21 deg" figure is not an animation
error. It is the rest-pose frame mismatch between the two rigs: the angle between the Cast rig's rest rotation of each
digit*_0 relative to its hand and the player rig's rest rotation of the same bone, taken relative either to the hand
(29.5/23.7/18.2/14.1 deg for index/middle/ring/pinky) or to its meta_* bone (19.2/20.6/21.8/24.1). Both average about
21 deg. It is the offset at which the finger roots sit differently at rest, not how far the animated fingers stray
from the source. Unreal is untouched, waiting for the physics thread.


## Unreal pass (2026-12-18, 08:40Z)

Build: TorridEditor builds after linking RenderCore (GGameThreadTime/GRenderThreadTime) and fixing two compile errors from
the groom commit. `-NoGroom` added for cost comparisons. Groom import (Tools/ImportGroom.ps1, import_groom.py) now uses
the UE 5.9 API (GroomLibrary binding, nested constraints) and converts Blender's Y-up metres to Z-up cm. Brine:
G_Bistre, 2,210 strands, bound. Marl: Bistre head re-exported from the shielded hair (368,456 verts, 413,779 tris) and
imported (38 shapes), groom G_Bistre with 720 plait strands, bound.

OPEN, groom not visible: "GROOM bound ... binding 1" is logged, but at the portrait the Bistre stills match Ochre's, and
with -GroomOnly the plait at the parting disappears with no strands in its place. Nothing stray shows elsewhere in frame.
Next is an editor viewport check of the groom's transform, strand width and the sim settle (the strands may sit inside
the head, be too thin, or collapse under the sim).

OPEN, groom frame cost: editor -game numbers are not valid. Game thread jumps from 4.85 ms to about 200 ms (shader
compiles), the RiggerFilm path never reaches the portrait view, and the groom only renders in full dress. The
measurement belongs in the packaged build with csvprofile over the Bell portrait windows (ochre_portrait_perf.py),
with and without -NoGroom. Saved/AAA/GroomCost_Brine.json holds the invalid run for the record.

Hands: A_Rigger_Atelier_Sef/Mara imported on Oakum (3.0 s, 60 fps). `-AtelierHands=Sef|Mara` layers hand_X and the
digits over the body clips. Over the 480-frame film the weight is 1.0 standing and 0 while walking (frames 90-120 and
270), then recovers. The first-person camera draws the separate FP arms, so Previews/Oakum/Atelier/UE_Hands.png shows
the same pose for Sef and Mara. Seeing the layer needs a third-person Rigger view, or the layer on the FP arms too.

Brow streak: Tools/skin_streak.py maps the pale baked arcs above both brows (from a UV render) to SkinBase texels and
repaints them from nearby skin, keeping pores. Art/Player/Ochre/Brine/SkinBase_Destreaked.png sits beside the
untouched original; Saved/AAA/EyeCorner/Streak_BeforeAfter.png. It is not yet in the Unreal head's textures. Inner
eye-corner shadows are not started. Packaging and the release are not started; the release upload waits for dyl's OK.


## Groom visibility, hands, destreak, package (2026-12-18, 09:15Z)

Grooms visible: G_Bistre renders on both heads (Previews/Bistre/Unreal/GroomCheck_{Marl,Brine}_material.png). Causes,
in the order checked: (a) GPU skin cache was off by engine default, now on in DefaultEngine.ini, but that alone did not
show the hair. (c) The main cause: the logged bounds put the groom 171 cm below the floor, upside down and mirrored
front to back. The Alembic import now uses X -90 with a z mirror, since Blender is right-handed and Unreal left. Strand
radius was written in cm while points were in metres (2.5 cm strands); hair.py now writes metres. (d) The binding
targets the same SK_Rigger_Bistre the component uses. (b) The default grey material is replaced by M_Groom_Bistre
(Hair shading model, used with hair strands, albedo from the strand slot: Brine .019 grey, Marl .062/.014/.010
auburn). (e)(f) Not needed: the hair renders with the sim on at LOD 0. -GroomLOD0 and -GroomNoSim are kept for
diagnosis.

Hands: the Atelier layer also drives the first-person arms (same skeleton, bones matched by name). In
Previews/Oakum/Atelier/UE_Hands.png the first-person fingers carry the clip. Sef and Mara still look alike because
their indicate hand chains differ by only 0-8 deg; the gesture is in the arm, which the hand-only layer leaves out by
design. The third-person view in that film is a walking back view, too far to read the hands.

Destreak: /Game/Workshop/Player/Ochre/Brine/SkinBase now holds SkinBase_Destreaked.png. The original is kept as
SkinBase_Original, so the swap is reversible by duplicating it back. Previews/Bistre/Unreal/Brine_Destreak_BeforeAfter.png
shows the arc above the brow gone, with a faint trace left low on the temple. Inner eye-corner shadows are not done;
they need a canthus fill in the sculpt stage.

Package: Builds/Rigger/Windows built and staged at 09:04Z. Groom cost in the packaged build is NOT measured yet. In
the packaged run the Bistre head fits but the groom never binds (no GROOM line), while the same content binds in the
editor. The build now logs the groom lookup and any load failure. Next: repackage, run Tools/groom_cost_packaged.py
(csv capture cut to 520 frames because the film ends at 638), then the packaged-versus-editor captures. No release
was uploaded.


## Packaged groom cost and release staging (2026-12-18, 09:20Z)

The repackaged Rigger build binds the groom ("GROOM lookup ... exists 1", "GROOM bound G_Bistre"). The first package was
cooked from an older state. Brine close-up (Bell portrait camera, 1080p, 115 frames between screenshot readbacks,
csvprofile): with the groom, median frame 6.08 ms and GPU 5.54 ms; without, 5.32 and 4.00. That is +0.75 ms frame and
+1.53 ms GPU (Saved/AAA/GroomCostPackaged_Brine.json). Street (RiggerFilm views, ledger GPU): within noise, -0.2 ms in
view 0 and +0.75 ms in view 2, since the head is small or off screen (GroomCostStreet_Brine.json). The ledger's
game-thread figure reads about 200 ms with and without the groom in both builds and is not usable.

Release: dyl approved a draft release (09:09Z card). Staged in Builds/Release/aaa-character-1 with SHA256SUMS:
Art_Player_Oakum (522 MB), Art_Player_Bistre_Brine (742 MB, with the destreaked skin base), Art_Heron (74 MB),
Content_Workshop_Player_Oakum (156 MB), Content_Workshop_Player_Brine (1,010 MB, with Ochre/Brine textures),
Content_Heron (90 MB). Marl's Bistre outputs are left out because the card named Bistre/Brine. Not uploaded: this
machine has no gh CLI, and the GitHub connector cannot create releases or upload assets.


## Release blocked, Marl staged, canthus pass (2026-12-18, 09:35Z)

No gh anywhere on this PC. spindle-1 went up through Tools/moth_release.py, which uses git's stored GitHub credential;
that is dyl's call, so nothing was uploaded. Marl's archives are staged too (Art_Player_Bistre_Marl 513 MB,
Content_Workshop_Player_Marl 659 MB), pending dyl's yes. SHA256SUMS covers all 8 archives.

Canthus: bistre.py now lays the lid Fold shell onto the skin within 0.5 cm of each inner corner, before the Brine
export: 166 vertices moved, up to 0.25 cm, with every shape key carried. The raking-light result is marginal:
corner-box mean +0.6/+2.9 levels, darkest 5% -10/-1 (Saved/AAA/EyeCorner/Canthus_BeforeAfter.png). The Fold gap is
not what makes the wedge. It is the Head mesh's own deep medial pocket, which needs a sculpt there. The Brine Bistre
FBX is re-exported with this change; the Unreal reimport waits for an "Unreal free". Two more geometry faults showed
in the same render: a Brow hair card hanging as a pointed sliver at the screen-left inner brow, and a stray Brow/Fold
bit above the screen-right eye, the likely "missed ray" spot.


## Draft release and eye pass (2026-12-18, 10:25Z)

Draft release aaa-character-1 (dyl approved 09:24Z, git's saved login via moth_release.token): 8 archives (Marl
included) plus SHA256SUMS, unpublished and not a prerelease, target claude/project-thread-rah3mb, every remote size equal
to the local one (Saved/AAA/Release.json). Draft URL:
https://github.com/dylandlr/torrid/releases/tag/untagged-0cdf51d3f1783382f39a (it becomes aaa-character-1 on publish).

Eyes (Tools/bistre.py, reruns with the Brine export; Saved/AAA/EyeCorner/Eyes_BeforeAfter.png, side-lit):
- Canthus pocket: Laplacian relax plus a small outward push at each medial canthus, lid margin pinned, deltas on every
  shape key. Hill-climbed 0.4/0.8/1.2, kept 1.2: corner mean +8.8 (right eye) and +9.2 (left eye) levels; the darkest
  5% barely move (-10/-2). Softer, not gone.
- Missed ray: the bright blob above Brine's left eye (x +3.3, z 166.3) is a spike of the lid Fold shell (it shows
  only when the Fold slot renders). 12 vertices standing more than 0.05 cm proud of the skin are tucked 0.05 cm behind
  it. The blob is gone; a small crease remains where the Fold meets the skin.
- Inner-brow sliver: it is a fold-over flap of the Head shell itself at the right inner brow crease, not a brow card.
  Plain Laplacian smoothing (up to 40 passes) did not flatten it. flap() finds the 12 Head faces whose normals point
  more than 90 deg from their 2-ring average, then shrinkwraps their 21 vertices (and a 38-vertex margin at half weight)
  onto a 30-pass smoothed copy of the shell. Dark wedge pixels drop 36% (2,064 to 1,323) and the sliver reads as a
  small notch at normal scale. Extreme close-ups show some lumps at the margin; a hand sculpt would finish it.
SK_Rigger_Bistre.fbx (Brine) is re-exported with these changes and waits for an Unreal slot to reimport.


## Final summary (2026-12-18, 10:30Z)

Done
- Hair pipeline: the plait law is parity-tested against ochre_hair.marl (0.0). `plait.shield_cm` (Marl 1.8 cm) keeps the
  mass shrink off the braid footprint, taking the four-view score against Ochre from 10.62 to 9.17. Groom radii are now
  written in metres.
- Grooms in Unreal: Brine (2,210 strands) and Marl (720-strand plait) are imported, bound to SK_Rigger_Bistre, simulated,
  and use Hair-model materials M_Groom_Bistre. They were invisible because of an upside-down, mirrored Alembic
  conversion and 100x-wide strands; the GPU skin cache is now on. Packaged Brine close-up cost: +0.75 ms frame and
  +1.53 ms GPU at 1080p. Street: within noise.
- Atelier hands: Sef and Mara retargeted with the curl kept, imported, and layered over the body and first-person arms
  with `-AtelierHands`; walking fades them out.
- Bistre face: the baked pale arcs above the brows are repainted (skin_streak.py, SkinBase swapped in Unreal, original
  kept). Eye geometry, scripted in bistre.py: the lid fold is laid onto the skin, the canthus pocket relaxed (corner
  +9 levels side-lit), the missed-ray Fold spike above the left eye tucked, and the brow fold-over flap shrinkwrapped
  (dark wedge -36%). Reimported into Unreal; at the portrait camera these changes are barely visible (eye band diff
  0.15, inner corners under 1.1 levels).
- Build: TorridEditor builds (RenderCore linked); Rigger packaged and verified; draft release aaa-character-1 uploaded
  with 8 archives and SHA256SUMS, sizes verified, waiting for dyl to publish.

Still short of AAA
- Inner-corner shadow and brow notch: softer, not gone. The Head mesh's medial pocket and the brow fold need a hand
  sculpt. A small crease remains where the tucked Fold meets the skin above the left eye.
- The temple streak is mostly removed, with a faint trace low on the temple.
- Sef and Mara hand layers differ only in the arm: their indicate hand chains are within 0-8 deg of each other.
- The groom has no per-strand colour variation or root-to-tip gradient (a single albedo per edition), and the groom
  binding has no LODs or cards fallback tuned yet.
- The game-thread figure in the RIGGER cost ledger reads about 200 ms in every run and is not usable; only GPU numbers
  are trustworthy.
