# Import the striped cuff and leather bracer Oakum wears from outside into Plugins\OakumClockHelmet\Content\Bracer.
# .\Tools\ImportOuterBracer.ps1 -File C:\...\SK_Rigger_CuffOut.fbx    The game wears it with -OuterBracer.
# Needs the `unreal` claim and no other Unreal of ours running. Writes one new asset and changes nothing else.
param([Parameter(Mandatory)][string]$File)
$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot
$content=Join-Path $root 'Plugins\OakumClockHelmet\Content'
if((Get-Item -LiteralPath $content).LinkType) { throw "$content is a link to another folder. Import only into a real one." }
$ue=if ($env:UE_ROOT) { $env:UE_ROOT } else { 'C:\Program Files\Epic Games\UE_5.9' }
$exe=Join-Path $ue 'Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
$log=Join-Path $root 'Saved\Logs\OuterBracer.log'
New-Item -ItemType Directory -Force (Split-Path $log) | Out-Null
$env:TORRID_BRACER_FILE=(Resolve-Path -LiteralPath $File).Path
& $exe "$root\Torrid.uproject" -run=pythonscript "-script=$root\Tools\import_outer_bracer.py" -AllowCommandletRendering -asynctexturecompilation=0 -asyncskeletalmeshcompilation=0 '-ini:Engine:[SystemSettings]:Interchange.FeatureFlags.Import.FBX=0' -Unattended -NoSplash -NoP4 -DisablePlugins=ModelContextProtocol '-DDC=(InstalledEnginePak,ZenLocal(ReadOnly=true),Local)' "-LocalDataCachePath=$root\Saved\HandPreviewCache" "-abslog=$log"
$failed=$LASTEXITCODE
Select-String -LiteralPath $log -Pattern 'OUTERBRACER' | ForEach-Object Line
if($failed -or !(Select-String -LiteralPath $log -Pattern 'OUTERBRACER OK' -Quiet)) { throw "See $log" }
