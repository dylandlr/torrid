param([switch]$Verify,[switch]$Finish,[string]$Strength='')
$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot
$ue=if ($env:UE_ROOT) { $env:UE_ROOT } else { 'C:\Program Files\Epic Games\UE_5.9' }
$exe=Join-Path $ue 'Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
$log=Join-Path $root $(if($Verify){'Saved\Logs\DustCheck.log'}else{'Saved\Logs\DustImport.log'})
$flags=if($Verify){@('-AllowCommandletRendering','-d3d12','-RenderOffscreen','-CheckNative','-NoTextureStreaming','-DDC=(InstalledEnginePak,ZenLocal(ReadOnly=true),Local)',"-LocalDataCachePath=$root\Saved\HandPreviewCache",'-ini:Engine:[DevOptions.Shaders]:bAllowAsynchronousShaderCompiling=False')}else{@('-nullrhi')}
$flags=@($flags)
if($Finish){$flags+='-SiroccoFinish'}
if($Strength){$flags+="-WearStrength=$Strength"}
& $exe "$root\Torrid.uproject" -run=pythonscript "-script=$root\Tools\import_sirocco.py" @flags -asynctexturecompilation=0 -asyncstaticmeshcompilation=0 "-ini:Engine:[SystemSettings]:Interchange.FeatureFlags.Import.FBX=0" -unattended -NoP4 -NoSplash -NoSound "-abslog=$log" -stdout -FullStdOutLogOutput | Select-String 'SIROCCO|LogPython: Error|Critical error|LogMaterial: Error|Commandlet execution' | ForEach-Object {$_.Line.Substring(0,[math]::Min(230,$_.Line.Length))}
if($LASTEXITCODE -or !(Select-String -LiteralPath $log -Pattern "SIROCCO_OK" -Quiet)) {throw "See $log"}
