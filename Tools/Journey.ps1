# Repeatable normal-game runs, including a cold reload. Never touch a player's saves.
$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot
$exe="$root\Builds\Windows\Torrid.exe"
$suite="TorridQA-$([guid]::NewGuid().ToString('N').Substring(0,12))"
$qa=(New-Item -ItemType Directory -Path "$root\Saved\$suite").FullName
Write-Output "Isolated QA folder $qa"
function Invoke-TorridScenario([string]$Scenario,[string]$UserFolder){
    $log="$root\Saved\Logs\Journey-$Scenario.log"
    $argsList=@("-UserDir=`"$UserFolder`"","-TideJourney=$Scenario","-windowed","-ResX=1600","-ResY=900","-ForceRes","-RenderOffscreen","-Unattended","-NoSplash","-NoSteam","-NoScreenMessages","-Abslog=`"$log`"")
    $started=Get-Date
    $job=Start-Process -FilePath $exe -ArgumentList $argsList -WorkingDirectory $root -WindowStyle Hidden -PassThru
    if(!$job.WaitForExit(700000)){throw "Timed out in $Scenario"}
    $result=Select-String -Path $log -Pattern 'TORRID JOURNEY|: Error:|Fatal error|Ensure condition failed|Failed to compile Material'
    $result | Select-Object -Last 8 | ForEach-Object Line
    if($job.ExitCode -ne 0 -or (Get-Item $log).LastWriteTime -lt $started -or
       !($result -match "TORRID JOURNEY PASS $Scenario ") -or ($result -match 'FAIL|: Error:|Fatal error|Ensure condition failed|Failed to compile Material')){
        Select-String -Path $log -Pattern 'TORRID STEP'|Select-Object -Last 3|ForEach-Object Line
        throw "Failed $Scenario. See $log"
    }
}
# A first launch with no file must open on the street.
$new=(New-Item -ItemType Directory -Path "$root\Saved\$suite-Streets").FullName
Invoke-TorridScenario Streets $new
if(!(Test-Path "$new\Saved\SaveGames\Torrid_LastRain.sav")){throw 'The new story was not saved'}
Invoke-TorridScenario Start $qa
$slot="$qa\Saved\SaveGames\Torrid_LastRain2.sav"
if(!(Test-Path $slot) -or (Test-Path "$qa\Saved\SaveGames\Torrid_LastRain.sav")){throw 'Wrong profile'}
# A file saved in the auction hall must open on the street too and lose nothing. Run it on a copy.
$kept=(New-Item -ItemType Directory -Path "$root\Saved\$suite-Kept").FullName
Copy-Item -LiteralPath "$qa\Saved" -Destination $kept -Recurse
Invoke-TorridScenario StreetsKept $kept
Invoke-TorridScenario Finish $qa
if(!(Test-Path "$qa\Saved\SaveGames\Torrid_Collection.sav")){throw 'Missing ending archive'}
# Simulate an obsolete property on a separate COPY of the synthetic save.
$guard=(New-Item -ItemType Directory -Path "$root\Saved\$suite-Guard").FullName
$fixture=(New-Item -ItemType Directory -Path "$guard\Saved\SaveGames").FullName
Copy-Item -LiteralPath "$qa\Saved\Config" -Destination "$guard\Saved" -Recurse
$copy="$fixture\Torrid_LastRain2.sav"
$data=[IO.File]::ReadAllBytes($slot)
$idx=[Text.Encoding]::ASCII.GetString($data).IndexOf("Marks`0",[StringComparison]::OrdinalIgnoreCase)
if($idx -lt 0){throw 'No Marks field found'}
$data[$idx]=[byte][char]'Z'
[IO.File]::WriteAllBytes($copy,$data)
$original=(Get-FileHash $copy).Hash
Invoke-TorridScenario Guard $guard
if((Get-FileHash $copy).Hash -ne $original){throw 'Incompatible slot was overwritten'}
Write-Output 'PASS cold resume, profile isolation, ending archive and incompatible save protection'
Invoke-TorridScenario Meet $qa
Invoke-TorridScenario Directory $qa
Invoke-TorridScenario City $qa
Write-Output 'PASS all eighteen interiors, records and return from city'
