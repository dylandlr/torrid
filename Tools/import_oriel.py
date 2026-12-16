"""Oriel window material. The preview project is the only writable target."""
from pathlib import Path
import sys,shutil,hashlib
import unreal as ue
sys.path.insert(0,str(Path(__file__).resolve().parent))
import materials as mat
from materials import ED,MP,TC,GRAPH,wire,props,save
R=Path(__file__).resolve().parents[1]
P=Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_dir())).resolve()
dest=mat.DEST='/Game/Workshop/Oriel'
mat.ART=P/'Content/Workshop/Oriel/Sources'
verify='-checkplate' in ue.SystemLibrary.get_command_line().lower()
name='M_Lantern'
src=R/'Art/Oriel/T_Lantern.png'
if not verify:
    assert P==(R/'Saved/Studio/Opal/Preview').resolve()
    if not ED.does_directory_exist(dest):ED.make_directory(dest)
    mat.ART.mkdir(exist_ok=True,parents=True)
    target=mat.ART/src.name
    if not target.exists():shutil.copyfile(src,target)
    assert target.read_bytes()==src.read_bytes()
    tex=mat.texture(src.name,TC.TC_BC7)
    props(tex,srgb=True,lod_bias=0,max_texture_size=4096)
    tex.get_editor_property('asset_import_data').scripted_add_filename(target.as_posix(),0,'')
    save(tex)
    m=mat.Material(name)
    pins={'Pane':m.node('TextureCoordinate',-1710,-1040,coordinate_index=0),
          'Grid':m.node('TextureCoordinate',-1710,-843,coordinate_index=1),
          'State':m.node('TextureCoordinate',-1710,-632,coordinate_index=2),
          'Sight':m.node('CameraVectorWS',-1710,-408),
          'FaceDir':m.node('PixelNormalWS',-1710,-223),
          'Plates':m.node('TextureObject',-1710,15,texture=tex)}
    code=(R/'Tools/Oriel.ush').read_text(encoding='utf-8-sig')
    shader=m.node('Custom',-1074,-502,description='Oriel  /  Depth and streaks',code=code,
                  inputs=[props(ue.CustomInput(),input_name=k) for k in pins],
                  output_type=ue.CustomMaterialOutputType.CMOT_FLOAT3)
    for pin,n in pins.items():wire(n,shader,pin)
    m.outputs={MP.MP_EMISSIVE_COLOR:shader,MP.MP_BASE_COLOR:m.rgb(-541,-686,(.023,.038,.041)),
               MP.MP_ROUGHNESS:m.node('Constant',-478,-272,r=.29)}
    m.commit()
    props(m.asset,two_sided=False)
    save(m.asset)
a=ED.load_asset(dest+'/'+name)
tex=ED.load_asset(dest+'/T_Lantern')
assert isinstance(a,ue.Material) and isinstance(tex,ue.Texture2D)
assert tex.blueprint_get_size_x()==4096 and tex.blueprint_get_size_y()==4096
assert tex.get_editor_property('srgb')
for pin in [MP.MP_BASE_COLOR,MP.MP_ROUGHNESS,MP.MP_EMISSIVE_COLOR]:
    assert GRAPH.get_material_property_input_node(a,pin)
if verify:
    assert not GRAPH.recompile_material(a)
    assert set(GRAPH.get_material_used_textures(a))=={tex}
ue.log('ORIEL_DONE')
