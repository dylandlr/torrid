# Make the collar leather with unstretched grain in Plugins/OakumClockHelmet. .\Tools\ImportCollarGrain.ps1
# Needs the `unreal` claim and no other Unreal of ours running. Reads the game's own collar material and never changes it.
$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot
$ue=if ($env:UE_ROOT) { $env:UE_ROOT } else { 'C:\Program Files\Epic Games\UE_5.9' }
$exe=Join-Path $ue 'Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
$log=Join-Path $root 'Saved\Logs\CollarGrain.log'
New-Item -ItemType Directory -Force (Split-Path $log) | Out-Null
$env:TORRID_ROOT=$root
& $exe "$root\Torrid.uproject" -run=pythonscript "-script=$root\Tools\collar_grain.py" -AllowCommandletRendering -asynctexturecompilation=0 -asyncskeletalmeshcompilation=0 '-ini:Engine:[SystemSettings]:Interchange.FeatureFlags.Import.FBX=0' -Unattended -NoSplash -NoP4 -DisablePlugins=ModelContextProtocol '-DDC=(InstalledEnginePak,ZenLocal(ReadOnly=true),Local)' "-LocalDataCachePath=$root\Saved\HandPreviewCache" "-abslog=$log"
if($LASTEXITCODE -or !(Select-String -LiteralPath $log -Pattern 'COLLARGRAIN OK' -Quiet)) { Select-String -LiteralPath $log -Pattern 'COLLARGRAIN' | ForEach-Object Line; throw "See $log" }
Select-String -LiteralPath $log -Pattern 'COLLARGRAIN' | ForEach-Object Line
