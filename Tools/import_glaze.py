"""Area-source reflection on a lit, transparent corneal shell."""
import unreal as ue, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import materials as mat
from materials import MP,props,wire,save,GRAPH
import player_dermis
mat.DEST='/Game/Workshop/Player'
m=mat.Material('M_Glaze_Window')
blend=getattr(ue.BlendMode,'BLEND_ALPHA_COMPOSITE',None)
if blend is None:blend=ue.BlendMode.BLEND_ALPHACOMPOSITE
props(m.asset,blend_mode=blend,translucency_lighting_mode=ue.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING)
f0=.023
m.outputs[MP.MP_BASE_COLOR]=m.rgb(-460,-900,(.00018,.00023,.00027))
m.outputs[MP.MP_ROUGHNESS]=m.node('Constant',-460,-690,r=.065)
m.outputs[MP.MP_SPECULAR]=m.node('Constant',-460,-510,r=f0/.08)
coat=m.node('Fresnel',-990,-284,exponent=5.,base_reflect_fraction=f0)
m.outputs[MP.MP_OPACITY]=coat
position=m.node('WorldPosition',-3660,208)
ray=m.node('ReflectionVectorWS',-2970,186)
def pane(name,y,falloff,gain):
    source=m.node('VectorParameter',-3690,y,parameter_name=name,default_value=ue.LinearColor(0,0,0,1))
    vec=m.binary('Subtract',-3360,y,source,position)
    L=m.node('Normalize',-3080,y);wire(vec,L)
    cosine=m.binary('DotProduct',-2780,y,L,ray)
    # An angular Gaussian models the finite soft edge of each pane.
    sat=m.node('Saturate',-2490,y);wire(cosine,sat)
    profile=m.node('Power',-2220,y,const_exponent=falloff);wire(sat,profile,'Base')
    return m.binary('Multiply',-1960,y,profile,gain)
near=pane('NearPane',5,249.,1.)
far=pane('FarPane',496,523.,.63)
light=m.node('ScalarParameter',-1740,790,parameter_name='PaneLight',default_value=0.)
coverage=m.binary('Add',-1660,248,near,far)
reflection=m.binary('Multiply',-1250,292,coverage,light)
colored=m.binary('Multiply',-882,328,reflection,m.rgb(-1170,675,(.91,.957,1.)))
# Add reflected incident radiance through the additive channel. There is
# no constant glow. In darkness, local light strength and radiance are zero.
m.outputs[MP.MP_EMISSIVE_COLOR]=m.binary('Multiply',-494,300,colored,coat)
for usage in player_dermis.USAGE:GRAPH.set_base_material_usage(m.asset,usage,True)
m.commit()
props(m.asset,two_sided=False)
save(m.asset)
ue.log('GLAZE_OK')

