"""Unlabelled, north-up plan sheets of the shipped wards.

Run python -B Tools/survey.py. The geometry, corner normals, and pigments
come solely from the runtime VEY1 stream (see court.py export). Streets.json
supplies only the room crop centres. No editor, game, or Blender is launched.
"""
import json
import os
from pathlib import Path
import struct
import zlib
from time import perf_counter

os.environ.setdefault('OPENBLAS_NUM_THREADS','1')
os.environ.setdefault('NUMBA_NUM_THREADS','1')
import numpy as np
from numba import njit
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'Content'/'Models'
DEST=ROOT/'Saved'/'Survey'
CUT=2.68
HEADER=struct.Struct('<16si3fii')


def load():
    parts=[]
    with (SOURCE/'Streets.tide').open('rb') as f:
        signature,count=struct.unpack('<4si',f.read(8))
        if signature!=b'VEY1':
            raise ValueError('Unsupported street mesh')
        for j in range(count):
            name,style,cy,cx,cz,size,packed=HEADER.unpack(f.read(HEADER.size))
            name=name.rstrip(b'\0')
            body=f.read(packed)
            # Every block except the moving clock hands uses the city pivot.
            if name.startswith(b'WdsHand'):
                continue
            raw=zlib.decompress(body)
            if len(raw)!=size or size%216:
                raise ValueError('Invalid mesh block')
            t=np.frombuffer(raw,'<f4').reshape(-1,3,18)
            px=t[:,:,1]*.01+cx*.01
            py=t[:,:,0]*.01+(cy-35000)*.01
            pz=t[:,:,2]*.01+cz*.01
            # Original Blender winding is recovered by undoing the XY swap.
            keep=(px.min(1)<41.6)&(px.max(1)>-41.6)&(py.min(1)<51.6)&(py.max(1)>-51.6)
            keep &= (pz.min(1)<CUT)&(pz.max(1)>-2.1)
            if name==b'WdsSpine':
                # This group includes a lower plinth whose underside is outside
                # the slab crop. Exclude its upper surface from winding counts.
                keep &= pz.max(1)>-.30
            if not np.any(keep):
                continue
            # Only the positions, per-corner lighting, and face pigments are
            # needed inside the tile loop. Hold the filtered data once.
            q=np.empty((np.count_nonzero(keep),16),np.float32)
            q[:,0:9:3]=px[keep]
            q[:,1:9:3]=py[keep]
            q[:,2:9:3]=pz[keep]
            q[:,9:12]=np.clip(.68+.33*t[keep,:,5]-.24*t[keep,:,4]+.20*t[keep,:,3],.42,1.29)
            rgb=np.power(t[keep,0,14:17],1/2.2)*255
            emission=t[keep,0,13]
            street=name==b'WdsPaving'
            if street:
                # Muted slate and green paving, with the warm tram rails left
                # distinct. Preserve tile-to-tile pigment and elevation changes.
                if style not in (1,3):
                    rgb=rgb*.30+np.array([58,78,78])
            else:
                # Warm limewash, terra-cotta timber and oxidised copper.
                rgb=rgb*.90+np.array([28,23,17])
                if style==4:
                    rgb=rgb*np.array([1.09,1.19,1.19])
                if style==1:
                    rgb+=np.array([10,14,13])
            q[:,12:15]=rgb
            q[:,15]=np.minimum(1,emission*.68)
            parts.append(q)
    return np.concatenate(parts)


