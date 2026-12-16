"""Local NPC surfacing. All material maps are generated in the character's own UV space."""
from cast_measure import D,R,load,plates
from works_finish import cv,raster,np
from pathlib import Path
import sys,json,wave,hashlib
from scipy.ndimage import gaussian_filter1d
def ease(x):
    t=np.clip(x,0.,1.)
    return t*t*(3.-2.*t)
def gauss(x,y,w,h):return np.exp(-((x/w)**2+(y/h)**2))
def tex(path):
    return cv.imread(str(path),cv.IMREAD_COLOR)[:,:,::-1].copy()
def sample(src,uv):
    return cv.remap(src,np.ascontiguousarray(uv.astype('f')*np.array([src.shape[1],src.shape[0]],'f')-.5),None,cv.INTER_LINEAR,borderMode=cv.BORDER_REPLICATE)
def pbr(name,slot,col,metal,rough,detail):
    base=D/name
    gray=cv.cvtColor(col,cv.COLOR_RGB2GRAY).astype('f')
    def blur(s):return cv.GaussianBlur(gray,(0,0),s)
    high=(gray-blur(1.55))/255.
    low=(gray-blur(5.2))/255.
    grain=np.random.default_rng(317).standard_normal(gray.shape,dtype='f')*.007
    relief=np.clip(high*.63+low*.37,-.29,.29)+grain
    def write(role,arr):
        f=base/f'T_{name}_{slot}_{role}.png'
        assert cv.imwrite(str(f),np.clip(arr[:,:,::-1]+.5,0,255).astype('uint8'),[cv.IMWRITE_PNG_COMPRESSION,3])
    write('Base',col.astype('f')+(high*34.+grain*136.)[:,:,None])
    write('MR',np.stack((np.ones_like(gray),np.clip(rough-relief*.41,.18,.85),metal+high*.12),2)*255)
    nx,ny=[cv.Sobel(relief,cv.CV_32F,1-i,i,ksize=3,scale=.125) for i in (0,1)]
    normal=np.stack((-nx*detail,ny*detail,np.ones_like(gray)),2)
    normal/=np.linalg.norm(normal,axis=2,keepdims=True)
    write('Normal',127.5+normal*127.5)
def garment(name,a,tr,face,h):
    w=4096
    path=plates(name)
    uv=np.column_stack((a[:,6:8]*w-.5,np.ones(len(a),'f')))
    src=tex(path/(name+'Color.png'))
    col=cv.resize(src,(w,w),interpolation=cv.INTER_CUBIC)
    # Keep the original albedo on the head, rebake the tailored garment reference in UV0.
    attrs=np.column_stack((face,(h-a[:,2])))
    attrs[:,2]*=ease((h-23.-a[:,2])/4.)
    dep,m=raster(uv,tr,attrs,w,True)
    ref=sample(tex(path/(name+'.png')),m[:,:,:2]) if face[:,2].any() else col
    weight=np.clip(m[:,:,2]*(dep>0),0,.92)
    for i in range(3):
        col[:,:,i]=col[:,:,i]*(1-weight)+ref[:,:,i]*weight
    crown=ease((12.5-m[:,:,3])/5.)*(dep>0)
    crown=cv.dilate(crown,np.ones((7,7),'uint8'))
    del dep,m,weight,ref
    mr=cv.resize(tex(path/(name+'ORM.png')),(w,w))
    r,g,b=col.astype('f').transpose(2,0,1)
    brass=ease((r-101)/68)*ease((r-b-40)/53)*ease((g-66)/45)
    metal=np.maximum(brass*.51,mr[:,:,2].astype('f')/255*.83)
    rough=.37+mr[:,:,1].astype('f')/255*.33-.21*metal
    hair=crown*ease((132-r)/73)
    col=np.clip(col*(1-.12*hair[:,:,None]),0,255).astype('uint8')
    rough=np.maximum(rough,.82*hair)
    metal*=1.-hair
    del r,g,b,mr,crown,hair
    pbr(name,'Coat',col,metal,rough,1.07)
