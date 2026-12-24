"""Import the Dryhand's pictures and build its three materials in /Game/Winders. Touches nothing else.

Vertex colour carries the coat's dye at quarter strength (white is .25), see Dress() in Court.cpp.
ORM: green = roughness, blue = metal. Red is the lamp behind the eyes on the head, and cloth on the coat and limbs.
The second UV set lays two 4 cm tiles over the big pictures: twill where there is cloth, fine grain elsewhere.
Both tiles hold a normal in red and green and a height in blue. All normals are green-down.
The parameter Lamp (0 to 1.6) is one walker's own light, set by LightWinder() in Winders.inl.
"""
from pathlib import Path
import sys, unreal as ue
sys.path.insert(0, str(Path(__file__).resolve().parent))
import materials as mat
from materials import ED, MP, TC, GRAPH, props, save, wire
root = Path(__file__).resolve().parents[1]
mat.DEST = dest = '/Game/Winders'; mat.ART = root/'Docs/Winders/Source'
if not ED.does_directory_exist(dest): ED.make_directory(dest)
ST = ue.MaterialSamplerType


def picture(name, kind, size=4096):
    t = mat.texture(name+'.jpg', kind)
    # Procedural meshes tell the streamer little about their scale, and it then draws faces and coats at a quarter size.
    props(t, srgb=name.endswith('_B'), flip_green_channel=False, lod_bias=0, max_texture_size=size, never_stream=True); save(t)
    assert isinstance(t, ue.Texture2D) and t.blueprint_get_size_x() == t.blueprint_get_size_y() == size, name
    return t


tiles = [picture(f'T_Dryhand{k}_N', TC.TC_BC7, 1024) for k in ('Twill', 'Grain')]
for sheet in ('Head', 'Coat', 'Limbs'):
    maps = [picture(f'T_Dryhand{sheet}_{k}', kind) for k, kind in (('B', TC.TC_BC7), ('N', TC.TC_NORMALMAP), ('ORM', TC.TC_MASKS))]
    m = mat.Material('M_Dryhand'+sheet); one, two = m.node, m.binary
    B, N, ORM = (one('TextureSample', -2300, y, texture=t) for t, y in zip(maps, (-700, 0, 500)))
    props(N, sampler_type=ST.SAMPLERTYPE_NORMAL); props(ORM, sampler_type=ST.SAMPLERTYPE_MASKS)
    rough, metal, red = (m.channel(ORM, -2050, y, c) for y, c in ((560, 'g'), (660, 'b'), (460, 'r')))
    clean = lambda v, x, y: (lambda q: (wire(v, q), q)[1])(one('Saturate', x, y))
    dyed = clean(two('Multiply', -1800, -650, B, two('Multiply', -2050, -400, one('VertexColor', -2300, -400), 4.)), -1650, -650)
    fine = one('TextureCoordinate', -2600, 1000, coordinate_index=1)
    twill, grain = (one('TextureSample', -2300, y, texture=t, sampler_type=ST.SAMPLERTYPE_LINEAR_COLOR) for t, y in zip(tiles, (900, 1200)))
    for q in (twill, grain): wire(fine, q, 'UVs')
    if sheet == 'Head': tile, power, base, used = grain, one('Constant', -1700, 1400, r=.24), dyed, [grain]
    else:
        # The cloth mask spreads over the buttons' edges. Metal is never woven.
        cloth = two('Multiply', -1800, 800, red, clean(two('Subtract', -1950, 900, one('Constant', -2050, 860, r=1.), two('Multiply', -2050, 960, metal, 4.)), -1870, 900))
        tile = one('LinearInterpolate', -1700, 1050); wire(grain, tile, 'A'); wire(twill, tile, 'B'); wire(cloth, tile, 'Alpha')
        power = two('Add', -1550, 850, two('Multiply', -1680, 850, cloth, 1.2), .6)
        deep = two('Multiply', -1400, 700, two('Multiply', -1500, 700, two('Subtract', -1600, 700, m.channel(tile, -1650, 760, 'b'), .55), .7), cloth)
        base = clean(two('Multiply', -1150, -500, dyed, two('Add', -1300, 600, deep, 1.)), -1000, -500); used = [twill, grain]
    # Add the slopes of the tile to those of the big picture. A tile is stored 0 to 1, so .5 is flat.
    slope = one('ComponentMask', -1500, 1050, r=True, g=True, b=False, a=False); wire(tile, slope)
    lean = two('Multiply', -1200, 1050, two('Subtract', -1350, 1050, slope, .5), power)
    bent = one('AppendVector', -1050, 1050); wire(lean, bent, 'A'); wire(one('Constant', -1200, 1200, r=0.), bent, 'B')
    normal = one('Normalize', -700, 200); wire(two('Add', -850, 200, N, bent), normal, 'VectorInput')
    m.outputs = {MP.MP_NORMAL: normal, MP.MP_ROUGHNESS: rough, MP.MP_METALLIC: metal}
    if sheet == 'Head':
        lamp = one('ScalarParameter', -1800, -100, parameter_name='Lamp', default_value=1.)
        warm = two('Multiply', -1500, 350, B, m.rgb(-1800, 400, (1., .6, .27)))
        m.outputs[MP.MP_EMISSIVE_COLOR] = two('Multiply', -1200, 350, warm, two('Multiply', -1500, 200, red, two('Multiply', -1650, 100, lamp, 2.2)))
        # The wire is painted glowing. Out, it is only dark glass.
        out = two('Multiply', -1500, -100, two('Multiply', -1500, 0, red, .75), clean(two('Subtract', -1650, -50, one('Constant', -1800, 0, r=1.), lamp), -1580, -50))
        base = one('LinearInterpolate', -1200, -400); wire(dyed, base, 'A'); wire(m.rgb(-1500, -300, (.02, .014, .008)), base, 'B'); wire(out, base, 'Alpha')
    m.outputs[MP.MP_BASE_COLOR] = base
    m.commit()
    a = ED.load_asset(f'{dest}/M_Dryhand{sheet}')
    assert isinstance(a, ue.Material) and all(GRAPH.get_material_property_input_node(a, p) for p in m.outputs)
    assert {t.get_name() for t in GRAPH.get_material_used_textures(a)} == {t.get_name() for t in maps}|{q.get_editor_property('texture').get_name() for q in used}, sheet
ue.log('DRYHAND_OK')
