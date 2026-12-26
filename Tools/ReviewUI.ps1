# Capture the shipping HUD drawing paths from an unattended editor game.
[CmdletBinding()]
param(
    [ValidateSet('All','Main','Region')][string]$Set = 'All',
    [ValidatePattern('^[a-zA-Z0-9-]+$')][string]$Run = (Get-Date -Format 'yyyyMMdd-HHmmss'),
    [switch]$NoLateWards,
    [switch]$LateCitizens
)
$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $PSScriptRoot
$Engine = if ($env:UE_ROOT) { $env:UE_ROOT } else { 'C:\Program Files\Epic Games\UE_5.9' }
$Exe = Join-Path $Engine 'Engine\Binaries\Win64\UnrealEditor.exe'
$Base = Join-Path $Root "Saved\TorridQA-$Run"
$Kit = Join-Path $Root 'Docs\Interface'
$Manifest = Get-Content -LiteralPath "$Kit\screens.json" -Raw -Encoding utf8 | ConvertFrom-Json
if (!(Test-Path -LiteralPath $Exe)) {throw "Editor missing at $Exe"}
# Git ignores the shop row, so a separate worktree lacks it until it is copied from the main checkout.
if ($Set -ne 'Main' -and !(Test-Path -LiteralPath "$Root\Art\AshRow.study")) {throw 'Region screens need Art\AshRow.study. Copy it from the main checkout.'}
if (Test-Path -LiteralPath $Base) {throw "Choose a new run identifier. Already present at $Base"}
New-Item -ItemType Directory -Path $Base | Out-Null
$Missing = @()
$Output = @()
foreach ($Mode in @('Main','Region')) {
    if ($Set -ne 'All' -and $Set -ne $Mode) { continue }
    $Regional = $Mode -eq 'Region'
    $Test = if ($Regional) {'VeyRegion'} else {'VeyReview'}
    $Log = "$Base\$Mode.log"
    $Arguments = @(
       ('"'+$Root+'\Torrid.uproject"'),'-game',"-TideTest=$Test",'-windowed','-ResX=1600','-ResY=900','-ForceRes',
       '-RenderOffscreen','-Unattended','-NoSound','-NoSplash','-NoLiveCoding','-NoP4','-NoScreenMessages',
       '-NoSteam','-ModelContextProtocolPort=18765',('-UserDir="'+$Base+'"'),('-Abslog="'+$Log+'"')
    )
    if ($Regional) {$Arguments += '-AshStairs'}
    if ($NoLateWards) {$Arguments += '-NoLateWards'}
    if ($LateCitizens) {$Arguments += '-LateCitizens'}
    Write-Output "Starting $Mode in $Base"
    $Proc = Start-Process -FilePath $Exe -ArgumentList $Arguments -PassThru -WindowStyle Hidden -WorkingDirectory $Root
    # Windows PowerShell 5.1 loses the exit code unless the handle is read while the game runs.
    $null = $Proc.Handle
    $Proc.WaitForExit()
    $Status = $Proc.ExitCode
    $Images = "$Base\Saved\Screenshots"
    $Expected = @($Manifest | Where-Object { $_.file.StartsWith('Region-') -eq $Regional })
    foreach ($Screen in $Expected) {
        if (!(Test-Path -LiteralPath "$Images\$($Screen.file)")) {
            $Missing += $Screen.file
        } else {
            $Output += $Screen
        }
    }
    Write-Output "$Test closed with code $Status. $($Output.Count) images so far."
    $Errors = @(Select-String -LiteralPath $Log -Pattern 'Fatal error|Ensure condition failed|TORRID SKY Missing|VEY UI (film missing|plate missing)' )
    if ($Status -ne 0 -or $Errors.Count) {
        $Errors | Select-Object -First 4
        throw "Review stopped. See $Log"
    }
}
if ($Output.Count -gt 0) {
    $Review = Join-Path $Base 'Gallery'
    New-Item -ItemType Directory -Path "$Review\shots" -Force | Out-Null
    foreach ($Screen in $Output) {
        Copy-Item -LiteralPath "$Images\$($Screen.file)" -Destination "$Review\shots"
    }
    ConvertTo-Json -InputObject $Output -Depth 4 | Set-Content -LiteralPath "$Review\screens.json" -Encoding utf8
    python -B -X utf8 "$Kit\shots.py" $Review
    if ($LASTEXITCODE) {throw 'Cannot assemble the gallery'}
    python -B -X utf8 "$Kit\sky_check.py" "$Review\shots"
    if ($LASTEXITCODE) {throw 'Inspect the flagged sky captures'}
    Write-Output "$Review\index.html"
}
if ($Missing.Count) {throw ("Screens not reached in this run: " + ($Missing -join ', '))}
