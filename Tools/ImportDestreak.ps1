# Swap Brine skin base for the destreaked map. .\Tools\ImportDestreak.ps1
param()
$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot
$ue=if ($env:UE_ROOT) { $env:UE_ROOT } else { 'C:\Program Files\Epic Games\UE_5.9' }
$exe=Join-Path $ue 'Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
$log=Join-Path $root "Saved\Logs\DestreakImport.log"
& $exe "$root\Torrid.uproject" -run=pythonscript "-script=$root\Tools\import_destreak.py" -nullrhi -DisablePlugins=ModelContextProtocol '-DDC=(InstalledEnginePak,ZenLocal(ReadOnly=true),Local)' "-LocalDataCachePath=$root\Saved\HandPreviewCache" -unattended -NoP4 -NoSplash -NoSound "-abslog=$log" -stdout -FullStdOutLogOutput | Select-String 'LogPython: .*DESTREAK|LogPython: Error|Error:|Critical error|Commandlet execution'
if($LASTEXITCODE -or !(Select-String -LiteralPath $log -Pattern "DESTREAK_OK" -Quiet)) {throw "See $log"}
