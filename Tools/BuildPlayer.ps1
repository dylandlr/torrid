[CmdletBinding()]
param([ValidateSet('New','Prepare','Body','Build','Check','Preview','Import','Verify','Publish','Tailor','LOD')][string]$Stage='Check',
    [ValidatePattern('^[A-Za-z][A-Za-z0-9_]{1,31}$')][string]$Edition='Rigger',
    [ValidateSet('Brine','Marl')][string]$From='Brine',
    [string]$Blender='C:\Program Files\Blender Foundation\Blender 5.3\blender.exe')
$ErrorActionPreference='Stop'
$prior=$env:TORRID_PLAYER
Push-Location (Split-Path $PSScriptRoot)
function Invoke-RiggerStage([string]$Tool,[switch]$WithHands) {
    if($WithHands){
        & $Blender -b Art/HandsRig.blend --disable-autoexec --python-exit-code 1 -P "Tools/$Tool.py"
    }else{
        & $Blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P "Tools/$Tool.py"
    }
    if($LASTEXITCODE){throw "$Tool failed"}
}
try {
    $env:TORRID_PLAYER=$Edition
    $folder="Art/Player/$Edition"
    if($Stage -eq 'New'){
        if(Test-Path -LiteralPath $folder){throw 'Choose an unused player edition.'}
        $sources=@('Cut.json','Boot.glb','Hood.glb','Boot.glb.json','Hood.glb.json','Boot.png','Hood.png','Boot.png.json','Hood.png.json','T_Rigger_Hide_Base.png','T_Rigger_Hide_Base.png.json','Head.glb','Head.glb.json','Head.png','Head.png.json')
        foreach($item in $sources) {
            if(!(Test-Path -LiteralPath "Art/Player/$From/$item")){throw "Missing source $From/$item"}
        }
        New-Item -ItemType Directory -Path $folder | Out-Null
        foreach($item in $sources){
            Copy-Item -LiteralPath "Art/Player/$From/$item" -Destination $folder
        }
        return
    }
    if($Stage -in 'Prepare','Body','Build'){
        if((Test-Path "$folder/Pending.json") -or (Test-Path "$folder/Verified.json")){throw 'Use a new edition. Existing exports are locked.'}
        if($Stage -ne 'Body'){
            python -B Tools/player_source.py
            if($LASTEXITCODE){throw 'Invalid source geometry'}
            Invoke-RiggerStage player_hands -WithHands
            if($Stage -eq 'Prepare'){return}
        }
        Invoke-RiggerStage player_body
    }
    python -B Tools/test_player_assets.py
    if($LASTEXITCODE){throw 'Rig integrity check failed'}
    if($Stage -in 'Build','Body','Preview'){Invoke-RiggerStage player_studio}
    if($Stage -eq 'Import'){& .\Tools\ImportPlayer.ps1}
    if($Stage -in 'Import','Verify'){& .\Tools\ImportPlayer.ps1 -Verify}
    if($Stage -in 'Tailor','LOD'){
        $script=if($Stage -eq 'Tailor'){'player_tailor'}else{'player_lod'}
        $studio=if($Stage -eq 'Tailor'){'Foundation'}else{'Unhood'}
        if(!(Test-Path -LiteralPath "Previews/$Edition/$($studio)_Studio.blend")){
            throw "Use Publish first to create the $studio studio scene for $Edition."
        }
        & $Blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P "Tools/$script.py" -- $Edition
        if($LASTEXITCODE){throw "$script failed"}
    }
    if($Stage -eq 'Publish'){
        Invoke-RiggerStage publish_player
        python -B Tools/test_player_export.py
        if($LASTEXITCODE){throw 'GLB verification failed'}
    }
} finally {
    $env:TORRID_PLAYER=$prior
    Pop-Location
}
