$ErrorActionPreference='Stop'
Push-Location (Split-Path $PSScriptRoot)
try {
$html=Get-Content -Raw -Encoding UTF8 Previews/Weave.html
$js=(($html -split '<script>')[1] -split '</script>')[0]
$js | node --check
if($LASTEXITCODE){throw 'Invalid review JavaScript'}
foreach($hit in [regex]::Matches($html,'(?:href|src|poster)="([^"]+)"')){
    $ref=$hit.Groups[1].Value
    if(!(Test-Path -LiteralPath "Previews/$ref")){throw "Missing $ref"}
}
foreach($cut in @('Brine','Marl')){
 foreach($file in @('Rest','Feet','Stride','Palm','Knuckles','Seed','Listen','Walk','Sprint','Outfit','Unhood','Inspect','Turn','Extend','Foundation','Dressed','Reach','Fit0','Fit1','Fit2','Fit3','Fit4','Fit5','Fit6','Fit7','Fit8','Fit9','Fit10','Fit11','Fit12','Fit13','Tailor')){
    if(!(Test-Path -LiteralPath "Previews/$cut/$file.png")){throw "Missing $cut/$file"}
 }
}
'PASS local review assets, 64 stills and script parse'
} finally { Pop-Location }
