param([switch]$Verify,[switch]$UpgradeSkin)
$scriptName=if($UpgradeSkin){'upgrade_player_skin.py'}else{'import_player.py'}
$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot
$ue=if ($env:UE_ROOT) { $env:UE_ROOT } else { 'C:\Program Files\Epic Games\UE_5.9' }
$exe=Join-Path $ue 'Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
$log=Join-Path $root $(if($Verify){'Saved\Logs\RiggerCheck.log'}else{'Saved\Logs\RiggerImport.log'})
$flags=if($Verify){@('-AllowCommandletRendering','-d3d12','-RenderOffscreen','-CheckArms')}else{@('-nullrhi')}
if ((Get-PSDrive (Get-Item $root).PSDrive.Name).Free -lt 575MB) { throw 'Need room for local editor scratch files.' }
& $exe "$root\Torrid.uproject" -run=pythonscript "-script=$root\Tools\$scriptName" @flags '-DDC=(InstalledEnginePak,ZenLocal(ReadOnly=true),Local)' "-LocalDataCachePath=$root\Saved\HandPreviewCache" -asynctexturecompilation=0 -asyncskeletalmeshcompilation=0 "-ini:Engine:[SystemSettings]:Interchange.FeatureFlags.Import.FBX=0" -unattended -NoP4 -NoSplash -NoSound "-abslog=$log" -stdout -FullStdOutLogOutput | Select-String 'LogPython: .*RIGGER_|LogPython: Error|Critical error|LogMaterial: Error|Commandlet execution'
if($LASTEXITCODE -or !(Select-String -LiteralPath $log -Pattern "RIGGER_OK" -Quiet)) {throw "See $log"}
