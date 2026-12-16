# Build the artist preview on Windows without a multi-gigabyte editor PCH.
$ErrorActionPreference = 'Stop'
$Root = Split-Path $PSScriptRoot
$Engine = if($env:UE_ROOT){$env:UE_ROOT}else{'C:\Program Files\Epic Games\UE_5.9'}
$SDK = "$Root\.deps\sdk\c"
if (Test-Path "$SDK\Include\10.0.26100.0\um\Windows.h") {
    $env:UE_SDKS_ROOT = "$Root\.deps\AutoSDK"
    $env:WindowsSdkDir = "$SDK\"
    $env:WindowsSDKVersion = "10.0.26100.0\"
    $env:UniversalCRTSdkDir = "$SDK\"
    $env:UCRTVersion = "10.0.26100.0"
}
& "$Engine\Engine\Build\BatchFiles\Build.bat" TorridEditor Win64 Development "-Project=$Root\Torrid.uproject" -WaitMutex -NoHotReloadFromIDE -NoPCH -NoSharedPCH -ForceUnity -DisableAdaptiveUnity -MaxParallelActions=2
exit $LASTEXITCODE
