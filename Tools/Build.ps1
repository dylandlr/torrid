param([string]$Target = "TorridEditor", [string]$Configuration = "Development")
$ErrorActionPreference = 'Stop'
$Root = Split-Path $PSScriptRoot
$Engine = if ($env:UE_ROOT) { $env:UE_ROOT } else { 'C:\Program Files\Epic Games\UE_5.9' }
$SDK = "$Root\.deps\sdk\c"
if (Test-Path "$SDK\Include\10.0.26100.0\um\Windows.h") {
    $env:UE_SDKS_ROOT = "$Root\.deps\AutoSDK"
    $env:WindowsSdkDir = "$SDK\"
    $env:WindowsSDKVersion = "10.0.26100.0\"
    $env:UniversalCRTSdkDir = "$SDK\"
    $env:UCRTVersion = "10.0.26100.0"
}
& "$Engine\Engine\Build\BatchFiles\Build.bat" $Target Win64 $Configuration "-Project=$Root\Torrid.uproject" -WaitMutex -NoHotReloadFromIDE -MaxParallelActions=4
exit $LASTEXITCODE

