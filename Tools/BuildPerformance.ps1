[CmdletBinding()]
param([Parameter(Mandatory=$true)][ValidatePattern('^[A-Za-z][A-Za-z0-9_]{1,31}$')][string]$Edition,
 [ValidateSet('Build','Voice','Import')][string]$Stage='Build',
 [string]$Blender='C:\Program Files\Blender Foundation\Blender 5.3\blender.exe')
$ErrorActionPreference='Stop'
$prior=$env:TORRID_PERFORMANCE_EDITION
Push-Location (Split-Path $PSScriptRoot)
try{
    $env:TORRID_PERFORMANCE_EDITION=$Edition
    if($Stage -eq 'Import'){
        & .\Tools\ImportExpressions.ps1
    }elseif($Stage -eq 'Voice'){
        python -B Tools/player_voice.py $Edition
        if($LASTEXITCODE){throw 'Missing Fish Audio source or invalid articulation cues.'}
    }else{
        if(Test-Path "Content/Workshop/Player/$Edition/SK_Rigger_Performance.uasset"){throw 'Use a fresh edition for revised facial geometry.'}
        if(!(Test-Path "Art/Player/$Edition/Head.glb")){throw 'Prepare an unhooded head before rigging expressions.'}
        & $Blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P Tools/player_expression.py -- $Edition
        if($LASTEXITCODE){throw 'Expression rig failed'}
    }
}finally{
    $env:TORRID_PERFORMANCE_EDITION=$prior
    Pop-Location
}
