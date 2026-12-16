"""Balance skin, moving eyelid bands and lip pigment in the same head UVs."""
from sienna_maps import ROOT,head,smooth,raster,ortho,lookup,N,Image,np,json,sha,code,distance_transform_edt,gaussian_filter
import kohl_maps as lids
D=ROOT/'Ochre'
def pigment(ed):
    src=ROOT/'Sienna'/ed
    out=D/ed
    out.mkdir(exist_ok=True,parents=True)
    man=ed=='Brine'
    mesh=head(ed)
    v,uv,f=mesh
    plane=np.zeros((N,N,3),'f')
    raster(uv*N-.5,v[:,1],f,v,plane,np.full((N,N),1.e5,'f'))
    files=['SkinBase.png','SkinMasks.png','SkinNormal.png']
    items=[np.array(Image.open(src/x).convert('RGB')) for x in files]
    dest=[np.empty_like(a) for a in items]
    for start in range(0,N,128):
        first=max(0,start-16)
        strip=slice(first,min(N,start+144))
        core=slice(start-first,start-first+128)
        pts=plane[strip]
        d,idx=distance_transform_edt(pts[...,2]==0,return_indices=True)
        x,y,z=pts[tuple(idx)].transpose(2,0,1)
        (r,g,b),(ao,rough,skin),(nx,ny,nz)=[a[strip].astype('f').transpose(2,0,1) for a in items]
        a=np.abs(x)
        def spot(cx,cz,rx,rz):return np.exp(-((a-cx)/rx)**2-((z-cz)/rz)**2)
        front=smooth(d,9,3).astype('f')*smooth(-y,2.7,6)
        lip=front*spot(.45,158.27,1.79,.54)
        cupid=front*spot(.56,159.06 if man else 159.,.53,.32)*smooth(g,65,127)
        nose=front*spot(.95,160.82,.66,.37)*smooth(g,102,44)*smooth(g,18,49)
        # Keep the dark opening of the nostrils. Recover warm halftone around the alae.
        ala=front*spot(.04,162.37,.96,1.62)*smooth(g,90,158)
        inner=front*spot(1.76,165.76,1.36,1.24)*smooth(g,103,38)*smooth(g,18,47)
        orbit=front*spot(3.12,164.14,1.84,.53)*smooth(g,76,123)
        paint=lip*(.14 if man else 1.)
        r+=paint*3.9-cupid*8+nose*12+inner*13-ala*2-orbit*4
        g+=paint*8.2-cupid*10+nose*8+inner*9-ala*5-orbit*5
        b+=paint*8.1-cupid*11+nose*6+inner*7-ala*7-orbit*6
        # Microgrooves in the upper and lower lip vary along the curved vermilion.
        q=x+.024*np.sin(9*x+4*z)+.035*np.sin(3*x-3*z)
        line=np.maximum(0,np.cos(59*q+np.sin(q*17)+.09*np.cos(31*z)))**5
        relief=lip*(.68+.31*np.sin(19*x+3*z))*line
        r-=5*relief;g-=4*relief;b-=3*relief
        rough+=8*cupid-6*lip+7*relief
        dy,dx=np.gradient(gaussian_filter(relief,.61))
        sx=(nx-127.5)/(nz-127.5)+.32*dx
        sy=(ny-127.5)/(nz-127.5)+.32*dy
        scale=127.5/np.sqrt(1+sx*sx+sy*sy)
        for im,ch in zip(dest,[(r,g,b),(ao,rough,skin),(127.5+sx*scale,127.5+sy*scale,127.5+scale)]):
            im[start:start+128]=code(np.stack(ch,axis=-1)[core])
    for a,path in zip(dest,files):Image.fromarray(a).save(out/path,compress_level=3)
    record=json.loads((src/'Skin.json').read_text())
    record.update(inputs={p:sha(src/p) for p in files},sha256={p:sha(out/p) for p in files})
    (out/'Skin.json').write_text(json.dumps(record,indent=2))
    lookup(out/files[0],*ortho(mesh,920)).save(out/'SkinAfter.png')
    print(ed,'skin',flush=True)
def margin():
    # Each atlas quarter occupies a separate moving ring. Reproject skin all
    # the way to the last row so that a blink doesn't reveal a color step.
    atlas={k:np.empty((N,N,3),'B') for k in lids.TAGS}
    phi=(np.arange(N,dtype='f')+.5)*(2*np.pi/N)
    upper=smooth(np.sin(phi),-.075,.14)
    t=np.clip(((np.arange(1024,dtype='f')+.5)-64)/896.,0,1)[:,None]
    for i,ed in enumerate(('Brine','Marl')):
        source={k:np.array(Image.open(D/ed/('Skin'+k+'.png'))) for k in ['Base','Masks']}
        ref=np.array(Image.open(ROOT/ed/'Head.png').convert('RGB').crop((540,600,1508,1050)))
        for offset,side in enumerate((-1,1)):
            m=i*2+offset
            tiles=lids.strip(m,ed,side,lids.socket(ed,side,source),ref)
            # Narrow, pigmented fringe on the upper margin and a pearly tear shelf beneath.
            outer=smooth(np.cos(phi),-.89,.55)
            lash=upper*np.exp(-((t-.063)/(.055+.036*outer))**2)*(.28+.72*outer)
            wet=(1-upper)*np.exp(-((t-.047)/.061)**2)
            blend=upper*np.exp(-((t-.296)/.175)**2)
            pigment=tiles['Base'].astype('f')
            pigment+=((np.array([44,23,23])-pigment)*lash[...,None])*(.36 if i==0 else .72)
            pigment+=np.array([18,14,12])*wet[...,None]+np.array([9,6,3])*blend[...,None]
            tiles['Base']=code(pigment)
            masks=tiles['Masks'].astype('f')
            masks[...,1]+=lash*9.-wet*12.
            tiles['Masks']=code(masks)
            for k in tiles:atlas[k][m*1024:(m+1)*1024]=tiles[k]
            print(ed,'margin',side,flush=True)
    for k in atlas:Image.fromarray(atlas[k]).save(D/('Fold'+k+'.png'),compress_level=3)
    (D/'Fold.json').write_text(json.dumps({k:sha(D/('Fold'+k+'.png')) for k in atlas},indent=2))
if __name__=='__main__':
    for ed in ('Brine','Marl'):pigment(ed)
    margin()
