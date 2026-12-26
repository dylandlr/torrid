# Put the fitted masks into /Game/Workshop/Escapement. Copy the packed folder to Saved\Incoming\Escapement first. Needs the `unreal` claim.
# -Pictures runs after a good import and only makes pictures, in Saved\Masks.
# -To /OakumClockHelmet/Blacktide -Only SK_Blacktide_Oakum puts Oakum's mask alone into that plugin instead.
# -From names another folder that holds the unpacked files, for example in another checkout.
param([switch]$Pictures,[string]$To='/Game/Workshop/Escapement',[string[]]$Only,[string]$From)
$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot
if($To -notmatch '^/\w+(/\w+)+$'){throw "$To isn't an asset folder."}
if($Pictures -and $PSBoundParameters.ContainsKey('To')){throw 'The pictures are only for the masks in /Game/Workshop/Escapement.'}
$steps=$To.Trim('/').Split('/')
$base=if($steps[0] -eq 'Game'){'Content'}else{"Plugins\$($steps[0])\Content"}
if(!(Test-Path -LiteralPath (Join-Path $root $(if($steps[0] -eq 'Game'){'Content'}else{"Plugins\$($steps[0])"})))){throw "$($steps[0]) is missing from this checkout."}
# Every folder on the way must be this checkout's own.
$walk=$root
foreach($part in ($base.Split('\')+$steps[1..($steps.Count-1)])){
    $walk=Join-Path $walk $part;$folder=Get-Item -LiteralPath $walk -Force -ErrorAction SilentlyContinue
    if($folder -and $folder.Attributes -band [IO.FileAttributes]::ReparsePoint){throw "$walk is a link to another checkout. Nothing was written."}
}
if(!$From){$From=Join-Path $root 'Saved\Incoming\Escapement'}
if(!$Pictures -and !(Test-Path -LiteralPath (Join-Path $From 'facts.json'))){throw "facts.json is missing from $From. Copy the unpacked files there first."}
if($From -match '\s'){throw "$From has a space in it. Use a folder without one."}
$ue=if($env:UE_ROOT){$env:UE_ROOT}else{'C:\Program Files\Epic Games\UE_5.9'}
$exe=Join-Path $ue 'Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
$script=if($Pictures){'picture_masks'}else{'import_masks'}
$log=Join-Path $root "Saved\Logs\$script.log"
$extra=@("-MasksTo=$To","-MasksFrom=$($From.Replace('\','/'))");if($Only){$extra+="-MasksOnly=$($Only -join ',')"}
& $exe "$root\Torrid.uproject" -run=pythonscript "-script=$root\Tools\$script.py" -AllowCommandletRendering -d3d12 -RenderOffscreen -asynctexturecompilation=0 -asyncskeletalmeshcompilation=0 '-ini:Engine:[SystemSettings]:Interchange.FeatureFlags.Import.FBX=0' -unattended -NoP4 -NoSplash -NoSound @extra "-abslog=$log" -stdout -FullStdOutLogOutput | Select-String 'MASKS|LogPython: Error|Critical error|LogMaterial: Error|Commandlet execution' | ForEach-Object {$_.Line.Substring(0,[math]::Min(230,$_.Line.Length))}
if($LASTEXITCODE -or !(Select-String -LiteralPath $log -Pattern 'MASKS_OK' -Quiet)){throw "See $log"}
