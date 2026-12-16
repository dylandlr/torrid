"""Bake game PBR channels in model UV space. Input is the registered enamel atlas.
All arithmetic is over the mesh's material channels. Do not replace the source plates."""
from pathlib import Path
import sys, hashlib, json
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'Saved/WorksBakePkgs'))
import cv2 as cv
cv.setNumThreads(3)
a=ROOT/'Art/Service'
out=a/'Alloy'
out.mkdir(exist_ok=True)
def read(path):
    return cv.cvtColor(cv.imread(str(path)),cv.COLOR_BGR2RGB)
def write(name,x):
    p=out/(name+'.png')
    assert cv.imwrite(str(p),cv.cvtColor(np.clip(x+.5,0,255).astype('uint8'),cv.COLOR_RGB2BGR),[cv.IMWRITE_PNG_COMPRESSION,3])
    return hashlib.sha256(p.read_bytes()).hexdigest()
def smooth(x):
    x=np.clip(x,0,1)
    return x*x*(3-2*x)
def low(x,s):return cv.GaussianBlur(x,(0,0),s)
def bake(code):
    raw=read(a/'Finish'/(code+'.png'))
    assert raw.shape==(4096,4096,3)
    def native(k):
        return cv.resize(read(a/'Native'/('T_Vey_'+code+'_'+k+'.png')),(4096,4096),interpolation=cv.INTER_CUBIC)
    # Warm neutral cast metal, coloured enamel, cloth and optical lacquer.
    # Use the unlit pigment to identify alloy families independent of the sun.
    C=raw.astype('f')
    R,G,B=C.transpose(2,0,1)
    y=cv.cvtColor(C,cv.COLOR_RGB2GRAY)
    light=low(y,3.1)
    broad=low(y,13.)
    fleck=np.clip((y-light)/22.,-1.,1.)
    edge=np.clip((light-broad)/37.,-1.,1.)
    relief=fleck*.73+edge*.27
    lacquer=0.
    old=native('MR')[:,:,1].astype('f')/255
    body=smooth((y-38)/54)
    if code=='Dew':
        china=smooth((B-109)/60)*smooth((R-120)/58)
        patina=smooth((G-R+5)/22)
        alloy=(1.-china)*(1.-.69*patina)*(.3+.7*body)
        C*=1.-.14*patina[:,:,None]
        lacquer=.32*china
    if code=='Sweep':
        blue=smooth((B-R+4)/34)
        lining=smooth((R-179)/51)*smooth((G-B-55)/44)
        alloy=(1.-blue)*(1.-lining)*(.48+.52*body)
        C*=(1.-.124*blue-.094*alloy)[:,:,None]
        # Bronze inset optics on the proboscis have a polished inner meniscus.
        u,v=np.meshgrid(np.arange(4096,dtype='f')/4096,np.arange(4096,dtype='f')/4096)
        lacquer=np.maximum(*[smooth((1.02-np.hypot((u-x)/.035,(v-z)/.036))*6.) for x,z in [(.588,.13),(.203,.55)]])
        alloy*=1.-.55*lacquer
        C[:,:,0]+=lacquer*62
        C[:,:,1]+=lacquer*24
        alloy*=1.-.72*lacquer
        C[:,:,2]-=lacquer*20
    if code=='Porter':
        pigment=smooth((R-G-37)/36)
        wicker=pigment*smooth((G-49)/37)*smooth((R-G-55)/24)
        alloy=(1.-pigment)*(.4+.6*body)
        C[:,:,0]-=pigment*24+wicker*19
        C[:,:,1]+=wicker*8
        C[:,:,2]+=pigment*9+wicker*10
        # The two opaline lenses are islands near the top and port edge.
        v,u=np.ogrid[:4096,:4096]
        u=u.astype('f')*(520./4096)
        v=v.astype('f')*(520./4096)
        opal=np.maximum(*[smooth((1.-np.hypot((u-x)/10.,(v-z)/8.6))*4.) for x,z in [(126.6,11.1),(28.,236.4)]])
        opal*=smooth((B-G+11)/10)
        alloy*=1.-opal
        C+=(opal[:,:,None]*np.array([93.,78.,44.],dtype='f'))
    if code=='Mole':
        enamel=smooth((R-143)/58)*smooth((G-B-18)/38)
        valve=smooth((R-G-54)/40)*smooth((124-G)/46)
        lacquer=smooth((G-R+2)/29)
        alloy=(1.-enamel)*(1.-valve)*(1.-lacquer)*(.45+.55*body)
        C*=(1.-.094*enamel-.075*alloy)[:,:,None]
        C[:,:,1]+=lacquer*17.
    # Tool wear and oxidation are correlated with cast edges. Preserve paint across UV seams.
    metal=np.clip(.76*alloy+relief*.11+.04,.042,.89)
    rough=np.clip(.41+.37*(old-.55)-.083*alloy-.078*relief-.21*lacquer,.135,.71)
    if code=='Porter':rough+=.136*wicker
    if code=='Dew':rough+=.06*patina
    C+=np.clip(13*relief+6*edge,-19,16)[:,:,None]
    hashes={}
    hashes['Enamel']=write(code+'_Enamel',C)
    del R,G,B,C
    hashes['MR']=write(code+'_MR',np.stack([np.full_like(y,255.),rough*255,metal*255],axis=2))
    # Preserve the generator's tangent normal and add pore-scale relief from
    # transferred enamel detail. glTF uses +Y up. UE flips green at import.
    H=low(np.clip((y-light)/42.,-.7,.7),.82)
    N=(native('Normal').astype('f')-127.5)/127.5
    for i in (0,1):
        d=cv.Sobel(H,cv.CV_32F,1-i,i,ksize=3,scale=.125)
        N[:,:,i]+=(-1 if not i else 1)*np.clip(d*.30,-.115,.115)
    N/=np.maximum(np.sqrt((N*N).sum(2)),1.e-7)[:,:,None]
    hashes['Normal']=write(code+'_Normal',N*127.5+127.5)
    (out/(code+'.json')).write_text(json.dumps(dict(sha256=hashes,size=4096,source=hashlib.sha256((a/'Finish'/(code+'.png')).read_bytes()).hexdigest()),indent=2))
    print('PBR',code,'roughness',np.percentile(rough,[10,90]),'metal',np.percentile(metal,[10,90]),flush=True)
if __name__=='__main__':
    for code in sys.argv[1:] or ['Sweep','Porter','Mole','Dew']:bake(code)
