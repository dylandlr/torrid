# Import the story people's captured movement (nine clips and Mara's freed hands) into Plugins/StoryMotion/Content.
# .\Tools\ImportStoryClips.ps1 -Folder C:\...\story-for-unreal
# Needs the `unreal` claim and no other Unreal of ours running. Writes only to that plugin: clips that are there stay, except the first
# version of Mara's carry and wait_carry, which is replaced. Run it again if it was stopped.
param([Parameter(Mandatory)][string]$Folder)
$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot
$ue=if ($env:UE_ROOT) { $env:UE_ROOT } else { 'C:\Program Files\Epic Games\UE_5.9' }
$exe=Join-Path $ue 'Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
$log=Join-Path $root 'Saved\Logs\StoryClips.log'
New-Item -ItemType Directory -Force (Split-Path $log) | Out-Null
# The plugin is mounted only if its Content folder is there.
New-Item -ItemType Directory -Force (Join-Path $root 'Plugins\StoryMotion\Content') | Out-Null
$env:TORRID_STORY_FBX=(Resolve-Path -LiteralPath $Folder).Path
& $exe "$root\Torrid.uproject" -run=pythonscript "-script=$root\Tools\import_story_clips.py" -EnablePlugins=MeshModelingToolset -AllowCommandletRendering -asynctexturecompilation=0 -asyncskeletalmeshcompilation=0 '-ini:Engine:[SystemSettings]:Interchange.FeatureFlags.Import.FBX=0' -Unattended -NoSplash -NoP4 -DisablePlugins=ModelContextProtocol '-DDC=(InstalledEnginePak,ZenLocal(ReadOnly=true),Local)' "-LocalDataCachePath=$root\Saved\HandPreviewCache" "-abslog=$log"
if($LASTEXITCODE -or !(Select-String -LiteralPath $log -Pattern 'STORYCLIPS OK' -Quiet)) { Select-String -LiteralPath $log -Pattern 'STORYCLIPS' | ForEach-Object Line; throw "See $log" }
Select-String -LiteralPath $log -Pattern 'STORYCLIPS' | ForEach-Object Line
