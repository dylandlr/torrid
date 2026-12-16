# Run the player camera at every ground-floor approach.
$ErrorActionPreference='Stop'
$Root=Split-Path $PSScriptRoot
$UserDir="$Root\Saved\TorridQA-Frontages"
$Log="$Root\Saved\Logs\Frontages.log"
$started=Get-Date
$ArgsList=@("-UserDir=`"$UserDir`"", "-TideTest=Frontages", "-windowed", "-ResX=1920","-ResY=1080","-ForceRes","-RenderOffscreen","-Unattended","-NoSound","-NoSplash","-NoScreenMessages","-NoSteam","-Abslog=`"$Log`"")
$Job=Start-Process -FilePath "$Root\Builds\Windows\Torrid.exe" -ArgumentList $ArgsList -PassThru -WindowStyle Hidden -WorkingDirectory $Root
if(!$Job.WaitForExit(500000)){throw 'Capture timed out'}
Select-String -Path $Log -Pattern 'TORRID FRONTAGES|TORRID fitted|cornea registration|Fatal error|Error:' | Select-Object -Last 13 | ForEach-Object Line
if($Job.ExitCode -ne 0 -or (Get-Item $Log).LastWriteTime -lt $started -or !(Select-String -Path $Log -Pattern 'TORRID FRONTAGES PASS 18' -Quiet)){throw "Camera pass incomplete. Inspect $Log"}
$frames=@(Get-ChildItem -Path "$UserDir\Saved\Screenshots\Front??.png" -File | Where-Object LastWriteTime -GE $started)
if($frames.Count -ne 18){throw "Missing frames. Found $($frames.Count)"}
if(@(Select-String -Path $Log -Pattern 'TORRID fitted corneas').Count -ne 4){throw "Missing eye registration"}

