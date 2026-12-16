param([ValidateSet('DriverTour','CityTour')][string]$Test='CityTour',[int]$Width=1600)
$ErrorActionPreference='Stop'
$Root=Split-Path $PSScriptRoot
$UserDir="$Root\Saved\TorridQA-$Test"
$Log="$Root\Saved\Logs\$Test.log"
$Start=Get-Date
$Height=[int]($Width*9/16)
$Argv=@("-UserDir=`"$UserDir`"","-TideTest=$Test","-windowed","-ResX=$Width","-ResY=$Height","-ForceRes","-RenderOffscreen","-Unattended","-NoSplash","-NoScreenMessages","-NoSteam","-AudioMixer","-AudioMixerPlatform=AudioMixerNull","-Abslog=`"$Log`"")
$Job=Start-Process -FilePath "$Root\Builds\Windows\Torrid.exe" -ArgumentList $Argv -PassThru -WindowStyle Hidden -WorkingDirectory $Root
if(!$Job.WaitForExit(320000)){throw 'Tour timed out'}
$Tag=if($Test -eq 'CityTour'){'TORRID COUNTERS PASS 24 returns 6 cases'}else{'TORRID DRIVER PASS 6 cars 3 boats'}
Select-String -Path $Log -Pattern 'TORRID DRIVER|TORRID COUNTERS|TORRID HARBOUR|: Error:|Fatal error' |Select-Object -Last 12|ForEach-Object Line
if($Job.ExitCode -ne 0 -or (Get-Item $Log).LastWriteTime -lt $Start -or !(Select-String -Path $Log -Pattern $Tag -Quiet)){throw "Incomplete $Test"}
if(Select-String -Path $Log -Pattern 'TORRID .* FAIL|Ensure condition failed|: Error:|Fatal error' -Quiet){throw "An error occurred in $Test"}
$Frames=@(Get-ChildItem "$UserDir\Saved\Screenshots\*.png" |Where-Object LastWriteTime -GE $Start)
if(($Test -eq 'CityTour' -and $Frames.Count -ne 27) -or ($Test -eq 'DriverTour' -and $Frames.Count -ne 4)){throw "Missing frames $($Frames.Count)"}
Write-Output "$Test passed with $($Frames.Count) captured views"
