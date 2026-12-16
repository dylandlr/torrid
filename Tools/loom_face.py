"""Project character concept landmarks onto the original skinned Rigger head UV atlas.
python -B Tools/loom_face.py Brine Marl
"""
import sys
import hashlib
import json
import numpy as np
from numba import njit
from PIL import Image, ImageFilter
from pathlib import Path
from scipy.ndimage import map_coordinates, gaussian_filter, distance_transform_edt
ROOT=Path(__file__).resolve().parents[1]/'Art/Player'
N=4096


def smooth(x,lo,hi):
    t=np.clip((x-lo)/(hi-lo),0.,1.)
    return t*t*(3-2*t)


def head(ed):
    d=ROOT/ed
    spec=json.loads((d/'Cut.json').read_text(encoding='utf-8-sig'))
    man=spec['anatomy']=='male'
    p=np.load(d/'Head.npz')
    v=p['v'].copy()
    v[:,2]=(v[:,2]-v[:,2].min())/np.ptp(v[:,2])*spec.get('head_height',33.1 if man else 32.25)+146.1
    v[:,0]*=spec.get('head_width',17.85 if man else 18.3)/np.ptp(v[:,0])
    v[:,1]*=(22.65 if man else 22.8)/np.ptp(v[:,1])
    v[:,1]+=-.65-(1-smooth(v[:,2],148,156))*(1.92 if man else .4)
    uv=p['uv'].copy()
    uv[:,1]=1-uv[:,1]
    return v,uv,p['f']


@njit
def raster(xy,depth,f,attr,out,zbuf):
    h,w=zbuf.shape
    for i,j,k in f:
        x0,y0=xy[i]
        x1,y1=xy[j]
        x2,y2=xy[k]
        d=(x1-x0)*(y2-y0)-(x2-x0)*(y1-y0)
        if abs(d)<1.e-8:
            continue
        for y in range(max(0,int(min(y0,y1,y2))),min(h,1+int(max(y0,y1,y2)))):
            for x in range(max(0,int(min(x0,x1,x2))),min(w,1+int(max(x0,x1,x2)))):
                b=((x-x0)*(y2-y0)-(x2-x0)*(y-y0))/d
                c=((x1-x0)*(y-y0)-(x-x0)*(y1-y0))/d
                a=1-b-c
                if min(a,b,c)<-1.e-6:
                    continue
                z=depth[i]*a+depth[j]*b+depth[k]*c
                if z<zbuf[y,x]:
                    zbuf[y,x]=z
                    for t in range(attr.shape[1]):
                        out[y,x,t]=a*attr[i,t]+b*attr[j,t]+c*attr[k,t]


def ortho(mesh,size=840):
    v,uv,f=mesh
    x,y,z=v.T
    xy=np.column_stack((size*.5+x*size/23.0, (175.9-z)*size/23.0))
    plane=np.zeros((size,size,2),'f')
    depth=np.full((size,size),1.e5,'f')
    raster(xy,y,f,uv,plane,depth)
    return plane,depth


def lookup(texture,uv,depth):
    rgb=np.array(Image.open(texture).convert('RGB'))
    st=uv[...,::-1].transpose(2,0,1)*rgb.shape[0]-.5
    result=np.stack([map_coordinates(rgb[...,c],st,order=1,mode='nearest') for c in range(3)],axis=-1)
    result[depth>50]=40
    return Image.fromarray(result)

