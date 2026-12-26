# Import the ice porter's thaw cart into Plugins/StoryMotion/Content/ThawCart.
# .\Tools\ImportThawCart.ps1 -Folder C:\...\thaw-cart-for-unreal
# .\Tools\ImportThawCart.ps1 -IceOnly        only makes the ice's material again; the old one is kept in Saved\AssetBackup
# Needs the `unreal` claim and no other Unreal of ours running. Writes only new files in that folder of the plugin and replaces nothing.
param([string]$Folder,[switch]$IceOnly)
$ErrorActionPreference='Stop'
if(!$IceOnly -and !$Folder) { throw 'Give -Folder, or -IceOnly' }
$root=Split-Path $PSScriptRoot
$ue=if ($env:UE_ROOT) { $env:UE_ROOT } else { 'C:\Program Files\Epic Games\UE_5.9' }
$exe=Join-Path $ue 'Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
$log=Join-Path $root 'Saved\Logs\ThawCart.log'
New-Item -ItemType Directory -Force (Split-Path $log) | Out-Null
# The plugin is mounted only if its Content folder is there.
New-Item -ItemType Directory -Force (Join-Path $root 'Plugins\StoryMotion\Content') | Out-Null
$env:TORRID_THAW_CART=if($IceOnly) { '' } else { (Resolve-Path -LiteralPath $Folder).Path }
$env:TORRID_THAW_CART_ICE=if($IceOnly) { '1' } else { '' }
$done=if($IceOnly) { 'THAWCART ice OK' } else { 'THAWCART OK' }
if($IceOnly) {
    $ice=Join-Path $root 'Plugins\StoryMotion\Content\ThawCart\M_ThawCart_Ice.uasset'
    $kept=Join-Path $root ('Saved\AssetBackup\ThawCart_ice_'+(Get-Date -Format 'yyyyMMdd-HHmmss'))
    New-Item -ItemType Directory $kept | Out-Null
    Copy-Item -LiteralPath $ice $kept
}
& $exe "$root\Torrid.uproject" -run=pythonscript "-script=$root\Tools\import_thaw_cart.py" -AllowCommandletRendering -asynctexturecompilation=0 -asyncskeletalmeshcompilation=0 '-ini:Engine:[SystemSettings]:Interchange.FeatureFlags.Import.FBX=0' -Unattended -NoSplash -NoP4 -DisablePlugins=ModelContextProtocol '-DDC=(InstalledEnginePak,ZenLocal(ReadOnly=true),Local)' "-LocalDataCachePath=$root\Saved\HandPreviewCache" "-abslog=$log"
if($LASTEXITCODE -or !(Select-String -LiteralPath $log -Pattern $done -Quiet)) { Select-String -LiteralPath $log -Pattern 'THAWCART' | ForEach-Object Line; throw "See $log" }
Select-String -LiteralPath $log -Pattern 'THAWCART' | ForEach-Object Line
