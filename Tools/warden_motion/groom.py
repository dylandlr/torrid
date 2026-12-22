"""Build the Warden's combed groom over the measured, unmodified #13 head.

Coordinates in centimetres. Front arcs travel brow > crown > nape, side arcs
travel temple > ear > nape. The clumps each have an explicit, shaped guide.
The .wgr file is the editor exchange format. Runtime needs only the cooked Groom.
"""
import argparse
import hashlib
import json
import struct
from pathlib import Path

import numpy as np
from scipy import ndimage as nd
from scipy.spatial import cKDTree


def grid(surface, top):
    """Interpolate a radial head profile and reparameterize in cm of surface arc."""
    x, y, z = surface.T
    z = z + 8.6
    if top:
        # Put the axis at the height of the overhanging waves, to avoid bridging
        # the recess between the forehead and the swept forelock.
        a, b, r = x, np.arctan2(y-6.65, z), np.hypot(y-6.65, z)
        ul, ur, bl, br, ref = -8.95, 8.95, -.34, 3.72, 0.
    else:
        a, b, r = y, np.arctan2(x, z), np.hypot(x, z)
        ul, ur, bl, br, ref = -2.7, 10., .45, 3.46, .76
    b = np.where(b < -1., b+np.pi*2, b)
    keep = (a >= ul-.2) & (a <= ur+.2) & (b >= bl-.03) & (b <= br+.03)
    u = np.linspace(ul, ur, 351)
    v = np.linspace(bl, br, 711)
    A, B = np.meshgrid(u, v, indexing='ij')
    kd = cKDTree(np.stack([a[keep], b[keep]*10], axis=1))
    d, ix = kd.query(np.stack([A,B*10],axis=2), k=8)
    w = 1 / (.024+d)**2
    raw = np.sum(w*r[keep][ix], axis=2)/w.sum(axis=2)
    R = nd.gaussian_filter(raw, (2.5,1.45))
    # Keep local relief from the sculpt, round off polygon-scale creases.
    m = np.hypot(np.diff(R,axis=1), R[:,1:]*np.diff(v)).cumsum(axis=1)
    arc = np.pad(m, ((0,0),(1,0)))
    arc -= arc[:,[np.argmin(abs(v-ref))]]
    line = np.arange(-3., 38., .04)
    vb = np.array([np.interp(line,s,v) for s in arc])
    def trace(a, s, lift):
        ai = (a-ul)/(ur-ul)*(len(u)-1)
        bi = nd.map_coordinates(vb,[ai,(s-line[0])/.04],order=1,mode='nearest')
        rad = nd.map_coordinates(R,[ai,(bi-bl)/(br-bl)*(len(v)-1)],order=1,mode='nearest') + lift
        t, z = rad*np.sin(bi), rad*np.cos(bi)-8.6
        return np.stack([a, t+6.65, z] if top else [t, a, z],axis=-1)
    return trace


def resample(co, steps):
    # Uniform physical spacing also keeps the simulated tip length independent
    # of local curvature and of the groom editor's LOD curve simplification.
    d = np.linalg.norm(np.diff(co,axis=1),axis=2)
    arc = np.column_stack([np.zeros(len(co)),np.cumsum(d,axis=1)])
    t = np.linspace(0,1,steps)
    points = np.empty((len(co),steps,3),'f')
    for i in range(len(co)):
        for j in range(3):
            points[i,:,j] = np.interp(arc[i,-1]*t,arc[i],co[i,:,j])
    return points


