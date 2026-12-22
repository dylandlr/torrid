# Import the Atelier hand clips onto a player edition. .\Tools\ImportAtelier.ps1 [-Edition Oakum] [-Takes Sef,Mara]
param([string]$Edition='Oakum',[string]$Takes='Sef,Mara')
$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot
$ue=if ($env:UE_ROOT) { $env:UE_ROOT } else { 'C:\Program Files\Epic Games\UE_5.9' }
$exe=Join-Path $ue 'Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
$log=Join-Path $root "Saved\Logs\AtelierImport_$Edition.log"
$env:TORRID_PLAYER=$Edition;$env:TORRID_ATELIER_TAKES=$Takes
& $exe "$root\Torrid.uproject" -run=pythonscript "-script=$root\Tools\import_atelier.py" -nullrhi -DisablePlugins=ModelContextProtocol '-DDC=(InstalledEnginePak,ZenLocal(ReadOnly=true),Local)' "-LocalDataCachePath=$root\Saved\HandPreviewCache" "-ini:Engine:[SystemSettings]:Interchange.FeatureFlags.Import.FBX=0" -unattended -NoP4 -NoSplash -NoSound "-abslog=$log" -stdout -FullStdOutLogOutput | Select-String 'LogPython: .*ATELIER|LogPython: Error|Critical error'
if($LASTEXITCODE -or !(Select-String -LiteralPath $log -Pattern "ATELIER_OK" -Quiet)) {throw "See $log"}
