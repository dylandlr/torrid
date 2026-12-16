[CmdletBinding()]
param(
    [ValidateSet('Prepare','Build','Check','Import','Verify','Audition','Proof')][string]$Stage='Check',
    [ValidatePattern('^[A-Za-z][A-Za-z0-9_]{1,39}$')][string[]]$Role,
    [string]$Blender = 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe'
)
$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot
Push-Location $root
try{
    $cfg=Get-Content -Raw -Encoding UTF8 Art/Cast/Roles.json|ConvertFrom-Json
    if(!$Role -and $Stage -in 'Prepare','Build'){throw 'Choose a new resident with -Role.'}
    if(!$Role){$Role=@($cfg.PSObject.Properties.Name)}
    foreach($id in $Role){
        if($id -cnotmatch '^[A-Za-z][A-Za-z0-9_]{1,39}$'){throw 'Use a unique ASCII asset ID.'}
        if($Stage -ne 'Prepare' -and $id -cnotin $cfg.PSObject.Properties.Name){throw "Missing measurements for $id"}
        if($Stage -in 'Build','Prepare' -and ((Test-Path "Art/Cast/$id/Verified.json") -or (Test-Path "Art/Cast/$id/Pending.json"))){
            throw "$id already has a pending or verified UE import. Use a new ID for changes."
        }
    }
    function Invoke-CastStep([string]$Tool,[string[]]$Options){
        & python -B "Tools/$Tool.py" @Options
        if($LASTEXITCODE){throw "$Tool failed with $LASTEXITCODE"}
    }
    function Invoke-CastBlender([string]$Tool){
        & $Blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P "$root/Tools/$Tool.py" -- @Role
        if($LASTEXITCODE){throw "$Tool failed with $LASTEXITCODE"}
    }
    if($Stage -in 'Prepare','Build'){
        Invoke-CastStep cast_source $Role
        Invoke-CastStep cast_measure $Role
    }
    if($Stage -eq 'Build'){
        New-Item -ItemType Directory -Force -Path 'Previews/Cast'|Out-Null
        Invoke-CastStep cast_gate $Role
        foreach($step in 'cast_finish','cast_trim','cast_mesh'){Invoke-CastStep $step $Role}
        Invoke-CastBlender cast_rig
        Invoke-CastStep check_cast $Role
        Invoke-CastBlender cast_reload
        Invoke-CastBlender cast_studio
    }
    if($Stage -in 'Check','Verify','Import','Audition','Proof'){
        Invoke-CastStep check_cast $Role
        if($Stage -eq 'Import'){& "$PSScriptRoot/ImportCast.ps1" -Role $Role}
        if($Stage -in 'Import','Verify'){& "$PSScriptRoot/ImportCast.ps1" -Role $Role -Verify}
        if($Stage -in 'Verify','Import','Audition','Proof'){Invoke-CastStep check_cast ($Role+@('--verified'))}
        if($Stage -eq 'Audition'){
            foreach($id in $Role){
                Invoke-CastStep test_cast_pipeline @('--resident',$id,'--publish')
                Invoke-CastStep test_cast_pipeline @('--resident',$id,'--editor')
            }
        }
        if($Stage -eq 'Proof'){
            Invoke-CastStep test_cast_pipeline @('--publish')
            Invoke-CastStep test_cast_pipeline @('--editor')
            Invoke-CastStep test_cast_pipeline @('--film','--publish')
            Invoke-CastStep test_reeds @('--standalone','Builds/Cast/Windows','--cast')
        }
    }
}finally{Pop-Location}
