# Import the clockwork helmet e8 into Plugins/OakumClockHelmet (content-only plugin, /OakumClockHelmet/). .\Tools\ImportClockHelmet.ps1
# Needs: Saved\OakumHelmet\game_e8\ (12 files), the `unreal` claim on the collab board, no other Unreal of ours running.
$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot
$ue=if ($env:UE_ROOT) { $env:UE_ROOT } else { 'C:\Program Files\Epic Games\UE_5.9' }
$exe=Join-Path $ue 'Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
$log=Join-Path $root 'Saved\Logs\ClockHelmetImport.log'
New-Item -ItemType Directory -Force (Split-Path $log) | Out-Null
$env:TORRID_ROOT=$root
& $exe "$root\Torrid.uproject" -run=pythonscript "-script=$root\Tools\import_clock_helmet.py" -AllowCommandletRendering -asynctexturecompilation=0 -asyncskeletalmeshcompilation=0 '-ini:Engine:[SystemSettings]:Interchange.FeatureFlags.Import.FBX=0' -Unattended -NoSplash -NoP4 -DisablePlugins=ModelContextProtocol '-DDC=(InstalledEnginePak,ZenLocal(ReadOnly=true),Local)' "-LocalDataCachePath=$root\Saved\HandPreviewCache" "-abslog=$log"
if($LASTEXITCODE -or !(Select-String -LiteralPath $log -Pattern 'CLOCKHELMET_OK' -Quiet)) { Select-String -LiteralPath $log -Pattern 'CLOCKHELMET' | ForEach-Object Line; throw "See $log" }
Select-String -LiteralPath $log -Pattern 'CLOCKHELMET' | ForEach-Object Line
