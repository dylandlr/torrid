"""Bake the four animated lid bands in rest space. No service calls.

Run python -B Tools/kohl_maps.py then python -B Tools/kohl_maps.py --verify.
Use the Head skin shader on this UV set, with DirectX normals. UV0 in Blender
is (phi / tau, 1-(slot*1024+64+896*t)/4096). Split U at the outer corner.
"""
from pathlib import Path
from hashlib import sha256
import json
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter, map_coordinates, distance_transform_edt
from scipy.interpolate import PchipInterpolator
from loom_face import ROOT, head, raster, smooth

OUT=ROOT/'Kohl'
W,H=4096,1024
ED=('Brine','Marl')
TAGS=('Base','Normal','Masks')
STEPS=(0,.022,.05,.09,.15,.24,.34,.44,.54,.65,.76,.84,.90,.95,1)
SCALE=192
CX,CY=462,303

def code(a):
    return np.uint8(np.clip(a+.5,0,255))


def sample(im,coords):
    return np.stack([map_coordinates(ch,coords,order=1,output='f',mode='nearest')
                     for ch in im.transpose(2,0,1)],axis=-1)


def constants(ed):
    return (2.74,165.53,1.065,1.72) if ed=='Brine' else (3.03,165.25,1.185,2.075)


def lids(ed,side,u,v,t):
    # Project the original, uncut head before loom_sculpt's shared shape
    # change. The skin atlas is attached to this exact reference space.
    ex,ez,width,outer=constants(ed)
    edge=v*np.where(v>=0,.402,.352).astype('f')*(1-.125*u)*abs(v)**.37
    border=v*np.where(v>=0,1.09,1.25).astype('f')
    x=side*u*(width+(outer-width)*t)
    z=.045*u+edge*(1.-t)+border*t
    return CY-SCALE*z,CX+SCALE*x


def socket(ed,side,source):
    # Rasterize only the lifted socket area, at ~4x its atlas density.
    # Sample all channels before the warp to avoid crossing UV cuts.
    xyz,uv,faces=head(ed)
    ex,ez,_,_=constants(ed)
    screen=np.column_stack([CX+(xyz[:,0]-side*ex)*SCALE,CY-(xyz[:,2]-ez)*SCALE])
    chart=np.zeros((2*CY,2*CX,2),'f')
    depth=np.full(chart.shape[:2],1e5,'f')
    raster(screen,xyz[:,1],faces,uv,chart,depth)
    holes=depth>-3
    if holes.any():
        nearest=distance_transform_edt(holes,return_distances=False,return_indices=True)
        chart[holes]=chart[tuple(nearest[:,holes])]
    st=chart[...,::-1].transpose(2,0,1)*4096-.5
    return {k:sample(v,st) for k,v in source.items()}


def reference(ed,side,u,v,t,portrait):
    # Anchor the upper and lower free margins independently on the two
    # original fal portraits, with no painted sclera on the moving lid.
    # Positions in a (540,600,1508,1050) crop of the 2048 original.
    if ed=='Brine':
        inner,outer=(388,222) if side<0 else (582,745)
        hi=[270,252,242,235,233,233,237,245,263]
        lo=[277,277,280,283,284,283,280,274,267]
        span=47
        rise=51
    else:
        inner,outer=(366,174) if side<0 else (601,794)
        hi=[249,231,217,205,201,201,204,215,231]
        lo=[259,257,258,261,262,261,257,250,237]
        span=64
        rise=64
    knots=np.linspace(-1,1,9)
    up=PchipInterpolator(knots,hi)(u).astype('f')
    low=PchipInterpolator(knots,lo)(u).astype('f')
    # Do not extend the margin under the illustrated iris. At corners the
    # angular winding runs tangent to the actual corner crease.
    y=low+(up-low)*smooth(v,-.10,.10)-v*t*rise
    x=inner+(outer-inner)*(.5+.5*u)+side*span*u*t
    result=sample(portrait,(y,x))
    light=result[...,1]
    # Remove portrait key highlights and diffuse black eye cosmetics into
    # the local dermis. The lash roots get a narrow separate pigment band.
    target=np.array([144.,89.,66.] if ed=='Brine' else [165.,93.,65.],dtype='f')
    weight=(.48+.25*smooth(light,18.,75.))*(1-.60*smooth(light,115,190))
    return target+(result-target)*weight[...,None]


