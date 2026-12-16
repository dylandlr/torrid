$ErrorActionPreference='Stop'
$dir=(Resolve-Path -LiteralPath "$PSScriptRoot/../Builds/NineWells/Windows").Path
foreach($lead in 'Marl','Brine'){
$ini=' "-ini:Engine:[SystemSettings]:r.Streaming.Boost=2.5,[SystemSettings]:r.Streaming.FramesForFullUpdate=2"'
$file=Join-Path $dir "Play $lead Detail.cmd"
if(Test-Path -LiteralPath $file){throw 'Existing launcher'}
$orig=Get-Content -Raw -LiteralPath (Join-Path $dir "Play $lead.cmd")
if(!$orig.Contains(' -NoSteam')){throw 'Missing flags'}
Set-Content -LiteralPath $file -Encoding Ascii -Value $orig.Replace(' -NoSteam',($ini+' -NoSteam'))
}
