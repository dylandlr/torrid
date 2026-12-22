"""Unreal surfaces for a player edition that carries true-scale Tile coordinates (Tile.json).

Used by import_player.py. The cloth, leather and brass use the authored 4K Loom weft, Loom grain
and Patina alloy tiles on UV1 (16 cm, 12 cm, 12 cm repeats) with the dye still read from the
Gait atlas on UV0, so every panel keeps its original colour band. The hide keeps its painted
2K atlas and gains the grain relief. The goggle glass is a tinted, lit, translucent shell in the
manner of M_Glaze_Window. Nothing here touches the Brine or Marl editions.
"""
import json
from pathlib import Path
import unreal as ue
import materials as mat
from materials import ED,GRAPH,MP,TC,props,wire,save
USAGE=(ue.MaterialUsage.MATUSAGE_SKELETAL_MESH,ue.MaterialUsage.MATUSAGE_MORPH_TARGETS)
SHARED={'Weft':'/Game/Workshop/Player/Loom/Shared/','Grain':'/Game/Workshop/Player/Loom/Shared/','Alloy':'/Game/Workshop/Player/Patina/Shared/'}
SOURCE={'Weft':'Player/Loom/','Grain':'Player/Loom/','Alloy':'Player/Patina/'}
ATLAS='/Game/Workshop/Motion/Editions/Gait/T_Loom_Twill_Base'

def read(path,kind):
    obj=ED.load_asset(path)
    if not isinstance(obj,kind):raise ValueError((path,kind,obj))
    return obj

def tile(stem,role,kind,verify):
    path=SHARED[stem]+stem+role
    if ED.does_asset_exist(path) or verify:
        t=read(path,ue.Texture2D)
    else:
        prior=mat.DEST
        try:
            mat.DEST=SHARED[stem].rstrip('/')
            t=mat.texture(SOURCE[stem]+stem+role+'.png',kind)
            props(t,srgb=kind==TC.TC_BC7,lod_bias=0,max_texture_size=4096,never_stream=True)
            save(t)
        finally:mat.DEST=prior
    assert t.blueprint_get_size_x()==4096==t.blueprint_get_size_y(),path
    assert t.get_editor_property('compression_settings')==kind,path
    return t

