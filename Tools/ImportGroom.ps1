# Import a hair-pipeline Groom.abc with crown simulation. .\Tools\ImportGroom.ps1 -Edition Brine [-Head SK_Rigger_Bistre]
param([string]$Edition='Brine',[string]$Head='SK_Rigger_Bistre')
$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot
$ue=if ($env:UE_ROOT) { $env:UE_ROOT } else { 'C:\Program Files\Epic Games\UE_5.9' }
$exe=Join-Path $ue 'Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
$log=Join-Path $root "Saved\Logs\GroomImport_$Edition.log"
$env:TORRID_GROOM_EDITION=$Edition;$env:TORRID_GROOM_HEAD=$Head
& $exe "$root\Torrid.uproject" -run=pythonscript "-script=$root\Tools\import_groom.py" -nullrhi -DisablePlugins=ModelContextProtocol '-DDC=(InstalledEnginePak,ZenLocal(ReadOnly=true),Local)' "-LocalDataCachePath=$root\Saved\HandPreviewCache" -unattended -NoP4 -NoSplash -NoSound "-abslog=$log" -stdout -FullStdOutLogOutput | Select-String 'LogPython: .*GROOM|LogPython: Error|Error:|Critical error|Commandlet execution'
if($LASTEXITCODE -or !(Select-String -LiteralPath $log -Pattern "GROOM_OK" -Quiet)) {throw "See $log"}
