# Import the Thenar hand and its sleeve together, verify each, and prove nothing under Content was written.
# Needs the `unreal` claim, no other Unreal of ours running, and the source files placed as Saved\OakumHelmet\IMPORT.md says.
$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot
foreach($f in 'Art\Rill\Thenar\SK_Thenar.fbx','Art\Rill\Thenar\Fit.json','Art\Rill\Thenar\Normal.png','Art\Rill\Thenar\Roughness.png','Saved\Studio\Rill\ThenarFull.json','Art\Tessera\Thenar\SK_TesseraThenar.fbx','Art\Tessera\Thenar\Gauge.json') {
    if(!(Test-Path -LiteralPath (Join-Path $root $f))){throw "Missing $f"}
}
function Get-ContentState {
    $seen=@{}
    # The trailing separator makes this read through the Content junction.
    foreach($f in Get-ChildItem -LiteralPath (Join-Path $root 'Content\') -Recurse -File -Force){$seen[$f.FullName]="$($f.LastWriteTimeUtc.Ticks) $($f.Length)"}
    if($seen.Count -lt 100){throw "Only $($seen.Count) files read under Content"}
    $seen
}
$before=Get-ContentState
$palm=$env:TORRID_PALM
try {
    & "$PSScriptRoot\ImportNacre.ps1" -Hand Thenar
    & "$PSScriptRoot\ImportNacre.ps1" -Hand Thenar -Verify
    & "$PSScriptRoot\ImportTessera.ps1" -Hand Thenar
    & "$PSScriptRoot\ImportTessera.ps1" -Hand Thenar -Verify
} finally {
    $env:TORRID_PALM=$palm
    $after=Get-ContentState
    $changed=@(@($before.Keys)+@($after.Keys) | Sort-Object -Unique | Where-Object {$before[$_] -ne $after[$_]})
    "THENAR Content files before $($before.Count), after $($after.Count), changed $($changed.Count)"
    $changed | Select-Object -First 20
}
if($changed.Count){throw 'Files under Content changed during the import. Another thread may have written them; check the list.'}
'THENAR_IMPORT_OK'
