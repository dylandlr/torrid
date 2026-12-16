$ErrorActionPreference='Stop'
$dir=(Resolve-Path -LiteralPath "$PSScriptRoot/../Builds/Canopy/Windows").Path
foreach($lead in 'Play Marl','Play Brine','Test the Valve'){
    $source=if($lead -eq 'Test the Valve'){"$lead.cmd"}else{"$lead Detail.cmd"}
    $name=Join-Path $dir "$lead Fine.cmd"
    if(Test-Path -LiteralPath $name){throw 'Preserve existing launcher'}
    $orig=Get-Content -Raw -LiteralPath (Join-Path $dir $source)
    if(!$orig.Contains('FramesForFullUpdate=2')){throw 'Unexpected settings'}
    $new=$orig.Replace('FramesForFullUpdate=2','FramesForFullUpdate=1,[SystemSettings]:r.Streaming.MaxTempMemoryAllowed=192')
    Set-Content -LiteralPath $name -Encoding Ascii -Value $new.TrimEnd()
}
$file=Join-Path $dir 'Walk the Exchanges.cmd'
if(Test-Path -LiteralPath $file){throw 'Existing launcher'}
$valve=Get-Content -Raw -LiteralPath (Join-Path $dir 'Test the Valve Fine.cmd')
Set-Content -LiteralPath $file -Encoding Ascii -Value $valve.Replace(' -AtDunborne','').Replace('TestVisit','ExchangeVisit').TrimEnd()
