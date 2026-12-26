# Import Oakum's human walk, his weight-shifting stand or his human run into Plugins/OakumClockHelmet.
# .\Tools\ImportHumanWalk.ps1 -Fbx C:\...\A_Rigger_Walk_Human.fbx (or A_Rigger_Stand_Shift.fbx, A_Rigger_Run_Human.fbx)
# Needs the `unreal` claim and no other Unreal of ours running. Writes one new clip and changes nothing else.
param([Parameter(Mandatory)][string]$Fbx)
$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot
$ue=if ($env:UE_ROOT) { $env:UE_ROOT } else { 'C:\Program Files\Epic Games\UE_5.9' }
$exe=Join-Path $ue 'Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
$log=Join-Path $root 'Saved\Logs\HumanWalk.log'
New-Item -ItemType Directory -Force (Split-Path $log) | Out-Null
$env:TORRID_WALK_FBX=(Resolve-Path -LiteralPath $Fbx).Path
& $exe "$root\Torrid.uproject" -run=pythonscript "-script=$root\Tools\import_human_walk.py" -AllowCommandletRendering -asynctexturecompilation=0 -asyncskeletalmeshcompilation=0 '-ini:Engine:[SystemSettings]:Interchange.FeatureFlags.Import.FBX=0' -Unattended -NoSplash -NoP4 -DisablePlugins=ModelContextProtocol '-DDC=(InstalledEnginePak,ZenLocal(ReadOnly=true),Local)' "-LocalDataCachePath=$root\Saved\HandPreviewCache" "-abslog=$log"
if($LASTEXITCODE -or !(Select-String -LiteralPath $log -Pattern 'HUMANWALK OK' -Quiet)) { Select-String -LiteralPath $log -Pattern 'HUMANWALK' | ForEach-Object Line; throw "See $log" }
Select-String -LiteralPath $log -Pattern 'HUMANWALK' | ForEach-Object Line
