# Put the fitted masks into /Game/Workshop/Escapement. Copy the packed folder to Saved\Incoming\Escapement first. Needs the `unreal` claim.
$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot
foreach($part in 'Content','Content\Workshop','Content\Workshop\Escapement'){
    $folder=Get-Item -LiteralPath (Join-Path $root $part) -Force -ErrorAction SilentlyContinue
    if(!$folder -and $part -eq 'Content'){throw 'Content is missing.'}
    if($folder -and $folder.Attributes -band [IO.FileAttributes]::ReparsePoint){throw "$part is a link to another checkout. Nothing was written."}
}
if(!(Test-Path -LiteralPath "$root\Saved\Incoming\Escapement\facts.json")){throw 'Saved\Incoming\Escapement\facts.json is missing. Copy the packed folder there first.'}
$ue=if($env:UE_ROOT){$env:UE_ROOT}else{'C:\Program Files\Epic Games\UE_5.9'}
$exe=Join-Path $ue 'Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
$log=Join-Path $root 'Saved\Logs\MasksImport.log'
& $exe "$root\Torrid.uproject" -run=pythonscript "-script=$root\Tools\import_masks.py" -AllowCommandletRendering -d3d12 -RenderOffscreen -asynctexturecompilation=0 -asyncskeletalmeshcompilation=0 '-ini:Engine:[SystemSettings]:Interchange.FeatureFlags.Import.FBX=0' -unattended -NoP4 -NoSplash -NoSound "-abslog=$log" -stdout -FullStdOutLogOutput | Select-String 'MASKS|LogPython: Error|Critical error|LogMaterial: Error|Commandlet execution' | ForEach-Object {$_.Line.Substring(0,[math]::Min(230,$_.Line.Length))}
if($LASTEXITCODE -or !(Select-String -LiteralPath $log -Pattern 'MASKS_OK' -Quiet)){throw "See $log"}
