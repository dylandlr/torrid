param([switch]$Verify,[switch]$Probe,[switch]$Repair,[switch]$Cicada,[switch]$Flight,[switch]$Service)
$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot
$ue=if ($env:UE_ROOT) { $env:UE_ROOT } else { 'C:\Program Files\Epic Games\UE_5.9' }
$exe=Join-Path $ue 'Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
$log=Join-Path $root $(if($Verify){'Saved\Logs\NativeCheck.log'}else{'Saved\Logs\NativeImport.log'})
$flags=if($Verify){@('-AllowCommandletRendering','-d3d12','-RenderOffscreen','-CheckNative')}else{@('-nullrhi')}
$flags=@($flags)
if($Service){
    $flags+='-ServiceWorks'
    $log=Join-Path $root $(if($Verify){'Saved\Logs\ServiceVerify.log'}else{'Saved\Logs\ServiceImport.log'})
}
if($Flight){
    $flags+='-StormFlight'
    $log=Join-Path $root $(if($Verify){'Saved\Logs\FlightVerify.log'}else{'Saved\Logs\FlightImport.log'})
}
if($Repair -and ($Verify -or $Probe)){throw 'Repair must run separately.'}
if($Cicada){$flags+='-Cicada'}
if($Probe){$flags+='-ProbeNative'}
if($Repair){$flags+='-RepairNative'}
& $exe "$root\Torrid.uproject" -run=pythonscript "-script=$root\Tools\import_native.py" @flags -asynctexturecompilation=0 -asyncstaticmeshcompilation=0 "-ini:Engine:[SystemSettings]:Interchange.FeatureFlags.Import.FBX=0" -unattended -NoP4 -NoSplash -NoSound "-abslog=$log" -stdout -FullStdOutLogOutput | Select-String 'VEY_NATIVE|LogPython: Error|Critical error|LogMaterial: Error|Commandlet execution' | ForEach-Object {$_.Line.Substring(0,[math]::Min(230,$_.Line.Length))}
if($LASTEXITCODE -or !(Select-String -LiteralPath $log -Pattern "VEY_NATIVE_OK" -Quiet)) {throw "See $log"}