def noise_field(seed):
    # Seamless treatment at the outer canthus. Warp a sampled relief field
    # from the fal skin plate. Crop size and UV aspect put most of the
    # follicle marks at .12–.30 mm across rather than a screen-space grain.
    plate=np.asarray(Image.open(ROOT/'Weave'/'Pores.png').convert('L'),dtype='f')
    plate-=gaussian_filter(plate,8.)
    plate/=np.std(plate)
    rng=np.random.default_rng(93217+seed)
    y,x=rng.integers(0,950,size=2)
    tile=plate[y:y+256,x:x+1024].copy()
    fade=smooth(np.arange(48,dtype='f'),0.,48.)[None,:]
    tile[:,:48]=tile[:,:48]*fade+plate[y:y+256,x+1024:x+1072]*(1.-fade)
    cloud=rng.normal(size=(50,256)).astype('f')
    cloud=gaussian_filter(cloud,(1.,1.1),mode=('reflect','wrap'))
    cloud/=cloud.std()
    return tile,cloud


def strip(index,ed,side,surface,portrait):
    phase=np.float32(index*3.5+1.)
    phi=((np.arange(W,dtype='f')+.5)*(2*np.pi/W))[None,:]
    u,v=np.cos(phi),np.sin(phi)
    upper=smooth(v,-.11,.11)
    outer=smooth(u,.56,.98)
    inner=smooth(u,-.75,-.99)
    # Keep the limbal transitions soft. The fine wrinkles interrupt one
    # another and bend with the orbital contour rather than concentric rings.
    tile,cloud=noise_field(index)
    output={k:np.empty((H,W,3),'uint8') for k in TAGS}
    upper_line=.42+.034*np.sin(3*phi+phase)+.045*u
    lower_line=.43-.054*u+.041*np.cos(4*phi+phase)
    def ridge(t,location,width):
        return np.exp(-((t-location)/width)**2)
    for first in range(0,H,128):
        start,end=max(0,first-3),min(H,first+131)
        c=slice(first-start,first+128-start)
        j=slice(first,first+128)
        rows=np.arange(start,end,dtype='f')[:,None]+.5
        t=np.clip((rows-64)/896,0.,1.)
        src=lids(ed,side,u,v,t)
        surrounding=sample(surface['Base'],src)
        data=sample(surface['Masks'],src)
        color=reference(ed,side,u,v,t,portrait)
        # On the last five rings use the local underlying skin unmodified.
        # Closing the eye changes which surface is visible at the junction.
        feather=smooth(t,.48,.90)
        # Full resolution cross fibres, slanted orbital fine lines and
        # broken lower folds. All angular frequencies are integral at U=1.
        pix=(phi*(W/(2*np.pi)))
        grain=map_coordinates(tile,((rows*.245)+2.8*np.sin(5*phi+phase),
                               pix*.25+2.1*np.sin(rows*.013+6*phi)),order=3,mode='grid-wrap')
        grain=np.clip(grain,-3,3)
        mottling=map_coordinates(cloud,(rows*.047+0*u,pix*.0625+0*rows),order=3,mode='grid-wrap')
        surface_wave=.0022*np.sin(29*phi+phase)+.0026*mottling
        sulcus=ridge(t,upper_line+surface_wave,.031)*upper*abs(v)**.47
        bag=ridge(t,lower_line+surface_wave,.031)*(1.-upper)*abs(v)**.8
        lines=np.zeros_like(grain)
        for n in range(6):
            k=phase+1.59*n
            center=.212+.079*n+.029*np.sin(3*phi+k)+.012*np.cos((8+n)*phi-k)
            lines+=ridge(t,center+.35*surface_wave,.004+.001*(n%3))*(.42+.39*np.sin((11+n)*phi+k))
        # Bright translucent lower margin, warm medial canthus and softened
        # upper lid kohl. No shadows are projected onto the orbital margin.
        wet=(1.-smooth(t,.014,.081))*(1.-.5*upper)
        lash=ridge(t,.044,.047)*upper*(1.-inner*.9)
        crease=sulcus*8.+bag*5.+lines*(3.1 if ed=='Brine' else 2.2)
        color+=np.array([11.,-1.,1.],dtype='f')*(inner*(1.-t))[...,None]
        color+=((1.87*grain+2.76*mottling)-crease)[...,None]
        color+=wet[...,None]*(np.array([181.,104.,87.],dtype='f')-color)*.79
        color+=lash[...,None]*(np.array([53.,27.,25.],dtype='f')-color)*(.73 if ed=='Brine' else .88)
        color+=(surrounding-color)*feather[...,None]
        # Tangent XYZ in DirectX convention. Width and radial derivatives
        # differ, especially where the lids meet at the outer corner.
        h=grain*.136+.055*mottling-.64*sulcus-.43*bag-.215*lines+.47*wet
        dx=.5*(np.roll(h,1,1)-np.roll(h,-1,1))
        dy=-np.gradient(h,axis=0)
        gain=(1.-.65*wet)*(1.-.83*feather)
        dx=np.clip(dx*gain,-.21,.21)
        dy=np.clip(dy*gain*1.51,-.24,.24)
        scale=127.5/np.sqrt(1.+dx*dx+dy*dy)
        ao=np.clip(.995-.024*sulcus-.016*bag-.009*lines+.009*np.minimum(grain,0),.90,1.)
        rough=np.clip(.551-.267*wet-.019*grain-.009*mottling+.025*lash,.237,.647)
        sss=np.clip(.96-.24*lash+.02*mottling,.55,1.)
        masks=np.stack((ao,rough,sss),axis=-1)*255.
        masks+=(data-masks)*feather[...,None]
        output['Base'][j]=code(color[c])
        output['Normal'][j]=code(127.5+np.stack((dx*scale,dy*scale,scale),axis=-1)[c])
        output['Masks'][j]=code(masks[c])
    return output

