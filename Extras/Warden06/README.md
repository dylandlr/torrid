# Warden 06 · Old Chimes

When a tram jumps the high line, the crew sends Six. The red shoulder tells a banksman which side carries the pressure line. The low brow keeps windblown salt off the pilot's visor.

[Get the models and Unreal assets](https://github.com/dylandlr/torrid/releases/tag/warden-06-v1.0.0) · [Check the download hashes](SHA256SUMS.txt) · [Rigging and play guide](Manual.md)

![Warden in its neutral pose, captured in Unreal Engine](https://github.com/dylandlr/torrid/releases/download/warden-06-v1.0.0/Warden06_Studio.png)

This directory contains the code for an original Torrid pressure suit, its Blender tools and a standalone Unreal 5.9 third-person proving yard. The project runs independently of the main RPG. The release includes the finished art and native Unreal content. No installer is needed to inspect the GLBs.

| Release file | Use |
| --- | --- |
| Warden06_4K.glb | Full 435,326-triangle suit, 4K maps, 51 pieces, one 61-joint skin and five animations |
| Warden06_2K.glb | Identical geometry and clips with 2K maps |
| Warden06_Field_2K.glb | 325,286 triangles and 2K maps for distance work |
| Warden06_Rig.zip | Blender master, control rig, authored example, FBXs, texture sets, motion baker, module exporter and checks |
| Warden06_Unreal.zip | BK06 project, 42 native assets, C++ sources and project settings |
| Warden06_Studio.png | Full-resolution still from the packaged game |

## Use the release

Pick the GLB for a self-contained model. For an editable rig, extract the rig ZIP into an empty directory and open `Edition/Warden06_IK.blend`. Keep the neighboring directories together. The `Takes` scene includes keyed controls. FBX maps use the sibling `4K` directory. The README inside that archive describes the surface conventions.

For the playable demo, extract the Unreal ZIP to a second empty directory. Build `BK06Editor` for Win64 Development in UE 5.9 and press Play. Movement uses WASD, mouse orbit and Shift. Reach each plate in order and press R. Tab enters inspection. Q switches motion, E separates the suit and Space holds a pose. Play starts inside the suit. The demo is silent. It does not add boarding, combat, a human character mesh or inventory integration to Torrid.

To work from Git, place the Unreal ZIP's `Runway/Content` folder beside `Runway/BK06.uproject` here. Copy the rig ZIP's art folders and Blender scenes into `Edition`. The source files here use normalized line endings. The scripts and gameplay match the archives. Earlier design studies, the local viewer, reference videos and compiled Windows game mentioned in workshop notes are outside this public model distribution.

## Verify the files

Run `python verify.py path/to/downloads` using Python 3.11 or later. It checks the downloaded files in the selected folder against this revision's manifest and reports absent files separately. Add `--all` to require the full set. The verifier checks each ZIP's internal hashes, the three GLB skeletons, mesh counts, texture sizes and animation names. It never extracts or runs the files.

The `Checks` directory holds Blender and Unreal readback tests. Run them in a scratch copy. Their output JSON is written beside the asset folders. `fbx_reload.py` opens all 18 files with texture search disabled. `check_native.py` runs under the project's Unreal Python plugin and reads every native package, material assignment, rig reference and armor map size.

```powershell
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P Checks/fbx_reload.py -- Edition
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P Checks/artist_reload.py -- Edition
```

This is a separate source snapshot. There are no changes to the main game's code or project settings.
