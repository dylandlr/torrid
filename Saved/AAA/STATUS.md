# AAA status (2026-12-18, 03:xx UTC)

Hands: the Atelier hand clips are right. The flat fingers in the earlier renders came from the capture, not the clip.
Re-importing the FBX onto Rigger.blend does not drive its bones (the importer folds the pose into its own bone rest).
The clip carries the curl: digit1_1_L is at 11.0 deg at frame 90 when keyed and in the imported FBX armature, the same
as the Cast source. atelier_retarget.py now saves the keyed rig as A_Rigger_Atelier_<Who>.blend beside the FBX and
atelier_hand_capture.py renders from it. digit*_0 now hangs from its metacarpal (meta_*, held at rest) rather than the
hand. The rest-frame mismatch is about 21 deg on average either way (better for index/middle, worse for ring/pinky).
Sef and Mara EX_*_indicate were rerun: 32 bones, 181 frames. Previews/Oakum/Atelier/{Sef,Mara}_Sheet.png show the
fingers curled and the wrist reaching as in the Cast hands. The braid seam is not a config fix. Tighter plies plus less
end sink scored worse against Ochre (crown 3.48 vs 3.04), and 1.25x strand width was neutral (2.97 vs 3.04 crown,
5.57 vs 5.53 front). Head-on, the Ochre braid covers the hairline more fully and the Bistre braid lets the shell show at
the first crossing. That needs a change to the law (coverage at the braid head, or excluding the braid footprint from
the shell pull), not parameters. Marl.json is back on the parity-tested law, and the matched views are rebuilt from it.
Unreal is untouched, waiting for the physics thread.
