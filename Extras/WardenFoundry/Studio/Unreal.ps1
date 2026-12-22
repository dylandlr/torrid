param([ValidateSet('Import','Stage','Capture')][string]$Mode='Import',
      [string]$Models='Warden06,WatchHelm,WardenHero',
      [string]$Engine='C:\Program Files\Epic Games\UE_5.9')
$ErrorActionPreference='Stop'
$suite=Split-Path $PSScriptRoot
$project=Join-Path (Split-Path (Split-Path $suite)) 'Torrid.uproject'
$sdkRoot=Join-Path (Split-Path $project) '.deps'
if (Test-Path "$sdkRoot\sdk\c\Include\10.0.26100.0\um\Windows.h") {
    $env:UE_SDKS_ROOT="$sdkRoot\AutoSDK"
    $env:WindowsSdkDir="$sdkRoot\sdk\c\"
    $env:WindowsSDKVersion="10.0.26100.0\"
    $env:UniversalCRTSdkDir=$env:WindowsSdkDir
    $env:UCRTVersion=$env:WindowsSDKVersion
}
$exe=Join-Path $Engine 'Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
$env:WARDEN_MODELS=$Models
$label=$Mode+'_'+$Models.Replace(',','_')
$log=Join-Path $suite ('Review\'+$label+'.log')
$argsCommon=@($project,'-NoP4','-unattended','-NoSplash','-NoSound','-NoLiveCoding',
    '-DDC=(InstalledEnginePak,ZenLocal(ReadOnly=true),Local)',"-LocalDataCachePath=$suite\Review\DDC",
    '-asynctexturecompilation=0','-asyncskeletalmeshcompilation=0',"-abslog=$log")
if ($Mode -eq 'Capture') {
    & $exe @argsCommon '/Game/WardenFoundry/FoundryInspection' -game -d3d12 -RenderOffscreen -ResX=3840 -ResY=2160 -ForceRes -NoScreenMessages
} else {
    $script=if ($Mode -eq 'Import') {'ue_import.py'} else {'ue_stage.py'}
    & $exe @argsCommon -nullrhi -run=pythonscript "-script=$PSScriptRoot\$script" '-ini:Engine:[SystemSettings]:Interchange.FeatureFlags.Import.FBX=0' -stdout -FullStdOutLogOutput |
        Select-String 'WARDEN_FOUNDRY|LogPython: Error|Critical error|Fatal error'
}
if ($LASTEXITCODE) {throw "Unreal failed. See $log"}
