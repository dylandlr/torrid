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
