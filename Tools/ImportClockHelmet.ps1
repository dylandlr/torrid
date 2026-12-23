# Import the clockwork helmet into Plugins/OakumClockHelmet (content-only plugin, /OakumClockHelmet/). .\Tools\ImportClockHelmet.ps1 [-Build e10|e11|e13]
# Needs: Saved\OakumHelmet\game_e9\ (12 files; e10 and e11 add game_e10\ or game_e11\ with 3 FBX files and reuse the e9 textures; e13 reads Art\OakumHelmet\game_e12 and game_e13 for its new files), the `unreal` claim on the collab board, no other Unreal of ours running.
param([ValidateSet('e9','e10','e11','e13')][string]$Build='e9')
$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot
$ue=if ($env:UE_ROOT) { $env:UE_ROOT } else { 'C:\Program Files\Epic Games\UE_5.9' }
$exe=Join-Path $ue 'Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
$log=Join-Path $root 'Saved\Logs\ClockHelmetImport.log'
New-Item -ItemType Directory -Force (Split-Path $log) | Out-Null
$env:TORRID_ROOT=$root
$env:TORRID_HELMET_BUILD=$Build
& $exe "$root\Torrid.uproject" -run=pythonscript "-script=$root\Tools\import_clock_helmet.py" -AllowCommandletRendering -asynctexturecompilation=0 -asyncskeletalmeshcompilation=0 '-ini:Engine:[SystemSettings]:Interchange.FeatureFlags.Import.FBX=0' -Unattended -NoSplash -NoP4 -DisablePlugins=ModelContextProtocol '-DDC=(InstalledEnginePak,ZenLocal(ReadOnly=true),Local)' "-LocalDataCachePath=$root\Saved\HandPreviewCache" "-abslog=$log"
if($LASTEXITCODE -or !(Select-String -LiteralPath $log -Pattern 'CLOCKHELMET_OK' -Quiet)) { Select-String -LiteralPath $log -Pattern 'CLOCKHELMET' | ForEach-Object Line; throw "See $log" }
Select-String -LiteralPath $log -Pattern 'CLOCKHELMET' | ForEach-Object Line
