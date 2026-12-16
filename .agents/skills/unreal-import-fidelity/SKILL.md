---
name: unreal-import-fidelity
description: Preserve the look of static and rigged 3D assets from Blender, FBX or glTF into Unreal Engine. Use for new game imports and to diagnose lost detail, changed shading, unexpected silhouettes or animation defects against an approved source render.
---

# Unreal import fidelity

Keep the original, the character or environment fit, the actual exported file, and the previous working package separately identifiable. Work on a new mesh or material until a comparison justifies replacing the default. Retain the existing skeleton and sockets when an asset shares a rig.

## Localize the change

1. View the supplied images and inspect the original scene with file scripts disabled. Record camera projection, scale, pose, lights, view transform, active modifiers, shader parameters, texture dimensions and channel meanings. Compare source and fit under the same lights. For changed proportions, frame the same features from anatomical or mechanical landmarks. Use close and gameplay distances and an unseen reverse or grazing angle.
2. Render the exported or returned mesh in the **same** Blender scene with the same camera, material and seed. Import vertex color layers and point the shader at their actual names. Compare silhouettes, seams, creases and highlights. Report any asset-only pixel error with its mask, scale and renderer. This isolates transport and excludes Unreal lighting and shading.
3. For a reproducible mesh check use [the round-trip commands](references/roundtrip.md). Compare base LOD triangles, orientation, corner positions, UVs, normals and vertex tint. Inspect hard edges, mirroring, tangent basis and smoothing separately. Resolve discrepancies at the earliest stage that introduced them. For an intentional remesh, compare projected silhouette and local landmarks instead of forcing vertex correspondence.
4. Audit the material that the **spawned component** actually uses. Inspect base color in sRGB, data channels in linear space, packed masks, UV index, vertex multiplication, normal green convention and normal strength. Check opacity, scattering, roughness and specular against the source. Verify compilation, intended LOD, texture sizes, resident mip counts and sampler settings in the real build. Full mip residency alone cannot establish visible sharpness.
5. Compare old and new Unreal captures with identical inputs, pose, lens, exposure, lights and resolution. Isolate suspicious passes with unlit or buffer views when available. Recheck in normal gameplay with production anti-aliasing, motion, shadows and color grading. Tune local surfaces before changing shared lighting or renderer settings. Keep the result only if it improves the approved features without new artifacts in the reserved view.
6. For deforming assets check bind transforms, weight limits, clip extremes, contact and a continuous motion sweep. For machinery test pivots and clearance through the full cycle. Verify at least one cooked run when claiming game parity. Present labeled reference, fit, previous and revised in-game frames and identify remaining mismatches. Separate numeric transfer fidelity from subjective appearance.

In Torrid use the live review dashboard for actual rendering and gameplay milestones. See `Docs/Nacre.md` in the game checkout for the hand-specific example. Reuse the method, keeping other assets' authored settings and scale.
