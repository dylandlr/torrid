# Import the ice porter's thaw cart into Plugins/StoryMotion/Content/ThawCart.
# .\Tools\ImportThawCart.ps1 -Folder C:\...\thaw-cart-for-unreal
# Needs the `unreal` claim and no other Unreal of ours running. Writes only new files in that folder of the plugin and replaces nothing.
param([Parameter(Mandatory)][string]$Folder)
$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot
$ue=if ($env:UE_ROOT) { $env:UE_ROOT } else { 'C:\Program Files\Epic Games\UE_5.9' }
$exe=Join-Path $ue 'Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
$log=Join-Path $root 'Saved\Logs\ThawCart.log'
New-Item -ItemType Directory -Force (Split-Path $log) | Out-Null
# The plugin is mounted only if its Content folder is there.
New-Item -ItemType Directory -Force (Join-Path $root 'Plugins\StoryMotion\Content') | Out-Null
$env:TORRID_THAW_CART=(Resolve-Path -LiteralPath $Folder).Path
& $exe "$root\Torrid.uproject" -run=pythonscript "-script=$root\Tools\import_thaw_cart.py" -AllowCommandletRendering -asynctexturecompilation=0 -asyncskeletalmeshcompilation=0 '-ini:Engine:[SystemSettings]:Interchange.FeatureFlags.Import.FBX=0' -Unattended -NoSplash -NoP4 -DisablePlugins=ModelContextProtocol '-DDC=(InstalledEnginePak,ZenLocal(ReadOnly=true),Local)' "-LocalDataCachePath=$root\Saved\HandPreviewCache" "-abslog=$log"
if($LASTEXITCODE -or !(Select-String -LiteralPath $log -Pattern 'THAWCART OK' -Quiet)) { Select-String -LiteralPath $log -Pattern 'THAWCART' | ForEach-Object Line; throw "See $log" }
Select-String -LiteralPath $log -Pattern 'THAWCART' | ForEach-Object Line
