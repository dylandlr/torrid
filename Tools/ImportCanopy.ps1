param([switch]$Verify,[switch]$Main)
$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot
$ue=if ($env:UE_ROOT) { $env:UE_ROOT } else { 'C:\Program Files\Epic Games\UE_5.9' }
$exe=Join-Path $ue 'Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
$log=Join-Path $root $(if($Verify){'Saved\Logs\CanopyCheck.log'}else{'Saved\Logs\CanopyImport.log'})
$flags=if($Verify){@('-AllowCommandletRendering','-d3d12','-RenderOffscreen','-CheckPlate','-NoTextureStreaming','-DDC=(InstalledEnginePak,ZenLocal(ReadOnly=true),Local)',"-LocalDataCachePath=$root\Saved\HandPreviewCache",'-ini:Engine:[DevOptions.Shaders]:bAllowAsynchronousShaderCompiling=False')}else{@('-nullrhi')}
$flags=@($flags)
$game=if($Main){"$root\Torrid.uproject"}else{"$root\Saved\Studio\Opal\Preview\Torrid.uproject"}
& $exe $game -DisablePlugins=ModelContextProtocol -run=pythonscript "-script=$root\Tools\import_canopy.py" @flags -asynctexturecompilation=0 -asyncstaticmeshcompilation=0 "-ini:Engine:[SystemSettings]:Interchange.FeatureFlags.Import.FBX=0" -unattended -NoP4 -NoSplash -NoSound "-abslog=$log" -stdout -FullStdOutLogOutput | Select-String 'SUN_CLOTH|LogPython: Error|Critical error|LogMaterial: Error|Commandlet execution' | ForEach-Object {$_.Line.Substring(0,[math]::Min(230,$_.Line.Length))}
if($LASTEXITCODE -or !(Select-String -LiteralPath $log -Pattern "SUN_CLOTH_OK" -Quiet)) {throw "See $log"}
