"""Bake game PBR channels in model UV space. Input is the registered enamel atlas.
All arithmetic is over the mesh's material channels. Do not replace the source plates."""
from pathlib import Path
import sys, hashlib, json
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'Saved/WorksBakePkgs'))
import cv2 as cv
cv.setNumThreads(3)
a=ROOT/'Art/Copper'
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
    import struct
    buf=(a/(code+'.glb')).read_bytes()
    n=struct.unpack_from('<I',buf,12)[0]
    doc=json.loads(buf[20:20+n])
    mat=doc['materials'][0]
    def native(k):
        idx=mat['normalTexture' if k=='Normal' else 'pbrMetallicRoughness']
        if k=='MR':idx=idx['metallicRoughnessTexture']
        view=doc['bufferViews'][doc['images'][doc['textures'][idx['index']]['source']]['bufferView']]
        img=cv.imdecode(np.frombuffer(buf,np.uint8,view['byteLength'],28+n+view.get('byteOffset',0)),cv.IMREAD_COLOR)
        return cv.resize(img[:,:,::-1],(4096,4096),interpolation=cv.INTER_CUBIC)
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
    patina=smooth((G-R+6)/25)
    cream=smooth((B-110)/62)*smooth((R-165)/47)
    if code=='Font':
        valve=smooth((R-G-48)/30)*smooth((112-G)/50)
        alloy=(1.-cream)*(1.-.85*patina)*(1.-valve)*(.43+.57*body)
        lacquer=.34*cream+.16*valve
        C*=(1.-.16*patina)[:,:,None]
    if code=='Ornament':
        alloy=(1.-.78*patina)*(.53+.47*body)
        C*=(1.-.13*patina)[:,:,None]
    if code=='Registry':
        varnish=smooth((R-G-28)/22)*smooth((110-G)/57)
        alloy=(1.-varnish)*(.19+.81*body)
        lacquer=.21*varnish
        C[:,:,0]-=varnish*11.
    if code=='Coach':
        blue=smooth((B-R+1)/38)
        alloy=(1.-.88*blue)*(1.-cream)*(.35+.65*body)
        lacquer=.24*blue
        C*=(1.-.08*blue)[:,:,None]
    # Tool wear and oxidation are correlated with cast edges. Preserve paint across UV seams.
    metal=np.clip(.76*alloy+relief*.11+.04,.042,.89)
    rough=np.clip(.41+.37*(old-.55)-.083*alloy-.078*relief-.21*lacquer,.135,.71)
    if code=='Ornament':rough+=.06*patina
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
    for code in sys.argv[1:] or ["Coach","Ornament","Font","Registry"]:bake(code)
