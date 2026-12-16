param([switch]$Verify,[ValidatePattern('^[A-Za-z][A-Za-z0-9_]{1,39}$')][string[]]$Role)
$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot
$ue=if ($env:UE_ROOT) { $env:UE_ROOT } else { 'C:\Program Files\Epic Games\UE_5.9' }
$exe=Join-Path $ue 'Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
$log=Join-Path $root $(if($Verify){'Saved\Logs\CastCheck.log'}else{'Saved\Logs\CastImport.log'})
$flags=if($Verify){@('-AllowCommandletRendering','-d3d12','-RenderOffscreen','-VerifyCast')}else{@('-nullrhi')}
$flags=@($flags)
if($Role){$flags+=('-CastRoles='+($Role -join ','))}
& $exe "$root\Torrid.uproject" -run=pythonscript "-script=$root\Tools\import_cast.py" @flags -asynctexturecompilation=0 -asyncstaticmeshcompilation=0 -asyncskeletalmeshcompilation=0 "-ini:Engine:[SystemSettings]:Interchange.FeatureFlags.Import.FBX=0" -unattended -NoP4 -NoSplash -NoSound "-abslog=$log" -stdout -FullStdOutLogOutput | Select-String 'CAST_PASS|CAST_OK|LogPython: Error|Critical error|LogMaterial: Error|Commandlet execution' | ForEach-Object {$_.Line.Substring(0,[math]::Min(230,$_.Line.Length))}
if($LASTEXITCODE -or !(Select-String -LiteralPath $log -Pattern "CAST_OK" -Quiet)) {throw "See $log"}
