"""World-space ochre dust for Sirocco road and flagstone materials."""
import unreal as ue
import materials as mat
from materials import MP,ED,wire,props
def read(name):
    t=ED.load_asset(mat.DEST+'/T_Dust_'+name)
    ue.log(f'PAVE_MAP {name} {t.blueprint_get_size_x()}x{t.blueprint_get_size_y()}')
    assert t.blueprint_get_size_x()==2048 and t.blueprint_get_size_y()==2048
    return t
def coat(m,name,ao):
    # Dust settles in crevices. The road mesh rebases in 100 m increments.
    # The 500 cm period therefore wraps with no jump across origins.
    def sat(a,x,y):
        b=m.node('Saturate',x,y);wire(a,b);return b
    def mul(a,b,x,y):return m.binary('Multiply',x,y,a,b)
    def one(a,x,y):
        b=m.node('OneMinus',x,y);wire(a,b);return b
    def plus(a,b,x,y):return m.binary('Add',x,y,a,b)
    def lerp(a,b,f,x,y):
        z=m.node('LinearInterpolate',x,y)
        wire(a,z,'A')
        if isinstance(b,float):props(z,const_b=b)
        else:wire(b,z,'B')
        wire(f,z,'Alpha')
        return z
    pos=m.node('WorldPosition',-3600,1350)
    xy=m.node('ComponentMask',-3330,1350,r=True,g=True,b=False,a=False);wire(pos,xy)
    def wind(period,y):
        t=m.node('TextureSample',-2670,y,texture=read('Lime_B'))
        wire(mul(xy,1./period,-2980,y),t,'UVs')
        return m.channel(t,-2400,y,'r')
    wide=wind(500.,1300)
    W=sat(plus(mul(wide,-5.,-2040,1350),4.32,-1800,1350),-1500,1350)
    C=sat(mul(one(ao,-1100,1760),2.25,-846,1760),-645,1760)
    joints=mul(C,plus(mul(W,.208,-1100,1450),.052,-864,1450),-420,1500)
    film=mul(mul(W,W,-1010,1130),.17,-660,1130)
    mask=mul(plus(joints,film,-106,1260),1. if name=='Setts' else .72,160,1260)
    warm=m.rgb(320,-134,(.30,.177,.091))
    m.outputs[MP.MP_BASE_COLOR]=lerp(m.outputs[MP.MP_BASE_COLOR],warm,mask,635,-370)
    m.outputs[MP.MP_ROUGHNESS]=lerp(m.outputs[MP.MP_ROUGHNESS],.89,mask,680,406)
    n=lerp(m.outputs[MP.MP_NORMAL],m.rgb(80,100,(0.,0.,1.)),mul(mask,.45,360,777),610,67)
    nrm=m.node('Normalize',890,77);wire(n,nrm)
    m.outputs[MP.MP_NORMAL]=nrm

