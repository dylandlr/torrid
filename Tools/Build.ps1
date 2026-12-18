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
# Record the commit and dirty paths before the build; Tools/run_manifest.py stamps the module's digest after it.
$Pending = if (Get-Command python -ErrorAction SilentlyContinue) { & python -B "$Root\Tools\run_manifest.py" begin } else { $null }
& "$Engine\Engine\Build\BatchFiles\Build.bat" $Target Win64 $Configuration "-Project=$Root\Torrid.uproject" -WaitMutex -NoHotReloadFromIDE -MaxParallelActions=4
$Code = $LASTEXITCODE
if (!$Code -and $Pending) {
    $Suffix = if ($Configuration -eq 'Development') { '' } else { "-Win64-$Configuration" }
    $Module = if ($Target -like '*Editor') { "$Root\Binaries\Win64\UnrealEditor-Torrid$Suffix.dll" } else { "$Root\Binaries\Win64\$Target$Suffix.exe" }
    $env:TORRID_BUILD_SCRIPT = 'Tools/Build.ps1'
    & python -B "$Root\Tools\run_manifest.py" stamp $Pending $Target $Configuration $Module
    if ($LASTEXITCODE) { Write-Warning 'Build stamp not written' }
}
exit $Code

