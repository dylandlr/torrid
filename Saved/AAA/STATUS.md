# AAA status (2026-12-18)

Merged origin's a8645b0 into the worktree and kept its plait law (parity-tested against ochre_hair.marl, gap 0.0). My
earlier guide-type plait was dropped, and Marl keeps the 0.9 cm pull cap. test_pipelines and test_atelier_retarget pass.
The Marl hair run gives 720 plait strands, 7,781 shell vertices pulled (max 0.9 cm), 18 LOD cards and 413,779 head tris
(Silk 165,006, unchanged because the strand slot is reused). Matched views in Previews/Bistre/Marl_* are closer to Ochre
than the earlier run in all four views, with no silhouette gained. One small gap remains: a thin dark seam at the front
of the braid where the first crossing starts, and the plies sit slightly looser than Ochre's. The Atelier retarget
(Tools/atelier_retarget.py) never ran before; I fixed two stale-reference crashes and made the hand chain relative to the
forearm so it layers over body clips. Sef and Mara EX_*_indicate are exported as A_Rigger_Atelier_{Sef,Mara}.fbx with
.json records: 32 bones keyed, 181 frames, 50 of 61/64 bones shared. The 14 player-only bones (metacarpals, toes,
patellae, flaps) stay at rest, and the 11 Cast face bones are unused. OPEN: in the hand renders
(Previews/Oakum/Atelier/*_Sheet.png) the Rigger fingers still play nearly straight. The Cast rest pose holds an 11-15
degree knuckle curl and the Rigger rest pose is straight. The new `--fingers local` mode (parent-relative digits) did not
visibly change the render. The next check is whether the capture applies the imported action (slot assignment) or the
glove mesh hides the joints. Unreal work is untouched, waiting for the physics build.
