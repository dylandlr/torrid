param([switch]$ReuseCaptures)
$ErrorActionPreference='Stop'
Push-Location (Split-Path $PSScriptRoot)
try {
    if(!$ReuseCaptures){
        foreach($mode in 'Portrait','Port','Starboard','Loupe','Collar','Film'){
            foreach($ed in 'Brine','Marl'){
                $arglist=@('-B','Tools/test_player_sable.py','--scratch','--flax','--edition',$ed)
                if($mode -ne 'Portrait'){$arglist+=('--'+$mode.ToLower())}
                & python @arglist
                if($LASTEXITCODE){throw "$ed $mode failed"}
            }
        }
    }
    foreach($name in 'verify_sable','flax_surfaces','sable_sheets','flax_details','sable_comparison','flax_continuity'){
        & python -B "Tools/$name.py" --flax
        if($LASTEXITCODE){throw "$name failed"}
    }
    & node Tools/check_flax.cjs
    if($LASTEXITCODE){throw 'Review page check failed'}
} finally {
    Pop-Location
}
