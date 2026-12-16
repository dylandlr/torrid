# Run the actual conversation camera on each of the 19 upper rooms.
$ErrorActionPreference='Stop'
$Root=Split-Path $PSScriptRoot
$UserDir="$Root\Saved\TorridQA-Upstairs"
$Log="$Root\Saved\Logs\UpperTour.log"
$started=Get-Date
$ArgsList=@("-UserDir=`"$UserDir`"", "-TideTest=UpperTour", "-windowed", "-ResX=1920","-ResY=1080","-ForceRes","-RenderOffscreen","-Unattended","-NoSound","-NoSplash","-NoScreenMessages","-NoSteam","-Abslog=`"$Log`"")
$Job=Start-Process -FilePath "$Root\Builds\Windows\Torrid.exe" -ArgumentList $ArgsList -PassThru -WindowStyle Hidden -WorkingDirectory $Root
if(!$Job.WaitForExit(500000)){throw 'Capture timed out'}
Select-String -Path $Log -Pattern 'TORRID UPPER|TORRID fitted|cornea registration|Fatal error|Error:' | Select-Object -Last 13 | ForEach-Object Line
if($Job.ExitCode -ne 0 -or (Get-Item $Log).LastWriteTime -lt $started -or !(Select-String -Path $Log -Pattern 'TORRID UPPER PASS 19' -Quiet)){throw "Camera pass incomplete. Inspect $Log"}
$frames=@(Get-ChildItem -Path "$UserDir\Saved\Screenshots\Loft??.png" -File | Where-Object LastWriteTime -GE $started)
if($frames.Count -ne 19){throw "Missing frames. Found $($frames.Count)"}
