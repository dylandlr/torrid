"""Build or verify the isolated UE5 artist library. Run via Workshop.ps1.
UV0 measured in metres, with a multiplier to adjust imported mesh units.
"""
from pathlib import Path
import json, sys, hashlib
import unreal as ue
sys.path.insert(0,str(Path(__file__).resolve().parent))
import materials as mat
from materials import ED,MP,TC,GRAPH,wire
mat.DEST='/Game/Workshop/Drought'
base=mat.ART/'Drought'
verify='-checkworkshop' in ue.SystemLibrary.get_command_line().lower()
if not verify and not ED.does_directory_exist(mat.DEST):
    ED.make_directory(mat.DEST)
items=json.loads((base/'Index.json').read_text(encoding='utf-8-sig'))
pins=(MP.MP_BASE_COLOR, MP.MP_NORMAL, MP.MP_AMBIENT_OCCLUSION, MP.MP_ROUGHNESS, MP.MP_METALLIC)
for row in items:
    name=row['code']
    sources={}
    for suffix,compression in [('B',TC.TC_DEFAULT),('NDX',TC.TC_NORMALMAP),('ORM',TC.TC_MASKS)]:
        filename='T_'+name+'_'+suffix
        path=base/(filename+'.png')
        assert hashlib.sha256(path.read_bytes()).hexdigest()==row['sha256'][suffix]
        if verify:
            tex=ED.load_asset(mat.DEST+'/'+filename)
        else:
            tex=mat.texture('Drought/'+path.name,compression)
        assert isinstance(tex,ue.Texture2D)
        assert bool(tex.get_editor_property('srgb'))==(suffix=='B')
        assert tex.get_editor_property('compression_settings')==compression
        dim=tex.blueprint_get_size_x(),tex.blueprint_get_size_y()
        assert dim==(1024,1024), (filename,dim)
        assert not tex.get_editor_property('flip_green_channel')
        sources[suffix]=tex
    target='M_Drought_'+name
    pkg=mat.DEST+'/'+target
    if not verify and not ED.does_asset_exist(pkg):
        m=mat.Material(target)
        uv=m.node('TextureCoordinate',-1610,100,coordinate_index=0)
        factor=m.node('ScalarParameter',-1610,310,parameter_name='MetresPerUV',default_value=1.)
        unit=m.binary('Multiply',-1290,260,factor,100./row['period_cm'])
        coord=m.binary('Multiply',-1090,80,uv,unit)
        for (slot,tex),y in zip(sources.items(),(-410,-30,360)):
            node=m.node('TextureSample',-835,y,texture=tex)
            wire(coord,node,'UVs')
            if slot in ('B','NDX'):
                m.outputs[pins[0 if slot=='B' else 1]]=node
            else:
                for n,k in enumerate('rgb'):
                    mask=m.node('ComponentMask',-405,325+n*165,r=k=='r',g=k=='g',b=k=='b',a=False)
                    wire(node,mask)
                    m.outputs[pins[2+n]]=mask
        m.commit()
    saved=ED.load_asset(pkg)
    assert isinstance(saved,ue.Material)
    for pin in pins:
        assert GRAPH.get_material_property_input_node(saved,pin),str(pin)
    assert 'MetresPerUV' in map(str,GRAPH.get_scalar_parameter_names(saved))
    if verify:
        issues=GRAPH.recompile_material(saved)
        if issues: raise RuntimeError(str(issues))
    ue.log('TORRID_WORKSHOP '+name+' 1024x1024 B NDX ORM 5 connected inputs')
ue.log('TORRID_WORKSHOP_OK '+str(len(items))+' '+('recompile' if verify else 'import'))
