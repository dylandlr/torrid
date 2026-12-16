# Oriel · The Lamplit Row

[Compare the windows](../Previews/Studio/Oriel.html) · [Play the street film](Oriel/LamplitRow.mp4) · [Read the test measurements](Oriel/Checks.json)

On Jasper Turn, two opal lamps hang at different heights. Passing the corner reveals a clock behind the lamps. On the other side of the building, an arched window looks into the mains room. A raised blind exposes the brass collars at the top of each riser.

![Jasper Turn, Windows game](Oriel/OrielLive25.webp)

## Glass at street level

The new glass replaces the plain lit and unlit surfaces of the street elevations, including pointed arches, steel sashes, projecting bays and upper window grids. The stone surrounds, mullions, exterior blinds, signs and shop displays remain geometry. Eight small Blender sets supply the imagery behind them.

The view direction drives two separate offsets inside the glass material. The first moves the display of books, ceramics, clocks, pipes or drawers. The second moves nearer objects such as tied curtains and pendant lamps. At an acute angle the back wall falls into shadow. Each opening keeps its original lighting state on the near façades. Higher and more distant bands use a seeded grid with fewer bright rooms. A margin that grows at lower texture resolutions keeps an opening from sampling the adjacent set.

These are decorative views through glass. A room visible above the street may differ from the actual interior reached through the door. Objects in the rendered layers have no physics or interaction. The distant skyline still includes simplified blocks and repeated bands. The glass adds a material section to each affected block. It keeps the existing triangles and requires additional shader work and texture memory.

## What the comparisons changed

| Pass | Observation | Decision |
| --- | --- | --- |
| Inlay | Upstairs panes read as yellow panels or dark voids. | Keep the glass outlines and add depth behind them. |
| First Blender study | Matching pendant lamps and heavy silk made the workshop resemble the hotel. | Open the workshop blind, use small lights in the music hall and hang the hotel lamps at different heights. |
| First camera run | The street camera stayed below the road even while player positions advanced. | Reject the recording. Disable the spectator override and check that each sequence changes visually. |
| Amber | The layers shifted correctly. Dark glass reflected too much blue and distant lamps drew attention away from the street. | Reduce the blue, restrain distant lights and protect texture edges. |
| Warm glass | The clock at Jasper Turn stays visible, the lamps are warmer, and the unlit openings recede. | Keep after checking the moving camera and the 28-stop tour. |

The material and scene decisions are visual judgments. The Windows tour separately checks the same sites, room meshes, floor materials, walker counts and 399 wall records as Inlay. A second test compares 288 camera positions over four streets. The measurement file reports mean absolute RGB differences on a 0–255 scale at four sampled frames per street. This checks how well the editor image carries into the game. The fixed-step recording cannot measure real-time performance.

The 12-second film combines four consecutive three-second camera passes from the packaged game. It uses a separate stereo mix of 25 existing ElevenLabs sound cues and the score StreetSong. The capture itself runs with game audio disabled. Speech remains untouched.

## Run and inspect

Restore the [runtime project](../README.md) first. On Windows with Unreal Engine 5.9, the local SDK and Python 3.11 with Pillow, use fresh output directories for the build and tests.

```powershell
./Tools/BuildWorkshop.ps1
./Tools/PackageInlay.ps1 -Edition Oriel
python -B Tools/studio_inlay.py OrielLive --oriel --windows
python -B Tools/oriel_walk.py Plain --windows --plain
python -B Tools/oriel_walk.py Live --windows
```

Open `Builds/Oriel/Windows/Play Brine.cmd` or `Play Marl.cmd`. Add `-FlatPanes` to the game command line for the original glass. The test cameras use `-HallCheck -GlassWalk` and isolated save directories.

To regenerate the Blender scene use `blender -b --factory-startup --disable-autoexec --python Tools/oriel_bench.py` with Blender 5.3. Each miniature occupies three collections for the back, foreground and lighting. The hotel opens by default. Hide its three collections before displaying another set. The generator writes `Art/Oriel/The Lamplit Row.blend` and the source renders. Run `python -B Tools/oriel_atlas.py` to create the 4096 × 4096 RGBA sheet. The shader source is in [Oriel.ush](../Tools/Oriel.ush). The importer deliberately writes only to the production machine’s isolated preview project. The runtime release contains both compiled Unreal assets. The complete review script also requires retained historical captures and the local sound provenance records.
