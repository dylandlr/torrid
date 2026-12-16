"""UE editor material graphs for the eight GLB models and the vault pool."""
import sys
import unreal as ue
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from materials import texture, Material, props, wire, TC, MP, ED, DEST, save

def axis(m,src,x,y,ch):
    out=m.node('ComponentMask',x,y,r=ch=='r',g=ch=='g',b=ch=='b',a=False)
    wire(src,out)
    return out

def figure(name,role):
    m=Material('M_'+name)
    def sample(slot,compression,y):
        tex=texture('Figures/'+name+slot+'.png',compression)
        return m.node('TextureSample',-1700,y,texture=tex)
    color=sample('Color',TC.TC_DEFAULT,-810)
    if role in ('echo','keeper'):
        ref=sample('',TC.TC_DEFAULT,-1420)
        wire(m.node('TextureCoordinate',-2020,-1430,coordinate_index=1),ref,'UVs')
        blend=m.node('LinearInterpolate',-1090,-940)
        wire(color,blend,'A')
        # Signed mouth coordinates on the registered 3D surface, in lip radii.
        lip=m.node('TextureCoordinate',-3480,-1900,coordinate_index=3)
        u=axis(m,lip,-3230,-2030,'r')
        v=axis(m,lip,-3230,-1770,'g')
        def unary(op,x,y,value):
            node=m.node(op,x,y)
            wire(value,node)
            return node
        width=unary('OneMinus',-2790,-2050,m.binary('Multiply',-3000,-2050,u,u))
        opening=m.node('ScalarParameter',-2800,-1810,parameter_name='Open',default_value=0.)
        height=m.binary('Multiply',-2490,-2030,width,opening)
        dist=m.binary('Subtract',-2250,-2020,height,unary('Abs',-2500,-1650,v))
        cavity=unary('Saturate',-1780,-1950,m.binary('Multiply',-2020,-1980,dist,4.5))
        lips=m.node('LinearInterpolate',-1410,-1810)
        wire(ref,lips,'A')
        wire(m.rgb(-1710,-1690,(.018,.004,.006)),lips,'B')
        wire(cavity,lips,'Alpha')
        wire(lips,blend,'B')
        wire(m.node('VertexColor',-1430,-1120),blend,'Alpha','A')
        color=blend
    masks=sample('ORM',TC.TC_MASKS,-410)
    m.outputs[MP.MP_BASE_COLOR]=m.binary('Multiply',-810,-810,color,1.12)
    rough=axis(m,masks,-1180,-385,'g')
    metal=axis(m,masks,-1180,-160,'b')
    m.outputs[MP.MP_ROUGHNESS]=m.binary('Max',-690,-350,rough,.25)
    m.outputs[MP.MP_METALLIC]=m.binary('Multiply',-710,-170,metal,.84)
    base=.10
    if role in ('echo','keeper'): base=.26
    glow=m.binary('Multiply',-550,70,color,base)
    if role in ('echo','keeper','bird'):
        fr=m.node('Fresnel',-1190,240,exponent=3.7,base_reflect_fraction=.005)
        edge=m.binary('Multiply',-835,196,fr,m.rgb(-1180,448,(.014,.29,.375) if role!='bird' else (.45,.23,.04)))
        glow=m.binary('Add',-286,96,glow,edge)
        masks=m.node('VertexColor',-2360,1150,desc='Head or wing / chest / hem')
        def param(key,x,y):
            return m.node('VectorParameter',x,y,parameter_name=key,default_value=ue.LinearColor(0,0,0,0))
        def weighted(ch,data,x,y):
            return m.binary('Multiply',x,y,axis(m,masks,x-350,y,ch),data)
        angle=m.node('ScalarParameter',-1795,832,parameter_name='Turn',default_value=0.)
        head=m.node('RotateAboutAxis',-1380,840,period=360.)
        wire(param('Axis',-1980,540),head,'NormalizedRotationAxis')
        wire(angle,head,'RotationAngle')
        wire(param('Pivot',-1800,1080),head,'PivotPoint')
        wire(m.node('WorldPosition',-1780,1290),head,'Position')
        part=weighted('r',head,-810,689)
        breathe=weighted('g',param('Breathe',-1410,1420),-810,1220)
        cloth=weighted('b',param('Cloth',-1390,1700),-810,1640)
        offset=m.binary('Add',-540,960,part,breathe)
        if role in ('echo','keeper'):
            influence=m.node('TextureCoordinate',-1730,2110,coordinate_index=2)
            jaw=m.binary('Multiply',-815,1980,axis(m,influence,-1380,2080,'r'),param('Jaw',-1320,2270))
            lids=m.binary('Multiply',-815,2420,axis(m,influence,-1380,2490,'g'),param('Lids',-1320,2650))
            face=m.binary('Add',-530,2220,jaw,lids)
            offset=m.binary('Add',-240,820,offset,face)
        m.outputs[MP.MP_WORLD_POSITION_OFFSET]=m.binary('Add',-300,1190,offset,cloth)
    m.outputs[MP.MP_EMISSIVE_COLOR]=glow
    m.commit()
    props(m.asset,two_sided=False)
    save(m.asset)

def pool():
    m=Material('M_Pool')
    tex=ED.load_asset(DEST+'/granite_tile_02_nor_dx_2k')
    def sheet(u,v,s,t,y):
        uv=m.node('TextureCoordinate',-1530,y,u_tiling=u,v_tiling=v)
        motion=m.node('Panner',-1270,y,speed_x=s,speed_y=t)
        wire(uv,motion,'Coordinate')
        pattern=m.node('TextureSample',-960,y,texture=tex)
        wire(motion,pattern)
        return pattern
    ripple=m.binary('Add',-594,328,sheet(7.,3.,.028,.014,260),sheet(4.2,8.,-.018,.032,680))
    unit=m.node('Normalize',-313,310)
    wire(ripple,unit)
    m.outputs[MP.MP_NORMAL]=unit
    fr=m.node('Fresnel',-905,-300,exponent=3.5,base_reflect_fraction=.06)
    m.outputs[MP.MP_BASE_COLOR]=m.rgb(-421,-590,(.007,.041,.050))
    m.outputs[MP.MP_EMISSIVE_COLOR]=m.binary('Multiply',-486,-181,fr,m.rgb(-904,-84,(.006,.075,.098)))
    m.outputs[MP.MP_ROUGHNESS]=m.node('Constant',-460,92,r=.104)
    m.outputs[MP.MP_METALLIC]=m.node('Constant',-450,-410,r=.39)
    m.commit()

pool()
for name,role in zip('Iona Mara Sef Keeper Mother Lemon Lion Heron'.split(),'echo echo echo keeper sculpture plant relief bird'.split()):
    figure(name,role)
ue.log('TORRID_FIGURES_READY')
