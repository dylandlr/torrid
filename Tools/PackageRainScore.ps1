# Side-by-side Development package. Use the regular game and profile layout.
param([switch]$SkipBuild, [switch]$SkipCook)
$ErrorActionPreference = 'Stop'
$Root = Split-Path $PSScriptRoot
$Engine = if ($env:UE_ROOT) { $env:UE_ROOT } else { 'C:\Program Files\Epic Games\UE_5.9' }
if (Test-Path "$Root\.deps\AutoSDK") { $env:UE_SDKS_ROOT = "$Root\.deps\AutoSDK" }
$Destination = "$Root\Builds\RainScore\Windows"
$Bank = "$Root\Content\AudioSource\Orchestra"
if (!(Test-Path "$Bank\RainScore.bank") -or !(Test-Path "$Bank\Credits.txt")) {
    throw 'Install the RainScore runtime archive or run Tools/rain_bank.py before packaging.'
}
if (Test-Path "$Destination\Torrid\Saved\SaveGames") {
    throw 'This package has player saves. Pick a fresh staging directory before rebuilding.'
}
$Build = if ($SkipBuild) { '-skipbuild' } else { '-build' }
$Cook = if ($SkipCook) { '-skipcook' } else { '-cook' }
& "$Engine\Engine\Build\BatchFiles\RunUAT.bat" BuildCookRun "-project=$Root\Torrid.uproject" -nop4 -unattended -utf8output -installed -nocompileeditor -skipbuildeditor -platform=Win64 -clientconfig=Development $Build $Cook -map=/Engine/Maps/Entry -stage "-stagingdirectory=$Root\Builds\RainScore" -pak -iostore -compressed -nodebuginfo -nocompile -NoSign -NoXGE
if ($LASTEXITCODE) { exit $LASTEXITCODE }
$Manifest = "$Destination\Manifest_UFSFiles_Win64.txt"
foreach ($Asset in 'RainScore.bank','Credits.txt') {
    if (!(Select-String -LiteralPath $Manifest -SimpleMatch "Torrid/Content/AudioSource/Orchestra/$Asset" -Quiet)) {
        throw "The game package is missing $Asset"
    }
}
Copy-Item -LiteralPath "$Bank\Credits.txt" -Destination "$Destination\Music credits.txt"
Write-Output "Score and credits staged in $Destination"
