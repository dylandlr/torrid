# Greater Vey · Production plan for the dry season

[Current district report](../Previews/City/Production.md) · [Walk the streets](Districts.html) · [Material samples](Sirocco.html) · [Rig precedent](StormFlight.md) · [Release procedure](AshWindows.md)

The first playable test is a delivery across Kettle Mile. Follow a porter through the tram shadow to a working counter. Look up and trace the water pipe to the roof. Find the matching drain at ground level, descend and see who keeps it clear. This is a proposed art and traversal test. [All four service models](ServiceRounds.md) passed source verification. The appointment survey covers 45 outdoor placements and four underground assignments. The next review should follow an entire journey between appointments.

## Read the baseline first

The [current stationary sample](../Saved/Logs/ServicePerf.log) took 4.08 ms median and 5.24 ms at p95. The previous [Storm Flight sample](../Saved/Logs/StormPerf.log) took 3.05 ms median and 3.77 ms at p95. Treat this as a performance regression to investigate. Reproduce at the same camera with a warm shader cache and isolate the moving chassis, service lights, clockwork components and background load before raising the geometry target.

The Storm Flight survey counted **1,577,106 block triangles at Kettle Mile** with five close blocks. White Steps loaded the most lots, 1,696. Crane Orchard kept the most close blocks, ten. Blue Hospital loaded 1,060,545 block triangles even without a cicada roost. Use these four stops for the first comparison. The [live report](../Previews/City/Production.md) can change with subsequent builds.

[Block assembly](../Source/Torrid/Borough.cpp) counts procedural mesh sections and the level-zero triangles of registered static exhibits. [The camera test](../Source/Torrid/BoroughCameraTest.inl) records every loaded block at arrival. Counts include distant geometry and may include hidden exhibits. They omit separately animated components, screen coverage, material cost and shadow passes. Several arrivals may include the same parcel. A pedestrian assignment is evidence of a route. Check actual motion and visibility in the film.

## Order of work

| Priority | Build and inspect | Acceptance checkpoint |
| --- | --- | --- |
| 1 · Ground contact | At Kettle Mile and Blue Hospital connect rooftop condensers to stain paths, valve seats and dry gutter mouths. Reserve the strongest verdigris for damp seams. Put ochre abrasion under cart wheels and pale chalk on exposed stone. | At 0.5, 2 and 10 metres, inspect one corner in sun, shade and low side light. No floating straps, stretched end grain, mirrored numbers or obvious tile seam. |
| 2 · Roof and shop profiles | At White Steps and Tower Exchange change the height, setback and function of each adjoining crown. Give the extractor a flue, the boarding house a drying court and the pharmacy a louvred cool room. Carry the same service line inside. | Read the three trades from 30 m with signs hidden. At 10 m read the names. From the reverse approach, adjacent shops must differ in silhouette and door placement. |
| 3 · Occupied rooms | At the Rushes and Nine Courts, follow one seller from a swatch stall to a storage loft. In Glass Hill and Tern Gardens, pair a shaded patient room with a costly enclosed garden. Add cloth repairs, account chits and low stock where residents work. | Walk the entrance, lift, aisle and return. Repeat after a save. Maintain a continuous 1 m clear route after player clearance. Check all eight building-use samples and both claim buildings. |
| 4 · Living services | Stage one role per working place. A resident pauses, the machine performs a task, both disengage. Keep the return aisle clear. Reserve lush green for maintained condensate beds and a single dark wet mark for a real leak. | Record two full cycles at normal game speed. Include one interruption by a cart, one transition indoors and one transfer away and back. No lost part, foot slide, duplicate actor or sound continuing after departure. |

### Roll out by district

| Streets | Signature to preserve | Second-pass inspection |
| --- | --- | --- |
| Kettle Mile, Old Chimes | Red municipal cloth, visible bell mechanisms, pale pressure faces | Follow the pipes onto the roof. Compare the rear of the clockmaker with the street entrance. |
| Cold Foundry, Kiln Bank, Westing Yard | Blackened trestles, brick heat shields, salt fossils | Separate hot exhaust from water returns. Check the 62 infill lots sampled at Kiln Bank for repeating boundaries. |
| The Rushes, The Nine Courts, Toll End | Dyed cloth, removable booths, brass scales, toll markers | Preserve sightlines to scales and let people queue clear of crossings. |
| Tower Exchange, High Narrows, White Steps | Sawtooth roofs, kite markings, long vertical shadows | Compare an upper landing with the reverse skyline. Step across both detail boundaries. |
| Crane Orchard, Tern Gardens | Wind scoops, dry trellises, occasional watered basins | Inspect the full flock against the skyline and watch the roofline when turning back. |
| Glass Hill, Blue Hospital | Porcelain, shade screens and protected aqueducts | Check glazing at low angles and ensure ward markers remain readable. |
| The Salt Apron | Basalt cuts, sparse thorn, salt flats and long views | Preserve the empty pedestrian sample. No urban service patrol or planted avenue on the shelf. |

## Decide what deserves a unique asset

