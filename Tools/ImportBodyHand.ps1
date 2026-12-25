# Import Oakum's thicker body hands into Plugins/OakumClockHelmet/Content/Hands.
# .\Tools\ImportBodyHand.ps1 -Folder C:\...\hands (OakumHands.fbx and the three Skin*.png)
# Needs the `unreal` claim and no other Unreal of ours running. Writes five new assets and changes nothing else.
# -SkinOnly rebuilds the skin material on hands that are already imported.
param([Parameter(Mandatory)][string]$Folder,[switch]$SkinOnly)
$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot
$ue=if ($env:UE_ROOT) { $env:UE_ROOT } else { 'C:\Program Files\Epic Games\UE_5.9' }
$exe=Join-Path $ue 'Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
$log=Join-Path $root 'Saved\Logs\BodyHand.log'
New-Item -ItemType Directory -Force (Split-Path $log) | Out-Null
$env:TORRID_HAND_SKIN_ONLY=if($SkinOnly) { '1' } else { '' }
$env:TORRID_HAND_FOLDER=(Resolve-Path -LiteralPath $Folder).Path
& $exe "$root\Torrid.uproject" -run=pythonscript "-script=$root\Tools\import_body_hand.py" -AllowCommandletRendering -asynctexturecompilation=0 -asyncskeletalmeshcompilation=0 '-ini:Engine:[SystemSettings]:Interchange.FeatureFlags.Import.FBX=0' -Unattended -NoSplash -NoP4 -DisablePlugins=ModelContextProtocol '-DDC=(InstalledEnginePak,ZenLocal(ReadOnly=true),Local)' "-LocalDataCachePath=$root\Saved\HandPreviewCache" "-abslog=$log"
if($LASTEXITCODE -or !(Select-String -LiteralPath $log -Pattern 'BODYHAND OK' -Quiet)) { Select-String -LiteralPath $log -Pattern 'BODYHAND' | ForEach-Object Line; throw "See $log" }
Select-String -LiteralPath $log -Pattern 'BODYHAND' | ForEach-Object Line
