# Put the Dryhand's packet and material into this checkout's own Content. Needs the `unreal` claim.
# -Python <exe with numpy> also checks the packet against Citizens.tide.
param([string]$Python='')
$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot
$content=Get-Item -LiteralPath (Join-Path $root 'Content') -Force
if($content.Attributes -band [IO.FileAttributes]::ReparsePoint){throw 'Content is a link to another checkout. Nothing was written.'}
$ue=if($env:UE_ROOT){$env:UE_ROOT}else{'C:\Program Files\Epic Games\UE_5.9'}
$exe=Join-Path $ue 'Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
$log=Join-Path $root 'Saved\Logs\DryhandImport.log'
& $exe "$root\Torrid.uproject" -run=pythonscript "-script=$root\Tools\import_dryhand.py" -AllowCommandletRendering -d3d12 -RenderOffscreen -asynctexturecompilation=0 -unattended -NoP4 -NoSplash -NoSound "-abslog=$log" -stdout -FullStdOutLogOutput | Select-String 'DRYHAND|LogPython: Error|Critical error|LogMaterial: Error|Commandlet execution' | ForEach-Object {$_.Line.Substring(0,[math]::Min(230,$_.Line.Length))}
if($LASTEXITCODE -or !(Select-String -LiteralPath $log -Pattern 'DRYHAND_OK' -Quiet)){throw "See $log"}
New-Item -ItemType Directory -Force (Join-Path $root 'Content\Models') | Out-Null
Copy-Item -LiteralPath "$root\Docs\Winders\Source\Winders.tide" -Destination "$root\Content\Models\Winders.tide" -Force
if($Python){& $Python -B "$root\Tools\test_winders.py" "$root\Content"; if($LASTEXITCODE){throw 'Winders.tide failed its check'}}
'DRYHAND_IMPORT_OK'
