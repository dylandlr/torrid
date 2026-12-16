# Glaze | Light on the cornea

[Inspect the game](../Previews/Glaze/index.html#eyes) or play as [Brine](../Builds/Glaze/Windows/Play%20Brine.cmd) or [Marl](../Builds/Glaze/Windows/Play%20Marl.cmd). Press **O** for the character portrait, hold right mouse for a closer view and use **[** or **]** to orbit. **N**, **X** and **Z** trigger three performances. [All controls](Glaze.txt).

This lighting variant uses the [Umber geometry and animation](Umber.md). The Blender studio views belong to that fitting. Only the Windows captures show the new corneal material.

## Looking at the evidence

[Eye lighting](../Previews/Glaze/Reflection.png) uses identical Windows portrait frames from the three treatments. At the top of each pair are native game pixels. Below is an enlargement using nearest-neighbor sampling. Umber uses broad portrait sources. Wick adds a small point light. Glaze keeps Wick’s illumination and adds an analytic reflection of two nearby panes. [Measurements](../Previews/Glaze/Reflection.json) list peak and median luminance and bright pixel count for each iris crop. These values describe the pictures, with no threshold for resemblance.

The game supplies both pane positions in world coordinates. At each point on the transparent cornea, the shader compares the reflected viewing direction with the directions to the panes. The lobes have different angular widths. Light radiance is scaled by the Fresnel reflectance and added through the emissive output alongside standard surface lighting. The term goes to zero when the light is off. This approximation has no ray-traced occlusion. It is active in the inspection portrait. The normal exploration view keeps scene lighting.

[Art and both game builds](../Previews/Glaze/Study.png) uses Flax as the starting point. [Comparison movie](../Previews/Glaze/Comparison.mp4) puts Flax on the left and Glaze on the right. [Brine](../Previews/Glaze/Brine/Glaze.mp4) and [Marl](../Previews/Glaze/Marl/Glaze.mp4) include the full movement and wardrobe test. These are fixed-step recordings with the existing Fish Audio clips mixed at their logged cues.

## Building from source

Preserve Umber, Wick and Flax for review. Build the game and editor, run Tools/ImportGlaze.ps1 to author the shared material, then Tools/PackageGlaze.ps1 -SkipBuild. Tools/CheckGlaze.ps1 runs six modes per character and assembles the evidence. Use -ReuseCaptures to check the existing runs. The runtime override is recorded separately from the base mesh slot in the [package audit](../Previews/Glaze/Audit.json). The [source deformation replay](../Previews/Glaze/Replay.json) uses the logged facial movements from this build. [Movie checks](../Previews/Glaze/Continuity.json) and [surface tests](../Previews/Glaze/Surfaces.json) cover frame integrity and texture data.

