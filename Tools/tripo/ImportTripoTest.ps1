$ErrorActionPreference='Stop'
$root=Split-Path (Split-Path $PSScriptRoot)
$ue=if ($env:UE_ROOT) { $env:UE_ROOT } else { 'C:\Program Files\Epic Games\UE_5.9' }
$exe=Join-Path $ue 'Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
$log=Join-Path $root 'Saved\Logs\TripoImport.log'
& $exe "$root\Torrid.uproject" -run=pythonscript "-script=$root\Tools\tripo\import_tripo_ue.py" -AllowCommandletRendering -d3d12 -RenderOffscreen -asynctexturecompilation=0 -asyncstaticmeshcompilation=0 "-ini:Engine:[SystemSettings]:Interchange.FeatureFlags.Import.FBX=0" -unattended -NoP4 -NoSplash -NoSound "-abslog=$log" -stdout -FullStdOutLogOutput | Select-String 'TRIPO_|LogPython: Error|Critical error|Commandlet execution' | ForEach-Object {$_.Line.Substring(0,[math]::Min(400,$_.Line.Length))}
# The meshopt GLB is expected to log an Interchange error (unsupported extension), so the editor exits
# non-zero; success is the TRIPO_UE_OK marker.
if(!(Select-String -LiteralPath $log -Pattern "TRIPO_UE_OK" -Quiet)) {throw "See $log"}
Select-String -LiteralPath $log -Pattern 'LogInit: Display: Log\w+: (Error|Warning)' | ForEach-Object {$_.Line.Substring(0,[math]::Min(300,$_.Line.Length))}