@njit
def raster(t,left,top,scale,side):
    # Pixel-centre sampling with a half-open edge rule. Counting signed
    # crossings below the slice plane fills the cut faces of closed solids,
    # including vertical walls whose own projection has zero area.
    depth=np.full((side,side),-2.25,np.float32)
    color=np.zeros((side,side,4),np.uint8)
    fill=np.zeros((side,side),np.int16)
    for p in t:
        ax=(p[0]-left)*scale-.5
        ay=(top-p[1])*scale-.5
        bx=(p[3]-left)*scale-.5
        by=(top-p[4])*scale-.5
        cx=(p[6]-left)*scale-.5
        cy=(top-p[7])*scale-.5
        x0=max(0,int(np.ceil(min(ax,bx,cx))))
        y0=max(0,int(np.ceil(min(ay,by,cy))))
        x1=min(side,int(np.ceil(max(ax,bx,cx))))
        y1=min(side,int(np.ceil(max(ay,by,cy))))
        if x1<=x0 or y1<=y0:
            continue
        det=(bx-ax)*(cy-ay)-(by-ay)*(cx-ax)
        if abs(det)<.00001:
            continue
        winding=1 if det>0 else -1
        # Inward projected barycentric derivatives.
        du=(cy-ay)/det
        dv=(ay-by)/det
        eu=(ax-cx)/det
        ev=(bx-ax)/det
        # Avoid counting both facets on a shared tessellation edge.
        tu=du>0 or (du==0 and eu>0)
        tv=dv>0 or (dv==0 and ev>0)
        tw=du+dv<0 or (du+dv==0 and eu+ev<0)
        az=p[2]
        bz=p[5]-az
        cz=p[8]-az
        for y in range(y0,y1):
            u0=(y-ay)*eu
            v0=(y-ay)*ev
            for x in range(x0,x1):
                u=u0+(x-ax)*du
                if u<-1e-10 or (u<=1e-10 and not tu):
                    continue
                v=v0+(x-ax)*dv
                if v<-1e-10 or (v<=1e-10 and not tv):
                    continue
                w=1-u-v
                if w<-1e-10 or (w<=1e-10 and not tw):
                    continue
                z=az+u*bz+v*cz
                if z>=CUT:
                    continue
                fill[y,x]+=winding
                if z<=depth[y,x] or winding>0:
                    continue
                depth[y,x]=z
                lum=p[9]*w+p[10]*u+p[11]*v
                for k in range(3):
                    color[y,x,k]=min(255,int(lum*p[k+12]))
                color[y,x,3]=int(255*p[15])
    for j in range(side):
        for i in range(side):
            if fill[j,i]>0:
                depth[j,i]=CUT
    return depth,color


