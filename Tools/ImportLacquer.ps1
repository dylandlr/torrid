param([switch]$Verify,[ValidateSet('BlackLacquer','Capstan','Mended','Heron','Reeds','Crescent','Tide')][string]$Gun='BlackLacquer')
$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot
$ue=if ($env:UE_ROOT) { $env:UE_ROOT } else { 'C:\Program Files\Epic Games\UE_5.9' }
$exe=Join-Path $ue 'Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
$log=Join-Path $root $(if($Verify){"Saved\Logs\${Gun}Check.log"}else{"Saved\Logs\${Gun}Import.log"})
$flags=@(if($Verify){@('-AllowCommandletRendering','-d3d12','-RenderOffscreen','-VerifyLacquer')}else{'-nullrhi'})
if($Gun -eq 'Capstan'){$flags+='-CapstanGun'}; if($Gun -notin 'BlackLacquer','Capstan'){$flags+="-${Gun}Blade"}
& $exe "$root\Torrid.uproject" -run=pythonscript "-script=$root\Tools\import_lacquer.py" @flags '-DDC=(InstalledEnginePak,ZenLocal(ReadOnly=true),Local)' "-LocalDataCachePath=$root\Saved\HandPreviewCache" -asynctexturecompilation=0 -asyncskeletalmeshcompilation=0 "-ini:Engine:[SystemSettings]:Interchange.FeatureFlags.Import.FBX=0" -unattended -NoP4 -NoSplash -NoSound "-abslog=$log" -stdout -FullStdOutLogOutput | Select-String 'LogPython: .*LACQUER_|LogPython: Error|Critical error|LogMaterial: Error|Commandlet execution'
if($LASTEXITCODE -or !(Select-String -LiteralPath $log -Pattern "LACQUER_OK" -Quiet)) {throw "See $log"}
