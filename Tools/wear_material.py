"""Weathering for the Sirocco street finishes (dyl's reference video, 23 Dec 2026).

Walls: grime settles in crevices, rain streaks run down from ledges and fixings, broad damp stains, paint worn
through to the plaster in small chips, rust on the metal parts. Ground (the _Wet variants only, chosen in game by
-WetStreets): puddles that reflect the lamps, broken up by dry setts, with wet joints between.
Every pattern reads the Lime_B map in world space. The road rebases in 100 m steps, so every horizontal period
divides 10000 cm and wraps with no jump across origins.
"""
import materials as mat
from materials import MP,wire,props

GRIME_TINT=(.5,.44,.36)   # what grime multiplies a paint by where it lies thickest
PLASTER=(.43,.40,.355)
RUST=(.23,.092,.036)


class Kit:
    def __init__(self,m,noise_map,x0=-3600,y0=1900):
        self.m,self.map,self.x,self.y=m,noise_map,x0,y0
        self.pos=m.node('WorldPosition',x0,y0)

    def at(self):
        self.y+=90
        return self.x+600,self.y

    def sat(self,a):
        b=self.m.node('Saturate',*self.at());wire(a,b);return b

    def mul(self,a,b):return self.m.binary('Multiply',*self.at(),a,b)

    def add(self,a,b):return self.m.binary('Add',*self.at(),a,b)

    def one(self,a):
        b=self.m.node('OneMinus',*self.at());wire(a,b);return b

    def lerp(self,a,b,f):
        z=self.m.node('LinearInterpolate',*self.at())
        wire(a,z,'A')
        if isinstance(b,float):props(z,const_b=b)
        else:wire(b,z,'B')
        wire(f,z,'Alpha')
        return z

    def ramp(self,a,gain,shift):
        """saturate(a*gain+shift): a soft threshold on a noise reading."""
        return self.sat(self.add(self.mul(a,gain),shift))

    def noise(self,across,down):
        """Lime_B's red channel, across = period along the wall (cm), down = period in height (cm); down=None reads
        the ground plane (x, y) instead."""
        m=self.m
        if down is None:
            uv=m.node('ComponentMask',*self.at(),r=True,g=True,b=False,a=False);wire(self.pos,uv)
            uv=self.mul(uv,1./across)
        else:
            x=m.channel(self.pos,*self.at(),'r');y=m.channel(self.pos,*self.at(),'g');z=m.channel(self.pos,*self.at(),'b')
            u=self.mul(self.add(x,y),1./across)
            v=self.mul(z,-1./down)
            uv=m.node('AppendVector',*self.at());wire(u,uv,'A');wire(v,uv,'B')
        t=m.node('TextureSample',*self.at(),texture=self.map)
        wire(uv,t,'UVs')
        return m.channel(t,*self.at(),'r')


def wear(m,noise_map,ao,chips=True,strength=1.,grime_amount=.85):
    """Walls and trim. Pass 2 (24 Dec): pass 1 was too faint to read at street distance, so every mask is heavier.
     Changes base colour, roughness and (on metal) metallic."""
    k=Kit(m,noise_map)
    crevice=k.sat(k.mul(k.one(ao),3.))
    streak=k.ramp(k.noise(200.,1250.),3.5,-1.3)
    blotch=k.ramp(k.noise(625.,625.),2.8,-1.0)
    grime=k.sat(k.add(k.add(k.mul(crevice,.7),k.mul(streak,.5)),k.mul(blotch,.4)))
    # Pass 2's -3.9 bleached whole timbers (the ice cart, stall bases) to plaster grey: chips stay sparse, and never
    # on wood, which has no plaster under it.
    chip=k.ramp(k.noise(50.,50.),6.,-4.5)
    metal=m.outputs[MP.MP_METALLIC]
    # Finish3 turned the stalls' brass trim (Oxide finish) flat terracotta at every strength: rust covered about half of
    # every metal face and ignored strength. Now it is sparse, sits mostly in crevices and follows strength, so brass
    # still reads as brass.
    rust=k.mul(k.mul(k.sat(k.mul(metal,3.)),k.ramp(k.noise(250.,160.),3.,-2.1)),
               k.mul(k.add(k.mul(crevice,.6),m.node('Constant',*k.at(),r=.4)),.8*strength))
    # Grime darkens and warms the paint it sits on rather than replacing it: Finish4's lerp to one brown turned the
    # stalls' teal panels and lamp posts grey-brown (post hue 161 to 36). A multiply keeps each paint's hue.
    color=k.mul(m.outputs[MP.MP_BASE_COLOR],k.lerp(m.rgb(*k.at(),(1.,1.,1.)),m.rgb(*k.at(),GRIME_TINT),k.mul(grime,grime_amount*strength)))
    if chips:color=k.lerp(color,m.rgb(*k.at(),PLASTER),k.mul(chip,.6*strength))
    m.outputs[MP.MP_BASE_COLOR]=k.lerp(color,m.rgb(*k.at(),RUST),rust)
    rough=k.lerp(m.outputs[MP.MP_ROUGHNESS],.95,k.mul(grime,.5))
    m.outputs[MP.MP_ROUGHNESS]=k.lerp(rough,.9,rust)
    m.outputs[MP.MP_METALLIC]=k.lerp(metal,0.,rust)


def wet(m,noise_map,ao):
    """Setts and flags, after the dust coat: puddles and wet joints."""
    k=Kit(m,noise_map,y0=2900)
    puddle=k.ramp(k.noise(1000.,None),4.5,-2.9)
    joints=k.mul(k.sat(k.mul(k.one(ao),2.)),.35)
    damp=k.sat(k.add(puddle,joints))
    m.outputs[MP.MP_BASE_COLOR]=k.mul(m.outputs[MP.MP_BASE_COLOR],k.lerp(m.node('Constant',*k.at(),r=1.),.5,damp))
    # .16, not mirror-smooth: at .06 the sky and a bright light past the right edge of the Market row burnt the
    # far paving to flat pale yellow-green at grazing angles (finish pass 1 stills).
    # .16 still read as a yellow-green lawn right of the fish stall in Finish2: the wet sheen mirrored the dust sky over
    # the whole far paving. .26 keeps the puddles glossy up close and lets the far stones keep their own colour.
    # Finish4: still a lawn at .26 on the far square of the wet Evening row (dry 63,58,48 to wet 135,130,82): far
    # off, the sheen mirrors the dust sky over every stone. Past 15 m the wet roughness rises to .55 by 45 m, so far
    # paving reads as dark damp stone and the near puddles keep their gloss.
    far=k.sat(k.mul(k.add(m.node('PixelDepth',*k.at()),-1500.),1./3000.))
    wet_rough=k.lerp(m.node('Constant',*k.at(),r=.26),.55,far)
    m.outputs[MP.MP_ROUGHNESS]=k.lerp(m.outputs[MP.MP_ROUGHNESS],wet_rough,damp)
    n=k.lerp(m.outputs[MP.MP_NORMAL],m.rgb(*k.at(),(0.,0.,1.)),puddle)
    flat=m.node('Normalize',*k.at());wire(n,flat)
    m.outputs[MP.MP_NORMAL]=flat
