"""UE facial materials. Build from a clean commandlet with Tools/ImportDermis.ps1."""
from pathlib import Path
import sys
import unreal as ue
sys.path.insert(0, str(Path(__file__).resolve().parent))
import materials as mat
from materials import ED, GRAPH, MP, TC, props, save, wire

USAGE = (ue.MaterialUsage.MATUSAGE_SKELETAL_MESH, ue.MaterialUsage.MATUSAGE_MORPH_TARGETS)
SLOTS = ('Head', 'VeyFace', 'Iris', 'Sclera', 'Cornea')
ROOT = '/Game/Workshop/Player/'


def texture(folder, name, mode):
    prior = mat.DEST
    try:
        mat.DEST = ROOT+folder
        path = mat.DEST+'/'+name
        if ED.does_asset_exist(path):
            tex = ED.load_asset(path)
        else:
            tex = mat.texture(f'Player/{folder}/{name}.png', mode)
            props(tex, srgb=mode==TC.TC_BC7, lod_bias=0)
            save(tex)
        assert isinstance(tex, ue.Texture2D) and tex.get_editor_property('compression_settings') == mode, path
        assert tex.get_editor_property('srgb') == (mode==TC.TC_BC7), path
        assert tex.blueprint_get_size_x()==tex.blueprint_get_size_y()>=1024
        return tex
    finally:
        mat.DEST = prior


def blend(m, x, y, left, right, weight):
    out = m.binary('LinearInterpolate', x, y, left, right)
    wire(weight, out, 'Alpha')
    return out


def face(m, edition):
    # Keep the packaged base colour and the atlas UVs. Dermis packs the
    # segmented skin mask and rebalanced G/B roughness and metal from MR.
    props(m.asset, shading_model=ue.MaterialShadingModel.MSM_SUBSURFACE)
    albedo = ED.load_asset(mat.DEST+'/T_Rigger_Head_Base')
    assert isinstance(albedo, ue.Texture2D)
    color = m.node('TextureSample', -1340, -600, texture=albedo)
    pack = m.node('TextureSample', -1340, -145, texture=texture(edition,'T_Orbit_Dermis',TC.TC_MASKS))
    skin = m.channel(pack, -935, -180, 'r')
    m.outputs[MP.MP_BASE_COLOR] = color
    m.outputs[MP.MP_ROUGHNESS] = m.channel(pack, -925, 15, 'g')
    m.outputs[MP.MP_METALLIC] = m.channel(pack, -925, 178, 'b')
    m.outputs[MP.MP_SPECULAR] = blend(m, -392, -236, m.node('Constant',-670,-288,r=.5), .345, skin)
    # Opacity in the opaque subsurface model controls light transmission.
    scatter = m.binary('Multiply', -835,-488, color,m.rgb(-1180,-821,(.48,.216,.142)))
    m.outputs[MP.MP_SUBSURFACE_COLOR] = m.binary('Multiply', -355,-514,scatter,skin)
    m.outputs[MP.MP_OPACITY] = blend(m,-384,46,m.node('Constant',-635,25,r=1.),.86,skin)
    uv = m.node('TextureCoordinate', -2100,510)
    repeats = m.node('ScalarParameter',-2110,715,parameter_name='PoreRepeat',default_value=4.5)
    n = m.node('TextureSample', -1480,500,texture=texture('Weave','T_Orbit_Pores_NDX', TC.TC_NORMALMAP))
    wire(m.binary('Multiply', -1770,558,uv,repeats), n,'UVs')
    strength = m.node('ScalarParameter',-949,415,parameter_name='PoreStrength', default_value=.73)
    weight = m.binary('Multiply', -656,386,skin,strength)
    m.outputs[MP.MP_NORMAL] = blend(m,-315,585,m.rgb(-789,697,(0.,0.,1.)),n,weight)


