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

Marl: `Marl.json` now uses the `plait` guide type (three plies crossing round the crown path, the law of
`ochre_hair.marl` made parametric: plies, strands per ply, turn, pitch, across, relief). 1,328 crown strands come out as
the braid, 7,620 covered shell vertices tucked with the pull capped at 0.9 cm; matched views Previews/Bistre/Marl_*.
An earlier run with the wave law (braid came out as waves, pull 3.58 cm) is retired under Saved/Retired.

## What the game uses

The playable heads still render the strand ribbons; `Groom.abc` is written but Torrid.uproject does not enable the
HairStrands plugin, so groom assets, their physics and the braid simulation are a content step after enabling it.
`Hair.json` beside each output records strand counts, coverage and shell movement; `test_pipelines.py` checks the guide
ranges, the shrink's monotonicity and the card reduction.
