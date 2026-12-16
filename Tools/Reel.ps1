param([int]$Width=1920, [int]$From=0,[switch]$Walkthrough,[switch]$StreetTour,[switch]$Performance)
$ErrorActionPreference='Stop'
if(([int]$StreetTour.IsPresent+[int]$Walkthrough.IsPresent+[int]$Performance.IsPresent) -gt 1){throw 'Choose a single capture mode.'}
if($Performance -and ($From -lt 0 -or $From -gt 6)){throw 'Performance -From takes a shot index from 0 through 6.'}
$Root=Split-Path $PSScriptRoot
$Engine=if($env:UE_ROOT){ $env:UE_ROOT }else{ 'C:\Program Files\Epic Games\UE_5.9' }
$Height=[int]($Width*9/16)
$Log="$Root\Saved\Logs\Capture.log"
$ArgsList=@("`"$Root\Torrid.uproject`"", "-game", "-TideTest=Reel", "-FromTake=$From", "-windowed", "-ResX=$Width","-ResY=$Height","-ForceRes","-RenderOffscreen","-Unattended","-NoSound","-NoSplash","-NoLiveCoding","-NoP4","-NoScreenMessages","-NoSteam","-Abslog=`"$Log`"")
if($Performance){$ArgsList+="-Performance"}
if($StreetTour){$ArgsList+="-StreetTour"}
if($Walkthrough){$ArgsList+="-Walkthrough"}
$Job=Start-Process -FilePath "$Engine\Engine\Binaries\Win64\UnrealEditor.exe" -ArgumentList $ArgsList -PassThru -WindowStyle Hidden -WorkingDirectory $Root
$Job.WaitForExit()
Select-String -Path $Log -Pattern 'TORRID CAMERA|Fatal error|Error:' | Select-Object -Last 13 | ForEach-Object Line
if($Job.ExitCode -ne 0 -or !(Select-String -Path $Log -Pattern 'TORRID CAMERA COMPLETE' -Quiet)){ throw "Camera pass incomplete. Inspect $Log" }
