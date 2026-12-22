param([Parameter(Mandatory=$true)][ValidateSet('Build','Play','Test','Review','Cook')][string]$Mode,[string]$Engine='C:\Program Files\Epic Games\UE_5.9',[string]$Pose='Route',[int]$W=1920,[int]$H=1080,[string[]]$Flags=@(),[string]$Label='')
$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot
$deps = Join-Path (Split-Path (Split-Path $root)) '.deps'
$SDK = "$deps\sdk\c"
if (Test-Path "$SDK\Include\10.0.26100.0\um\Windows.h") {
    $env:UE_SDKS_ROOT = "$deps\AutoSDK"
    $env:WindowsSdkDir = "$SDK\"
    $env:WindowsSDKVersion = "10.0.26100.0\"
    $env:UniversalCRTSdkDir = "$SDK\"
    $env:UCRTVersion = "10.0.26100.0"
}
$project=Join-Path $root 'Runway\BK06.uproject'
$exe=Join-Path $Engine 'Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
if(!$Label){$Label=$Pose}
$log=Join-Path $root ('Review\UE_'+$Mode+'_'+$Label+'.log')
$null=New-Item -ItemType Directory -Force -Path (Join-Path $root 'Review')
$cache=Join-Path $root '..\Bellkeeper06\Runway\Saved\Cache'
if (!(Test-Path -LiteralPath $cache)) { $cache=Join-Path $root 'Runway\Saved\Cache' }
$common=@($project,'-NoP4','-NoSplash','-NoSound','-unattended','-NoLiveCoding','-NoRestoreOpenAssetTabs','-DDC=(InstalledEnginePak,ZenLocal(ReadOnly=true),Local)',"-LocalDataCachePath=$cache", "-abslog=$log",'-asynctexturecompilation=0','-asyncskeletalmeshcompilation=0')
if ($Mode -eq 'Build') {
    & "$Engine\Engine\Binaries\DotNET\UnrealBuildTool\UnrealBuildTool.exe" BK06Editor Win64 Development "-Project=$project" -NoMutex -NoEngineChanges -NoUBA -NoHotReloadFromIDE -NoPCH -NoSharedPCH -MaxParallelActions=2 "-Log=$log"
    exit $LASTEXITCODE
}
if($Mode -eq 'Cook'){
    & "$Engine\Engine\Build\BatchFiles\RunUAT.bat" BuildCookRun "-project=$project" -noP4 -platform=Win64 -clientconfig=Development -build -ubtargs="-NoPCH -NoSharedPCH -MaxParallelActions=2" -cook -stage -pak "-stagingdirectory=$root\Station" -compressed -nodebuginfo -noeditor -unattended -utf8output
    exit $LASTEXITCODE
}
[string[]]$testFlags=if($Mode -ne 'Play'){@('-RenderOffscreen','-NoScreenMessages',"-BKReview=$Pose",'-UseFixedTimeStep','-FixedFPS=30','-FPS=30',"-BKOutput=$root\Review\$Label",'-NoVSync')}else{@('-windowed')}
& $exe @common -game -d3d12 "-ResX=$W" "-ResY=$H" -ForceRes @testFlags @Flags -stdout -FullStdOutLogOutput | Select-String 'BK06_|WARDEN_|Fatal error|Critical error|LogMaterial: Error'
if ($LASTEXITCODE) { exit $LASTEXITCODE }
if ($Mode -eq 'Test' -and $Pose -in 'Foundry','Route') {
    $pass=if ($Pose -eq 'Foundry') { 'WARDEN_FOUNDRY PASS' } else { 'BK06_RESULT PASS Route' }
    if (!(Select-String -LiteralPath $log -Pattern $pass -Quiet)) { throw "Review failed. See $log" }
}
