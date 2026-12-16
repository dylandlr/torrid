# Run the actual conversation camera on each of the islands and sky bridges.
$ErrorActionPreference='Stop'
$Root=Split-Path $PSScriptRoot
$UserDir="$Root\Saved\TorridQA-Waterfront"
$Log="$Root\Saved\Logs\WaterTour.log"
$started=Get-Date
$ArgsList=@("-UserDir=`"$UserDir`"", "-TideTest=WaterTour", "-windowed", "-ResX=1920","-ResY=1080","-ForceRes","-RenderOffscreen","-Unattended","-NoSound","-NoSplash","-NoScreenMessages","-NoSteam","-Abslog=`"$Log`"")
$Job=Start-Process -FilePath "$Root\Builds\Windows\Torrid.exe" -ArgumentList $ArgsList -PassThru -WindowStyle Hidden -WorkingDirectory $Root
if(!$Job.WaitForExit(500000)){throw 'Capture timed out'}
Select-String -Path $Log -Pattern 'TORRID WATER|TORRID fitted|cornea registration|Fatal error|Error:' | Select-Object -Last 13 | ForEach-Object Line
if($Job.ExitCode -ne 0 -or (Get-Item $Log).LastWriteTime -lt $started -or !(Select-String -Path $Log -Pattern 'TORRID WATER PASS 6 bridges 6 islands 6 speakers 5 signatures 2 rulings' -Quiet)){throw "Camera pass incomplete. Inspect $Log"}
$frames=@(Get-ChildItem -Path "$UserDir\Saved\Screenshots\*.png" -File | Where-Object LastWriteTime -GE $started)
if($frames.Count -ne 27){throw "Missing frames. Found $($frames.Count)"}
