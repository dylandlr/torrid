# Run the normal input journeys with a separate, disposable profile.
# With no arguments use the compiled editor game. For a packaged Development
# build, pass -Package pointing to the directory containing Torrid.exe.
param([string]$Package = "", [switch]$VaultOnly)
$ErrorActionPreference = 'Stop'
$Root = Split-Path $PSScriptRoot
$Engine = if ($env:UE_ROOT) { $env:UE_ROOT } else { 'C:\Program Files\Epic Games\UE_5.9' }
$Launch = @()
if ($Package) {
    $Game = (Resolve-Path -LiteralPath (Join-Path $Package 'Torrid.exe')).Path
} else {
    $Game = "$Engine\Engine\Binaries\Win64\UnrealEditor.exe"
    # The audio test needs no editor listener and may run alongside a live editor.
    $Launch = @("`"$Root\Torrid.uproject`"", '-game', '-NoLiveCoding',
        '-ini:EditorPerProjectUserSettings:[/Script/ModelContextProtocol.ModelContextProtocolSettings]:bAutoStartServer=False')
}
$Sandbox = (New-Item -ItemType Directory -Path "$Root\Saved\TorridQA-Rain-$([guid]::NewGuid().ToString('N').Substring(0,10))").FullName
Write-Output "Score logs and test saves in $Sandbox"
function Test-RainScene([string]$Scene, [string[]]$Checks) {
    $Log = "$Sandbox\$Scene.log"
    $Mode = if ($Scene -eq 'Vault') { '-TideTest=Vault' } else { "-TideJourney=$Scene" }
    $Flags = $Launch + @($Mode, "-UserDir=`"$Sandbox`"", "-AbsLog=`"$Log`"", '-ScoreTrace',
        '-AudioMixer', '-Unattended', '-RenderOffscreen', '-windowed', '-ResX=1280', '-ResY=720',
        '-ForceRes', '-NoSteam', '-NoSplash', '-NoP4', '-NoScreenMessages')
    $Run = Start-Process -FilePath $Game -ArgumentList $Flags -WorkingDirectory $Root -WindowStyle Hidden -PassThru
    if (!$Run.WaitForExit(1200000)) { throw "Timed out waiting for $Scene. Check $Log" }
    $Trace = Get-Content -LiteralPath $Log -Raw
    if ($Run.ExitCode -ne 0 -or $Trace -match 'TORRID JOURNEY FAIL|TORRID SCORE bank missing|Fatal error|Ensure condition failed|: Error:') {
        Select-String -LiteralPath $Log -Pattern 'TORRID JOURNEY FAIL|TORRID SCORE bank missing|Fatal error|Ensure condition failed|: Error:' |
            Select-Object -First 10 | ForEach-Object Line
        throw "Game error during $Scene (exit $($Run.ExitCode)). Check $Log"
    }
    if ($Trace -notmatch 'TORRID SCORE orchestra online' -or $Trace -notmatch 'TORRID SCORE stopped frame=(\d+) peak=(\d+)') {
        throw "Missing orchestra or render thread trace in $Log"
    }
    $Frames = [int]$Matches[1]
    $Peak = [int]$Matches[2]
    if ($Frames -lt 4410 -or $Peak -le 1 -or $Peak -ge 32767) {
        throw "Silent, clipped or stalled music in $Log (frames $Frames, peak $Peak)"
    }
    $Events = (Select-String -LiteralPath $Log -Pattern 'TORRID SCORE ' | ForEach-Object Line) -join "`n"
    foreach ($Check in $Checks) {
        if ($Events -notmatch $Check) { throw "Missing '$Check' in $Log" }
    }
    if ($Scene -eq 'Start') {
        # Allow for commands already in the audio queue when the player pauses.
        $Hold = [regex]::Match($Events, '(?s)pause=1 frame=(\d+).*?pause=0 frame=(\d+)')
        if (!$Hold.Success -or [Math]::Abs([long]$Hold.Groups[2].Value - [long]$Hold.Groups[1].Value) -gt 6144) {
            throw "The music clock did not hold during pause in $Log"
        }
        # Require audio between changes. The first flight before the pause is practice.
        $After = $Events.Substring($Hold.Index + $Hold.Length)
        $Last = [long]$Hold.Groups[2].Value
        foreach ($State in 'flight=1','flight=2','flight=3','flight=0 dialogue=0','dialogue=1 speech=1','dialogue=0 speech=0') {
            $Step = [regex]::Match($After, "frame=(\d+) [^`n]*?$State")
            if (!$Step.Success -or [long]$Step.Groups[1].Value -le $Last) {
                throw "No music movement into $State in $Log"
            }
            $Last = [long]$Step.Groups[1].Value
            $After = $After.Substring($Step.Index + $Step.Length)
        }
    }
    if ($Scene -ne 'Vault' -and $Trace -notmatch "TORRID JOURNEY PASS $Scene ") { throw "Incomplete journey in $Log" }
    Write-Output "PASS $Scene ($Frames stereo frames, peak $Peak/32768)"
}
if (!$VaultOnly) {
    Test-RainScene 'Start' @('mute=1', 'pause=1', 'pause=0', 'dialogue=1', 'speech=1', 'call=1',
        'area=0 flight=0 dialogue=0', 'flight=1', 'flight=2', 'flight=3')
    if (!(Test-Path -LiteralPath "$Sandbox\Saved\SaveGames\Torrid_LastRain2.sav") -or
        (Test-Path -LiteralPath "$Sandbox\Saved\SaveGames\Torrid_LastRain.sav")) { throw 'Unexpected profile' }
    Test-RainScene 'Finish' @('area=1', 'dialogue=1', 'finale=1')
}
Test-RainScene 'Vault' @('area=2')