def eyes():
    for idx,ed in enumerate(ED):
        source={k:np.asarray(Image.open(ROOT/'Loom'/ed/('Skin'+k+'.png')).convert('RGB')) for k in ('Base','Masks')}
        portrait=np.asarray(Image.open(ROOT/ed/'Head.png').convert('RGB').crop((540,600,1508,1050)))
        for si,side in enumerate((-1,1)):
            yield idx*2+si,ed,side,socket(ed,side,source),portrait


def bake():
    OUT.mkdir(exist_ok=True,parents=True)
    arrays={tag:np.empty((W,W,3),'uint8') for tag in TAGS}
    for index,ed,side,surface,portrait in eyes():
        atlas=strip(index,ed,side,surface,portrait)
        for name,texture in atlas.items():
            arrays[name][H*index:H*(index+1)]=texture
        print('Baked lid',ed,side,flush=True)
    for tag,array in arrays.items():
        path=OUT/('Fold'+tag+'.png')
        Image.fromarray(array).save(path,compress_level=3)
        print(path,path.stat().st_size,flush=True)
    assert sum((OUT/('Fold'+k+'.png')).stat().st_size for k in TAGS)<120000000



def unpack(ed,side,output,surface):
    # Probe the same triangulated 96-segment template as player_orbit.
    theta=np.linspace(0,2*np.pi,97,dtype='f')
    t=np.array(STEPS,dtype='f')
    u,v=np.cos(theta)[None,:],np.sin(theta)[None,:]
    y,x=lids(ed,side,u,v,t[:,None])
    xy=np.column_stack((x.ravel(),y.ravel()))
    uv=np.column_stack([np.tile(theta*W/(2*np.pi)-.5,len(t)),np.repeat(63.5+896*t,97)])
    triangles=[]
    for j in range(len(t)-1):
        for i in range(96):
            a=i+j*97
            triangles.extend(((a,a+1,a+97),(a+1,a+97,a+98)))
    chart=np.zeros((2*CY,2*CX,2),'f')
    depth=np.ones(chart.shape[:2],'f')
    raster(xy,np.zeros(len(xy),'f'),np.array(triangles,'i'),uv,chart,depth)
    original=surface['Base'].copy()
    # A grey aperture keeps the uncut scan's eyes out of this diagnostic.
    from PIL import ImageDraw
    screen=Image.fromarray(code(original))
    ImageDraw.Draw(screen).polygon([tuple(v) for v in xy[:97]],fill=(56,50,48))
    result=np.array(screen)
    tval=(chart[...,1]-63.5)/896.
    include=depth<.5
    ring=include&(tval>.90)&(tval<=1.)
    details={}
    for kind in ('Base','Masks'):
        overlay=sample(output[kind],chart[...,::-1].transpose(2,0,1))
        delta=abs(overlay[ring]-surface[kind][ring])
        details[kind+'_join_mean']=round(float(delta.mean()),3)
        details[kind+'_join_p95']=round(float(np.percentile(delta,95)),3)
        if kind=='Base':
            result[include]=code(overlay[include])
    return Image.fromarray(result),details


