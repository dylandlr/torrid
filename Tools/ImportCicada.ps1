# Put the storm cicada into this checkout's own Content. Needs the `unreal` claim.
# -WingOnly draws only the wing material again. -WingLate and -WingClip are trials for the speckled wings.
# Leave both trial switches out to get the usual wings back.
param([switch]$WingOnly,[switch]$WingLate,[switch]$WingClip)
$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot
# A link at any of these levels would write into another checkout. Cicada itself may not exist yet.
foreach($part in 'Content','Content\Workshop','Content\Workshop\Cicada'){
    $folder=Get-Item -LiteralPath (Join-Path $root $part) -Force -ErrorAction SilentlyContinue
    if(!$folder){if($part -eq 'Content\Workshop\Cicada'){continue};throw "$part is missing. Nothing was written."}
    if($folder.Attributes -band [IO.FileAttributes]::ReparsePoint){throw "$part is a link to another checkout. Nothing was written."}
}
$ue=if($env:UE_ROOT){$env:UE_ROOT}else{'C:\Program Files\Epic Games\UE_5.9'}
$trial=@('WingOnly','WingLate','WingClip' | Where-Object {$PSBoundParameters[$_]} | ForEach-Object {"-$_"})
$log=Join-Path $root 'Saved\Logs\CicadaImport.log'
& "$ue\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" "$root\Torrid.uproject" -run=pythonscript "-script=$root\Tools\import_cicada.py" -AllowCommandletRendering -d3d12 -RenderOffscreen -asynctexturecompilation=0 -unattended -NoP4 -NoSplash -NoSound @trial "-abslog=$log" -stdout -FullStdOutLogOutput | Select-String 'CICADA|LogPython: Error|Critical error|LogMaterial: Error' | ForEach-Object {$_.Line.Substring(0,[math]::Min(230,$_.Line.Length))}
if($LASTEXITCODE -or !(Select-String -LiteralPath $log -Pattern 'CICADA_IMPORT_OK' -Quiet)){throw "See $log"}
