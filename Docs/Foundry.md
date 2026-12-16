# Greater Vey | Working automata

The four source plates in Art/Service correspond in order to Dew, Sweep, Porter and Mole. The GLBs beside them are the original one-piece castings. Keep those inputs separate from Art/Service/Rigged, which contains the new editable scenes and interchange files. [Open the comparison](Foundry.html) after generating the film.

## Motion

| Machine | Input and output teeth | What moves |
| --- | --- | --- |
| Dew | 20 and 20 | Three neck bearings and both wing mantles |
| Sweep | 27 and 18 | Visor, paired optics and scoop |
| Porter | 18 and 36 | Head and two swinging panniers |
| Mole | 36 and 18 | Two angled stopcocks and two sights |

Select the winding shaft in Blender. The Phase property is in radians and runs from zero to four pi over four seconds. Every driven part reads this property. For a still pose, mute the phase driver and adjust the value, or scrub the timeline. The render loop covers frames 0 through 239 at 60 fps. The last sample at frame 240 repeats the starting pose. Hide the first collection named Casing to see the cassette. Its camera switch controls render visibility.

Each machine contains two toothed wheels, a slotted rocker, a connecting rod, a crosshead and a spring. The crank pin determines the rod angle and piston travel. The rocker follows the input pin. The spring changes length between its seats. Four mounting posts follow the back wall of each specific casting. The upper-level exterior movements use separate periodic laws on the same shaft. They do not model the entire transmission to each joint.

The game motor integrates shaft speed and a normalized charge state at steps of at most 1/240 s, using separate speed targets, cyclic loading and work demand. It samples the baked local transforms and interpolates them for rendering. No rigid body collision solver powers the teeth. A remote machine uses the original painted body until the player is within 16 m or requests inspection. Returning to the static body beyond 20 m prevents repeated switching at a single distance. The service chassis stays attached in street play. The inspection view isolates the machine above that chassis.

## Reproduce the art

The art project uses Blender 5.3 on Windows. Python needs NumPy, Pillow, OpenCV, SciPy and Numba. The workshop already has local bake dependencies under Saved/WorksBakePkgs. Run the following from the project root in PowerShell. Full rebuilding replaces generated outputs. Preserve any hand edits separately first.

```powershell
$blender = 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe'
python -B Tools/works_finish.py --verify
python -B Tools/check_rigged.py
& $blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P Tools/check_cassette.py --
& $blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P Tools/check_blender_import.py --
```

To regenerate the maps, run works_finish.py without --verify, followed by works_alloy.py. The first pass aligns landmarks and transfers source detail to visible UV islands. The second estimates dielectric, alloy and optical regions and preserves the original tangent normal under fine relief. The source plate is 2048 square. All three delivered texture channels are 4096 square, with upsampling outside the supported view. The projection is specific to these four plates.

```powershell
& $blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P Tools/works_rig.py -- --render
& $blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P Tools/works_inventory.py --
```

The export writes a local .train file under Content/Models/Works for each model, with positions in centimetres and 241 motion samples. The GLB stores the same animation as rigid node tracks. Each .blend packs its own material maps. Blender works in metres with the castings facing negative Y. The Unreal conversion exchanges X and Y and handles the normal map green channel at import.

## Game checks

Tools/ImportWorks.ps1 builds the Foundry materials. Run it with -Verify to check the twelve compiled map bindings. The shared material tool reuses existing Unreal texture assets by name. Reimport any changed source maps in Unreal before checking a later revision. The current texture files are under Art/Service/Alloy.

```powershell
.\Tools\ImportWorks.ps1 -Verify
python -B Tools/test_service.py --strict
python -B Tools/test_works.py
python -B Tools/test_works.py --film
python -B Tools/test_service.py --film
python -B Tools/pack_foundry.py
python -B Tools/city_budget.py --strict
python -B Tools/automata_review.py
```

These checks use the staged Windows game. Build and stage the game again after code or content changes. Check the staged captures for texture residency, reflection quality, framing and gaps at the joint liners. The archive test also exercises the inspection view after extraction. Run `python -B Tools/test_foundry.py` after that test. It compares the packed asset kit and the game logs with the export manifests. The CPU clearance test compares moving internal subassemblies and their clearances to the casing at discrete poses. It does not test every pair of overlapping shell liners or every intermediate instant. The city budget is an estimate of street geometry. Use the separate profile for frame times.
