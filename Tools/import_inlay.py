"""Create eight UE finishes, sharing the installed physical surface maps."""
import unreal as ue
from pathlib import Path
import json,hashlib,sys,shutil,os
sys.path.insert(0,str(Path(__file__).resolve().parent))
import materials as mat
from materials import ED,MP,TC,GRAPH,wire,props,save
root=Path(__file__).resolve().parents[1]
source=root/'Art/Inlay'
project=Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_dir())).resolve()
dest=mat.DEST='/Game/Workshop/Inlay'
verify='-checkplate' in ue.SystemLibrary.get_command_line().lower()
tiles={r['name']:r for r in json.loads((root/'Art/Sirocco/Tiles.json').read_text())}
recipes=json.loads((source/'Patterns.json').read_text())
assert len(recipes)==8
mat.ART=project/'Content/Workshop/Inlay/Sources'
if not verify:
    assert project==(root/'Saved/Studio/Opal/Preview').resolve()
    if not ED.does_directory_exist(dest):ED.make_directory(dest)
    mat.ART.mkdir(exist_ok=True,parents=True)
for i,recipe in enumerate(recipes):
    tag='T_Bolt'+str(i)
    name='M_Bolt'+str(i)
    local=source/(tag+'.png')
    assert hashlib.sha256(local.read_bytes()).hexdigest()==recipe['sha256']
    if verify:plate=ED.load_asset(dest+'/'+tag)
    else:
        path=mat.ART/local.name
        if not path.exists():shutil.copyfile(local,path)
        assert local.read_bytes()==path.read_bytes()
        plate=mat.texture(path.name,TC.TC_BC7)
        props(plate,srgb=True,lod_bias=0,max_texture_size=2048)
        plate.get_editor_property('asset_import_data').scripted_add_filename(path.as_posix(),0,'')
        save(plate)
    r=tiles[recipe['base']]
    maps=[ED.load_asset('/Game/Workshop/Sirocco/T_Dust_'+r['name']+'_'+k) for k in ('B','N','ORM')]
    for t in [*maps,plate]:assert isinstance(t,ue.Texture2D) and t.blueprint_get_size_x()==t.blueprint_get_size_y()==2048
    assert plate.get_editor_property('srgb')
    if not verify:
        m=mat.Material(name)
        grain,cut,mask=[m.node('TextureCoordinate',-1910,-460+480*j,coordinate_index=j) for j in range(3)]
        albedo,norm,orm,ink=[m.node('TextureSample',-1630,-800+368*j,texture=t) for j,t in enumerate([*maps,plate])]
        for t in (albedo,norm,orm):wire(grain,t,'UVs')
        wire(cut,ink,'UVs')
        weight=m.channel(mask,-1330,680,'r')
        base=m.node('VertexColor',-1070,186)
        relative=m.binary('Divide',-1260,-650,albedo,m.rgb(-1500,-1000,r['mean']))
        tooth=m.node('LinearInterpolate',-913,-645,const_a=1.,const_alpha=.29 if r["name"]=="Damask" else .79)
        wire(relative,tooth,'B')
        dye=m.binary('LinearInterpolate',-760,240,base,ink)
        # Feet abrade the middle of a bolt first. Keep both borders legible.
        across=m.channel(cut,-1440,1052,'r')
        centred=m.binary('Subtract',-1180,1050,across,.5)
        distance=m.node('Abs',-951,1050)
        wire(centred,distance)
        edge=m.binary('Multiply',-768,1050,distance,.47)
        colour=m.binary('Add',-532,1050,edge,.714)
        wire(m.binary('Multiply',-894,610,weight,colour),dye,'Alpha')
        rgb=m.binary('Multiply',-450,-480,dye,tooth)
        sat=m.node('Saturate',-231,-477)
        wire(rgb,sat)
        m.outputs={MP.MP_BASE_COLOR:sat,MP.MP_NORMAL:norm,MP.MP_ROUGHNESS:m.channel(orm,-431,203,'g'),MP.MP_AMBIENT_OCCLUSION:m.channel(orm,-430,376,'r')}
        if i==2:m.outputs[MP.MP_METALLIC]=m.channel(orm,-423,592,'b')
        m.commit()
        props(m.asset,two_sided=False)
        save(m.asset)
    a=ED.load_asset(dest+'/'+name)
    assert isinstance(a,ue.Material)
    for pin in [MP.MP_BASE_COLOR,MP.MP_NORMAL,MP.MP_ROUGHNESS,MP.MP_AMBIENT_OCCLUSION]:assert GRAPH.get_material_property_input_node(a,pin)
    if verify:
        assert not GRAPH.recompile_material(a)
        assert set(GRAPH.get_material_used_textures(a))==set([*maps,plate])
    ue.log('INLAY_FINISH '+name+' '+r['name'])
ue.log('INLAY_DONE')
