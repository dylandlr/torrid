# OakumClock

This is the approved Oakum fit. Keep the head and its mask 12 mm lower than the first fitting. The head top in the standing bind pose is 1770.02 mm above the soles. The eyes are 61.48 mm apart. Use the same shape in the unmasked, helmet and goggles views.

## See it in Torrid

Run [Play OakumClock](../Tools/Play%20OakumClock.cmd) in the Unreal Engine 5.9 checkout. Allow the first launch to prepare its textures and shaders. It opens Ash Stairs.

| Control | Result |
| --- | --- |
| F6 | Cycle through first person, walking camera and front view. |
| F4 | In either third-person view, cycle through the whole mask, bare face and goggles with the lower piece off. |
| O | Enter the close portrait view. It selects the bare face. Press O again to return to the front view. |
| W and left Shift | Walk and sprint. |
| F8 | Toggle the character display. |

The edition uses the olive shirt, leather shoulder strap, belt and trousers of the new fal body. The original boots are the only inherited clothing. Both hands are bare. Rigger and Salt Runner are preserved as independent older editions. The approved fit uses one outfit.

## Loading and camera checks

The playable command line includes `-game -AshStairs -WideCity -HandsStudy -Rigger -Weave -RiggerEdition=OakumClock`. Materials and meshes live in `/Game/Workshop/Player/OakumClock/`. The player also reads `Content/Models/OakumClockStride.txt` and `Content/Models/OakumClockTailored.txt`.

The first-person leader and Cuffs use 51 bones. Legs and its followers share the 64-bone Oakum skeleton. Keep the layer names expected by PlayerRigger.inl. Gloves contains skin and nails. Coat, Belt, Trim, Hide, Sleeves, Legs and Mantle together represent sections of the same new garment. Boot is the retained footwear.

| State | Mesh drawn by the controller |
| --- | --- |
| Full helmet | Hood contains the fitted head, clear lenses and shell. Face is hidden. |
| Bare face | Face contains the groom and the exposed head. Hood is hidden. |
| Goggles only | Base includes the body, boots, upper shell and fitted head, with the separate hand layer left visible. |

The controller hides Hood when showing the bare face. A head stored only in Hood disappears at that cut. Verify the independent Face mesh and the exact edition name in the RIGGER log. Without Weave the controller does not load the same face and wardrobe path. An edition-specific Bell.vis selects alternate performance assets, so this edition uses the Face path.

The fitted head shares a 101,197-vertex mesh across states, with a hair and collar clearance shape under the helmet. The 2.5-million-triangle SM_Oakum_Seed3D_HD is the full-resolution fal reference. Keep it separate from the skinned head. Use full-precision UVs and the authored normals and tangents at LOD 0. UV0 holds the 8K head material. UV1 carries the portrait, UV2 the registration mask and detail data, and UV3 the cheek sample. Vertex color encodes surface and transition parameters. On moving hardware those same extra channels carry the drive vectors. Rebuilding UVs or discarding vertex colors breaks the appearance.

Both brow gauges and the linked gear trains use material animation. The lenses, valve lift and vent plumes share a time source. The mouth fitting is a speaker. F4 changes the equipped assembly instantly. The animated release and return are in the Blender scene and fitted GLB. Eyes and mouth are integrated into the fitted face. This edition has no independent blink or spoken performance track.

## First launch and texture loading

Use the editor game command in the launcher for the uncooked checkout. It waits for texture, skeletal mesh and shader compilation, uses the existing HandPreviewCache, and gives texture updates 192 MB of temporary memory in this process. The first launch can take longer. These flags apply to this launcher only.

Leave Never Stream enabled on T_OC_HD_Pigment, T_OC_HD_ORM and T_OC_Target in the OakumClock folder. The combined cost is about 149 MiB while the character is loaded. In a fresh 1920 × 1080 Ash Stairs portrait run, ListTextures showed 8192, 8192 and 4096 respectively at the first, middle and last sample. All 23 maps were at their maximum dimensions by the second sample. Check the resident size field in the list, as the imported source dimensions alone do not establish what was on screen.

The regulator material uses the FBX importer's V conversion. Read channels 1–3 directly as pairs of signed tangent-space coefficients in centimetres. Static vertices share some moving material slots. Their red and green drive codes are zero and their world position offset must stay zero. A second V flip tears the shell apart as the clock runs. Confirm this with both Hood and Base equipped while walking, then look again once the pressure cycle has advanced.

The proof was recorded using the editor's game mode in a local development checkout. The camera controls are development features. The launcher leaves test recording and fixed-timestep flags off for interactive play.

## Editing

The self-contained OakumClock.blend opens with the approved bare face. Scene Properties → Custom Properties contains Helmet and Lower piece. In rendered view check frames 1, 86, 267 and 383 with both options enabled. The action editor includes the standing, walking, sprinting, reach, examination and head-turn tests. Keep the skeletal bind matrices unchanged. The fitted GLB contains the helmet only, at its full-body bind position in metres. Keep its world transform when parenting to the head. Choose one of the pressurized idle and release clips.
