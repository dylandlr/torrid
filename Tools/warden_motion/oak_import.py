"""One-shot Unreal Python commandlet. Bake one versioned UGroomAsset.
Set WARDEN_LOCKS=OakWave (or the new local candidate name).
"""
import os
from pathlib import Path
import re

import unreal as ue

KEY = os.environ['WARDEN_LOCKS']
assert re.fullmatch(r'Oak[A-Za-z0-9]{1,21}', KEY)
LOCATION = '/Game/Workshop/Crest/WardenFlow/'
TARGET = LOCATION + 'G_' + KEY
ASSETS = ue.get_editor_subsystem(ue.EditorAssetSubsystem)
M = ue.MaterialEditingLibrary
P = ue.MaterialProperty


def material():
    name = 'M_FlowLocks'
    if ASSETS.does_asset_exist(LOCATION+name):
        mat = ASSETS.load_asset(LOCATION+name)
        assert mat.get_editor_property('shading_model') == ue.MaterialShadingModel.MSM_HAIR
        assert mat.get_editor_property('used_with_hair_strands')
        return mat
    mat = ue.AssetToolsHelpers.get_asset_tools().create_asset(
        name, LOCATION.rstrip('/'), ue.Material, ue.MaterialFactoryNew())
    assert mat
    mat.set_editor_property('shading_model', ue.MaterialShadingModel.MSM_HAIR)
    mat.set_editor_property('used_with_hair_strands', True)
    mat.set_editor_property('two_sided', True)
    # This is a strand material. Use the actual per-point data from the
    # groom. No painted forehead cards, emissive gloss or baked highlights.
    attr = M.create_material_expression(mat,ue.MaterialExpressionHairAttributes,-1000,-340)
    scale = M.create_material_expression(mat,ue.MaterialExpressionMultiply,-380,-300)
    def scalar(key, default, x,y):
        e=M.create_material_expression(mat,ue.MaterialExpressionScalarParameter,x,y)
        e.set_editor_property('parameter_name', key)
        e.set_editor_property('default_value',default)
        return e
    assert M.connect_material_expressions(attr,'BaseColor',scale,'A')
    assert M.connect_material_expressions(scalar('Pigment',1.,-740,-60),'',scale,'B')
    assert M.connect_material_property(scale,'',P.MP_BASE_COLOR)
    assert M.connect_material_property(scalar('GlossWidth',.49,-380,40),'',P.MP_ROUGHNESS)
    assert M.connect_material_property(scalar('Highlight',.32,-380,220),'',P.MP_SPECULAR)
    M.recompile_material(mat)
    assert ASSETS.save_loaded_asset(mat,False)
    return mat


def run():
    payload=Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / 'Crest' / (KEY+'.wgr')
    assert payload.is_file(), payload
    assert not ASSETS.does_asset_exist(TARGET), 'Use a new name. Existing groom kept.'
    mat = material()
    ue.log('WARDEN shader '+mat.get_path_name())
    w=ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    ue.SystemLibrary.execute_console_command(w, 'Warden.BuildLocks '+KEY)
    path=Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_content_dir()))/(TARGET[6:]+'.uasset')
    if not path.is_file() or path.stat().st_size<65536:
        raise RuntimeError('The Warden groom did not pass import verification. Check the WARDEN log lines.')
    ue.log('WARDEN material and groom saved '+str(path.stat().st_size))


run()
