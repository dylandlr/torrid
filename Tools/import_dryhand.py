"""Import the Dryhand's three pictures and build M_Dryhand in /Game/Winders. Touches nothing else.

Vertex colour carries the coat's dye at quarter strength (white is .25), see Dress() in Court.cpp.
ORM: red = how much the eyes glow, green = roughness, blue = metal. The normal map is already green-down.
"""
from pathlib import Path
import hashlib, sys, unreal as ue
sys.path.insert(0, str(Path(__file__).resolve().parent))
import materials as mat
from materials import ED, MP, TC, GRAPH, props, save, wire
root = Path(__file__).resolve().parents[1]
mat.DEST = dest = '/Game/Winders'; mat.ART = root/'Docs/Winders/Source'
if not ED.does_directory_exist(dest): ED.make_directory(dest)
maps = {}
for k, kind in (('B', TC.TC_BC7), ('N', TC.TC_NORMALMAP), ('ORM', TC.TC_MASKS)):
    t = maps[k] = mat.texture(f'T_Dryhand_{k}.jpg', kind)
    props(t, srgb=k == 'B', flip_green_channel=False, lod_bias=0, max_texture_size=4096); save(t)
    assert isinstance(t, ue.Texture2D) and t.blueprint_get_size_x() == t.blueprint_get_size_y() == 4096, k
m = mat.Material('M_Dryhand')
B, N, ORM = (m.node('TextureSample', -1300, y, texture=maps[k]) for k, y in (('B', -500), ('N', 0), ('ORM', 400)))
props(N, sampler_type=ue.MaterialSamplerType.SAMPLERTYPE_NORMAL); props(ORM, sampler_type=ue.MaterialSamplerType.SAMPLERTYPE_MASKS)
dye = m.binary('Multiply', -900, -300, m.node('VertexColor', -1300, -250), 4.)
cloth = m.node('Saturate', -400, -450); wire(m.binary('Multiply', -650, -450, B, dye), cloth)
warm = m.binary('Multiply', -900, 700, B, m.rgb(-1300, 750, (1., .6, .27)))
power = m.binary('Multiply', -900, 550, m.channel(ORM, -1050, 550, 'r'), m.node('ScalarParameter', -1300, 900, parameter_name='Glow', default_value=2.2))
m.outputs = {MP.MP_BASE_COLOR: cloth, MP.MP_NORMAL: N, MP.MP_ROUGHNESS: m.channel(ORM, -650, 300, 'g'),
             MP.MP_METALLIC: m.channel(ORM, -650, 420, 'b'), MP.MP_EMISSIVE_COLOR: m.binary('Multiply', -450, 650, warm, power)}
m.commit()
a = ED.load_asset(dest+'/M_Dryhand')
assert isinstance(a, ue.Material) and all(GRAPH.get_material_property_input_node(a, p) for p in m.outputs)
assert {t.get_name() for t in GRAPH.get_material_used_textures(a)} == {t.get_name() for t in maps.values()}
ue.log('DRYHAND_OK')
