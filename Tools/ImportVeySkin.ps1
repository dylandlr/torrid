param([switch]$Verify)
$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot
$ue=if ($env:UE_ROOT) { $env:UE_ROOT } else { 'C:\Program Files\Epic Games\UE_5.9' }
$exe=Join-Path $ue 'Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
# Never import through a link into another checkout.
foreach($d in 'Content','Content\Streets'){$i=Get-Item -LiteralPath (Join-Path $root $d) -Force -ErrorAction SilentlyContinue;if($i -and ($i.Attributes -band [IO.FileAttributes]::ReparsePoint)){throw "$d is a link to another checkout; make it a real folder first"}}
$log=Join-Path $root $(if($Verify){'Saved\Logs\VeySkinCheck.log'}else{'Saved\Logs\VeySkinImport.log'})
$flags=if($Verify){@('-AllowCommandletRendering','-d3d12','-RenderOffscreen','-CheckNative','-NoTextureStreaming','-DDC=(InstalledEnginePak,ZenLocal(ReadOnly=true),Local)',"-LocalDataCachePath=$root\Saved\HandPreviewCache",'-ini:Engine:[DevOptions.Shaders]:bAllowAsynchronousShaderCompiling=False')}else{@('-nullrhi')}
$flags=@($flags)
& $exe "$root\Torrid.uproject" -run=pythonscript "-script=$root\Tools\import_veyskin.py" @flags -asynctexturecompilation=0 -asyncstaticmeshcompilation=0 "-ini:Engine:[SystemSettings]:Interchange.FeatureFlags.Import.FBX=0" -unattended -NoP4 -NoSplash -NoSound "-abslog=$log" -stdout -FullStdOutLogOutput | Select-String 'VEYSKIN|LogPython: Error|Critical error|LogMaterial: Error|Commandlet execution' | ForEach-Object {$_.Line.Substring(0,[math]::Min(230,$_.Line.Length))}
if($LASTEXITCODE -or !(Select-String -LiteralPath $log -Pattern "VEYSKIN_OK" -Quiet)) {throw "See $log"}
