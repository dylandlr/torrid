param([switch]$SkipBuild, [switch]$SkipCook)
$ErrorActionPreference = "Stop"
$Root = Split-Path $PSScriptRoot
$Engine = if ($env:UE_ROOT) { $env:UE_ROOT } else { 'C:\Program Files\Epic Games\UE_5.9' }
if(Test-Path "$Root\.deps\AutoSDK") { $env:UE_SDKS_ROOT = "$Root\.deps\AutoSDK" }
$Build = if($SkipBuild) { "-skipbuild" } else { "-build" }
$Cook = if($SkipCook) { "-skipcook" } else { "-cook" }
# Only stage into this edition. Keep the existing Greater Vey installation intact.
$destination=Join-Path $Root 'Builds\Sienna\Windows'
if (Test-Path (Join-Path $destination 'Torrid\Saved\SaveGames')) {throw 'A player save exists in this stage. Use a fresh stage before packaging.'}
& "$Engine\Engine\Build\BatchFiles\RunUAT.bat" BuildCookRun "-project=$Root\Torrid.uproject" -nop4 -unattended -utf8output -installed -nocompileeditor -skipbuildeditor -platform=Win64 -clientconfig=Development $Build $Cook -map=/Engine/Maps/Entry -stage "-stagingdirectory=$Root\Builds\Sienna" -pak -iostore -nodebuginfo -nocompile -NoSign -NoXGE
if($LASTEXITCODE){exit $LASTEXITCODE}
Copy-Item -LiteralPath "$Root\Tools\Play Sienna Brine.cmd" -Destination "$destination\Play Brine.cmd"
Copy-Item -LiteralPath "$Root\Tools\Play Sienna Marl.cmd" -Destination "$destination\Play Marl.cmd"
Copy-Item -LiteralPath "$Root\Tools\Play Sienna Brine 4K.cmd" -Destination "$destination\Play Brine 4K.cmd"
Copy-Item -LiteralPath "$Root\Tools\Play Sienna Marl 4K.cmd" -Destination "$destination\Play Marl 4K.cmd"
Copy-Item -LiteralPath "$Root\Docs\Sienna.txt" -Destination "$destination\Controls.txt"
exit 0
