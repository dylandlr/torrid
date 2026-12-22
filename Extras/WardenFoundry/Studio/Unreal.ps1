param([ValidateSet('Import','Stage','Capture')][string]$Mode='Import',
      [string]$Models='Warden06,WatchHelm,WardenHero',
      [string]$Engine='C:\Program Files\Epic Games\UE_5.9')
$ErrorActionPreference='Stop'
$env:UE_SKIP_UBT_SDK_SETUP='1'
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
    $frame=Join-Path $suite 'Review/Gallery4K.png'
    $started=Get-Date
    $shot=('DEFER '*85)+'HighResShot 3840x2160 filename=WardenFoundryGallery.png'
    $finish=('DEFER '*135)+'quit'
    $compile=('DEFER '*20)+'Editor.AsyncAssetCompilationFinishAll'
    $commands='r.ScreenPercentage 100,r.DynamicRes.OperationMode 0,r.Streaming.FullyLoadUsedTextures 1,'+$compile+','+$shot+','+$finish
    & $exe @argsCommon '/Game/WardenFoundry/FoundryInspection?game=/Script/Engine.GameModeBase' -game -d3d12 -RenderOffscreen -ResX=3840 -ResY=2160 -ForceRes -NoScreenMessages '-ini:Engine:[DevOptions.Shaders]:bAllowAsynchronousShaderCompiling=False' "-ExecCmds=$commands"
    $sourceShot=Join-Path (Split-Path $project) 'Saved/Screenshots/WindowsEditor/WardenFoundryGallery.png'
    if (!(Test-Path -LiteralPath $sourceShot) -or (Get-Item -LiteralPath $sourceShot).LastWriteTime -lt $started) { throw "Gallery capture missing. See $log" }
    Copy-Item -LiteralPath $sourceShot -Destination $frame
} else {
    $script=if ($Mode -eq 'Import') {'ue_import.py'} else {'ue_stage.py'}
    & $exe @argsCommon -nullrhi -run=pythonscript "-script=$PSScriptRoot\$script" '-ini:Engine:[SystemSettings]:Interchange.FeatureFlags.Import.FBX=0' -stdout -FullStdOutLogOutput |
        Select-String 'WARDEN_FOUNDRY|LogPython: Error|Critical error|Fatal error'
}
if ($LASTEXITCODE) {throw "Unreal failed. See $log"}
