"""Run in Blender. Four original two-colour resist prints, then a Cycles cloth proof."""
from pathlib import Path
import bpy,math,sys,json
import numpy as np
from mathutils import Vector
from math import pi,sin,cos
R=Path(__file__).resolve().parents[1]
out=R/'Art/Canopy'
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.render.engine='CYCLES';sc.cycles.samples=8
sc.render.resolution_x=1280;sc.render.resolution_y=720;sc.render.resolution_percentage=100
sc.render.threads_mode='FIXED';sc.render.threads=4
sz=1024
rng=np.random.default_rng(9024)
canvas=np.ones((sz*2,sz*2,4),dtype=np.float32)
v,u=np.mgrid[0:sz,0:sz].astype('f')/(sz-1)
# The tiny positional drift breaks the uniform registration of the printing blocks.
x=(u-.5)*2+.0028*np.sin(33*v)+.0015*np.sin(71*u+18*v)
y=(v-.5)*2+.0019*np.sin(41*u+37*v)+.002*np.cos(19*u-13*v)
a=np.abs(x);b=np.abs(y);r=np.hypot(x,y);t=np.arctan2(y,x);edge=1-np.maximum(a,b)
def line(q,w=.006):return abs(q)<w
def ellipse(cx,cy,w,h,angle=0):
    X=a-cx;Y=y-cy
    return ((X*cos(angle)+Y*sin(angle))/w)**2+((Y*cos(angle)-X*sin(angle))/h)**2
for k in range(4):
    ink=(edge<.031)|line(edge-.068,.012)|line(edge-.196,.011)|line(edge-.235,.004)
    band=np.minimum(a,b)
    if k==0:
        # Cicada wings and a solar halo.
        ink|=(line(r-.53,.018)|line(r-.59))|(abs(r-.655)<.035*np.cos(28*t))
        ink|=line(edge-.131-.031*np.sin(band*13*pi),.012)
        pale=(line(r-.555,.006)|line(edge-.131+.031*np.sin(band*13*pi),.009))
        for f in range(2):
            q=ellipse(.26,.10 if f==0 else -.15,.34 if f==0 else .26,.102,.42 if f==0 else -.64)
            ink|=q<1
            pale|=(q<.78)&((q>.59)|(np.cos(37*a+9*y)>.58))
        ink|=ellipse(0,-.052,.083,.252)<1
        pale|=(a<.037)&(b<.18)&(np.cos(49*y)>.15)
    elif k==1:
        # Tiled water scales interrupted by the rim of an old well.
        shell=np.zeros_like(ink)
        for row in range(-4,5):
            rr=np.hypot((x+row*.139+.139)%.278-.139,y-row*.164)
            shell|=line(rr-.156,.013)&(y>row*.164)
        ink|=(shell&(edge>.25))|line(r-.435,.026)|line(edge-.129,.032)
        pale=(line(r-.435,.009)|((abs(y-.083*np.cos(x*8))<.09)&(r<.375))|((edge>.10)&(edge<.159)&(np.cos(59*band)>.23)))
    elif k==2:
        # Channeled sun disk on the stepped roof of the high exchange.
        sun=np.hypot(x,y+.095)
        ink|=(sun<.204)|line(sun-.257,.01)|((np.cos(24*t)>.15)&(r<.66)&(r>.305)&(y<.18))
        for j in range(4):
            ink|=line(y-.14-.092*j-np.floor(a*7)*.06,.021)&(edge>.25)
        ink|=line(edge-.105)|line(edge-.155)
        pale=line(sun-.15,.014)|((abs(x)+b<.67)&line(a-.055,.018)&(y>.09))|((band%.18<.053)&(edge>.086)&(edge<.171))
    else:
        # A desert rosette with lanceolate leaves. Indigo merchants use a diamond border.
        ink|=(r<.135)|(r<.30+.32*np.cos(8*t))|line(r-.65,.013)
        pale=(r<.091)|line(r-.21-.31*np.cos(8*t),.014)|(line(np.sin(8*t),.047)&(r<.56)&(r>.18))
        q=abs(band%.145-.0725)+abs(edge-.132)
        ink|=q<.066;pale|=q<.031
    wear=np.clip(.85+.09*np.sin(12*x-5*y)*np.sin(24*y)+.10*rng.normal(size=u.shape),.12,1.)
    stitches=(line(edge-.044,.003)|line(edge-.217,.003))&((band*84)%1<.68)
    block=canvas[k//2*sz:(k//2+1)*sz,k%2*sz:(k%2+1)*sz]
    block[:,:,0]=np.where(ink,wear,0)
    block[:,:,1]=np.where(pale|stitches,wear,0)
    block[:,:,2]=np.clip(.93+.07*np.cos(pi*x)+.042*np.sin(12*pi*y)+.03*rng.normal(size=x.shape)-.19*np.exp(-11*edge),.35,1.)
def texture(name,data):
    h,w,_=data.shape
    im=bpy.data.images.new(name,width=w,height=h,alpha=False)
    im.colorspace_settings.name='Non-Color';im.pixels.foreach_set(np.ascontiguousarray(data[::-1]).reshape(-1))
    im.filepath_raw=str(out/(name+'.png'));im.file_format='PNG';im.save();im.pack();im.use_fake_user=True
    return im
plate=texture('T_Suncloth',canvas)
bpy.ops.wm.save_as_mainfile(filepath=str(out/'SunclothBlocks.blend'),compress=True)

