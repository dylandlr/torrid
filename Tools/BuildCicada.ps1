# Rebuild every game file of the cicada from its fal pieces: the full model, the three clips and the three lighter versions.
# Uses the graphics card for a few minutes. The 16 pieces must be in Docs\Cicada\Source (copies are in Saved\CicadaSource of the main folder).
$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot
if((Get-ChildItem "$root\Docs\Cicada\Source\cicada_*.glb").Count -ne 16){throw 'The 16 fal pieces are not in Docs\Cicada\Source'}
$blender=if($env:BLENDER){$env:BLENDER}else{'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe'}
$out="$root\Docs\Cicada\Model"
foreach($level in 0..3){
    $more=if($level){@('lod',"$level")}else{@()}
    & $blender -b --factory-startup --python-exit-code 1 -P "$root\Tools\cicada\build.py" -- $out export @more | Select-String '^triangles|Error'
    if($LASTEXITCODE){throw "Level $level failed"}
}
Get-Content "$out\levels.json"
