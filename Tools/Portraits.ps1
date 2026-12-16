# Run the actual conversation camera on each of the 26 speaking characters.
$ErrorActionPreference='Stop'
$Root=Split-Path $PSScriptRoot
$UserDir="$Root\Saved\TorridQA-Portraits"
$Log="$Root\Saved\Logs\PortraitSeries.log"
$started=Get-Date
$ArgsList=@("-UserDir=`"$UserDir`"", "-TideTest=PortraitSeries", "-windowed", "-ResX=1920","-ResY=1080","-ForceRes","-RenderOffscreen","-Unattended","-NoSound","-NoSplash","-NoScreenMessages","-NoSteam","-Abslog=`"$Log`"")
$Job=Start-Process -FilePath "$Root\Builds\Windows\Torrid.exe" -ArgumentList $ArgsList -PassThru -WindowStyle Hidden -WorkingDirectory $Root
if(!$Job.WaitForExit(500000)){throw 'Capture timed out'}
Select-String -Path $Log -Pattern 'TORRID PORTRAITS|TORRID fitted|cornea registration|Fatal error|Error:' | Select-Object -Last 13 | ForEach-Object Line
if($Job.ExitCode -ne 0 -or (Get-Item $Log).LastWriteTime -lt $started -or !(Select-String -Path $Log -Pattern 'TORRID PORTRAITS PASS 26' -Quiet)){throw "Camera pass incomplete. Inspect $Log"}
$frames=@(Get-ChildItem -Path "$UserDir\Saved\Screenshots\Portrait??.png" -File | Where-Object LastWriteTime -GE $started)
if($frames.Count -ne 26){throw "Missing frames. Found $($frames.Count)"}
if(@(Select-String -Path $Log -Pattern 'TORRID fitted corneas').Count -ne 4){throw "Missing eye registration"}
