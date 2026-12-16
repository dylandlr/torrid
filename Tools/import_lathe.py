"""Dunborne ceramic transfer, with the 2K hammered copper substrate below a smoother glaze."""
from pathlib import Path
import sys,unreal as ue
sys.path.insert(0,str(Path(__file__).resolve().parent))
import materials as mat
from materials import ED,GRAPH,MP,TC,props,wire,save
mat.ART=Path(__file__).resolve().parents[1]/'Art'
mat.DEST=dest='/Game/Workshop/Lathe'
verify='-checkplate' in ue.SystemLibrary.get_command_line().lower()
name='M_NineWells'
if not verify:
    if not ED.does_directory_exist(dest):ED.make_directory(dest)
    assert not ED.does_asset_exist(dest+'/'+name)
    plate=mat.texture('Lathe/T_NineWells.png',TC.TC_BC7)
    props(plate,srgb=True,lod_bias=0,max_texture_size=2048)
    save(plate)
else:plate=ED.load_asset(dest+'/T_NineWells')
normal,orm=[ED.load_asset('/Game/Workshop/Sirocco/T_Dust_Oxide_'+k) for k in ('N','ORM')]
for t in (plate,normal,orm):
    assert isinstance(t,ue.Texture2D) and t.blueprint_get_size_x()==t.blueprint_get_size_y()==2048
assert plate.get_editor_property('srgb')
if not verify:
    g=mat.Material(name)
    uv=g.node('TextureCoordinate',-1370,50,coordinate_index=0)
    pigment,grain,maps=[g.node('TextureSample',-1100,y,texture=t) for y,t in zip((-400,30,460),(plate,normal,orm))]
    for t in (pigment,grain,maps):wire(uv,t,'UVs')
    # The milky surface still follows small pits. Preserve the colour of the gilt transfer.
    soften=g.binary('LinearInterpolate',-570,64,g.rgb(-820,230,(0,0,1)),grain,const_alpha=.19)
    unit=g.node('Normalize',-360,64);wire(soften,unit)
    rough=g.node('LinearInterpolate',-370,390,const_a=.235,const_alpha=.36)
    wire(g.channel(maps,-725,445,'g'),rough,'B')
    metal=g.node('LinearInterpolate',-370,624,const_a=.075,const_b=.68)
    wire(g.channel(pigment,-770,-186,'r'),metal,'Alpha')
    g.outputs={MP.MP_BASE_COLOR:pigment,MP.MP_NORMAL:unit,MP.MP_ROUGHNESS:rough,MP.MP_METALLIC:metal,
               MP.MP_AMBIENT_OCCLUSION:g.channel(maps,-730,665,'r')}
    g.commit()
a=ED.load_asset(dest+'/'+name)
assert isinstance(a,ue.Material)
for p in [MP.MP_BASE_COLOR,MP.MP_NORMAL,MP.MP_ROUGHNESS,MP.MP_METALLIC,MP.MP_AMBIENT_OCCLUSION]:
    assert GRAPH.get_material_property_input_node(a,p)
if verify:
    assert not GRAPH.recompile_material(a)
    assert set(GRAPH.get_material_used_textures(a))=={plate,normal,orm}
ue.log('NINE_WELLS_OK')