def create(tag,name,edition):
    m = mat.Material(name)
    def scalar(prop, y, value):
        m.outputs[prop] = m.node('Constant', -376, y, r=value)
    if tag=='Head':
        face(m,edition)
    elif tag=='Cornea':
        props(m.asset,blend_mode=ue.BlendMode.BLEND_TRANSLUCENT,
              translucency_lighting_mode=ue.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING)
        m.outputs[MP.MP_BASE_COLOR] = m.rgb(-470,-550,(.013,.018,.02))
        scalar(MP.MP_ROUGHNESS,-252,.085)
        scalar(MP.MP_SPECULAR,-57,.35)
        rim = m.node('Fresnel',-1040,184,exponent=5.,base_reflect_fraction=0.)
        amount = m.binary('Multiply',-742,195,rim,.25)
        m.outputs[MP.MP_OPACITY] = m.binary('Add',-420,205,amount,.065)
        # Broad overhead bounce on the wet dome. Use the view-dependent half
        # vector so the catchlight moves with the lens, never the iris texture.
        view = m.node('CameraVectorWS',-2030,573)
        normal = m.node('PixelNormalWS',-1435,435)
        direction = m.binary('Add',-1730,610,view,m.rgb(-2050,791,(.11,.08,.55)))
        half = m.node('Normalize',-1470,639)
        wire(direction,half)
        incidence = m.binary('DotProduct',-1180,579,normal,half)
        shine = m.node('Power',-895,577,const_exponent=360.)
        wire(incidence,shine,'Base')
        m.outputs[MP.MP_EMISSIVE_COLOR] = m.binary('Multiply',-475,540,shine,m.rgb(-920,802,(13.,12.,10.)))
    else:
        if tag=='Iris':
            m.outputs[MP.MP_BASE_COLOR] = m.node('TextureSample',-884,-440,texture=texture('Weave','Iris',TC.TC_BC7))
        else:
            # Blender exports sRGB display values on this FBX vertex layer.
            # Decode before mixing with the surrounding linear albedo.
            base = m.node('VertexColor',-1270,-442)
            linear = m.node('Power',-1000,-442,const_exponent=2.2 if tag=='VeyFace' else 1.58)
            wire(base,linear,'Base')
            tint = (1.,1.,1.) if tag=='VeyFace' else (.92,.94,.98)
            m.outputs[MP.MP_BASE_COLOR] = m.binary('Multiply',-597,-414,linear,m.rgb(-1000,-724,tint))
        rough, spec = {'Sclera':(.245,.315),'VeyFace':(.54,.22),'Iris':(.34,.22)}[tag]
        scalar(MP.MP_ROUGHNESS,-50,rough)
        scalar(MP.MP_SPECULAR,145,spec)
    for usage in USAGE:
        GRAPH.set_base_material_usage(m.asset, usage, True)
    m.commit()
    if tag=='Cornea':
        props(m.asset,two_sided=False)
        save(m.asset)
    return m.asset


def build(ed,dest,verify=False):
    assert dest==ROOT+ed
    prior = mat.DEST
    try:
        mat.DEST = dest
        result = {}
        for tag in SLOTS:
            name = 'M_Orbit_'+tag
            path = dest+'/'+name
            refresh = __name__=='__main__' and tag=='VeyFace'
            asset = ED.load_asset(path) if verify or (not refresh and ED.does_asset_exist(path)) else create(tag,name,ed)
            assert isinstance(asset,ue.Material) and all(GRAPH.has_material_usage(asset,u) for u in USAGE),path
            if verify:
                errors = GRAPH.recompile_material(asset)
                assert not errors, (path, errors)
                expected = {'Head':{'T_Rigger_Head_Base','T_Orbit_Dermis','T_Orbit_Pores_NDX'},'Iris':{'Iris'}}
                assert {x.get_name() for x in GRAPH.get_material_used_textures(asset)}==expected.get(tag,set()),path
            result[tag] = asset
            ue.log('DERMIS_READY '+path)
        return result
    finally:
        mat.DEST = prior


if __name__=='__main__':
    for edition in ('Brine','Marl'):
        build(edition,ROOT+edition,'-verifydermis' in ue.SystemLibrary.get_command_line().lower())
    ue.log('DERMIS_OK')