1. **Reuse the eight 2K fal sources.** [The bake](../Tools/bake_sirocco.py) prepares lime, travertine, oxidised metal, cedar, sailcloth, damask, setts and flags. Keep the base colour in sRGB and both the DirectX normal and packed occlusion, roughness and metal mask in linear space. Their relief is inferred. Inspect the normal direction under a moving light. Review every source as a 3 × 3 repeat in Blender and along a 12 m wall in Unreal. Check mortar continuity at the next block and retain the regional wall-foot dust falloff.
2. **Weld the fixed construction.** Build a returns kit of jamb, lintel, corner coping, shade bracket, drain elbow and column foot. In Blender use metre dimensions, snap compatible joins, remove hidden coincident faces and weld shared vertices on continuous surfaces. Keep hard normal edges and UV seams, moving pivots, door clearance and material boundaries intact. Bake bevel wear into the shared trim where it survives 2 m inspection. Batch fixed faces by finish within each block. Keep collision simple.
3. **Spend detail on the encounter.** Reserve a unique mesh and UV set for an object whose shape, moving contact or clue matters up close. Check source GLB, Blender and packaged Unreal at the same orientation, focal length and neutral light. Verify dimensions, face orientation, texture assignments and 80 sampled positions, UVs and normals per imported section. Test one close object in play before approving another generation. Preserve its seed and source digest in the art register.

### Existing block streaming and proposed art treatment

Distances in [the streamer](../Source/Torrid/Borough.cpp) are metres to a block's survey point. They are independent of an individual machine's distance from the camera.

| Current block level | Enters / retained to | Art to keep |
| --- | --- | --- |
| Close | Under 155 m / 187 m | Recessed doors, shelves, utility clips, cloth hems, curb repairs and cast shadows |
| Middle | Under 345 m / 386 m | Welded balcony returns, roof service shapes, broad shop awnings and distinct panel colours |
| Far | Through 626 m / removed beyond 658 m | Simple volumes with recognisable roof breaks and narrow gaps to the sky |

On regular movement the current streamer stops after two rebuilds when the next request lies beyond 120 m. Urgent requests and instant tram loads can exceed that. Test a turn through each change in both directions. Keep street-facing corners anchored. Profile a fresh arrival separately from steady movement.

## Four service machines · proposed limits

Reserve one active instance of each outdoor role near the player. Retire the three exterior roles on descent and allow one Mole underground. Do not multiply high-detail machines by the number of loaded blocks. Reuse the role mesh and material when switching to another district.

| Role | Grounding and motion test | Proposed rigid articulation |
| --- | --- | --- |
| Dew | Condenser shoe on a load-bearing roof beam. Sight tube aligns with the return pipe. | Body, two shutters and float |
| Sweep | Brush contacts grit under the market shade. Wheels follow the road grade. | Chassis, brush, two wheel pairs and pan |
| Porter | Load stays inside the cradle from pickup to release. Pause before pedestrian crossings. | Body, two supports, cradle and two wheel pairs |
| Mole | Fit under the lowest service pipe and keep the hatch approach open. | Shell, two rollers, inspection arm and lamp |

* **Geometry.** The 50,000-triangle bodies required 4,392 to 5,434 further triangles per role for the working fixtures, above the initial proposal of 2,000. Three outdoor assemblies total 164,284 triangles. The mole has 55,434. Splitting existing parts around a pivot should preserve the original surface. Check the assembled count, including caps. At a proposed 18 m switch to at most 12,000 triangles and at 45 m to 2,500. Beyond 90 m retire the actor or use a fixed silhouette. Verify transitions under zoom. These machine limits are proposals.
* **Rig and lighting.** Start with at most six rigid sections and one shared material per role. Prioritise one close shadow-casting machine and one local task light. Share static textures. Move joints in local centimetres, check the rest pose and two extremes, then repeat after an origin shift. Preserve the clockwork silhouette through the motion.
* **Stress case.** The existing [storm rig](../Source/Torrid/StormRig.inl) has 12 bodies at 52,863 assembled triangles each. At Kettle Mile, 1,577,106 + 634,356 + 164,284 gives a conservative planning count of **2,375,746**. This includes the hidden docked copies. Inspect any change past 1.6 million block triangles, 2.4 million combined, or a 5% rise at one stop. Check the accounting again if service machines enter the block register.
* **Textures.** The eight existing families contain 24 baked maps. At a hypothetical 8 bits per pixel for each of three 2048² maps, with a full mip chain, one set is about 16 MiB. Three unique resident machine sets could add about 48 MiB. Confirm cooked formats, mip residency, texture pool headroom and allocations in Unreal. PNG file size cannot establish VRAM use.

## Reproduce and release

Run against a freshly staged Windows build. Copy the old survey to a separate baseline before refreshing the captures. Retain each baseline with its build identifier.

```powershell
python -B Tools/test_sirocco.py
python -B Tools/test_service_assets.py
python -B Tools/test_service.py --strict
python -B Tools/test_storm.py
python -B Tools/test_halls.py --standalone Builds/AshStairs/Windows
python -B Tools/city_budget.py
python -B Tools/city_budget.py --check
python -B Tools/profile_ash_windows.py
```

Use `--baseline Saved/CityPrior.json` with the budget script when that snapshot exists. Repeat the same options with `--check`. Add `--strict` for a final release gate once the service imports are present. The script reads `Art/Service/Native/Index.json`, `Verified.json`, the four source GLBs and the four Unreal mesh paths. The ServiceCheck log supplies triangle counts for the working parts and coverage at each tram stop. File checks do not inspect the compiled mesh or prove a working rig. Use the [Windows verification sequence](AshWindows.md) and repeat on a clean extraction.

Measure at 1600 × 900 on the same PC and settings. Run three normal-speed passes of 60 seconds for walking, driving and active patrols. Trace game, render and GPU time, visible triangles, draw calls, active components, dynamic lights, texture residency and stream rebuilds. Keep a separate cold-travel trace. Proposed targets are p95 below 16.67 ms and p99 below 33.33 ms during movement, no sustained pool overflow and no net actor growth after five return trips. Recheck each location with and without the new machines. Record any regression and the failing route with the build hash.
