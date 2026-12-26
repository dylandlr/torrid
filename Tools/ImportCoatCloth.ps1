# Import Oakum's cloth coat into Plugins\OakumClockHelmet\Content\Coat. .\Tools\ImportCoatCloth.ps1 -From <folder> | -LookOnly | -Looks [-Lift 2.2] | -Outfit <folder> [-Lift 1]
# The folder holds SK_Rigger_CoatCloth.fbx, OakumCoat.cage and the T_Coat_*.png files. They are made from the art, so they never go to GitHub.
# -LookOnly imports nothing: it only lists which garments draw the supplied coat's material today, and how many triangles each has.
# -Looks imports nothing: on the imported coat it brightens the dark cloth by -Lift and draws binding and rope from both sides.
# -Outfit imports the new upper coat and trousers into Content\Outfit: two SK_Rigger_*.fbx, two *.ofld and the T_*.png. The cloth coat comes first.
# A folder with T_Hide_Color.png holds the long leather coat instead: it has slots of its own and brings its skirt's OakumCoat.cage.
# Needs the `unreal` claim on the collab board and no other Unreal of ours running.
param([string]$From='',[switch]$LookOnly,[switch]$Looks,[string]$Outfit='',[double]$Lift=$(if($Outfit) { 1. } else { 2.2 }))
$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot
$content=Join-Path $root 'Plugins\OakumClockHelmet\Content'
if((Get-Item -LiteralPath $content).LinkType) { throw "$content is a link to another folder. Import only into a real one." }
$ue=if ($env:UE_ROOT) { $env:UE_ROOT } else { 'C:\Program Files\Epic Games\UE_5.9' }
$exe=Join-Path $ue 'Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
$log=Join-Path $root "Saved\Logs\$(if($Outfit) { 'OutfitImport' } elseif($Looks) { 'CoatClothLooks' } else { 'CoatClothImport' }).log"
New-Item -ItemType Directory -Force (Split-Path $log) | Out-Null
$env:TORRID_COAT_LOOK=if($LookOnly) { '1' } else { '' }
$env:TORRID_COAT_LIFT=$Lift.ToString([Globalization.CultureInfo]::InvariantCulture)
$script=if($Outfit) { 'import_outfit.py' } elseif($Looks) { 'coat_cloth_looks.py' } else { 'import_coat_cloth.py' }
$env:TORRID_COAT_FROM=if($LookOnly -or $Looks) { '' } else { (Resolve-Path -LiteralPath $(if($Outfit) { $Outfit } else { $From })).Path }
& $exe "$root\Torrid.uproject" -run=pythonscript "-script=$root\Tools\$script" -AllowCommandletRendering -asynctexturecompilation=0 -asyncskeletalmeshcompilation=0 '-ini:Engine:[SystemSettings]:Interchange.FeatureFlags.Import.FBX=0' -Unattended -NoSplash -NoP4 -DisablePlugins=ModelContextProtocol '-DDC=(InstalledEnginePak,ZenLocal(ReadOnly=true),Local)' "-LocalDataCachePath=$root\Saved\HandPreviewCache" "-abslog=$log"
Select-String -LiteralPath $log -Pattern 'COATCLOTH' | ForEach-Object Line
if($LASTEXITCODE -or !(Select-String -LiteralPath $log -Pattern 'COATCLOTH_OK' -Quiet)) { throw "See $log" }
if($Outfit) { Get-ChildItem -LiteralPath $env:TORRID_COAT_FROM | Where-Object Extension -in '.ofld','.cage' | Copy-Item -Destination (Join-Path $content 'Outfit') }
elseif(!$LookOnly -and !$Looks) { Copy-Item -LiteralPath (Join-Path $env:TORRID_COAT_FROM 'OakumCoat.cage') -Destination (Join-Path $content 'Coat\OakumCoat.cage') }
