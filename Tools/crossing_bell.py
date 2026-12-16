"""Blend worn metal over the existing fal casting only at public crossings."""
import unreal as ue
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import materials as mat
from materials import ED,GRAPH,MP,props,wire
mat.DEST='/Game/Workshop/Carillon'
verify='-checkcarillon' in ue.SystemLibrary.get_command_line().lower()
label='M_CrossingBell'
path=mat.DEST+'/'+label
samples=[]
def texture(stem,role,dim):
    t=ED.load_asset(stem+role)
    assert isinstance(t,ue.Texture2D) and t.blueprint_get_size_x()==dim and t.blueprint_get_size_y()==dim
    assert t.get_editor_property('srgb')==(role=='Base')
    samples.append(t)
    return t
brass=[texture('/Game/Workshop/Exhibits/T_Vey_S07_',s,2048) for s in ['Base','Normal','MR']]
wear=[texture('/Game/Workshop/Player/Patina/Shared/Alloy',s,4096) for s in ['Base','Normal','Masks']]
if not verify and not ED.does_asset_exist(path):
    m=mat.Material(label)
    uv=m.node('TextureCoordinate',-1850,600,coordinate_index=0,u_tiling=1.76,v_tiling=1.76)
    def fetch(key,x,y,coord=None):
        typ=ue.MaterialSamplerType
        mode=typ.SAMPLERTYPE_COLOR if key in [0,3] else typ.SAMPLERTYPE_NORMAL if key in [1,4] else typ.SAMPLERTYPE_MASKS
        t=m.node('TextureSample',x,y,texture=samples[key],sampler_type=mode)
        if coord:wire(coord,t,'UVs')
        return t
    base=fetch(0,-1470,-1090);normal=fetch(1,-1470,-710);mask=fetch(2,-1470,-340)
    ox=fetch(3,-1470,60,uv);grain=fetch(4,-1470,450,uv);patina=fetch(5,-1470,810,uv)
    def mul(a,b,x,y):return m.binary('Multiply',x,y,a,b)
    def add(a,b,x,y):return m.binary('Add',x,y,a,b)
    tint=m.node('Constant3Vector',-942,-1202,constant=ue.LinearColor(.61,.49,.405,1))
    m.outputs[MP.MP_BASE_COLOR]=mul(mul(base,tint,-702,-980),ox,-428,-770)
    nr=m.node('Normalize',-310,-451)
    wire(add(normal,mul(grain,.29,-921,342),-531,-423),nr)
    m.outputs[MP.MP_NORMAL]=nr
    metallic=m.channel(mask,-908,-244,'b')
    m.outputs[MP.MP_METALLIC]=add(mul(metallic,.57,-651,-236),.37,-352,-148)
    old=m.channel(mask,-928,-102,'g')
    scratch=m.channel(patina,-884,786,'g')
    m.outputs[MP.MP_ROUGHNESS]=add(mul(old,.48,-600,126),mul(scratch,.67,-605,395),-339,168)
    m.outputs[MP.MP_AMBIENT_OCCLUSION]=m.channel(patina,-384,733,'r')
    m.commit()
surface=ED.load_asset(path)
assert surface
if verify:
    assert not GRAPH.recompile_material(surface)
    assert set(GRAPH.get_material_used_textures(surface))==set(samples)
ue.log('CARILLON_OK bell on six maps')
