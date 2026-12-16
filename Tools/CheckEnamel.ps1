param([switch]$ReuseCaptures)
$ErrorActionPreference='Stop'
Push-Location (Split-Path $PSScriptRoot)
try {
    if(!$ReuseCaptures){
        foreach($mode in 'Portrait','Control','Loupe','Collar','Film'){
            foreach($ed in 'Brine','Marl'){
                $arglist=@('-B','Tools/test_player_sable.py','--scratch','--enamel','--edition',$ed)
                if($mode -eq 'Control'){$arglist+='--nofill'}
                elseif($mode -ne 'Portrait'){$arglist+=('--'+$mode.ToLower())}
                & python @arglist
                if($LASTEXITCODE){throw "$ed $mode failed"}
            }
        }
    }
    foreach($name in 'verify_sable','sable_sheets','enamel_details','sable_comparison','enamel_continuity'){
        & python -B "Tools/$name.py" --enamel
        if($LASTEXITCODE){throw "$name failed"}
    }
    & node Tools/check_enamel.cjs
    if($LASTEXITCODE){throw 'Review page check failed'}
} finally {
    Pop-Location
}
