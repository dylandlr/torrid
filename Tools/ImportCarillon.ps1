param([switch]$Verify)
$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot
$ue=if ($env:UE_ROOT) { $env:UE_ROOT } else { 'C:\Program Files\Epic Games\UE_5.9' }
$exe=Join-Path $ue 'Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
$log=Join-Path $root $(if($Verify){'Saved\Logs\CarillonCheck.log'}else{'Saved\Logs\CarillonImport.log'})
$flags=if($Verify){@('-AllowCommandletRendering','-d3d12','-RenderOffscreen','-CheckCarillon')}else{@('-nullrhi')}
$flags=@($flags)
& $exe "$root\Torrid.uproject" -run=pythonscript "-script=$root\Tools\import_carillon.py" @flags -asynctexturecompilation=0 -asyncstaticmeshcompilation=0 -asyncskeletalmeshcompilation=0 "-ini:Engine:[SystemSettings]:Interchange.FeatureFlags.Import.FBX=0" -unattended -NoP4 -NoSplash -NoSound "-abslog=$log" -stdout -FullStdOutLogOutput | Select-String 'CARILLON_BONES|CARILLON_OK|LogPython: Error|Critical error|LogMaterial: Error|Commandlet execution' | ForEach-Object {$_.Line.Substring(0,[math]::Min(230,$_.Line.Length))}
if($LASTEXITCODE -or !(Select-String -LiteralPath $log -Pattern "CARILLON_OK" -Quiet)) {throw "See $log"}
