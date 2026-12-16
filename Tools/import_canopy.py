"""Print over the original Vey PBR sailcloth. UV0 is the weave, UV1 the cut panel."""
from pathlib import Path
import sys,unreal as ue
sys.path.insert(0,str(Path(__file__).resolve().parent))
import materials as mat
from materials import ED,MP,TC,GRAPH,wire,props,save
mat.ART=Path(__file__).resolve().parents[1]/'Art'
mat.DEST=dest='/Game/Workshop/Canopy'
verify='-checkplate' in ue.SystemLibrary.get_command_line().lower()
name='M_Suncloth'
if not verify:
    if not ED.does_directory_exist(dest):ED.make_directory(dest)
    assert not ED.does_asset_exist(dest+'/'+name)
    plate=mat.texture('Canopy/T_Suncloth.png',TC.TC_BC7)
    props(plate,srgb=False,lod_bias=0,max_texture_size=2048)
    save(plate)
else:plate=ED.load_asset(dest+'/T_Suncloth')
base,norm,orm=[ED.load_asset('/Game/Workshop/Sirocco/T_Dust_Sail_'+k) for k in ('B','N','ORM')]
for t in (plate,base,norm,orm):
    assert isinstance(t,ue.Texture2D) and t.blueprint_get_size_x()==t.blueprint_get_size_y()==2048
assert not plate.get_editor_property('srgb')
if not verify:
    g=mat.Material(name)
    uv,block,opacity=[g.node('TextureCoordinate',-2060,-500+j*520,coordinate_index=j) for j in range(3)]
    paint,normal,rough,masks=[g.node('TextureSample',-1700,y,texture=t) for y,t in zip((-710,-325,60,510),(base,norm,orm,plate))]
    for t in (paint,normal,rough):wire(uv,t,'UVs')
    wire(block,masks,'UVs')
    strength=g.channel(opacity,-1780,940,'r')
    tint=g.node('VertexColor',-1140,-360)
    tooth=g.binary('Divide',-1300,-640,paint,g.rgb(-1540,-940,(.615128,.537881,.418899)))
    shadow=g.binary('Multiply',-1010,-715,tooth,g.channel(masks,-1320,882,'b'))
    dye=tint
    for j,(mask,colour) in enumerate([('r',(.014,.017,.019)),('g',(.87,.622,.301))]):
        weight=g.binary('Multiply',-1040,380+j*315,strength,g.channel(masks,-1300,390+215*j,mask))
        dye=g.binary('LinearInterpolate',-725+312*j,-210,dye,g.rgb(-708+312*j,55,colour))
        wire(weight,dye,'Alpha')
    cloth=g.binary('Multiply',-78,-313,dye,shadow)
    backlit=g.binary('Multiply',194,-180,cloth,.087)
    g.outputs={MP.MP_BASE_COLOR:cloth,MP.MP_NORMAL:normal,MP.MP_ROUGHNESS:g.channel(rough,-366,350,'g'),MP.MP_EMISSIVE_COLOR:backlit,MP.MP_AMBIENT_OCCLUSION:g.channel(rough,-635,350,'r')}
    g.commit()
a=ED.load_asset(dest+'/'+name)
assert isinstance(a,ue.Material) and a.get_editor_property('two_sided')
for p in [MP.MP_BASE_COLOR,MP.MP_NORMAL,MP.MP_ROUGHNESS,MP.MP_EMISSIVE_COLOR,MP.MP_AMBIENT_OCCLUSION]:
    assert GRAPH.get_material_property_input_node(a,p)
if verify:
    assert not GRAPH.recompile_material(a)
    assert set(GRAPH.get_material_used_textures(a))=={plate,base,norm,orm}
ue.log('SUN_CLOTH_OK')
