# Ash Stairs and the city kits

[Five readings](AshStairs.html) now places these three frontages in the running editor city. The original assembly notes below describe the Blender source and the earlier Windows release.

[Production catalogue](../Art/CityKits.csv) · [Blender study](../Art/AshStairs.blend) · [Pump GLB](../Art/ST_10_Pump.glb) · [Builder](../Tools/ash_stairs.py) · [Current Windows street](../Previews/GreaterVey.jpg)

![The Salt Hall, Mira Lockley, and E. Linn and Sons viewed from the opposite kerb](../Previews/AshStairsRow.jpg)

## What the player should read from across the street

At the Salt Hall the shutters stop at an easy lifting height. Work happens on the pavement. Sellers weigh salt just far enough under the sail to keep hot grit out of the pan. Louvres vent the dry store upstairs. The family next door will sell you water by the cup, but they have placed their collection of expensive measures behind a narrow counter. A nine-division water gauge over the door makes a promise a customer can check. At E. Linn & Sons the clocks sit upright in tall cases. High inspection windows give the repair bench the longest light of the day.

These are three **Blender façade studies** set on a 32.4 m frontage. Their names and shop assignments are examples for Kettle Mile. They are independent of the registered businesses in the playable city. The stills were rendered in Blender. The Windows game still draws its own geometry.

![The two display bays at Mira Lockley, including the pressure pump at right](../Previews/AshStairs.jpg)

## Open and reuse the study

Open `Art/AshStairs.blend` in Blender 5.3 with the repository layout intact. The file uses seven sets of linked 2K colour, DirectX normal and roughness maps and three local typefaces. [Credits and source licences](Credits.md) cover these resources. The library contains 39 collection assets, including three beginning with `ASH 01`, `ASH 02` and `ASH 03` for the assembled frontages. Other collections carry a catalogue family prefix. The prefix describes the closest design task. A decorative variant may share a prefix with its parent. The two cameras frame the water shop and the whole row.

- One Blender unit is one metre. The pivot of each frontage is the surveyed door at grade. Local X follows the frontage, positive Y points inside and Z points up. Place by the `ORIGIN_Front` marker and keep the authored horizontal scale.
- The display module `FC_07` exposes `STOCK_Center` 84 cm above grade. Remove the existing insert before adding another. `USE_Bell`, `USE_Pull` and `SPINDLE` mark possible hand contact or rotation points. The scene is static.
- The [pump exchange file](../Art/ST_10_Pump.glb) contains the measuring apparatus on its footplate. The removable bottles and label remain in the Blender scene. Place the mesh origin directly on the shelf socket. In glTF the face points along positive Z and Y is up. The prop measures 176.3 cm across, 132.3 cm high and 67.8 cm deep. Confirm fit in the opening, including the overhanging wheel and footplate.
- The pump has **34,140 triangles**, UV0, normals, tangents and four named material slots. The GLB contains flat PBR fallback colours. For the HD finish, use the Blender materials indicated by the `blender_material` and `map_source` material extras. The three map suffixes are `_diff_2k.jpg`, `_nor_dx_2k.jpg` and `_rough_2k.jpg`. Keep colour in sRGB. Treat the other two maps as data. The Blender nodes invert the green normal channel for preview. Preserve the original DirectX orientation in Unreal. Author a lower-detail mesh and a simple collision footprint before deployment.

From the repository root in PowerShell, rebuild the study and both renders with the command below. Add `-- --exchange` to rebuild only the pump file.

```powershell
& 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe' -b --factory-startup --python-exit-code 1 -P Tools/ash_stairs.py
```

## Where to spend the next production pass

[CityKits.csv](../Art/CityKits.csv) contains **185 briefs in 22 families**. IDs are stable within this edition. The source column is an integration reference or story anchor. The fit column gives a dimension or a placement rule. Each row is a task. Inventory, paid calls and finished assets must be tracked separately.

| Priority | Tasks | Production test |
| --- | ---: | --- |
| P0 | 43 | Ash Stairs, shop window detail, drain, dry intercept and nameless market. Read the lane from both sides, follow the lamps and find the coffer in bad light. |
| P1 | 47 | Repeated street parts, crowded courts, roof machinery, public spaces and the arid fringe. Test three widths, a steep block and a tram arrival. |
| P2 | 85 | Interiors, remaining trade stock, shelter, mine, island service fronts, cab and launch parts, authored ward markers. Follow a delivery from quay to upper suite. |
| P3 | 10 | Rare monuments, aquarium casting, submerged forest traces and one-off story machinery. Require a narrative location for each. |

