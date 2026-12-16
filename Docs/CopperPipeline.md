# Copper production notes

The current batch uses the four local PNGs and GLBs in `Art/Copper`. The receipt file there records the fal references, requests, versions and unit estimates. No generation call is needed to rebuild from those files. The four 2048-square references came from google/nano-banana-3. The four bodies came from fal-ai/hyper3d/rodin/v2.5. All plate registration, material work, articulation, set dressing and capture run locally.

## Rebuilding from the project root

Run the artist steps with the project's Works bake environment and Blender 5.3. The approved camera fits and 640-square landmark pairs are stored in `Tools/copper_finish.py`. Its optional `--align --solve` writes candidate fits for inspection and cannot overwrite the approved camera constants.

```powershell
$blender = 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe'
python -B Tools/copper_finish.py --align
python -B Tools/copper_finish.py
python -B Tools/copper_alloy.py
& $blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P Tools/copper_export.py
& $blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P Tools/copper_studio.py
& .\Tools\ImportCopper.ps1
& .\Tools\ImportCopper.ps1 -Verify
python -B Tools/copper_review.py --assets
```

Use a new asset revision when the hash of a GLB or atlas changes. Unreal’s verified receipt binds the previous revision. The static-mesh editor readback needs D3D12. Editor warnings about CPU access concern that inspection. The player uses static mesh components and builds the moving parts separately.

For the scout LODs, use the existing full-size flight assets as input to `Tools/copper_scouts.py` in Blender and run `Tools/ImportScouts.ps1` and its `-Verify` pass. The full meshes stay on the first pair. The small wings keep their original local pivots.

## Testing a new revision

Build Torrid and TorridEditor, then stage with `Tools/PackageAsh.ps1 -SkipBuild`. The capture tests use dedicated user directories. Start with the Windows frames and compare the editor at the same revision. Review the six views before publishing a new reel.

```powershell
python -B Tools/test_halls.py --standalone Builds/AshStairs/Windows
python -B Tools/test_coach.py --publish
python -B Tools/test_copper.py --publish
python -B Tools/test_copper.py --editor
python -B Tools/test_copper.py --film --publish
python -B Tools/city_budget.py --strict
python -B Tools/copper_review.py --pack
```

For another district, choose the supporting structures and the moving clearances before buying a model. The cab plate deliberately leaves out wheels and chassis. The grille and tap fit a street module with space to approach either side. Preserve the previous UV set, keep a fixed scale and pivot, and recheck visibility and clearance after the Windows cook. A plate can resolve details only where the front surface is visible. Unseen faces still require a turntable inspection.
