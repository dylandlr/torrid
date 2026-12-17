param([switch]$SkipBuild, [switch]$SkipCook,[ValidateSet('Inlay','Oriel','Velum','Relay','Nacre','Tessera','Glint','Folio','Lapis','Gesso','Carillon','Spindle','Docket','Westgate','Chimes')][string]$Edition='Inlay')
$ErrorActionPreference = "Stop"
$Root = Split-Path $PSScriptRoot
$Engine = if ($env:UE_ROOT) { $env:UE_ROOT } else { 'C:\Program Files\Epic Games\UE_5.9' }
if(Test-Path "$Root\.deps\AutoSDK") { $env:UE_SDKS_ROOT = "$Root\.deps\AutoSDK" }
$Build = if($SkipBuild) { "-skipbuild" } else { "-build" }
$Cook = if($SkipCook) { "-skipcook" } else { "-cook" }
# Only stage into this edition. Keep the existing Greater Vey installation intact.
$destination=Join-Path $Root "Builds\$Edition\Windows"
if ((Test-Path -LiteralPath $destination) -and (Get-ChildItem -LiteralPath $destination -Force | Select-Object -First 1)) {throw "$Edition is already staged. Use a fresh destination."}
& "$Engine\Engine\Build\BatchFiles\RunUAT.bat" BuildCookRun "-project=$Root\Torrid.uproject" -nop4 -unattended -utf8output -installed -nocompileeditor -skipbuildeditor -platform=Win64 -clientconfig=Development $Build $Cook -map=/Engine/Maps/Entry -stage "-stagingdirectory=$Root\Builds\$Edition" -pak -iostore -nodebuginfo -nocompile -NoSign -NoXGE
if($LASTEXITCODE){exit $LASTEXITCODE}
Copy-Item -LiteralPath "$Root\Tools\Play Ochre Brine.cmd" -Destination "$destination\Play Brine.cmd"
Copy-Item -LiteralPath "$Root\Tools\Play Ochre Marl.cmd" -Destination "$destination\Play Marl.cmd"
Copy-Item -LiteralPath "$Root\Tools\Play Ochre Brine 4K.cmd" -Destination "$destination\Play Brine 4K.cmd"
Copy-Item -LiteralPath "$Root\Tools\Play Ochre Marl 4K.cmd" -Destination "$destination\Play Marl 4K.cmd"
Copy-Item -LiteralPath "$Root\Docs\Ochre.txt" -Destination "$destination\Controls.txt"
if($Edition -in 'Carillon','Spindle','Docket','Westgate','Chimes'){
    Copy-Item -LiteralPath "$Root/Tools/Visit Carillon.cmd" -Destination "$destination/Visit Carillon.cmd"
}
if($Edition -in 'Spindle','Docket','Westgate','Chimes'){
    Copy-Item -LiteralPath "$Root/Tools/Visit Spindle.cmd" -Destination "$destination/Visit Spindle.cmd"
}
exit 0
