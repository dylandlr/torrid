param([switch]$Verify)
$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot
$ue=if ($env:UE_ROOT) { $env:UE_ROOT } else { 'C:\Program Files\Epic Games\UE_5.9' }
$exe=Join-Path $ue 'Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
$log=Join-Path $root $(if($Verify){'Saved\Logs\WorkshopCheck.log'}else{'Saved\Logs\WorkshopImport.log'})
$flags=if($Verify){@('-AllowCommandletRendering','-d3d12','-RenderOffscreen','-CheckWorkshop')}else{@('-nullrhi')}
if ((Get-PSDrive (Get-Item $root).PSDrive.Name).Free -lt 720MB) { throw 'Less than 720 MB available for the editor.' }
& $exe "$root\Torrid.uproject" -run=pythonscript "-script=$root\Tools\import_drought.py" @flags -asynctexturecompilation=0 -unattended -NoP4 -NoSplash -NoSound "-abslog=$log" -stdout -FullStdOutLogOutput | Select-String 'TORRID_WORKSHOP|LogPython: Error|LogMaterial: Error|Critical error|out of disk|Commandlet execution'
if($LASTEXITCODE -or !(Select-String -LiteralPath $log -Pattern "TORRID_WORKSHOP_OK 6" -Quiet)) {throw "See $log"}
