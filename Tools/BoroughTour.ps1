param([switch]$Census,[switch]$Candidate,[int]$Width=1600)
$ErrorActionPreference='Stop'
$Root=Split-Path $PSScriptRoot
$UserDir="$Root\Saved\TorridQA-Borough"
$Log="$Root\Saved\Logs\BoroughTour.log"
$Start=Get-Date
$Height=[int]($Width*9/16)
$Argv=@("-UserDir=`"$UserDir`"","-TideTest=BoroughTour","-windowed","-ResX=$Width","-ResY=$Height","-ForceRes","-RenderOffscreen","-Unattended","-NoSplash","-NoScreenMessages","-NoSteam","-NoSound","-Abslog=`"$Log`"")
if($Census){$Argv+='-Census'}
$Executable="$Root\Builds\Windows\Torrid.exe"
if($Candidate){
  $Executable="$Root\Builds\Windows\Torrid\Binaries\Win64\TorridRegionTest-$PID.exe"
  if(Test-Path -LiteralPath $Executable){throw 'Existing test path'}
  $Source="$Root\Binaries\Win64\Torrid.exe"
  $Hash=(Get-FileHash -LiteralPath $Source).Hash
  New-Item -ItemType HardLink -Path $Executable -Target $Source | Out-Null
}
try {
  $Job=Start-Process -FilePath $Executable -ArgumentList $Argv -PassThru -WindowStyle Hidden -WorkingDirectory $Root
  if(!$Job.WaitForExit(320000)){throw 'Tour timed out'}
  Select-String -Path $Log -Pattern 'TORRID REGION|TORRID CENSUS|: Error:|Fatal error' |Select-Object -Last 22|ForEach-Object Line
  if($Job.ExitCode -ne 0 -or (Get-Item $Log).LastWriteTime -lt $Start -or !(Select-String -Path $Log -Pattern 'TORRID REGION PASS' -Quiet)){throw 'BoroughTour failed'}
  if(Select-String -Path $Log -Pattern 'TORRID .* FAIL|Ensure condition failed|: Error:|Fatal error' -Quiet){throw 'An error occurred during BoroughTour'}
  foreach($N in 'Kettle','Tram','Portico','Lobby','Tenants','Lane','Narrows','Yard','Orchard','Hospital','SteamCab','Trade','MarketTrade','ShopHall','MarketHall','ShopFloor','MarketFloor','WaterGate','Sewer','NightMarket','Bunker','SaltMine','PearClaim','Eighteen','SaltApron'){
    $F=Get-Item -LiteralPath "$UserDir\Saved\Screenshots\$N.png"
    if($F.LastWriteTime -lt $Start -or $F.Length -lt 30000){throw "Missing image $N"}
  }
} finally {
  if($Candidate -and $Job.HasExited -and (Get-FileHash -LiteralPath $Executable).Hash -eq $Hash -and (Get-FileHash -LiteralPath $Source).Hash -eq $Hash){Remove-Item -LiteralPath $Executable}
}
