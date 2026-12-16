param([switch]$SkipBuild, [switch]$SkipCook)
$ErrorActionPreference = "Stop"
$Root = Split-Path $PSScriptRoot
$Engine = if ($env:UE_ROOT) { $env:UE_ROOT } else { 'C:\Program Files\Epic Games\UE_5.9' }
if(Test-Path "$Root\.deps\AutoSDK") { $env:UE_SDKS_ROOT = "$Root\.deps\AutoSDK" }
$Build = if($SkipBuild) { "-skipbuild" } else { "-build" }
$Cook = if($SkipCook) { "-skipcook" } else { "-cook" }
# Only stage into this edition. Keep the existing Greater Vey installation intact.
$destination=Join-Path $Root 'Builds\Canopy\Windows'
if (Test-Path -LiteralPath $destination) {throw 'Preserve the existing stage. Choose an unused edition.'}
if ((Get-PSDrive C).Free -lt 10GB) {throw 'Check working space before staging.'}
if ($SkipCook) {throw 'The printed cloth material and sound archive require a fresh cook.'}
& "$Engine\Engine\Build\BatchFiles\RunUAT.bat" BuildCookRun "-project=$Root\Torrid.uproject" -nop4 -unattended -utf8output -installed -nocompileeditor -skipbuildeditor -platform=Win64 -clientconfig=Development $Build $Cook -map=/Engine/Maps/Entry -stage "-stagingdirectory=$Root\Builds\Canopy" -pak -iostore -nodebuginfo -nocompile -NoSign -NoXGE
if($LASTEXITCODE){exit $LASTEXITCODE}
Copy-Item -LiteralPath "$Root\Tools\Play Ochre Brine.cmd" -Destination "$destination\Play Brine.cmd"
Copy-Item -LiteralPath "$Root\Tools\Play Ochre Marl.cmd" -Destination "$destination\Play Marl.cmd"
Copy-Item -LiteralPath "$Root\Tools\Play Ochre Brine 4K.cmd" -Destination "$destination\Play Brine 4K.cmd"
Copy-Item -LiteralPath "$Root\Tools\Play Ochre Marl 4K.cmd" -Destination "$destination\Play Marl 4K.cmd"
Copy-Item -LiteralPath "$Root\Docs\Canopy.txt" -Destination "$destination\Controls.txt"
& "$Root\Tools\AddCanopyDetail.ps1"
& "$Root\Tools\AddCanopyFine.ps1"
exit 0
