param([ValidateRange(0,7)][int]$From=0)
$ErrorActionPreference='Stop'
$Root=Split-Path $PSScriptRoot
$UserDir="$Root\Saved\TorridQA-Rounds"
$Log="$Root\Saved\Logs\RoundsFilm.log"
$started=Get-Date
$ArgsList=@("-UserDir=`"$UserDir`"", "-TideTest=Reel", "-RoundsTour", "-FromTake=$From", "-windowed", "-ResX=1920","-ResY=1080","-ForceRes","-RenderOffscreen","-Unattended","-NoSound","-NoSplash","-NoScreenMessages","-NoSteam","-Abslog=`"$Log`"")
$Job=Start-Process -FilePath "$Root\Builds\Windows\Torrid.exe" -ArgumentList $ArgsList -PassThru -WindowStyle Hidden -WorkingDirectory $Root
if(!$Job.WaitForExit(500000)){throw 'Capture timed out'}
Select-String -Path $Log -Pattern 'TORRID CAMERA|Fatal error|Error:' | Select-Object -Last 13 | ForEach-Object Line
if($Job.ExitCode -ne 0 -or (Get-Item $Log).LastWriteTime -lt $started -or !(Select-String -Path $Log -Pattern 'TORRID CAMERA COMPLETE' -Quiet)){throw "Camera pass incomplete. Inspect $Log"}
$frames=@(Get-ChildItem -Path "$UserDir\Saved\RoundsFilm\Take????.jpg" -File | Where-Object LastWriteTime -GE $started)
if($frames.Count -ne (8-$From)*96){throw "Missing frames. Found $($frames.Count)"}
