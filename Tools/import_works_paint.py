"""Import and round-trip the Ash Stairs native GLB derivatives into UE 5.9."""
import unreal as ue
from pathlib import Path
import sys,json,hashlib,math
sys.path.insert(0,str(Path(__file__).resolve().parent))
import materials as mat
from materials import ED,GRAPH,MP,TC,TOOLS,props,wire,save
mat.DEST=dest='/Game/Workshop/Foundry'
verify='-checknative' in ue.SystemLibrary.get_command_line().lower()
if not verify and not ED.does_directory_exist(dest):ED.make_directory(dest)
for code in ('Dew','Sweep','Porter','Mole'):
    textures={}
    base=mat.ART/'Service'/'Alloy'
    hashes=json.loads((base/(code+'.json')).read_text())['sha256']
    for role,compression in [('Enamel',TC.TC_BC7),('Normal',TC.TC_NORMALMAP),('MR',TC.TC_MASKS)]:
        stem=code+'_'+role
        assert hashlib.sha256((base/(stem+'.png')).read_bytes()).hexdigest()==hashes[role]
        tex=ED.load_asset(dest+'/'+stem) if verify else mat.texture('Service/Alloy/'+stem+'.png',compression)
        if not verify:
            props(tex,srgb=role=='Enamel',max_texture_size=4096,lod_bias=0,never_stream=False,flip_green_channel=role=='Normal')
            save(tex)
        assert tex.blueprint_get_size_x()==tex.blueprint_get_size_y()==4096
        assert tex.get_editor_property('compression_settings')==compression
        assert tex.get_editor_property('srgb')==(role=='Enamel') and tex.get_editor_property('flip_green_channel')==(role=='Normal')
        textures['Base' if role=='Enamel' else role]=tex
    name='M_Foundry_'+code
    if not verify:
        m=mat.Material(name)
        uv=m.node('TextureCoordinate',-1180,30,coordinate_index=0)
        for (role,tex),y in zip(textures.items(),(-410,-55,325)):
            node=m.node('TextureSample',-780,y,texture=tex)
            wire(uv,node,'UVs')
            if role=='MR':
                for channel,slot in [('g',MP.MP_ROUGHNESS),('b',MP.MP_METALLIC)]:
                    mask=m.node('ComponentMask',-350,300 if channel=='g' else 525,r=False,g=channel=='g',b=channel=='b',a=False)
                    wire(node,mask)
                    m.outputs[slot]=mask
            else:m.outputs[MP.MP_BASE_COLOR if role=='Base' else MP.MP_NORMAL]=node
        m.commit()
    m=ED.load_asset(dest+'/'+name)
    assert m
    for pin in (MP.MP_BASE_COLOR,MP.MP_NORMAL,MP.MP_METALLIC,MP.MP_ROUGHNESS):
        assert GRAPH.get_material_property_input_node(m,pin)
    if verify:
        assert not GRAPH.recompile_material(m)
        assert set(GRAPH.get_material_used_textures(m))==set(textures.values())
    ue.log('VEY_NATIVE_FINISH '+code)
ue.log('VEY_NATIVE_OK')
