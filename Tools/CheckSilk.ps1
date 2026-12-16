param([switch]$ReuseCaptures,[switch]$Archived)
$ErrorActionPreference='Stop'
Push-Location (Split-Path $PSScriptRoot)
try {
    if(!$ReuseCaptures){
        foreach($mode in 'Portrait','Port','Starboard','Loupe','Collar','Film'){
            foreach($ed in 'Brine','Marl'){
                $arglist=@('-B','Tools/test_player_sable.py','--scratch','--silk','--edition',$ed)
                if($mode -ne 'Portrait'){$arglist+=('--'+$mode.ToLower())}
                & python @arglist
                if($LASTEXITCODE){throw "$ed $mode failed"}
            }
        }
    }
    foreach($name in 'verify_sable','sable_sheets','silk_details','sable_comparison','silk_continuity'){
        $checkArgs=@('-B',"Tools/$name.py",'--silk')
        if($Archived -and $name -eq 'verify_sable'){$checkArgs+='--archived'}
        & python @checkArgs
        if($LASTEXITCODE){throw "$name failed"}
    }
    & node Tools/check_silk.cjs
    if($LASTEXITCODE){throw 'Review page check failed'}
} finally {
    Pop-Location
}
