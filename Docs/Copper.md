# The Copper Works  /  Greater Vey

Open [the comparison](Copper.html) with the archive folders together. Each study opens on a Windows gameplay capture. Compare the fal plate with a Cycles render of the isolated casting, then check the same shapes and materials in the district. The [18-second film](../Previews/Copper/Copper.mp4) uses moving review cameras in the packaged game. The soundtrack uses the game's music, ambience and timed effects.

## What to look for

* **Kettle Mile** · A gilded sun marks the paired [water board and dispenser](../Previews/Copper/Frontage.png). The metalwork changes with the local tram builders. In the game, stand in front of the green body, look toward the handle and press G or controller X. The stopcock turns and water runs into the bowl.
* **Shop counter** · Look across [Mira’s counter](../Previews/Copper/Shop.png) for the red register. Face the keys and press G or X. The money drawer slides toward you. Neither interaction changes inventory or funds.
* **Street** · Use F or D-pad up on a road or next to a parked cab. Steer with A and D. W drives forward, S reverses, Space brakes and F parks. Look at the offset crank pins and the piston travel. The small wheels turn faster than the large ones over the same distance.

## What is in the studio files

| Casting | Blender | GLB | Depth × width × height, cm | Unreal triangles |
|---|---|---|---|---:|
| Coach body | [Scene](../Art/Copper/Studio/Coach.blend) | [Model](../Art/Copper/Studio/Coach.glb) | 262 × 143 × 158 | 50,000 |
| Sun grille | [Scene](../Art/Copper/Studio/Ornament.blend) | [Model](../Art/Copper/Studio/Ornament.glb) | 16.2 × 90 × 90 | 50,000 |
| Street font | [Scene](../Art/Copper/Studio/Font.blend) | [Model](../Art/Copper/Studio/Font.glb) | 53 × 62 × 158 | 49,997 |
| Register | [Scene](../Art/Copper/Studio/Registry.blend) | [Model](../Art/Copper/Studio/Registry.glb) | 40 × 50 × 48 | 50,000 |

The packaged game builds the moving mechanisms, lighting, chassis and joinery at runtime. The studio downloads contain the static castings with metric pivots. The mechanical animations use geometry and kinematic links in Unreal. The fountain stream is a short animated mesh. The rear and hidden surfaces were inferred from single views.

The plate and fal 3D sources each start at 2048 pixels square. Visible details are registered onto the nearest surface in UV space. Separate 4096-pixel bakes carry colour, tangent normals and packed roughness and metallic channels. This process adds relief and retains the generator’s off-axis material detail. It cannot recover every edge from a single photograph. Unreal uses BC7 colour, BC5 normals with green inverted during import and a linear mask texture. The three degenerate triangles removed for Unreal belong to the fountain. The editor checks the entire tangent stream and 80 sampled positions, normals and UV pairs per casting. The archive verifier compares the three embedded GLB images byte for byte with the PNGs used for the Unreal import.

The work covers four reusable castings, six regional building traditions, fitted interiors and a drivable vehicle family. Standard wall modules, distant vehicles, props and people throughout the city still vary in fidelity.
## Editor and packaged game

The comparison used fixed time steps with the same cameras at 1920 × 1080. Each number below is the average absolute difference over red, green and blue channels in the central 1200 × 720 pixels on a 0–255 scale. The project flags a shot at 8. A low number indicates consistent delivery through Unreal’s Windows cook. The plate and Blender comparisons use different camera projections and light rigs and are judged visually.

| Shot | Mean absolute channel difference |
|---|---:|
| Street wall | 3.193 |
| Grille | 2.930 |
| Fountain | 0.046 |
| Shop | 0.370 |
| Register | 0.210 |
| Steam cab | 0.482 |

The coach uses 31,696 additional runtime triangles for its frame and running gear. The crank follows the pin’s actual wheel transform through the dead centres. Its test covers 177 poses, independent turning speeds, forward and reverse motion, braking, parking and getting back in.
