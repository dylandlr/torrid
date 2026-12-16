$ErrorActionPreference='Stop'
$Root=Split-Path $PSScriptRoot
$Exe="$Root\Builds\Windows\Torrid.exe"
$UserDir="$Root\Saved\TorridQA-Aspect"
foreach($Case in @('Iona,1280,720','Origin,1024,768','Walk,2560,1080','Settings,2560,1440')){
    $Shot,$Width,$Height=$Case.Split(',')
    $Log="$Root\Saved\Logs\Aspect-$Shot.log"
    $Screen="$UserDir\Saved\Screenshots\$Shot.png"
    $Start=Get-Date
    $Params=@("-UserDir=`"$UserDir`"","-TideTest=$Shot","-windowed","-ResX=$Width","-ResY=$Height","-ForceRes","-RenderOffscreen","-Unattended","-NoSound","-NoSplash","-NoSteam","-Abslog=`"$Log`"")
    $Job=Start-Process -FilePath $Exe -ArgumentList $Params -WindowStyle Hidden -PassThru -WorkingDirectory $Root
    if(!$Job.WaitForExit(120000)){throw "Capture timed out for $Shot"}
    if($Job.ExitCode -ne 0 -or (Get-Item $Screen).LastWriteTime -lt $Start){throw "No new capture for $Shot"}
    Copy-Item -LiteralPath $Screen -Destination "$Root\Previews\$Shot-$Width.png"
    Select-String -Path $Log -Pattern 'Tracing Screenshot|TORRID TEST'|ForEach-Object Line
}
