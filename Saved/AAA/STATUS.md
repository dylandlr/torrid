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
