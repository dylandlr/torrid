param([switch]$Verify,[ValidateSet('Nacre','Thenar')][string]$Hand='Nacre')
$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot
$env:TORRID_PALM=$Hand
$tag=$Hand.ToUpper()
$ue=if ($env:UE_ROOT) { $env:UE_ROOT } else { 'C:\Program Files\Epic Games\UE_5.9' }
$exe=Join-Path $ue 'Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
$log=Join-Path $root $(if($Verify){"Saved\Logs\${Hand}Check.log"}else{"Saved\Logs\${Hand}Import.log"})
$flags=if($Verify){@('-AllowCommandletRendering','-d3d12','-RenderOffscreen','-CheckNacre')}else{@('-nullrhi')}
$flags=@($flags)
& $exe "$root\Torrid.uproject" -run=pythonscript "-script=$root\Tools\import_nacre.py" @flags -asynctexturecompilation=0 -asyncstaticmeshcompilation=0 -asyncskeletalmeshcompilation=0 "-ini:Engine:[SystemSettings]:Interchange.FeatureFlags.Import.FBX=0" -unattended -NoP4 -NoSplash -NoSound "-abslog=$log" -stdout -FullStdOutLogOutput | Select-String "${tag}_LOD|${tag}_OK|LogPython: Error|Critical error|LogMaterial: Error|Commandlet execution" | ForEach-Object {$_.Line.Substring(0,[math]::Min(230,$_.Line.Length))}
if($LASTEXITCODE -or !(Select-String -LiteralPath $log -Pattern "${tag}_OK" -Quiet)) {throw "See $log"}