def project(ed,world):
    # Landmarks measured in 690-wide orthographic views, locked to the
    # original generated wound, brows, nostrils, mouth line and beard.
    x,y,z=world.T
    u=x*30.
    v=(175.9-z)*30.
    a=abs(u)
    man=ed=='Brine'
    if man:
        fy=np.interp(v,[0,110,234,277,311,365,438,460,510,519,548,605,690],
                     [71,155,224,261,288,323,373,389,423,434,453,485,542])
        sx=np.interp(v,[90,235,274,313,410,450,520,560,625],
                     [.716,.722,.731,.756,.74,.737,.742,.758,.763])
        # Reduce compression of the nasal wings relative to the cheek.
        sx+=.043*np.exp(-((v-442)/48)**2-(a/59)**2)
        edge=np.interp(v,[50,120,200,300,370,500,580,695],[116,139,156,175,189,167,149,59])
        ex,ey,ew,eh=82.,311.1,53.,30.
        seam=520+7*(a/65)**2
        foot=662
    else:
        fy=np.interp(v,[0,91,236,269,320,379,424,451,468,514,535,558,607,678,705],
                     [48,116,224,246,280,319,352,376,391,411,435,455,483,525,543])
        sx=np.interp(v,[90,220,265,320,390,473,540,613],[.805,.792,.78,.797,.778,.774,.756,.755])
        sx+=.051*np.exp(-((v-450)/43)**2-(a/60)**2)
        edge=np.interp(v,[0,100,200,305,362,410,500,610,698],[102,145,163,180,190,179,167,136,50])
        ex,ey,ew,eh=91.,319.5,62.,31.
        seam=534+10*(a/69)**2
        foot=673
    fx=345.+u*sx
    outer=smooth(v,111 if man else 99,169 if man else 151)*smooth(v,foot,foot-52)
    outer*=smooth(a,edge+9,edge-25)*smooth(-y,2.,5.)
    orbital=np.hypot((a-ex)/ew,(v-ey)/eh)
    outer*=smooth(orbital,.90,1.45)
    # Keep original pixels bordering the independently rigged lip and
    # eyelid meshes. Do not project teeth, eye whites or socket shadows.
    outer*=1-.70*smooth(abs(v-seam),17,4)*smooth(a,80,55)
    weights=outer.astype('f')
    uv=(np.array([fy,fx],dtype='f')*(2048/690))-.5
    return uv,weights


def sample(texture,uv):
    return map_coordinates(texture,uv,order=1,mode='nearest')


def concept(ed):
    portrait=np.array(Image.open(ROOT/ed/'Head.png').convert('RGB'))
    rgb=portrait.astype('f')
    r,g,b=rgb.transpose(2,0,1)
    skin=smooth(r-b,13,44)*smooth(r,80,138)
    # Suppress broad studio illumination in concept art without removing
    # chromatic weathering, fine creases, or local pigmentation.
    l=.25*r+.60*g+.15*b
    blurred=np.array(Image.fromarray(l.astype('uint8')).filter(ImageFilter.GaussianBlur(29)),dtype='f')
    light=(np.clip(blurred-122,-35,52)*.31+smooth(l,169,228)*21)*skin
    for ch in range(3):
        rgb[...,ch]-=light
    return np.clip(rgb,0,255).astype('uint8')


