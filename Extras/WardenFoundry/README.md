# Warden Foundry

The red-shouldered **Warden 06** is a municipal works suit from Torrid. The asymmetric shoulder shells, gauge, chest chevron and rear turbine come from the owner's four-view design. An alternative full suit and a removable watch helmet are included for comparison.

## Open the models

Extract `WardenFoundry-Blender.zip` into this directory. Open `Edition/Warden06/Warden06.blend` for the corrected suit. Textures are packed. The untouched fal GLBs and edited concept plates are in `Source`. The five independent workshop fixtures are in `Edition/Equipment/FoundryTools.blend`.

| Asset | Geometry | Material maps |
| --- | --- | --- |
| Four-view Warden | 500,000 triangles, 61 bones | 4096 color with a redrawn stencil and dial over a 2048 base. 2048 normal and metal/roughness. |
| Alternative Warden | 421,879 triangles, same skeleton | Native 4096 color and metal/roughness. The rear shell differs from the original design. |
| Watch helmet | 173,019 triangles, rigid attachment | Native 4096 color and metal/roughness. |

For Torrid, extract `WardenFoundry-Unreal.zip` into a UE 5.9 project's root. Open `/Game/WardenFoundry/FoundryInspection`. Both meshes and all five clips refer to the same saved skeleton within that content folder. There is no dependency on a replacement city map. The primary mesh is a high-detail model with no authored lower LODs.

## Play the separate works yard

Place the new Unreal ZIP's `Content/WardenFoundry` in `Runway/Content/WardenFoundry`. The yard also needs `Runway/Content/Bellkeeper` from the [original proving-yard release](https://github.com/dylandlr/torrid/releases/tag/warden-06-v1.0.0). Open `Runway/BK06.uproject`, build its editor module and select Play. The gameplay equipment and damage behavior live in this standalone C++ project.

Move with WASD. Shift changes gait, the mouse orbits the suit, and R vents. V cycles the sentry carriage. B exchanges the field and watch helmets. C cycles the bare hand, dock fork, bore auger and rescue projector. G cycles the three drive profiles. The tools demonstrate mounting and movement. The yard does not yet implement cargo pickup, excavating material or a rescue spray. The pilot uses a seated proxy. Pooled steam particles rise, mix with wind and dissipate at the suit and the station.

## Reproduce the comparisons

1. Inspect the incoming GLBs with `Studio/inspect_glb.py`. Keep the four-view donor, the single-view candidate and their native maps apart.
2. Fit in Blender using `Studio/prepare.py` and the original Warden armature. This step reads the earlier model from the sibling `Bellkeeper06/Edition` folder. Author the UV-space stencil and dial with `surface_samples.py`, `livery.py` and `install_livery.py`. The packed final Blender files already include this work.
3. Run `roundtrip.py` from each packed Blender file with the model name after `--`. It reopens the actual FBX and compares physical dimensions, triangles, UV-layer count and bones against the Blender fit. `turntable.py` renders the same four angles in Blender.
4. Inside Torrid, `Studio/ue_import.py` builds explicit Unreal materials from the map manifest. Bind sRGB color, linear packed roughness in G and metalness in B, and the DirectX normal where one exists. Save the generated skeleton before importing clips. Run `ue_stage.py` in a fresh process to reopen each mesh and clip from disk. The original animation FBXs are read from the sibling `Bellkeeper06/Edition/FBX` folder.
5. The proving yard's `-BKReview=Foundry` mode exercises the carriage, helmet, three hand fittings and vapor. It checks resident texture mips and the live material render proxies. Use a 3840×2160 viewport for the 4K review.

SHA-256 checksums accompany both asset archives.
