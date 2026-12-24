# Warden lock simulation prototype (offline, not in the game)

Codex's next step (oakum-leather handoff, 19:07Z): short locks that keep root direction and rest shape. Tools:
Tools/oak_sim_motion.py (head motion from Art/Player/Oakum/Rigger.blend: walk, sprint, 70 deg head turn) and
Tools/oak_sim.py (solvers free / pbd / rod over OakComb's 1,752 guides; scores below). Inputs copied from the main
checkout's Saved (Crest/Oak*.wgr, WardenDetail/Oakum, WardenSim/HeadMotion.npz).

Collision proxy: front face skin below the hairline plus the Vesper mask, as an implicit signed distance (plane
through the 8 nearest samples, averaged normal, valid only where the projection lands within 0.2 cm of a sample),
start-of-step contact planes against tunnelling through the thin mask, 4 substeps, final contact projection repeated
until clear, rest allowance (a point may sit as deep as the sculpt already does). Proxy sample spacing 0.05-0.06 cm.

Round 2 (60 Hz, 4 substeps, all three takes; Saved/WardenSim/round2):

| Run | Max penetration cm | Mean deviation cm | Forehead drop cm | Eye frames | Tip sway cm | Max stretch |
| --- | --- | --- | --- | --- | --- | --- |
| rod k1 d.05 (best) | 0.030 | 0.112 | 0.082 | 0 | 0.344 | 4.7 |
| rod k1 d.15 | 0.369 (turn) | 0.114 | 0.083 | 0 | 0.349 | 5.0 |
| rod k.8 d.05 | 0.455 (turn) | 0.150 | 0.115 | 0 | 0.456 | 5.6 |
| pbd k.85 d.05 | 0.035 | 0.007 | 0.091 | 0 | 0.026 (near rigid) | 5.5 |
| free (round 1, 1 substep, OakComb) | - | 3.70 | 6.63 | 321 | - | - |

Status: the Cosserat rod keeps the sculpt (drop 0.08 cm against the free sim's 6.6 cm, no eye intrusion) with some
motion, but contact is not yet robust: penetration is 0.02-0.03 cm at best (about half the proxy spacing) and spikes in
the head turn for other parameters, and contact stretches short segments up to ~5x. Next: contact as a constraint
inside the rod solve (not a post-pass), per-segment length restoration after contact, 30/144 Hz stability, stills.