@njit
def ink(depth,color,pad,scale,ox,oy):
    # Relief shadow from upper left, with contact shading sampled around the
    # receiver. The hatch is registered to world coords, not tile origins.
    size=depth.shape[0]-2*pad
    out=np.empty((size,size,3),np.uint8)
    short=max(1,int(scale*.046))
    mid=max(2,int(scale*.154))
    far=max(3,int(scale*.389))
    long=max(4,int(scale*.686))
    for j in range(pad,pad+size):
        for i in range(pad,pad+size):
            z=depth[j,i]
            hi=max(depth[j-1,i],depth[j,i-1])
            lo=min(depth[j+1,i],depth[j,i+1])
            below=min(lo,depth[j-1,i],depth[j,i-1])
            above=max(hi,depth[j+1,i],depth[j,i+1])
            a=ox+i
            b=oy+j
            grain=((a*713+b*2773+a*b*463)%131-65)*.041
            if z>2.6799:
                # Cut masonry, with an ivory bevel and solid graphite outline.
                rim=min(depth[j-short,i],depth[j+short,i],
                        depth[j,i-short],depth[j,i+short])<2.66
                hatch=(a+b)%max(4,int(scale*.083))
                value=-27 if hatch<max(1,int(scale*.016)) else 0
                if below<2.66:
                    out[j-pad,i-pad,0]=31
                    out[j-pad,i-pad,1]=36
                    out[j-pad,i-pad,2]=39
                else:
                    v=grain+(17 if rim else value)
                    out[j-pad,i-pad,0]=int(216+v)
                    out[j-pad,i-pad,1]=int(178+v)
                    out[j-pad,i-pad,2]=int(124+v)
                continue
            if z<-.47:
                out[j-pad,i-pad,0]=32
                out[j-pad,i-pad,1]=40
                out[j-pad,i-pad,2]=43
                continue
            # Local occlusion around furniture feet, shelves and jambs.
            occ=0.
            shadow=0.
            seed=((i+ox)*73856093)^((j+oy)*19349663)
            seed=(seed^(seed>>11))*1274126177
            for step,radius in enumerate((short,mid,far,long)):
                # Stratified jitter replaces four hard rectangular shadow steps
                # with a soft penumbra without increasing the sampling budget.
                noise=((seed>>(step*8))&255)/255.-.5
                d=max(1,min(long,int(radius*(1.0+noise*.92))))
                if step==3:
                    d=int(far+(long-far)*(.5+noise))
                delta=d/scale
                cover=0.
                for u,v in ((d,0),(0,d),(-d,0),(0,-d)):
                    h=depth[j+v,i+u]-z-.006
                    if h>0:
                        cover+=min(1.,h/(delta+.015))
                occ+=cover/(1.+delta*2.4)
                if depth[j-d,i-d]-z>delta*.94+.012:
                    shadow+=.066
                if depth[j-d,i-d//2]-z>delta*.89+.016:
                    shadow+=.034
            # Sun gilds raised top edges. Small steps delineate individual
            # slabs even when the materials on both sides happen to match.
            high=min(1.,max(0.,(z-min(depth[j-1,i],depth[j,i-1]))*14))
            low=min(1.,max(0.,(above-z)*11))
            edge=min(1.,max(0.,(z-below)*5))
            emm=color[j,i,3]/255.
            value=max(.28,1.03-.045*occ-shadow-.26*low-.29*edge)
            value=value*(1-.69*emm)+1.12*emm
            for k in range(3):
                channel=color[j,i,k]
                light=max(0,channel-64)*.082
                tint=(k-1)*5*(1.-value)
                result=2+grain+channel*value+light+high*32+tint
                if result>197:
                    result=197+(result-197)*.47
                out[j-pad,i-pad,k]=max(0,min(255,int(result)))
    return out


class Survey:
    def __init__(self,triangles):
        self.triangles=triangles
        self.x0=triangles[:,0:9:3].min(1)
        self.y0=triangles[:,1:9:3].min(1)
        self.x1=triangles[:,0:9:3].max(1)
        self.y1=triangles[:,1:9:3].max(1)

    def tile(self,x,y,size,ppm):
        # Overlap AO and antialias filters, then trim to seamless, integer
        # output tiles. Limit peak raster memory to one work tile.
        aa=2
        margin=3
        scale=ppm*aa
        pad=round(scale*.72)
        halo=pad+margin*aa
        left=x-halo/scale
        top=y+halo/scale
        side=size*aa+2*halo
        keep=((self.x0<=left+side/scale)&(self.x1>=left)&
              (self.y0<=top)&(self.y1>=top-side/scale))
        z,c=raster(self.triangles[keep],left,top,scale,side)
        data=ink(z,c,pad,scale,round(left*scale),round(-top*scale))
        image=Image.fromarray(data)
        image=image.resize((size+2*margin,)*2,Image.Resampling.LANCZOS)
        return image.crop((margin,margin,margin+size,margin+size))

    def city(self):
        dest=Image.new('RGB',(3200,4000))
        for row in range(5):
            for col in range(4):
                part=self.tile(-40+col*20,50-row*20,800,40)
                dest.paste(part,(col*800,row*800))
            print('Rendered city row',row+1,flush=True)
        return dest


def save(image,name):
    path=DEST/(name+'.webp')
    image.save(path,quality=93,method=3)
    with Image.open(path) as check:
        assert check.size==image.size
        check.load()
    print(name,image.size,path.stat().st_size,flush=True)


def main():
    start=perf_counter()
    DEST.mkdir(exist_ok=True,parents=True)
    atlas=Survey(load())
    homes=json.loads((SOURCE/'Streets.json').read_text(encoding='utf-8-sig'))['homes']
    assert len(homes)==18
    for i,row in enumerate(homes):
        x,y=row['center']
        save(atlas.tile(x-6.5,y+6.5,1040,80),f'{i:02}')
    save(atlas.city(),'city')
    print('Survey complete',round(perf_counter()-start,1),'seconds')


if __name__=='__main__':
    main()

