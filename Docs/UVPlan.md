# Preserving fine surface detail in VEY1

**Keep the archived coordinates.** They pass the orientation check at their original precision. The graphics upload can discard narrow UV differences, particularly on small brass details. Higher resolution source maps alone cannot recover them.

[Offline evaluator](../Tools/uv_candidate.py) · [Current mesh loader](../Source/Torrid/Court.cpp) · [Surface graph](../Tools/materials.py) · [Street export](../Tools/court.py) · [Existing street regression](../Tools/test_street_uv.py)

## Scope of the dry run

The evaluator read **6,017,757 triangles in 1,733 sections** from the five VEY1 archives. It makes proposals in memory and never writes game content. No proposed change is active in the packaged game. The test models stored UV0 values at triangle corners. It does not count visible rendering defects.

Each entry below is the number of collapsed UV triangles followed by the number whose winding reversed. The reference is the signed UV determinant of the archived float32 corners evaluated in float64. The half simulation rounds to binary16, expands to float32 and evaluates the same determinant as the street regression. The original float32 values pass for every model, including when the arithmetic itself runs at float32.

| Archive | Triangles | Current half | Whole repeats | Local rounding | Guarded edits | UV0 + UV3 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Citizens | 931,520 | 21,939 / 275 | 21,939 / 275 | 0 / 0 | 21,447 / 270 | 0 / 0 |
| Ninth | 62,664 | 575 / 97 | 575 / 97 | 0 / 0 | 575 / 97 | 0 / 0 |
| Streets | 2,718,267 | 24 / 93 | 24 / 93 | 0 / 0 | 23 / 93 | 0 / 0 |
| Vey | 2,055,560 | 10,319 / 843 | 15 / 23 | 0 / 0 | 358 / 69 | 0 / 0 |
| Waterfolk | 249,746 | 5,763 / 75 | 5,763 / 75 | 0 / 0 | 5,629 / 73 | 0 / 0 |
| **All** | **6,017,757** | **38,620 / 1,383** | **28,316 / 563** | **0 / 0** | **28,032 / 602** | **0 / 0** |

The initial 40,003 numerical problems include **824 on the untextured light style**. The current `fixtures()` material uses emissive vertex colour only. Removing its 723 collapses and 101 reversals leaves 39,179 candidates on textured sections. Use a visible close-up and the underlying material before assigning retopology work. The Citizen `Pil16T` and Waterfolk `Bay5T` sections contain high concentrations of small details. For Vey, inspect City, Vault, Stations and Quay. For Streets, begin with `WdsIsle4` and `WdsPassages`.

The eight FIG1 archives use indexed character or sculpture atlases. [Their loader](../Source/Torrid/Figures.cpp) already uses UV3 for lip data. They are outside the repeat test. The procedurally constructed Greater Vey blocks, future workshop materials, lightmaps and hand rigs are outside the five archived meshes too.

## Why individual corrections are risky

All 24 Court surface assets checked contain `TA_Wrap` and neither clamp nor mirror tags. The current Court graph samples UV0 directly. An integer translation of **all three corners together** preserves phase and gradients before rounding. Wrapping the corners independently would destroy cross-tile interpolation. If a new shader multiplies the coordinate by a nonintegral factor, an offset of one input tile may change the sampled phase. Recheck the actual graph before extending this treatment to a new material.

1. **Whole repeats** subtract the nearest integer to the midpoint of each triangle's UV bounds. This reproduces the first part of `_street_finish` on every face. Vey gains the most. The existing Streets export already has this adjustment.
2. **Local rounding** revisits only triangles with the wrong half-precision sign or zero area. After the integer translation, 28,875 still need help. For each of the six scalar components consider the nearest half value and the other enclosing half. Search the 64 masks. Cross a rounding threshold by the least representable float32 step when necessary. For a mask that reverses the authored UVs, also try the exact bracket values. Keep valid orientation at both precisions and minimise peak authored movement, breaking ties by total movement. This is a minimum over those candidates only.
3. **Guarded edits** first attempt a common integer shift for connected faces. A candidate must keep the signed area, limit the quantized area ratio to 0.25–4, and stay within 0.5 authored and 1 sampled texel per axis after the common offset. These are evaluation thresholds on a 2048-pixel reference axis. They can be tightened for hero assets. Reject conflicting copies of a shared endpoint and repeat until no further split is introduced.

