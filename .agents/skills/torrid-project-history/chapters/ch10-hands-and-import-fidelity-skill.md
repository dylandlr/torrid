# Chapter 10: First-Person Hands and the Unreal Import Fidelity Skill

## Core Idea
The owner supplied a hand asset and demanded the in-game hands look exactly like its pre-import renders, through "a repeatable skill that you know how to do for any 3D model". The result is the project skill `unreal-import-fidelity` and five builds of hand work. The hands are close; a true 1:1 match was never claimed.

## Owner Direction
- "I also created a hand asset we can use as reference to create hands."
- "Review the rendering for the hands and the images of them rendered before we put them into our game and work to make them look exactly like that. This needs to be a repeatable skill that you know how to do for any 3D model we create and want to import into the game."

## Build by Build
| Build | What changed |
|---|---|
| Mercer | Hand asset studied: 56,416 triangles, 21 joints, 4K albedo/normal/roughness; "Test the Water" action; thumb overlap fixed; joints mapped to the game rig. Not yet in game. |
| Rill | Asset integrated on the existing 51-bone rig for both characters (112,832 triangles for two hands), separate cuffs, six fitting iterations. Commit `26a0861`. |
| Relay | Finding: the 4K textures were already loading fully; camera placement, material build, lighting and animation caused the perceived loss. Two-stage wrist rotation, 4K leather cuffs and brass. Commit `d0977ee`. |
| Nacre | Pipeline rebuilt and skill created. Commit `924a871`. |
| Glint | Real streaming bug found: some hand textures showed at 2K in close-ups. Targeted preloading (adds ~0.6–1.7 s at player setup). New mechanical pace gauge on the wrist, 160 modelled stitches. Commit `c43025d`, release named Tessera. |
| Gesso | Wrist pose corrected by 30° so nails get about twice the screen space; local inspection fill light. Commit `e801895`. |

## Causes of Quality Loss Found
| Cause | Fix |
|---|---|
| Fitting to the skeleton distorted fingers and flattened nail beds | Restore original nail profiles with a per-finger geometric fit |
| Procedural dust and grime drowned the skin colour | Reduce it sharply |
| Subsurface scattering lost in the fitted material | Restore source shader values; matching scattering in Unreal |
| Skin and nails shaded alike | Separate response from the roughness map |
| Reduced-precision UVs and tangents | Full-precision UVs, high-precision tangent basis |
| Amber city light yellowed the skin | Calibrate the hand material; do not change city lighting |
| Fallback checkerboard shown while textures reported loaded | Shader-completion and visible-pixel checks |
| Low mips held during first close-up | Preload, retry incomplete requests, verify 13/13 mips |
| Inspection pose hid the nails | Measure screen coverage; adjust wrist and shoulder |
| Blender comparison assigned every face to one material | Fixed and regression-tested |
| FBX weighted root joint read as an ordinary object | Check added; 3,140 weights recovered |

## The Workflow (eight stages)
1. **Original reference** — approved renders, source geometry, shaders, texture channels, dimensions, lighting.
2. **Blender preparation** — fitting, geometry preservation, blending, separate clothing and materials.
3. **Export** — FBX or glTF geometry, coordinates, UVs, normals, material assignments, vertex colours.
4. **Unreal re-export (round trip)** — export the imported mesh back to Blender and compare numerically, rendering under the original lighting.
5. **Material verification** — texture pixels, colour space, roughness, normal orientation, scattering, assignments.
6. **Screen coverage** — how much detail survives the real camera angle, distance and animation.
7. **Animation verification** — weights, joint deformation, intersections, clothing clearance, mechanical motion.
8. **Packaged gameplay** — identical sequences, native-resolution captures, texture residency, previous-build comparison.

The skill ships Python comparison tools, Blender and Unreal procedures and regression tests that inject defects on purpose (UV shift, reversed faces, missing triangle, swapped materials, wrong bone weights). Test count grew from 6 to 16 passing. It is referenced from the project's production instructions.

## Worked Example: Hand Round Trip
- Triangles before and after import: 112,832 / 112,832; reversed faces 0.
- UV displacement 0 texels; maximum vertex error 0.000031 mm.
- Same-conditions Blender render difference: 0.22 of 255.
- 632 animation frames swept, zero self-intersections; 51 bones kept; weight redistribution at most 0.00221%.
- Packaged game: 4096² textures, 13/13 mips, up to 1,920 frames checked, native 4K.

The 0.22 figure measures mesh transfer under identical Blender conditions. It does not mean the Unreal screenshot matches the studio render.

**Generalisation test.** The same workflow was run on a 50,000-triangle static prop and on the Carillon automaton (UV deviation under 0.00025 texel, controlled render difference 1.67 of 255).

## Still Open
- Narrower palm than the reference; thumbnail turned away in the inspection pose.
- Nails darker and foreshortened; fingertips soften in motion; amber market light.
- Brine and Marl share one hand mesh and material.
- Missing: skin light transmission, tendon movement, object-specific finger contact.
- 4K launchers did not always get the full comparison; one comparison page could not be opened visually by browser automation.

## Anti-patterns
- **Raising texture resolution to fix a pose or lighting problem.**
- **Trusting "texture loaded" reports** without checking rendered pixels.
- **Calling a numeric round-trip pass a visual match.**

## Key Takeaways
1. Run this workflow for every model: characters, clothing, vehicles, architecture, automata, props.
2. Find where detail is lost before paying to regenerate an asset.
3. Next targets named by the agent: faces, hair, layered clothing, then city assets.

## Connects To
- **ch05**: first import fix (static props).
- **ch08**: character texture streaming and shader findings.
- **ch06**: Carillon and Listener built through this pipeline.