def bake(ed):
    d=ROOT/ed
    out=ROOT/'Loom'/ed
    out.mkdir(parents=True,exist_ok=True)
    mesh=head(ed)
    v,uv,f=mesh
    # Only bake the front of the head. Behind the ears we retain the
    # original multi-view texture in its own UV charts, color corrected.
    plane=np.zeros((N,N,3),'f')
    zbuf=np.full((N,N),1.e5,'f')
    raster(uv*N-.5,v[:,1],f,v,plane,zbuf)
    del zbuf
    portrait=concept(ed)
    src=np.array(Image.open(d/'T_Rigger_Head_Base.png').convert('RGB').resize((N,N),Image.Resampling.LANCZOS))
    mask=np.array(Image.open(d/'T_Orbit_Dermis.png').getchannel('R').resize((N,N),Image.Resampling.BICUBIC))
    relief=np.array(Image.open(ROOT/'Weave'/'Pores.png').convert('L'),dtype='f')
    relief-=gaussian_filter(relief,5.)
    relief/=np.std(relief)
    target=(out/'SkinBase.png',out/'SkinNormal.png',out/'SkinMasks.png')
    base=np.zeros_like(src)
    normal=np.zeros_like(src)
    pack=np.zeros_like(src)
    count=0
    for first in range(0,N,96):
        end=min(first+96,N)
        start=max(0,first-10)
        stop=min(N,end+10)
        region=slice(start,stop)
        center=slice(first-start,end-start)
        pts=plane[region]
        empty=pts[...,2]==0
        distance,near=distance_transform_edt(empty,return_indices=True)
        nearest=tuple(near)
        poses=pts[nearest]
        x,y,z=poses.transpose(2,0,1)
        px,py=np.indices(empty.shape,dtype='f')
        px+=start
        # Approximate ~.2 mm per texel in the facial atlas. The old pore
        # map was sampled under 1 texel per pore. Keep the relief legible.
        pattern=map_coordinates(relief,[(px*.87+103)%len(relief),(py*.87+739)%len(relief)],order=1,mode='wrap')
        pattern=np.clip(pattern,-3.,3.)
        inside=distance<7.5
        area=(y<-1.9)&(z>152.1)&(z<173.0)&inside
        base0=src[region].astype('f')
        skin=mask[region].astype('f')/255
        r,g,b=base0.transpose(2,0,1)
        # Neutralize surplus red chroma from inverse reconstruction.
        r-=skin*(5 if ed=='Brine' else 9)
        g+=skin*(6 if ed=='Brine' else 13)
        b+=skin*(5 if ed=='Brine' else 8)
        if np.any(area):
            warp,strength=project(ed,poses[area])
            count+=np.count_nonzero((strength>.7))
            projected=np.stack([sample(portrait[...,i],warp) for i in range(3)],axis=-1).astype('f')
            w=.83*strength
            base0[area]+=w[:,None]*(projected-base0[area])
            a,b0,c=projected.T
            derm=smooth(a-c,11,34)*smooth(a,39,88)
            skin[area]+=strength*(derm-skin[area])
        # Hair, beard and eyebrow retain their distinct material response.
        skin=np.clip(skin,0,1)
        ax=np.abs(x)
        front=smooth(-y,2.5,6.)*inside
        nose=front*np.exp(-((z-162.1)/2.5)**2-(x/1.1)**2)
        lip=front*np.exp(-((z-(158.56 if ed=='Brine' else 158.29))/.65)**4-(ax/2.15)**6)
        brow=front*np.exp(-((z-169.5)/1.8)**2-(x/5.)**2)
        tint=(1.97*pattern+1.2*gaussian_filter(pattern,2.1))*skin
        base0+=tint[...,None]
        # Tangent normal XY is the negative image-space height derivative
        # (DirectX, positive green towards increasing texture row).
        tone=base0[...,1]*.63+base0[...,0]*.27+base0[...,2]*.1
        etched=np.clip(tone-gaussian_filter(tone,2.1),-22.,22.)
        detail=pattern*skin*(.115+.035*nose-.055*lip)
        height=detail+etched*(.004+.002*(1-skin))*smooth(distance.astype('f'),4,0)
        dy,dx=np.gradient(gaussian_filter(height,.48))
        dx=np.clip(-dx,-.31,.31)
        dy=np.clip(-dy,-.31,.31)
        scale=127.5/np.sqrt(1+dx*dx+dy*dy)
        # Dry desert skin, smooth oil film along the nose, lower lip, and
        # brow. Fiber shadows on hair receive no subsurface contribution.
        rough=.615+skin*(-.028-.060*nose-.096*lip-.040*brow-.024*pattern)-.0015*etched
        ao=np.clip(1.+.0033*np.minimum(etched,0)+.017*np.minimum(detail*6,0),.83,1.)
        def code(a):
            return np.uint8(np.clip(a+.5,0,255))
        base[first:end]=code(base0[center])
        normal[first:end]=code(np.stack([dx*scale,dy*scale,scale],axis=-1)[center]+127.5)
        pack[first:end]=code(np.stack([ao,np.clip(rough,.395,.737),skin],axis=-1)[center]*255.)
    del plane,src,mask
    print('Baked',ed,count,flush=True)
    for a,dest in zip([base,normal,pack],target):
        Image.fromarray(a).save(dest,compress_level=3)
        print(dest,dest.stat().st_size,flush=True)
    uv,dep=ortho(mesh,920)
    before=lookup(d/'T_Rigger_Head_Base.png',uv,dep)
    after=lookup(target[0],uv,dep)
    before.save(out/'SkinBefore.png')
    after.save(out/'SkinAfter.png')
    assert count>100000
    info={'mesh':'Head.npz','source':'Head.png','layout':'Head UV0, RGB sRGB base, DirectX normal, linear AO / roughness / SSS coverage, metallic 0',
          'dimensions':[N,N],'coverage':int(count),
          'sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in [*target,d/'Head.png',d/'Head.npz',d/'T_Rigger_Head_Base.png',d/'T_Orbit_Dermis.png',ROOT/'Weave'/'Pores.png']}}
    (out/'Skin.json').write_text(json.dumps(info,indent=2))



def verify(ed):
    """Re-rasterize the fitted face, UV channels and reference at matching landmarks."""
    from PIL import ImageDraw, ImageFont
    d=ROOT/ed
    out=ROOT/'Loom'/ed
    info=json.loads((out/'Skin.json').read_text())
    for name,digest in info['sha256'].items():
        path=next(base/name for base in (out,d,ROOT/'Weave') if (base/name).is_file())
        assert hashlib.sha256(path.read_bytes()).hexdigest()==digest,path
    mesh=head(ed)
    uv,depth=ortho(mesh,920)
    for name in ('Base','Masks','Normal'):
        f=out/('Skin'+name+'.png')
        with Image.open(f) as im:
            assert im.mode=='RGB' and im.size==(N,N),f
    assert np.array_equal(np.asarray(lookup(out/'SkinBase.png',uv,depth)),np.asarray(Image.open(out/'SkinAfter.png')))
    masks=np.asarray(lookup(out/'SkinMasks.png',uv,depth))
    normal=np.asarray(lookup(out/'SkinNormal.png',uv,depth),dtype='f')/127.5-1.
    # Compare at the exact landmarks used to register the concept. The
    # metric quantifies albedo agreement only, not lighting or anatomy.
    xx,yy=np.meshgrid(np.arange(920,dtype='f'),np.arange(920,dtype='f'))
    xyz=np.stack(((xx-460.)/40.,depth,175.9-yy/40.),axis=-1)
    coords,wt=project(ed,xyz.reshape(-1,3))
    concept=np.asarray(Image.open(d/'Head.png').convert('RGB'))
    registered=np.stack([sample(concept[...,i],coords) for i in range(3)],axis=-1).reshape(920,920,3)
    region=(wt.reshape(depth.shape)>.88)&(depth<0)
    dermis=region&(masks[...,2]>212)
    assert np.count_nonzero(dermis)>50000
    before=np.asarray(Image.open(out/'SkinBefore.png'))
    after=np.asarray(Image.open(out/'SkinAfter.png'))
    def delta(tex):
        return round(float(np.mean(np.abs(tex[region].astype('f')-registered[region]))),3)
    def metric(x):
        return round(float(np.mean(x[dermis])),4)
    agreement=dict(sampled_pixels=int(region.sum()),old_error_255=delta(before),new_error_255=delta(after),
                   mean_skin_roughness=metric(masks[...,1]/255.),mean_skin_ao=metric(masks[...,0]/255.),
                   mean_sampled_normal_length=metric(np.linalg.norm(normal,axis=-1)),
                   sampled_tangent_std=round(float(np.std(normal[dermis,:2])),4))
    print(ed,agreement,flush=True)
    assert .48<agreement['mean_skin_roughness']<.68
    assert .97<agreement['mean_sampled_normal_length']<1.01
    assert .008<agreement['sampled_tangent_std']<.14
    assert agreement['new_error_255']<agreement['old_error_255']
    # The uncut head is intentional here. VeyFace and the mobile eye
    # components are separate meshes and not painted into this UV layer.
    sheet=Image.new('RGB',(1552,724),(22,22,23))
    draw=ImageDraw.Draw(sheet)
    try:
        label=ImageFont.truetype('segoeui.ttf',23)
        small=ImageFont.truetype('segoeui.ttf',18)
    except OSError:
        label=small=ImageFont.load_default()
    for i,(title,a) in enumerate([('Concept   /   registered',registered),('Original albedo   /   2K',before),('Reprojected albedo   /   4K',after)]):
        col=i*512+16
        draw.text((col,9),title,fill='#ebdcc5',font=label)
        sheet.paste(Image.fromarray(a).crop((212,166,708,784)),(col,54))
    draw.text((16,684),ed+'    /    Facial atlas study. Unlit UV projection on the base scan, before the eye and mouth cuts. See Unreal for the animated character.',font=small,fill='#bbbbbb')
    sheet.save(out/'SkinReview.png')
    report=dict(method='Mean absolute sRGB error using registered, high-confidence front pixels of the original unlit head. Includes the source image used in the bake. This is not a game-render metric.',**agreement)
    (out/'SkinReview.json').write_text(json.dumps(report,indent=2))


if __name__=='__main__':
    args=[s for s in sys.argv[1:] if s!='--verify']
    for edition in args or ('Brine','Marl'):
        assert edition in ('Brine','Marl')
        if '--verify' not in sys.argv:
            bake(edition)
        verify(edition)

