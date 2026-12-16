"""Fit albedo and roughness against the Patina game captures. Units are bind-space cm."""
from loom_face import ROOT,head,smooth,raster,ortho,lookup,N
from scipy.ndimage import distance_transform_edt,gaussian_filter,map_coordinates
from PIL import Image
import numpy as np
import json,hashlib
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def code(x):return np.clip(x+.5,0,255).astype('B')
def bake(ed):
    man=ed=='Brine'
    out=ROOT/'Sienna'/ed
    out.mkdir(exist_ok=True,parents=True)
    src=ROOT/'Patina'/ed
    v,uv,f=head(ed)
    plane=np.zeros((N,N,3),'f')
    raster(uv*N-.5,v[:,1],f,v,plane,np.full((N,N),1.e5,'f'))
    files=['SkinBase.png','SkinMasks.png','SkinNormal.png']
    originals=[np.array(Image.open(src/x).convert('RGB')) for x in files]
    output=[np.empty_like(a) for a in originals]
    for start in range(0,N,128):
        first=max(0,start-16)
        strip=slice(first,min(N,start+144))
        core=slice(start-first,start-first+128)
        pts=plane[strip]
        d,idx=distance_transform_edt(pts[...,2]==0,return_indices=True)
        x,y,z=pts[tuple(idx)].transpose(2,0,1)
        (r,g,b),(ao,rough,derm),(nx,ny,nz)=[a[strip].astype('f').transpose(2,0,1) for a in originals]
        valid=smooth(d,8,3).astype('f')
        a=np.abs(x)
        def zone(cx,cz,rx,rz):return np.exp(-((a-cx)/rx)**2-((z-cz)/rz)**2)
        orbit=zone(2.93,165.19,2.17,1.01)
        lips=zone(0,158.41,2.11,.86)
        crown=zone(0,169.2,5.3,2.8)
        gloss=zone(0,162.55,1.24,2.84)
        cheek=zone(4.42,162.4,2.17,2.06)
        front=valid*smooth(-y,1.,5.)*smooth(z,153,156)*smooth(z,173,171)
        light=smooth(g,50,134)
        skin=front*(derm/255)
        # Derive the tint from value, so the low end never crushes the sockets.
        tint=skin*(.55+.45*light)*(1-.84*orbit)*(1-.69*lips)
        red,green,blue=(.016,.054,.092) if man else (.039,.095,.116)
        r*=1-tint*red
        g*=1-tint*green
        b*=1-tint*blue
        for ch,lift in ((r,8.),(g,6.),(b,4.)):
            ch+=skin*(orbit*lift-(3. if man else 1.25)*lips-2.1*light*crown)
        # Lift the cool jaw shadows under the ears without tinting jewelry.
        ear=valid*smooth(a,6.42,7.61)*smooth(z,158.3,160.6)*smooth(z,167.2,165.35)*smooth(y,-4.,-1.)*smooth(y,3.6,1.)
        ear*=smooth(r-b,10,35)*smooth(r,52,92)
        r+=ear*(17. if man else 6.)
        g+=ear*(21. if man else 8.)
        b+=ear*(14. if man else 5.)
        lum=.22*r+.66*g+.12*b
        fine=np.clip(lum-gaussian_filter(lum,2.2),-16,16)
        smoothness=.077*gloss+.065*crown+.022*cheek
        rough+=255*skin*(smoothness-.032*lips-.02*orbit)
        rough-=ear*9
        dy,dx=np.gradient(gaussian_filter(fine,.62))
        relief=.0023*ear+.0014*skin*(1-orbit)
        sx=(nx-127.5)/np.maximum(nz-127.5,32)-dx*relief
        sy=(ny-127.5)/np.maximum(nz-127.5,32)-dy*relief
        scale=127.5/np.sqrt(1+sx*sx+sy*sy)
        for dest,vals in zip(output,[(r,g,b),(ao,np.clip(rough,90,204),derm),(127.5+sx*scale,127.5+sy*scale,127.5+scale)]):
            dest[start:start+128]=code(np.stack(vals,axis=-1)[core])
    for a,path in zip(output,files):Image.fromarray(a).save(out/path,compress_level=3)
    info=dict(reference=sha(ROOT/ed/'Head.png'),reference_size=Image.open(ROOT/ed/'Head.png').size,
        size=[N,N],inputs={p:sha(src/p) for p in files},sha256={p:sha(out/p) for p in files},
        channels='sRGB pigment, linear AO/roughness/scatter, tangent DX')
    (out/'Skin.json').write_text(json.dumps(info,indent=2))
    lookup(out/files[0],*ortho((v,uv,f),920)).save(out/'SkinAfter.png')
    print(ed,'baked',flush=True)

def iris():
    # The pupil in the illustration is wider. Compress the stroma through a
    # continuous radial remapping, preserving the limbus and all striations.
    src=ROOT/'Loom/StromaBase.png'
    out=ROOT/'Sienna/StromaBase.png'
    a=np.asarray(Image.open(src).convert('RGB'))
    dest=np.empty_like(a)
    grid=(np.arange(N,dtype='f')+.5-N/2)/(N/2)
    for j in range(0,N,128):
        y,x=np.broadcast_arrays(grid[j:j+128,None],grid[None,:])
        r=np.hypot(x,y)
        gain=1.-.193*smooth(r,.995,.435)
        uv=(np.stack((y,x))*gain+1.)*(N/2)-.5
        pigment=np.stack([map_coordinates(v,uv,order=1,mode='nearest') for v in a.transpose(2,0,1)],axis=-1)
        limbus=1.-.27*smooth(r,.76,.98)
        dest[j:j+128]=code(pigment*limbus[...,None]*[1.0,.87,.77])
    Image.fromarray(dest).save(out,compress_level=3)
    (out.parent/'Stroma.json').write_text(json.dumps({'source':sha(src),out.name:sha(out)},indent=2))
if __name__=='__main__':
    for ed in ('Brine','Marl'):bake(ed)
    iris()