The largest authored nudge was 0.267 reference texels and the largest sampled error among nudged triangles was 0.767. Yet the local path split **34,393 endpoint groups** that had shared a packed phase. On Vey one pair of copies could differ by 124.375 texels because only one face moved toward the origin. A tiny Streets triangle gained more than 4,600 times its UV area. A nonzero determinant alone is a poor release gate.

The guarded path resolves **11,369** numerical faults. Of those, 10,735 come from translating 56,803 connected Vey triangles without a fractional nudge. It leaves 28,634 unresolved. This check compares exact section-local positions whose *existing packed UVs* coincide modulo repeats. It can reject intentional shell boundaries. The test checks unchanged position, normal, tangent, roughness, metallic, emission and RGBA fields bit for bit in its simulated VEY1 records.

## A higher-precision alternative

First evaluate a float32 vertex path against the current game on the target hardware. The source data already passes. A separate option is to keep the existing procedural component and use its spare fourth coordinate channel for the rounding residual. The local UE 5.9 component forwards four UV channels. The Court loader currently supplies an empty UV3 array and treats UV1 and UV2 as material data. This alternative would need a paired loader and material change. It requires no new archive fields.

```text
high = roundToHalf(originalUV0)
low  = roundToHalf((originalUV0 - float32(high)) * 65536)
sampleUV = float32(high) + float32(low) * (1 / 65536)
```

The proposed shader uses the reconstructed coordinates for colour, normal and roughness together. Preserve full precision in the multiply, add and sample coordinates. Set UV3 to zero on shared material users without residual data. Use the exact uploaded high component in the subtraction. Guard the residual against half overflow, especially if a future city export uses a larger coordinate range. The peak scaled residual on this corpus was 4,088.

For this comparison group by exact position and *archived source phase* within one section. The first column counts groups with mismatched repeat phase after a normal half upload. The next two columns count mismatches with the residual and then the shared-grid adjustment.

| Archive | Raw splits | Residual splits | Shared-grid splits | Max error in reference texels | Max UV area error |
| --- | ---: | ---: | ---: | ---: | ---: |
| Citizens | 0 | 0 | 0 | 0.000123 | 1.429% |
| Ninth | 0 | 0 | 0 | 0.000245 | 0.258% |
| Streets | 98,495 | 2,682 | 0 | 0.03125 | 0.115% |
| Vey | 301 | 237 | 0 | 0.03125 | 2.454% |
| Waterfolk | 0 | 0 | 0 | 0.000123 | 1.429% |

The last two columns round up and describe the shared-grid candidate. Plain residuals already achieve zero detected collapses and reversals. Their largest remaining repeat mismatch is 1/64 of a reference texel. For exact agreement at the measured corners, find only groups with a mismatched reconstructed axis, choose the half step at the largest absolute input in that group for that axis, snap all its high components to that grid and recompute each low component. This changes **5,177 high scalars** across Streets and Vey. The result preserves measured signs and removes all detected exact endpoint splits in this sample.

Neither grouping finds almost-coincident positions, gaps across different sections, T-junctions, material discontinuities or pre-existing non-periodic UV seams. The result also excludes raster interpolation, derivatives, mip choice, tangent-space shading, animation and hardware-specific flushing. Sorting every shared endpoint during a frame is unsuitable for a shipping path. Compare the simpler residual path and a full-precision vertex stream first. Reserve a precomputed shared-grid exception list for a case where a visible seam remains.

## Reproduce and inspect

Run from the project root. The second command emits machine-readable metrics to standard output, including section hotspots, area ratios, measured movement and phase mismatches.

```powershell
python -B Tools/uv_candidate.py
python -B Tools/uv_candidate.py --json
python -B Tools/test_street_uv.py --after
```

The independent street check reproduced the 24 existing collapses, including one island interior, and 219,835 damp gradients. Compare matched game captures before accepting a new branch. Use the same lens, exposure and distance at the crossing, the Vault lettering, a watch case and the cuffs of a moving resident. Inspect glancing highlights and normal maps during movement. Measure frame time, memory and loading costs. Keep the current assets available until those comparisons pass.