Model 119 dimension-critical or articulated components locally. Build 57 variable spans, ground details and repeated assemblies procedurally. Keep paid generation for nine candidates whose unusual silhouettes benefit from sculpture. The first three are the paired heron bridge boss `AS_05`, the repaired cobalt pitcher `NM_06` and a single split salt fish `ST_23`. Inspect each in a neutral turntable before making a variant. Keep letters, scales, scratches and stamped evidence separate so the generator cannot alter a name or clue. Rebuild thin faces, attachment surfaces, UVs, material layers and distance meshes before import. No generation service runs from this catalogue.

## Fit to Greater Vey

1. Use [the lot survey](../Source/Torrid/Borough.cpp) first. Anchor at `FLot.Front` and align local X to `FLot.X`. Keep the entrance at zero. A 10.8 m study cannot be pressed into a 9.15 m rear frontage by squashing the glass. Reserve jambs and doors, count the full bays that fit each side, then generate narrow masonry returns. For a short bay, switch from paired stock to a single case. Use the existing 360 cm vertical bands and account for [real tower setbacks](../Source/Torrid/BoroughFacades.inl).
2. Use the eight existing occupancy kinds for the main section and the ground-floor trade for goods. In [the directory](../Source/Torrid/BoroughLetters.inl), arcade kind 1 selects `ST_01` through `ST_16` in trade order. Market kind 6 selects `ST_17` through `ST_32`. Both the window and [interior](../Source/Torrid/BoroughRooms.inl) must use the same index. Keep four typefaces and generated ownership names. Fit the actual text after layout, including long two-line names and apostrophes. The study's lettering and rates are editable examples.
3. Build variation from the proprietor's work. A bookshop has low sloped stands and shade. An auction room has visible lot numbers and space for queues. Ask which customer waits outside, what gets delivered at the back and how little water the business can run on. Keep a block's stone and iron related. Reject adjacent identical combinations of bay count, canopy profile, blade shape and goods. Use the parcel seed for weathering only after the form works.
4. Protect the 125 cm public strip on equipped kerbs, the 22 cm obstacle margin on each side, small-shop sightlines, lift returns and the approach to the street lid. The clockwork service pocket `AM_Dock` sits entirely in a recess, 64 cm wide, 80 cm deep and 90 cm high. Its own positive X points toward the path and its backplate begins at local X = −40 cm. Skip the pocket where it will obstruct a route.
5. Keep the [buried route](../Source/Torrid/BoroughBelow.inl) legible. Blue hoods point down, amber hoods lead back and the copper wheel locates every file. Reserve exactly eighteen marks for the exposed pear root. The market should show a list of names after public registration or the repair order after concealment. Keep the waterworks and salt mine structurally credible before adding one strange growth ring under a damaged gauge. Plant only where a catchment or leak could sustain life. The harbour tide and the dry inland canal belong on opposite sides of the locks.

## Delivery gates

- Compare the new silhouette against the [actual street](../Previews/GreaterVey.jpg) at eye level, along the kerb and from an upper landing. Use [the live shop examples](../Previews/Shopfronts.jpg) to test the exterior and service counter together. Check knobs, projecting signs, awnings, folded shutters and the nearest first-person reach pose. Resolve prop feet against street slope.
- The Blender study projects UVs by dominant plane at fixed physical scale. It uses repeating materials and editable text. For a shipping mesh, unwrap curved hero objects, bake bevel detail, review seams, add local wear masks and reserve a second unique UV set if baked lighting is used. Keep authored colour, normal and roughness sources at 1024 pixels per axis or above. A large map cannot rescue insufficient UV area.
- The current renderer batches nine styles per block. In [the vertex writer](../Source/Torrid/Borough.cpp), UV0 tiles the surface, the next channel carries surface parameters and the third carries light. Preserve these semantics if baking into that path. Alternatively build a separate instanced mesh pass for rigid repeated pieces. The study's individual Blender materials should be consolidated before either path.
- The three street tiers change near 155 and 345 m with distance hysteresis. Keep the highest detail for a much smaller measured window around the player. Collapse axle rings and lettering first, then glazing subdivisions. Retain the skyline, opening, sign colour and working lantern direction. Track frame time, draw calls and streaming spikes in the staged build before and after each wave. A desktop render cannot establish the runtime budget.
- Run `python -B Tools/test_borough_rooms.py`, then `.\Tools\BoroughTour.ps1 -Census` after integration. Repeat the booth, cupboard and lift approaches manually. The sample floor plans currently load separately and can exceed exterior dimensions. The three studies have no connected interiors, traffic simulation, collision or gameplay bindings. Derive interiors from measured lots before promising continuous views. This package covers the environment. Crowds, first-person animation, mechanisms and their audio require their own production passes.
