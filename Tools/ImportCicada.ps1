# Put the storm cicada into this checkout's own Content. Needs the `unreal` claim.
$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot
$content=Get-Item -LiteralPath (Join-Path $root 'Content') -Force
if($content.Attributes -band [IO.FileAttributes]::ReparsePoint){throw 'Content is a link to another checkout. Nothing was written.'}
$ue=if($env:UE_ROOT){$env:UE_ROOT}else{'C:\Program Files\Epic Games\UE_5.9'}
$log=Join-Path $root 'Saved\Logs\CicadaImport.log'
& "$ue\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" "$root\Torrid.uproject" -run=pythonscript "-script=$root\Tools\import_cicada.py" -AllowCommandletRendering -d3d12 -RenderOffscreen -asynctexturecompilation=0 -unattended -NoP4 -NoSplash -NoSound "-abslog=$log" -stdout -FullStdOutLogOutput | Select-String 'CICADA|LogPython: Error|Critical error|LogMaterial: Error' | ForEach-Object {$_.Line.Substring(0,[math]::Min(230,$_.Line.Length))}
if($LASTEXITCODE -or !(Select-String -LiteralPath $log -Pattern 'CICADA_IMPORT_OK' -Quiet)){throw "See $log"}