def make(cache, count, strength, seed, version):
    rng=np.random.default_rng(seed)
    points=np.concatenate([cache['Visage'], cache['Temple']]).astype(float)
    wave=grid(points,True)
    sides=[grid(points*[sign,1,1],False) for sign in [-1,1]]
    out=[]
    steps=16
    # Guide + feathered children. Soft breakups of the root line are important
    # here, including the asymmetric part on the scar side.
    t=np.linspace(0.,1.,35)[None,:]
    q=np.linspace(0.,1.,steps)[None,:]
    for region,n,children in [('part',310,27),('sweep',408,30),('crown',340,22),
                              ('left',242,23),('right',242,23),('whisp',148,6)]:
        n=int(round(n*count))
        side=region in ('left','right')
        sign=-1 if region=='left' else 1
        fine=region=='whisp'
        copies=children+1
        def scatter(v):
            return np.broadcast_to(v,(n,1)).repeat(copies,axis=0)
        def uniform(a,b):
            return scatter(rng.uniform(a,b,(n,1)))
        def noise(s):
            return scatter(np.clip(rng.normal(size=(n,1)),-2.3,2.3))*s
        def split(s):
            a=np.clip(rng.normal(size=(n*copies,1)),-2.5,2.5)*s
            a[::copies]=0.
            return a
        phase=uniform(-np.pi,np.pi)
        if side:
            # Temple hair bends back and down above the ears, slight upsweep
            # at the corners. Avoid crossing the scar or drawing a solid line.
            a=uniform(-1.34,8.6) if version=='Swell13' else uniform(2.7,8.7)
            short=(uniform(0.,1.)<.235) if version!='Swell13' else False
            front=np.interp(a,[-2,0,2,4,5.8,7.3,8.6],[4.1,3.,1.4,.47,.04,-.32,-.45])
            if sign<0: front-=.54*np.exp(-((a-5.9)/1.1)**2)
            s=front+np.minimum(9.,-np.log(uniform(.014,1.))*2.45)+noise(.08)
            length=uniform(4.6,8.)*np.clip(.70+.09*a,.49,1.)
            bend=uniform(-1.95,-.78)+.7*np.tanh((a-4.)/2.)
            loft=uniform(.08,.34)
            if version!='Swell13':
                # Only the short, downward sideburns reach below the ear helix.
                a=np.where(short,uniform(.12,4.55),a)
                edge=np.interp(a,[0,1,2,3,4,5],[1.97,1.39,1.,.74,.56,.15])
                s=np.where(short,edge+uniform(-.28,.94),s)
                bend=np.where(short,-uniform(1.95,3.65),bend)
                length=np.where(short,uniform(1.15,1.96),length)
                loft=np.where(short,uniform(.04,.125),loft)
        else:
            a=uniform(-6.45,6.45) if region=='part' else uniform(-7.15,7.15)
            # cm along the forehead starting at eye + 6.65cm.
            hairline=.87-.69*np.exp(-((a-.23)/2.06)**2)-.44*(abs(a)/6.5)**6
            hairline+=.05*np.sin(4.92*a)+.033*np.sin(8.3*a+.41)
            if region=='part':
                s=hairline+uniform(-.02,.61)+noise(.085)
                length=uniform(4.7,8.8)
                loft=uniform(.16,.44)
            elif region=='sweep':
                s=hairline+uniform(.4,9.3)
                length=uniform(6.4,11.2)
                loft=uniform(.15,.55)
            elif region=='crown':
                s=uniform(8.1,23.4)
                length=uniform(6.2,10.2)
                loft=uniform(.1,.38)
            else:
                s=hairline+uniform(-.32,9.)
                length=uniform(3.,8.8)
                loft=uniform(.36,.85)
            # Part above the left brow, raised central ridge, swept side waves.
            bend=np.tanh((a+1.94)*1.18)*uniform(.67,1.68)+.35*np.sin(a*1.2)+noise(.21)
            bend*=np.clip((8.35-abs(a))/2.,.25,1.)
            if region=='crown': bend=bend*.22-.22
            elif version!='Swell13':
                bend=bend*1.42+.33
                s-=.145+.33*np.exp(-((abs(a)-5.8)/.75)**2)
        long=(t*(length+split(.42)))
        s=s+split(.096 if region=='part' else .18)
        aspan=(a+split(.115)*(1.-.63*np.sin(np.pi*t))+
               bend*(.43*t+.57*np.sin(t*1.68))+split(.19)*t+
               (.28+.07*np.sin(phase))*(np.sin(t*5.2+phase)-np.sin(phase))*t+
               split(.033)*np.sin(11.*t+phase))
        aspan=np.clip(aspan,-2.5 if side else -8.6,9.4 if side else 8.6)
        # The first fractions of a mm sink into the sculpt. Use distinct crown
        # and tip heights so locks cross without sharing a shiny common edge.
        h=(loft+split(.056))*strength
        height=h*np.sin(np.pi*np.power(t,.76))**.8 + (.075+.05*np.cos(phase))*t
        height+=(.013+split(.012))*np.sin(t*12+phase)*np.sin(np.pi*t)
        height-=.145*np.exp(-t*24.)
        trace=sides[(sign+1)//2] if side else wave
        if version!='Swell13':
            if side:
                floor=2.7+.21*np.sin(phase)+.13*np.cos(t*5.+phase)
                aspan=np.where(short,np.maximum(aspan,-2.4+.22*np.cos(phase)),
                               np.maximum(aspan,floor))
                # End short strands before the concha, fade into the sculpt.
                edge=np.interp(aspan,[-2.5,-1.,0.,1.,2.,3.,5.],[4.35,3.95,3.48,3.12,2.66,2.45,2.2])
                long=np.where(short,np.minimum(long,edge-s+.11*np.sin(phase)),long)
                height-=np.where(short,.23*t**3,.03*t)
            else:
                aspan=np.clip(aspan,-8.36,8.36)
        P=trace(aspan,s+long,height)
        if side: P[:,:,0]*=sign
        P=resample(nd.gaussian_filter1d(P,.99,axis=1,mode='nearest'),steps)
        distance=np.linalg.norm(np.diff(P,axis=1),axis=2).sum(axis=1)
        keep=np.min(distance.reshape(n,copies),axis=1)>1.35
        keep=keep.repeat(copies)
        base=(.00295 if fine else .0046)*np.clip(1+noise(.11)+split(.08),.58,1.45)
        radius=base*(.82+.18*np.sin(q*np.pi))*np.clip((1.-q)/.35,.043,1.)**.65
        # Linear colour in the hair material, with a warmer, weathered tip.
        color=np.array([.033,.012,.0054])*(np.exp(noise(.27)+split(.17)))
        color*=np.column_stack([1+noise(.06),1.+noise(.04),1.+noise(.10)])
        out.append((region,copies,np.column_stack([color,np.concatenate([P,radius[...,None]],axis=-1).reshape(-1,steps*4)])[keep].astype('<f4')))
    return out,steps

def build(args):
    cache=np.load(args.folder/'Linen13/Scalp.npz')
    out,steps=make(cache,args.density,args.lift,args.seed,args.name)
    dst=args.folder/(args.name+'.wgr')
    regions={}
    with dst.open('wb') as file:
        file.write(struct.pack('<4sII',b'WGR1',steps,len(out)))
        for region,copies,data in out:
            assert np.all(np.isfinite(data)) and len(data)%copies==0
            n=len(data)//copies
            P=data[:,3:].reshape(len(data),steps,4)
            D=np.linalg.norm(np.diff(P[:,:,:3],axis=1),axis=2)
            assert D.min()>.001 and D.max()<1.7 and P[:,:,3].min()>0
            print(region,n,n*(copies-1),np.round(np.percentile(D.sum(axis=1),[0,50,100]),2))
            regions[region]=dict(guides=n,strands=n*(copies-1),length_cm=np.percentile(D.sum(axis=1),[0,50,100]).tolist())
            file.write(struct.pack('<II',n,copies-1))
            file.write(data.tobytes())
    report=dict(region=regions,guide_count=sum(v['guides'] for v in regions.values()),
                strand_count=sum(v['strands'] for v in regions.values()),points=steps,
                density=args.density,seed=args.seed,lift=args.lift,
                sha256=hashlib.sha256(dst.read_bytes()).hexdigest())
    dst.with_suffix('.groom.json').write_text(json.dumps(report,indent=2))
    print(report['guide_count'],report['strand_count'],report['sha256'])


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('name',choices=['Swell13','Rill13','Tide13'])
    parser.add_argument('--seed',default=4913,type=int)
    parser.add_argument('--lift',default=1.,type=float)
    parser.add_argument('--density',default=1.,type=float)
    parser.add_argument('--folder',default=Path(__file__).resolve().parents[2]/'Saved/WardenDetail',type=Path)
    build(parser.parse_args())