def verify():
    labels=[]
    maps={}
    for tag in TAGS:
        path=OUT/('Fold'+tag+'.png')
        with Image.open(path) as raw:
            assert raw.size==(W,W) and raw.mode=='RGB'
            maps[tag]=np.array(raw)
    review=Image.new('RGB',(2*CX*2+28,(2*CY+44)*2+58),(25,23,22))
    draw=ImageDraw.Draw(review)
    font=ImageFont.truetype('segoeui.ttf',24)
    for index,ed,side,surface,_ in eyes():
        output={k:a[index*H:(index+1)*H] for k,a in maps.items()}
        display,metrics=unpack(ed,side,output,surface)
        udelta=abs(output['Base'][:,0].astype('f')-output['Base'][:,-1]).mean()
        n=output['Normal'][::3,::3].astype('f')/127.5-1.
        unit=np.linalg.norm(n,axis=-1)
        stats=dict(edition=ed,side=side,strip=index,U_mean=round(float(udelta),3),
                   normal_error=round(float(np.max(np.abs(unit-1))),5),**metrics)
        x=8+(index%2)*(2*CX+12)
        y=(index//2)*(2*CY+44)
        review.paste(display,(x,y+40))
        draw.text((x,y+3),ed+'   /   '+('negative X' if side<0 else 'positive X'),fill='#f4dfc9',font=font)
        print(stats,flush=True)
        labels.append(stats)
    draw.text((8,review.height-48),'Unlit material study on the rest mesh. The iris, cornea, lashes and expression curves are separate.',fill='#f4dfc9',font=font)
    review.save(OUT/'FoldReview.png')
    paths=[OUT/('Fold'+tag+'.png') for tag in TAGS]
    report=dict(resolution=W,material='Head',R='AO',G='roughness',B='subsurface',normal='DirectX',mapping='U=phi/tau, pixel row from top=1024*strip+64+896*t',strips=labels,
                sha256={p.name:sha256(p.read_bytes()).hexdigest() for p in paths})
    (OUT/'Fold.json').write_text(json.dumps(report,indent=2))
    for stats in labels:
        assert stats['normal_error']<.01 and stats['U_mean']<3
        assert stats['Base_join_mean']<2 and stats['Masks_join_mean']<2


if __name__=='__main__':
    if '--verify' not in sys.argv:
        bake()
    verify()

