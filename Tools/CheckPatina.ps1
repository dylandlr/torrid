param([switch]$ReuseCaptures)
$ErrorActionPreference='Stop'
Push-Location (Split-Path $PSScriptRoot)
try {
    if(!$ReuseCaptures){
        foreach($mode in 'Portrait','Port','Starboard','Loupe','Collar','Film'){
            foreach($ed in 'Brine','Marl'){
                $arglist=@('-B','Tools/test_player_sable.py','--scratch','--patina','--edition',$ed)
                if($mode -ne 'Portrait'){$arglist+=('--'+$mode.ToLower())}
                & python @arglist
                if($LASTEXITCODE){throw "$ed $mode failed"}
            }
        }
    }
    foreach($name in 'verify_sable','flax_surfaces','sable_sheets','patina_regions','umber_details','sable_comparison','umber_continuity'){
        & python -B "Tools/$name.py" --patina
        if($LASTEXITCODE){throw "$name failed"}
    }
    $blender=if($env:BLENDER_EXE){$env:BLENDER_EXE}else{'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe'}
    & $blender -b --factory-startup --disable-autoexec -t 3 --python-exit-code 1 -P Tools/umber_replay.py -- --patina
    if($LASTEXITCODE){throw 'Replay failed'}
    & node Tools/check_patina.cjs
    if($LASTEXITCODE){throw 'Review page check failed'}
} finally {
    Pop-Location
}
