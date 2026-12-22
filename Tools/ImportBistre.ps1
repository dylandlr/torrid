$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot
$ue=if ($env:UE_ROOT) { $env:UE_ROOT } else { 'C:\Program Files\Epic Games\UE_5.9' }
$exe=Join-Path $ue 'Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
$log=Join-Path $root 'Saved\Logs\BistreImport.log'
& $exe "$root\Torrid.uproject" -run=pythonscript "-script=$root\Tools\import_bistre.py" -nullrhi '-DDC=(InstalledEnginePak,ZenLocal(ReadOnly=true),Local)' "-LocalDataCachePath=$root\Saved\HandPreviewCache" -asynctexturecompilation=0 -asyncskeletalmeshcompilation=0 "-ini:Engine:[SystemSettings]:Interchange.FeatureFlags.Import.FBX=0" -unattended -NoP4 -NoSplash -NoSound "-abslog=$log" -stdout -FullStdOutLogOutput | Select-String 'LogPython: .*BISTRE_|LogPython: Error|Critical error|Commandlet execution'
if($LASTEXITCODE -or !(Select-String -LiteralPath $log -Pattern "BISTRE_OK" -Quiet)) {throw "See $log"}
