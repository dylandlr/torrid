"""Import the Moth stain masks and build two deferred decal materials beside the Moth assets."""
import unreal as ue
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import materials as mat
from materials import ED,TOOLS,GRAPH,MP,TC,props,save,wire
DEST='/Game/Workshop/Moth'
D=mat.ART/'Moth'
def texture(name):
    target=DEST+'/'+name
    # Always reimport: the masks are drawn locally and change with the script.
    job=props(ue.AssetImportTask(),filename=(D/(name+'.png')).as_posix(),destination_path=DEST,factory=ue.TextureFactory(),automated=True,save=False,replace_existing=True)
    TOOLS.import_asset_tasks([job])
    tex=job.get_objects()[0] if job.get_objects() else ED.load_asset(target)
    assert isinstance(tex,ue.Texture2D) and tex.blueprint_get_size_x()==2048,name
    props(tex,compression_settings=TC.TC_MASKS,srgb=False)
    save(tex);return tex
def decal(name,mask,rgb,roughness,strength):
    path=DEST+'/'+name
    asset=ED.load_asset(path) if ED.does_asset_exist(path) else TOOLS.create_asset(name,DEST,ue.Material,ue.MaterialFactoryNew())
    GRAPH.delete_all_material_expressions(asset)
    props(asset,material_domain=ue.MaterialDomain.MD_DEFERRED_DECAL,blend_mode=ue.BlendMode.BLEND_TRANSLUCENT)
    sample=GRAPH.create_material_expression(asset,ue.MaterialExpressionTextureSample,-500,0)
    props(sample,texture=mask,sampler_type=ue.MaterialSamplerType.SAMPLERTYPE_MASKS)
    colour=GRAPH.create_material_expression(asset,ue.MaterialExpressionConstant3Vector,-300,-220)
    props(colour,constant=ue.LinearColor(*rgb,1.))
    rough=GRAPH.create_material_expression(asset,ue.MaterialExpressionConstant,-300,220)
    props(rough,r=roughness)
    gain=GRAPH.create_material_expression(asset,ue.MaterialExpressionMultiply,-200,80)
    props(gain,const_b=strength)
    wire(sample,gain,'A','R')
    assert GRAPH.connect_material_property(colour,'',MP.MP_BASE_COLOR)
    assert GRAPH.connect_material_property(rough,'',MP.MP_ROUGHNESS)
    assert GRAPH.connect_material_property(gain,'',MP.MP_OPACITY)
    errors=GRAPH.recompile_material(asset)
    assert not errors,errors
    save(asset)
    ue.log('MOTH_DECAL %s %d nodes'%(name,GRAPH.get_num_material_expressions(asset)))
brine=texture('T_Brine_Mask');salt=texture('T_Salt_Mask')
decal('M_Brine_Decal',brine,(.045,.048,.04),.3,.9)
decal('M_Salt_Decal',salt,(.86,.83,.76),.92,.55)
ue.log('MOTH_DECALS_OK')
