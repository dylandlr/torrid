"""Shared limbal and episcleral pigment, sRGB, temporal direction to image right.
Run python -B Tools/sable_veins.py. UV0=(.5+temporal_cm/3.36,.5-up_cm/3.36)
in UE. The wet specular lobe belongs to the shader, not this color field.
"""
from pathlib import Path
from math import sin, cos, atan2, hypot, pi
import random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy.ndimage import map_coordinates,gaussian_filter

D=Path(__file__).resolve().parents[1]/'Art/Player/Sable'
N=4096
SCALE=N/3.36


def network():
    # Primary episcleral vessels taper toward the corneal margin. Daughters
    # continue tangentially after bifurcation. Scatter in the translucent
    # tissue broadens the core and leaves a low-contrast surrounding blush.
    rng=random.Random(187455)
    rand=rng.uniform
    image=Image.new('L',(N,N),0)
    pen=ImageDraw.Draw(image)
    def pixel(x,z):
        return N*.5+x*SCALE-.5,N*.5-z*SCALE-.5
    def vessel(x,z,heading,length,thickness,strength,order):
        count=max(9,round(length/.009))
        last=pixel(x,z)
        points=[]
        twist=0.
        phases=rand(-pi,pi),rand(-pi,pi)
        for i in range(count):
            fraction=i/count
            twist=.9*twist+rand(-.087,.087)
            angle=heading+twist+.12*sin(i*.58+phases[0])+.15*sin(i*.23+phases[1])
            x+=length/count*cos(angle)
            z+=length/count*sin(angle)
            if hypot(x,z)<.563:break
            current=pixel(x,z)
            w=max(1,round(thickness*(1.-.78*fraction)))
            value=round(strength*(1.-fraction**3)*(.96+.04*sin(.24*i)))
            pen.line([last,current],value,width=w)
            last=current
            points.append((x,z,angle))
        if order>0 and len(points)>11:
            for k in range(2 if order==1 else 3):
                f=min(.91,.13+.267*k+rand(0.,.22))
                a,b,ang=points[int(f*len(points))]
                side=1 if (k+int(phases[0]))%2 else -1
                vessel(a,b,ang+side*rand(.36,1.04),length*rand(.28,.62)*(1.-.55*f),
                       thickness*.56,strength*rand(.55,.84),order-1)
    for side in (-1,1):
        for k in range(31):
            x=side*rand(1.03,1.38)
            z=rand(-.79,.71)
            heading=atan2(rand(-.26,.23)-z,side*.56-x)
            vessel(x,z,heading,rand(.32,.88),rand(2.6,7.7),rand(140,255),2)
        for k in range(24):
            z=side*rand(.84,1.19)
            x=rand(-.91,.91)
            vessel(x,z,atan2(-z,-x)+rand(-.56,.56),rand(.39,.75),rand(2.4,6.1),rand(115,218),1)
    return (np.asarray(image.filter(ImageFilter.GaussianBlur(1.42))),
            np.asarray(image.filter(ImageFilter.GaussianBlur(8.2))))


def step(a,b,x):
    t=np.clip((x-a)/(b-a),0.,1.)
    return t*t*(3-2*t)


def generate():
    D.mkdir(parents=True,exist_ok=True)
    core,halo=network()
    rng=np.random.default_rng(3118)
    field=gaussian_filter(rng.standard_normal((192,192),dtype='f'),1.38)
    field/=np.std(field)
    color=np.empty((N,N,3),dtype='uint8')
    x=(np.arange(N,dtype='f')[None,:]+.5-N*.5)/SCALE
    for y in range(0,N,144):
        part=slice(y,min(y+144,N))
        z=(N*.5-np.arange(part.start,part.stop,dtype='f')[:,None]-.5)/SCALE
        r=np.hypot(x,z)
        def clouds(f):
            return map_coordinates(field,((z+2.)*f+0*x,(x+2.)*f+0*z),mode='reflect',order=1)
        pigment=clouds(18.)*.94+clouds(61.)*.67+clouds(176.)*.36
        limb=step(.683,.549,r+.003*clouds(57.))
        corner=step(.696,1.31,abs(x)+.08*abs(z)+.009*clouds(12.))
        medial=step(-.79,-1.26,x)
        upper=step(-.036,.421,z-.046*x+.101*corner)
        lower=step(-.074,-.567,z-.041*x-.092*corner)
        red=(core[part].astype('f')+1.67*halo[part])/255.
        red*=step(.576,.84,r)*(.68+.32*corner)
        # Warm translucent tint in nasal fornix. Avoid flat white during
        # peripheral gaze while keeping the limbus visible in a small mip.
        for i,(center,l,c,m,t,b,v) in enumerate(((173,43,32,5,48,28,6),
                                                 (150,38,54,8,46,31,32),
                                                 (133,30,49,9,40,28,29))):
            a=center-l*limb-c*corner-m*medial-t*upper-b*lower-v*red+pigment
            color[part,:,i]=np.clip(a+.5,43.,176.).astype('uint8')
    assert color.shape==(4096,4096,3)
    path=D/'VeilBase.png'
    Image.fromarray(color).save(path,compress_level=4)
    with Image.open(path) as im:
        assert im.size==(N,N) and im.mode=='RGB'
        im.verify()
    print('VeilBase',path.stat().st_size,'bytes')
    for tx,tz in [(-1.13,0),(-.77,0),(.563,0),(.70,0),(.92,.27),(1.17,0)]:
        i,j=int(N*.5-tz*SCALE),int(N*.5+tx*SCALE)
        print(tx,tz,np.round(color[i-20:i+20,j-20:j+20].mean((0,1)),1))


if __name__=='__main__':
    generate()