def build(dest,base,verify,look):
    """Return the slot palette additions. `look(k)` builds or reads the edition's own painted surface."""
    report=json.loads((base/'Tile.json').read_text())
    prior=mat.DEST;mat.DEST=dest
    palette={}
    try:
        atlas=read(ATLAS,ue.Texture2D)
        maps={stem:{role:tile(stem,role,kind,verify) for role,kind in (('Base',TC.TC_BC7),('Masks',TC.TC_MASKS),('Normal',TC.TC_NORMALMAP))}
              for stem in ('Weft','Grain','Alloy')}
        def material(tag,fn):
            name='M_Rigger_'+tag
            if not verify:
                m=mat.Material(name)
                fn(m)
                for usage in USAGE:GRAPH.set_base_material_usage(m.asset,usage,True)
                m.commit()
            surface=read(dest+'/'+name,ue.Material)
            assert all(GRAPH.has_material_usage(surface,u) for u in USAGE)
            if verify:assert not GRAPH.recompile_material(surface)
            return surface
        def dye(m):
            uv0=m.node('TextureCoordinate',-2300,-640,coordinate_index=0)
            band=m.node('TextureSample',-1980,-640,texture=atlas);wire(uv0,band,'UVs')
            return band
        def tiled(m,stem):
            uv1=m.node('TextureCoordinate',-2300,120,coordinate_index=1)
            out={}
            for y,role in enumerate(('Base','Masks','Normal')):
                out[role]=m.node('TextureSample',-1760,y*370-260,texture=maps[stem][role]);wire(uv1,out[role],'UVs')
            return out
        def twill(m):
            weft=tiled(m,'Weft')
            rgb=m.binary('Multiply',-1070,-560,weft['Base'],dye(m))
            props(m.asset,shading_model=ue.MaterialShadingModel.MSM_CLOTH)
            m.outputs[MP.MP_BASE_COLOR]=rgb
            m.outputs[MP.MP_NORMAL]=weft['Normal']
            m.outputs[MP.MP_AMBIENT_OCCLUSION]=m.channel(weft['Masks'],-840,28,'r')
            m.outputs[MP.MP_ROUGHNESS]=m.channel(weft['Masks'],-840,209,'g')
            m.outputs[MP.MP_SPECULAR]=m.node('Constant',-220,490,r=.31)
            m.outputs[MP.MP_SUBSURFACE_COLOR]=m.binary('Multiply',-504,-225,rgb,.32)
            m.outputs[MP.MP_CUSTOM_DATA0]=m.node('Constant',-220,736,r=.26)
        def leather(m):
            grain=tiled(m,'Grain')
            m.outputs[MP.MP_BASE_COLOR]=m.binary('Multiply',-1070,-560,grain['Base'],dye(m))
            m.outputs[MP.MP_NORMAL]=grain['Normal']
            m.outputs[MP.MP_AMBIENT_OCCLUSION]=m.channel(grain['Masks'],-840,28,'r')
            m.outputs[MP.MP_ROUGHNESS]=m.channel(grain['Masks'],-840,209,'g')
            m.outputs[MP.MP_METALLIC]=m.channel(grain['Masks'],-880,353,'b')
            m.outputs[MP.MP_SPECULAR]=m.node('Constant',-220,490,r=.39)
        def brass(m):
            alloy=tiled(m,'Alloy')
            m.outputs[MP.MP_BASE_COLOR]=alloy['Base']
            m.outputs[MP.MP_NORMAL]=alloy['Normal']
            m.outputs[MP.MP_AMBIENT_OCCLUSION]=m.channel(alloy['Masks'],-840,28,'r')
            m.outputs[MP.MP_ROUGHNESS]=m.channel(alloy['Masks'],-840,209,'g')
            m.outputs[MP.MP_METALLIC]=m.channel(alloy['Masks'],-880,353,'b')
            m.outputs[MP.MP_SPECULAR]=m.node('Constant',-220,490,r=.5)
        def hide(m):
            # The painted hide keeps its atlas; the grain supplies relief and burnish variation.
            painted=look('Hide',m)
            grain=tiled(m,'Grain')
            m.outputs[MP.MP_BASE_COLOR]=painted['Base']
            m.outputs[MP.MP_NORMAL]=grain['Normal']
            m.outputs[MP.MP_AMBIENT_OCCLUSION]=m.channel(grain['Masks'],-840,28,'r')
            rough=m.node('LinearInterpolate',-520,210)
            wire(m.channel(painted['MR'],-840,180,'g'),rough,'A');wire(m.channel(grain['Masks'],-840,300,'g'),rough,'B')
            props(rough,const_alpha=.45)
            m.outputs[MP.MP_ROUGHNESS]=rough
            m.outputs[MP.MP_METALLIC]=m.channel(painted['MR'],-840,420,'b')
            m.outputs[MP.MP_SPECULAR]=m.node('Constant',-220,560,r=.39)
        def lens(m):
            blend=getattr(ue.BlendMode,'BLEND_TRANSLUCENT')
            props(m.asset,blend_mode=blend,translucency_lighting_mode=ue.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING)
            f0=.04
            m.outputs[MP.MP_BASE_COLOR]=m.rgb(-460,-900,(.028,.014,.006))
            m.outputs[MP.MP_ROUGHNESS]=m.node('Constant',-460,-690,r=.06)
            m.outputs[MP.MP_SPECULAR]=m.node('Constant',-460,-510,r=f0/.08)
            coat=m.node('Fresnel',-990,-284,exponent=5.,base_reflect_fraction=f0)
            m.outputs[MP.MP_OPACITY]=m.binary('Add',-520,-250,m.binary('Multiply',-760,-250,coat,.55),.62)
        palette['Twill']=material('Twill',twill)
        palette['Leather']=material('Leather',leather)
        palette['Brass']=material('Brass',brass)
        palette['Hide']=material('HideGrain',hide)
        if any('Lens' in v.get('slots',()) for v in report['meshes'].values()):
            palette['Lens']=material('Lens',lens)
            if not verify:props(palette['Lens'],two_sided=False);save(palette['Lens'])
    finally:mat.DEST=prior
    return palette
