param([switch]$SkipBuild, [switch]$SkipCook)
$ErrorActionPreference = "Stop"
$Root = Split-Path $PSScriptRoot
$Engine = if ($env:UE_ROOT) { $env:UE_ROOT } else { 'C:\Program Files\Epic Games\UE_5.9' }
if(Test-Path "$Root\.deps\AutoSDK") { $env:UE_SDKS_ROOT = "$Root\.deps\AutoSDK" }
$Build = if($SkipBuild) { "-skipbuild" } else { "-build" }
$Cook = if($SkipCook) { "-skipcook" } else { "-cook" }
# Only stage into this edition. Keep the existing Greater Vey installation intact.
$destination=Join-Path $Root 'Builds\Rigger\Windows'
if (Test-Path (Join-Path $destination 'Torrid\Saved\SaveGames')) {throw 'A player save exists in this stage. Use a fresh stage before packaging.'}
& "$Engine\Engine\Build\BatchFiles\RunUAT.bat" BuildCookRun "-project=$Root\Torrid.uproject" -nop4 -unattended -utf8output -installed -nocompileeditor -skipbuildeditor -platform=Win64 -clientconfig=Development $Build $Cook -map=/Engine/Maps/Entry -stage "-stagingdirectory=$Root\Builds\Rigger" -pak -iostore -nodebuginfo -nocompile -NoSign -NoXGE
if($LASTEXITCODE){exit $LASTEXITCODE}
Copy-Item -LiteralPath "$Root\Tools\Play Rigger.cmd" -Destination "$destination\Visit Ash Stairs.cmd"
Copy-Item -LiteralPath "$Root\Tools\Play Salt Runner.cmd" -Destination "$destination\Play Salt Runner.cmd"
Copy-Item -LiteralPath "$Root\Docs\AshStart.txt" -Destination "$destination\Visit.txt"
Copy-Item -LiteralPath "$Root\Tools\Explore Exchange.cmd" -Destination "$destination\Explore Exchange.cmd"
exit 0
