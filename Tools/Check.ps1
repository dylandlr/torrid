param(
    [ValidateSet("WardPeople","WardFollow","WardWork","Neighbor","Wards","Avenue","StreetMap","Infirmary","Residents","CourtYard","WardBook","WardDye","WardHall","WardEntry","WardEast","WardWest","Bell","Festival","Album","Finder","Archive","Letter","Files","Title","Origin","Iona","Walk","Lens","Gallery","Detail","Book","End","Vista","Pump","Deck","Mercy","Actor","Mara","Sef","KeeperFace","Vault","Sanctum","Crossing","Gate","VaultBook","Seed","Movie","Character","VaultEnd","Play","Pool","Settings","Quay","Market","Airship","Alarm","QuayBook","Copper")]
    [string[]]$Shots = @("Title","Walk","Iona","Book","Lens","End"),
    [int]$Width = 1440,
    [switch]$Standalone,
    [ValidateSet("Main","Display")][string]$Group="Main"
)
$ErrorActionPreference = 'Stop'
$Root = Split-Path $PSScriptRoot
$Engine = if ($env:UE_ROOT) { $env:UE_ROOT } else { 'C:\Program Files\Epic Games\UE_5.9' }
$Exe = "$Engine\Engine\Binaries\Win64\UnrealEditor.exe"
$Save = "$Root\Saved"
$Launch = @("`"$Root\Torrid.uproject`"", "-game")
if ($Standalone) {
    $Exe = "$Root\Builds\Windows\Torrid.exe"
    $UserDir = "$Root\Saved\TorridQA-Captures"
    if($Group -eq "Display"){$UserDir+="-Display"}
    $Save = "$UserDir\Saved"
    $Launch = @("-UserDir=`"$UserDir`"")
}
$Height = [int]($Width * 9/16)
foreach ($Shot in $Shots) {
    $Log = "$Root\Saved\Logs\Check-$Shot.log"
    $Output = "$Save\Screenshots\$Shot.png"
    $Arguments = $Launch + @("-TideTest=$Shot","-windowed","-ResX=$Width","-ResY=$Height","-ForceRes","-RenderOffscreen","-Unattended","-NoSound","-NoSplash","-NoLiveCoding","-NoP4","-NoScreenMessages","-NoSteam","-Abslog=`"$Log`"")
    $Time = Get-Date
    $Job = Start-Process -FilePath $Exe -ArgumentList $Arguments -PassThru -WindowStyle Hidden -WorkingDirectory $Root
    if (!$Job.WaitForExit(235000)) { throw "Capture timed out for $Shot. See $Log" }
    if (Test-Path $Log) {
        Select-String -Path $Log -Pattern 'TORRID (?!FIGURE)|Error:|Fatal error|Failed to compile Material' | Select-Object -Last 10 | ForEach-Object Line
    }
    if ($Job.ExitCode -ne 0 -or !(Test-Path $Output) -or (Get-Item $Output).LastWriteTime -lt $Time) {
        throw "Capture failed for $Shot (exit code $($Job.ExitCode)). See $Log"
    }
    if(Select-String -Path $Log -Pattern 'TORRID .* FAIL|TORRID REEL invalid|TORRID REEL decode failed|Fatal error|Ensure condition failed|Failed to compile Material|: Error:' -Quiet) { throw "Runtime check failed in $Log" }
    Copy-Item -LiteralPath $Output -Destination "$Root\Previews\$Shot.png"
}