def panel(name,a,tr,c,h):
    # High-density live patch in a dedicated tangent frame. Sample donor albedo on the outside edge.
    x,y,z=a[:,:3].T
    X=x*20+300;Y=(h-z)*20
    w=2048
    dep,m=raster(np.column_stack((X*w/600,Y*w/600,-y)),tr,a[:,6:8],w)
    base=sample(tex(plates(name)/(name+'Color.png')),m)
    xx,yy=np.meshgrid(np.arange(w,dtype='f')*(600./w),np.arange(w,dtype='f')*(600./w))
    u,eye,p,nose,mouth,chin,brow,hair=c['portrait']
    ax=xx-c['center']
    coords=np.stack((u+ax*p/c['pitch'],np.interp(yy,[0,c['forehead'],c['brow'],c['eyes'],c['nose'],c['mouth'],c['chin'],600],[0,hair,brow,eye,nose,mouth,chin,520])),2)
    portrait=sample(tex(D/(c.get('facePlate',name)+'.png')),coords/520.)
    blend=ease((dep-c['depth'])/1.86)*ease((153-abs(ax))/40.)*ease((yy-c['forehead']+40)/58.)*ease((c['chin']+11-yy)/34.)
    blend*=ease((124-abs(ax)*(1+np.clip((yy-c['mouth'])/125,0,1)*.37))/26)
    # Warm the sides using a low-frequency colour correction from the skin.
    jaw=ease((dep-4.5)/2.3)*ease((yy-205.)/60)*ease((550.-yy)/53)
    delta=np.array(c['tint'],dtype='f')
    base=base.astype('f')+jaw[:,:,None]*delta
    col=np.clip(base*(1-blend[:,:,None])+portrait*blend[:,:,None],0,255).astype('uint8')
    xeye=abs(ax)-c['pitch']
    wet=gauss(xeye,yy-c['eyes'],23,9)
    lip=gauss(ax,yy-c['mouth'],47,15)
    metal=np.zeros_like(xx)
    rough=.55-.27*wet-.11*lip-.18*metal-.06*gauss(ax,yy-c['nose'],25,45)
    rough=np.maximum(rough,.83*ease((205-yy)/65))
    pbr(name,'Skin',col,metal,rough,.72)
    cv.imwrite(str(D/name/'FaceCheck.png'),cv.resize(col[:,:,::-1],(600,600),interpolation=cv.INTER_AREA))
def envelope(name):
    source=D/'Inputs'/name/'Reply.wav'
    if not source.exists():source=R/'Content/AudioSource'/('VO_'+name.lower()+'.wav')
    with wave.open(str(source),'rb') as f:
        assert f.getsampwidth()==2 and f.getnframes()>f.getframerate()*.3,source
        hz=f.getframerate()
        samples=np.frombuffer(f.readframes(f.getnframes()),'<i2').reshape(-1,f.getnchannels()).mean(axis=1)/32768.
    frames=np.arange(0,len(samples),hz/60)
    rms=np.array([np.mean(samples[int(i):int(i+hz*.035)]**2)**.5 for i in frames])
    signal=gaussian_filter1d(ease((rms-.006)/max(.01,np.percentile(rms,94))),1.12)
    signal[:2]=0;signal[-2:]=0
    return signal

def main():
    cfg=json.loads((D/'Roles.json').read_text(encoding='utf-8-sig'))
    for name in [x for x in sys.argv[1:] if not x.startswith('--')] or cfg:
        c=cfg[name]
        (D/name).mkdir(exist_ok=True)
        a,tr,h,face,first,piv,digits=load(name)
        panel(name,a,tr,c,h)
        print('Head ready',name,flush=True)
        garment(name,a,tr,face,h)
        print('Clothes ready',name,flush=True)
if __name__=='__main__':main()
