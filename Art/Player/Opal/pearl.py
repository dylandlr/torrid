"""Opal. Non-destructive UE5 material comparison on the same geometry, rig and BC7 textures."""
from pathlib import Path
import sys,unreal as ue,json,hashlib
D=Path(__file__).resolve().parent
R=D.parents[2]
assert D==R/'Saved/Studio/Opal'
assert Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_dir())).resolve()==D/'Preview'
sys.path.insert(0,str(R/'Tools'))
import materials as mat, umber_eyes as base
from materials import MP,wire,props,save
choice=json.loads((D/'PearlInputs.json').read_text())
tag=choice['id']
assert tag=='Pearl'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def channel(m,tex,y):return m.channel(tex,-2100,y,'r')
def clamp(m,source,x,y):
    v=m.node('Saturate',x,y);wire(source,v);return v
def mix(m,a,b,t,x,y):
    v=m.node('LinearInterpolate',x,y)
    for key,arg in [('a',a),('b',b)]:
        if isinstance(arg,(float,int)):props(v,**{'const_'+key:arg})
        else:wire(arg,v,key.upper())
    wire(t,v,'Alpha');return v
def iris(ed):
    m=mat.Material('M_Sienna_Iris')
    tex=m.node('TextureSample',-2460,-660,texture=base._source('Sienna/Shared/StromaBase'))
    # UV centre is the pupil. Its dilation and rotation are governed by the existing moving lens mesh.
    uv=m.node('TextureCoordinate',-2870,410)
    center=m.binary('Subtract',-2600,410,uv,.50)
    rr=m.binary('DotProduct',-2380,410,center,center)
    # Black pupil floor, clear collarette and a softly shaded outer limbus.
    def band(start,slope,y):
        return clamp(m,m.binary('Multiply',-1910,y,m.binary('Subtract',-2130,y,rr,start),slope),-1650,y)
    outer=band(.122,10.1,650)
    inner=band(.029,42.,350)
    fib=clamp(m,m.binary('Multiply',-1860,90,channel(m,tex,90),6.2),-1610,90)
    tissue=m.binary('Multiply',-1330,180,fib,inner)
    rim=mix(m,1.,choice['edge'],outer,-1280,640)
    stain=mix(m,.14,1.,inner,-1290,400)
    # Drive diffuse and specular separately so the iris cannot generate a second corneal catchlight.
    gain=m.rgb(-2100,-990,choice[ed])
    rgb=m.binary('Multiply',-1720,-660,tex,gain)
    basecol=m.binary('Divide',-1140,-620,rgb,m.binary('Add',-1350,-390,m.binary('Multiply',-1620,-372,rgb,.39),1.))
    toned=m.binary('Multiply',-920,-520,basecol,m.binary('Multiply',-970,390,rim,stain))
    gray=m.binary('DotProduct',-1040,-840,basecol,m.rgb(-1430,-1100,(.2126,.7152,.0722)))
    grade=mix(m,basecol,gray,m.node('Constant',-910,-990,r=choice['gray'+ed]),-765,-680)
    mask=clamp(m,m.binary('Multiply',-1650,1130,channel(m,tex,1180),28.),-1310,1150)
    pooled=mix(m,.52,1.,mask,-925,1060)
    m.outputs[MP.MP_BASE_COLOR]=m.binary('Multiply',-360,-510,grade,m.binary('Multiply',-520,850,rim,pooled))
    m.outputs[MP.MP_ROUGHNESS]=mix(m,.70,.42,tissue,-760,110)
    m.outputs[MP.MP_SPECULAR]=mix(m,.009,.044,tissue,-730,320)
    return base._commit(m)
def lashes():
    m=mat.Material('M_Sable_Lash')
    v=m.node('VertexColor',-1570,-430)
    pigment=m.node('Power',-1230,-430,const_exponent=2.11)
    wire(v,pigment,'Base')
    # Keep the lash core dark but thin the contrast at grazing edges.
    edge=m.node('Fresnel',-1500,190,exponent=2.6,base_reflect_fraction=.09)
    tint=m.binary('Multiply',-910,-260,edge,m.rgb(-1300,420,(.025,.010,.006)))
    m.outputs[MP.MP_BASE_COLOR]=m.binary('Add',-660,-440,pigment,tint)
    m.outputs[MP.MP_SPECULAR]=m.node('Constant',-590,180,r=.11)
    m.outputs[MP.MP_ROUGHNESS]=m.node('Constant',-590,385,r=.68)
    return base._commit(m)

report={}
for ed in ['Brine','Marl']:
    mat.DEST=base.ROOT+ed
    folder=D/'Preview/Content/Workshop/Player'/ed
    assert (folder/'SK_Rigger_Ochre.uasset').is_file() and (D/'Seal'/ed/'PreviewImport.json').is_file()
    trans={}
    for path in ('M_Sienna_Iris','M_Umber_Sclera','M_Umber_Cornea','M_Sable_Lash'):
        p=folder/(path+'.uasset')
        assert p.is_file()
        trans[path]={'before':sha(p)}
    result=[iris(ed),lashes(),base._cornea(),base._sclera(base._source('Sable/Shared/VeilBase'),choice['white'+ed])]
    for asset in result:
        name=asset.get_name()
        assert name in trans and asset.get_path_name()==mat.DEST+'/'+name+'.'+name
        trans[name].update(after=sha(folder/(name+'.uasset')),nodes=mat.GRAPH.get_num_material_expressions(asset))
    report[ed]=trans
    ue.log('FIT_READY '+ed+' '+tag)
from materials import MP,props,wire,save,GRAPH
import player_dermis
mat.DEST='/Game/Workshop/Player'
m=mat.Material('M_Glaze_Window')
blend=getattr(ue.BlendMode,'BLEND_ALPHA_COMPOSITE',None)
if blend is None:blend=ue.BlendMode.BLEND_ALPHACOMPOSITE
props(m.asset,blend_mode=blend,translucency_lighting_mode=ue.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING)
f0=choice['f0']
m.outputs[MP.MP_BASE_COLOR]=m.rgb(-460,-900,(.00018,.00023,.00027))
m.outputs[MP.MP_ROUGHNESS]=m.node('Constant',-460,-690,r=choice['film'])
m.outputs[MP.MP_SPECULAR]=m.node('Constant',-460,-510,r=choice['fill']/.08)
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
near=pane('NearPane',5,293.,.94)
far=pane('FarPane',496,544.,.55)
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
report['window']=sha(D/'Preview/Content/Workshop/Player/M_Glaze_Window.uasset')
(D/(tag+'Receipt.json')).write_text(json.dumps(dict(parameters=choice,materials=report),indent=2))
ue.log('FIT_OK')
