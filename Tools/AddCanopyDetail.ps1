$ErrorActionPreference='Stop'
$dir=(Resolve-Path -LiteralPath "$PSScriptRoot/../Builds/Canopy/Windows").Path
foreach($lead in 'Marl','Brine'){
$ini=' "-ini:Engine:[SystemSettings]:r.Streaming.Boost=2.5,[SystemSettings]:r.Streaming.FramesForFullUpdate=2"'
$file=Join-Path $dir "Play $lead Detail.cmd"
if(Test-Path -LiteralPath $file){throw 'Existing launcher'}
$orig=Get-Content -Raw -LiteralPath (Join-Path $dir "Play $lead.cmd")
if(!$orig.Contains(' -NoSteam')){throw 'Missing flags'}
Set-Content -LiteralPath $file -Encoding Ascii -Value $orig.Replace(' -NoSteam',($ini+' -NoSteam'))
}
$launcher=Join-Path $dir 'Test the Valve.cmd'
if(Test-Path -LiteralPath $launcher){throw 'Existing launcher'}
Set-Content -LiteralPath $launcher -Encoding Ascii -Value ('@echo off', 'cd /d "%~dp0"', ('start "" "%~dp0Torrid.exe" -AshStairs -WideCity -AtDunborne -NoSteam -NoScreenMessages -windowed -ResX=1920 -ResY=1080 "-UserDir=%~dp0TestVisit"'+$ini))
