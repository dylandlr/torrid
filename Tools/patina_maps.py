"""Build face-specific Patina dermis maps in bind space, preserving the Loom UV seams."""
import sys,json,hashlib
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter as blur, distance_transform_edt, map_coordinates
from loom_face import ROOT,N,smooth,head,raster,lookup,ortho

def weather(ed):
    # Orthographic field at 100 texels/cm. Pigment, weathering and marks
    # occupy the same positions on both sides of split UV islands.
    rng=np.random.default_rng(3559 if ed=='Brine' else 9138)
    s=2048
    def field(n):
        v=rng.standard_normal((n,n),dtype='f')
        return np.asarray(Image.fromarray(v).resize((s,s),Image.Resampling.BICUBIC))
    p=.65*field(72)+.44*field(288)+.21*field(480)
    flush=.65*field(28)+.35*field(88)
    speck=np.zeros((s,s),'f')
    count=0
    for n in range(2900 if ed=='Marl' else 1800):
        x,z=rng.normal((0,163.1),(4.2,1.55))
        if n%5==0:z+=5.7
        if abs(x)>7.3 or not 155<z<171:continue
        i,j=round((174-z)*100),round(1024+x*100)
        rad=rng.uniform(1.3,4.6) if n%12 else rng.uniform(4,8)
        y,x=np.mgrid[-21:22,-21:22]/rad
        a=rng.uniform(.67,1.05)
        speck[i-21:i+22,j-21:j+22]+=np.exp(-.72*((x+.2*y)**2+(y/a)**2))*rng.uniform(.2,1.)
        count+=1
    return (p,flush,np.clip(speck*(1+p*.2),0,1.)),count

def bake(ed):
    out=ROOT/'Patina'/ed
    out.mkdir(exist_ok=True,parents=True)
    src=ROOT/'Loom'/ed
    mesh=head(ed)
    v,uv,f=mesh
    plane=np.zeros((N,N,3),'f')
    raster(uv*N-.5,v[:,1],f,v,plane,np.full((N,N),1.e5,'f'))
    files=['SkinBase.png','SkinMasks.png','SkinNormal.png']
    original=[np.array(Image.open(src/x).convert('RGB')) for x in files]
    output=[np.empty_like(a) for a in original]
    fields,num=weather(ed)
    man=ed=='Brine'
    count=0
    for start in range(0,N,128):
        first=max(0,start-16)
        strip=slice(first,min(N,start+144))
        core=slice(start-first,start-first+128)
        pts=plane[strip]
        d,idx=distance_transform_edt(pts[...,2]==0,return_indices=True)
        x,y,z=pts[tuple(idx)].transpose(2,0,1)
        (r,g,b),(ao,rough,derm),(nx,ny,nz)=[a[strip].astype('f').transpose(2,0,1) for a in original]
        skin=(derm/255)*smooth(d,9,4).astype('f')
        w=smooth(-y,1.3,5.2)*smooth(z,153,156)*smooth(z,173,171)*skin
        count+=int((w[core]>.5).sum())
        def zone(cx,cz,rx,rz):return np.exp(-((abs(x)-cx)/rx)**2-((z-cz)/rz)**2)
        cheek=zone(4.2,162.3,2.25,1.8)
        orbit=zone(2.8,165.2,2.35,1.15)
        nose=zone(0,162.5,1.15,2.65)
        lips=zone(0,158.54 if man else 158.23,2.08,.68)
        forehead=zone(0,169.5,5.3,2.45)
        bridge=zone(0,163.4,4.,.89)
        uv=np.stack([(174-z)*100,1024+x*100])
        p,flush,freckle=[map_coordinates(v,uv,order=1,mode='nearest') for v in fields]
        marks=freckle*np.clip(.23+.64*cheek+.7*bridge+.23*forehead,0,1)*(1-orbit)
        lum=.22*r+.66*g+.12*b
        # Compress only the broad light extrema, preserve hair, scar and folds.
        broad=blur(lum,4.5)
        shine=smooth(broad,114,192)
        lift=smooth(broad,131,51)
        light=lift*(9+9*orbit+4*cheek)-shine*(9+8*forehead+6*nose)+p*2.2
        stain=marks*(25 if man else 34)
        r+=w*(light-stain*.87+flush*2.65-3*cheek+1.5*lips)
        g+=w*(light-stain-flush*.54+1.4*cheek+1.4*orbit)
        b+=w*(light*.93-stain*.82-flush*.81+1.1*orbit+1.65*cheek)
        # Vary dry cheek, sebum film, eyelid and vermilion response.
        rough+=255*w*(.012+.025*forehead+.021*cheek-.042*nose-.035*lips-.029*orbit+.016*p+.009*flush)
        # Compose the existing microrelief in tangent slope space. Selective
        # crease response avoids converting freckles into engraved pits.
        fine=np.clip(lum-blur(lum,1.9),-18,18)
        dy,dx=np.gradient(blur(fine,.61))
        gain=1+w*(.18+.23*cheek+.11*nose-.41*orbit-.18*lips)
        sx=(nx-127.5)/np.maximum(nz-127.5,32)*gain-.0037*dx*w
        sy=(ny-127.5)/np.maximum(nz-127.5,32)*gain-.0037*dy*w
        scale=127.5/np.sqrt(1+sx*sx+sy*sy)
        ao+=w*np.minimum(fine,0)*.57
        for dest,vals in zip(output,[(r,g,b),(ao,np.clip(rough,90,199),derm),(127.5+sx*scale,127.5+sy*scale,127.5+scale)]):
            dest[start:start+128]=np.clip(np.stack(vals,axis=-1)[core]+.5,0,255).astype('uint8')
    assert count>100000
    for a,path in zip(output,files):Image.fromarray(a).save(out/path,compress_level=3)
    digest=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
    info=dict(reference=digest(ROOT/ed/'Head.png'),reference_size=Image.open(ROOT/ed/'Head.png').size,
        size=[N,N],face_pixels=count,candidate_marks=num,inputs={p:digest(src/p) for p in files},
        sha256={p:digest(out/p) for p in files},channels='sRGB pigment, linear AO/roughness/scatter, tangent DX')
    (out/'Skin.json').write_text(json.dumps(info,indent=2))
    lookup(out/files[0],*ortho(mesh,920)).save(out/'SkinAfter.png')
    print(ed,count,num,flush=True)

if __name__=='__main__':
    for ed in sys.argv[1:] or ['Brine','Marl']: bake(ed)
