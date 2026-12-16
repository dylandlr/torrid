[CmdletBinding()]
param(
    [ValidateSet('Plan','Build','Import','Verify','Check','Package','Proof')][string]$Stage='Check',
    [ValidatePattern('^[a-zA-Z][A-Za-z0-9_]{1,35}$')][string]$Edition,
    [string]$Brief='Art/Exchange/Brief.json',
    [string[]]$Select,
    [string]$Blender='C:\Program Files\Blender Foundation\Blender 5.3\blender.exe'
)
$ErrorActionPreference='Stop'
Push-Location (Split-Path $PSScriptRoot)
$prior=$env:TORRID_BLOCK
try{
    $env:TORRID_BLOCK=$Edition
    function Invoke-BlockTool([string]$Name,[string[]]$Params){
        & python -B "Tools/$Name.py" @Params
        if($LASTEXITCODE){throw "$Name failed"}
    }
    if($Stage -in 'Plan','Build'){
        if(!$Edition){throw 'Supply an edition name for a new layout.'}
        Invoke-BlockTool exchange_plan (@($Brief)+$Select)
        if($Stage -eq 'Build'){
            & $Blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P Tools/exchange_mesh.py
            if($LASTEXITCODE){throw 'Mesh export failed'}
        }
    }
    if($Stage -eq 'Check'){Invoke-BlockTool test_exchange_plan @()}
    if($Stage -eq 'Import'){& .\Tools\ImportExchange.ps1}
    if($Stage -in 'Import','Verify'){& .\Tools\ImportExchange.ps1 -Verify}
    if($Stage -in 'Package','Proof' -and $Edition){throw 'The proof cameras use the original six plots. Omit Edition.'}
    if($Stage -eq 'Package'){
        Invoke-BlockTool exchange_layout @()
        & .\Tools\Build.ps1 Torrid
        if($LASTEXITCODE){throw 'Game failed to compile'}
        & .\Tools\BuildWorkshop.ps1
        if($LASTEXITCODE){throw 'Editor failed to compile'}
        & .\Tools\PackageExchange.ps1 -SkipBuild
        if($LASTEXITCODE){throw 'Stage failed'}
    }
    if($Stage -eq 'Proof'){
        Invoke-BlockTool test_exchange @('--publish')
        Invoke-BlockTool test_exchange @('--editor')
        Invoke-BlockTool test_exchange_shop @('--standalone','Builds/Exchange/Windows')
        Invoke-BlockTool test_exchange @('--film','--publish')
    }
}finally{$env:TORRID_BLOCK=$prior;Pop-Location}
