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

The four-view suit is the preferred model. The shoulder marking and instrument face were repainted on the actual UVs. The carriage correction in `carriage.py` detaches 13,587 helmet and mandible triangles at the collar and binds the moving shell rigidly to the head. Apply it once after fitting, before the FBX round trip. To update an existing package, set `WARDEN_REIMPORT_CARRIAGE=1` during import.

The single-view alternative and watch hood include an enamel correction. `enamel.py` derives a paint mask from the original livery, and `pack_enamel.py` installs the corrected material map in Blender. Unreal reads the same map and the source material's sidedness. The inspection room uses the yard's work-light HDR so the burgundy and blue-green paint can be compared under consistent illumination.

The collar-mounted sight has a green lens, a rubber gasket and two steel yokes pinned to the chest rim. Its sight line stays above the field helmet when the carriage descends. To update this geometry in an existing Unreal package, export with `equipment.py` and set `WARDEN_REIMPORT_OPTIC=1` when importing `Equipment`. The importer assigns each static mesh material by slot index. The yard checks those assignments again from disk.

For a visual review, start with `Checks/Gallery.jpg`, `Checks/Carriage.jpg` and `Checks/WorksYard.jpg`. The four-view reconstruction has less surface wear than the original painting. The alternate is an exploratory model with a less faithful rear assembly and shoulder lettering.

SHA-256 checksums accompany both asset archives.
