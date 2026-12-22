# Hair pipeline

`Tools/pipeline/hair.py` turns the per-edition combs (`patina_hair`, `sienna_groom`, `ochre_hair`, `silk_hair`) into
one configurable stage. A character is `Art/Pipeline/Hair/<Name>.json`: the mass `centre`, the strand `slot` and its
row count, left and right `guides` (knots in azimuth and elevation), the `strand` law (reach, wave, lift, taper, twist,
width), the `mass` shell rule and the LOD `cards` count.

```powershell
& 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe' -b --factory-startup --disable-autoexec --python-exit-code 1 `
  -P Tools/pipeline/hair.py -- --config Brine --source Art/Player/Ochre/Brine/Sculpt.blend --object SK_Rigger_Ochre --out Art/Player/Bistre/Brine
```

## Stages

1. **Scalp.** The head slot is ray-sampled every 2 degrees of azimuth and elevation and smoothed, giving the low-frequency
   radius of the hair mass in every direction (`Scalp.radius`).
2. **Guides.** Each strand picks a position along its bank, blends the two neighbouring knot paths with a Catmull-Rom chain,
   and adds a per-strand phase, spread and wave.
3. **Strands.** Ribbons with two vertex columns per sample follow the path at `lift` above the scalp with width, taper and twist,
   written into the existing strand slot so UVs, weights and expression shapes survive.
4. **Mass shell.** Coverage is measured, not hand-tuned: a ray from every eligible shell vertex outward counts strand hits
   within `reach` cm. Covered vertices are pulled to the scalp radius minus `depth` with soft clipping, never outward, so the
   sculpted mass stays inside the strands in profile. Forehead, brows, lashes, ears and the lower face are below `min_z`.
5. **Cards.** Strands are clustered by root azimuth into `cards` wide ribbons for a reduced mesh (`HairCards.npz`).
6. **Groom.** Centrelines go to `Groom.abc` through Blender's Alembic exporter for Unreal's Groom importer.

## Brine and Marl

Brine: 2,210 strands re-combed from `Brine.json` (the Ochre wave knots), 7,251 covered shell vertices, 7,217 tucked by at most
0.77 cm; matched Blender views in Previews/Bistre show the occipital mass pulled in behind the strands (profile silhouette
loses 2,826 px and gains 136, Silhouette.json). This is the head that edition Bistre imports.

Marl: `Marl.json` uses the `plait` law with `rows: null`, so no wave comb runs on her. The plait is a parameterised
port of `ochre_hair.marl`, and `test_pipelines.py` checks it reproduces that function exactly for the same seed. Run on
2026-12-18: 720 braid strands, 18 cards, 413,779 head tris (Silk 165,006, the strand slot is reused). The first run left
a dark seam at the braid head, where the mass shrink pulled the shell in under the braid. `plait.shield_cm` now keeps the
shrink off shell vertices within that distance of the braid's centre paths. A hill-climb on the four matched views
(mean RGB difference from Ochre in the braid region, summed; lower is closer) gave: base 10.62, shield 0.8 cm 9.72,
1.2 cm 9.52, 1.8 cm 9.17, 2.5 cm 8.71. `plait.front` (front fan, 15% of samples at 1.6x width) scored 10.64 alone and
9.55 with the 1.2 cm shield. Marl uses 1.8 cm: 10,513 shell vertices shielded, 2,807 still pulled (cap 0.9 cm), and no
silhouette gained. 2.5 cm scores lower only because Ochre has no shrink at all; it reaches past the braid and leaves
most of the shrink off. `plait.front` stays available but is off. Matched views are in Previews/Bistre/Marl_*.

## What the game uses

The playable heads still render the strand ribbons; `Groom.abc` is written but Torrid.uproject does not enable the
HairStrands plugin, so groom assets, their physics and the braid simulation are a content step after enabling it.
`Hair.json` beside each output records strand counts, coverage and shell movement; `test_pipelines.py` checks the guide
ranges, the shrink's monotonicity and the card reduction.
