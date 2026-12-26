"""Author simulated lock guides and fine chestnut hair on the approved Warden.

Work in cm on the worn mesh. The root frame is the midpoint of the eyes.
WGR1 stores right, up, forward, radius. The UE reader maps this to X,Z,Y.
All styling is local to the scalp. The separate hand-fitted edge is kept.
"""
import argparse
import hashlib
import json
import re
import struct
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.spatial import cKDTree
from scipy import ndimage
from pathlib import Path

from oak_scalp import ROOT, PROJECT, CENTER, STEP, sample, direction, unit, SIGNATURE
from groom import resample
import oak_flow

OUT = PROJECT / 'Saved/Crest'
EYES = np.array([0., -9.5, 164.3])
# Measured break between pigment and forehead. Follow the asymmetry of
# his temples and the notch in the central forelock. No symmetric cap.
LINE = PchipInterpolator(
    [-65,-58,-54,-50,-46,-42,-38,-34,-30,-26,-22,-18,-14,-10,-6,-2,2,6,10,14,18,22,26,30,34,38,42,46,50,54,58,65],
    [0,5,16,21,23.3,27,29.7,35,39.7,38.7,38.7,39,37.3,36.3,34.7,33.7,33.3,34,35.3,37,38.7,39.7,40,41,41.3,33.7,26,21.7,19.3,12,5.7,0])


class Barber:
    def __init__(self, seed, lift, richness, comb, trim=False):
        self.rng = np.random.default_rng(seed)
        self.lift = lift
        self.richness = richness
        self.trim = trim
        sheet = np.load(ROOT/'Dome.npz')
        wearer = np.load(ROOT/'Oakum.npz')
        assert hashlib.sha256(wearer['p'].tobytes()).hexdigest() == SIGNATURE
        self.mask = cKDTree(wearer['mask'])
        self.r = sheet['radius']
        self.form = sheet['smooth']
        self.flow = oak_flow.field(self.r,sheet['rgb']) if comb else None
        self.frame = ndimage.gaussian_filter(self.r, STEP*1.85)
        self.info = []
        self.groups = []

    def surface(self, a, b, form):
        return direction(a,b)*sample(form,a,b)[...,None]

    def normal(self, a,b):
        dx = self.surface(a+.5,b,self.frame)-self.surface(a-.5,b,self.frame)
        dz = self.surface(a,b+.5,self.frame)-self.surface(a,b-.5,self.frame)
        return unit(np.cross(dx,dz))

    def locks(self, zone, n, k):
        # Per-lock flow first. Secondary strand variations converge within a
        # lock, then quietly separate at the tips. All children keep the same guide.
        f = self.rng.uniform
        def rand(low,high): return f(low,high,(n,1))
        def jitter(dev, hard=2.2): return self.rng.normal(size=(n,1)).clip(-hard,hard)*dev
        def sibling(dev):
            delta = self.rng.normal(size=(n,k+1)).clip(-2.5,2.5)*dev
            delta[:,0]=0
            return delta.reshape(-1,1)
        def spread(v): return np.repeat(v,k+1,axis=0)
        t = np.linspace(0,1,41)[None,:]
        if zone in ('wave','edge','loose'):
            # The left part is deliberately offset. Long locks fan right,
            # shorter ones curl towards the scar on the other side.
            a = rand(-36,36)
            b = LINE(a)+rand(.2,7.5)
            fall = np.tanh((a+17)*.32)
            da = (fall*9.6-a*.19+jitter(2.15))
            bow = -fall*2.7+jitter(.9)
            db = rand(30.,53.)-abs(a)*.27
            height = rand(.14,.31)
            if zone=='edge':
                b = LINE(a) + rand(-.55,1.2)
                db = rand(7,21)
                da *= .44
                bow *= .55
                height=rand(.052,.14)
            if zone=='loose':
                b = LINE(a) + rand(1.,21.)
                height = rand(.28,.59)
                da += jitter(4)
        elif zone == 'temple':
            a=rand(36,61)*np.where(rand(0,1)<.5,-1,1)
            b=np.maximum(14.,LINE(a))+rand(0,21)
            da=np.sign(a)*rand(2,12)
            db=rand(21,45)
            bow=np.sign(a)*rand(.3,3.)
            height=rand(.068,.18)
        elif zone == 'sides':
            a=rand(40,75)*np.where(rand(0,1)<.5,-1,1)
            b=rand(52.,129.)
            da=rand(-6,8)*np.sign(a)
            db=rand(26,49)
            bow=rand(-1.,3.)*np.sign(a)
            height=rand(.075,.17)
        else:
            a=rand(-42,42)
            b=rand(53,151)
            da=6*np.tanh((a+11.)/13.)+jitter(3)-a*.16
            db=rand(26.,51.)
            bow=rand(-1.,2.8)
            height=rand(.07,.22)
        db=np.minimum(db,164.-b)
        # Shorter, finer and softer at the free edge. No sawtooth cut line.
        rare=zone in ('edge','loose')
        if self.flow is not None:
            guide_a,guide_b=oak_flow.trace(self.flow,a,b,da,db,bow,t)
        a,b,da,db,bow,height=map(spread,(a,b,da,db,bow,height))
        pattern=spread(rand(0,2*np.pi))
        phase=pattern+sibling(.55)
        u=t*(1+sibling(.048))
        arc=np.sin(np.pi*u)
        curl=np.sin(2*np.pi*u+phase)
        loose=sibling(.27 if rare else .16)
        root_width=.62 if rare else .88
        az=a+da*u+bow*arc+arc*curl*(.47+loose)+sibling(root_width)*(1-.68*arc)+sibling(.62)*u**3
        beta=b+db*u+sibling(.34 if rare else .83)*(1-.58*arc)+sibling(.32)*np.sin(u*2*np.pi)
        if self.flow is not None:
            az+=spread(guide_a)-a-da*t-bow*np.sin(np.pi*t)
            beta+=spread(guide_b)-b-db*t
        az=np.clip(az,-82,82)
        raw=self.surface(az,beta,self.r)
        broad=self.surface(az,beta,self.form)
        toward=self.normal(az,beta)
        # Seat the root, let individual tips stand free. Keep normal offsets on
        # the underside of the quiff so they don't float out over the forehead.
        start=np.exp(-t*24.)
        relief=height*self.lift*((.65+.32*curl)*arc+.38*u**2)
        breakup=(sibling(.032)+sibling(.031)*curl)*np.sin(.84*np.pi*t)
        pad=.048*(1-start)-.052*start+relief+breakup
        if self.flow is not None:
            pad=.015*(1-start)-.052*start+relief*(1.34 if zone=='loose' else 1.)+.5*breakup
        if zone=='edge':
            pad=pad*.66
        v=CENTER+raw*start[...,None]+broad*(1-start[...,None])+toward*pad[...,None]
        v=ndimage.gaussian_filter1d(v,.73,axis=1,mode='nearest')
        v[:,0]=CENTER+raw[:,0]-.045*toward[:,0]
        if self.trim:
            # The broad waves are already sculpted. Only simulate the
            # short free ends. Anchor each tuft midway along its own
            # measured wave, with a shorter reach near the rigid mask.
            span=dict(edge=1.35,temple=1.22,wave=2.8,loose=3.35,
                      sides=2.25,crown=3.25)[zone]
            d=np.linalg.norm(np.diff(v,axis=1),axis=-1)
            walk=np.c_[np.zeros(len(v)),np.cumsum(d,axis=1)]
            reach=np.minimum(walk[:,-1:],spread(rand(.71,1.))*span)
            frac=spread(rand(0.,.32 if zone=='edge' else .98))
            start=frac*(walk[:,-1:]-reach)
            u=np.array([np.interp(x,xp,np.arange(len(xp))) for x,xp in zip(start+reach*t,walk)])
            i=np.minimum(u.astype(int),v.shape[1]-2)
            j=np.arange(len(v))[:,None]
            mix=(u-i)[...,None]
            def gather(data):
                return data[j,i]*(1.-mix)+data[j,i+1]*mix
            offsets=(.032+.105*self.lift*np.sin(np.pi*t)-.085*np.exp(-t*14))[...,None]
            v=CENTER+gather(raw)*(1.-t[...,None])+gather(broad)*t[...,None]+gather(toward)*offsets
        points=resample(v,16)
        gap=np.linalg.norm(np.diff(points,axis=1),axis=-1)
        # Reject entire clumps near a rigid object. Never cut through a cheek
        # strap by trimming just its guide.
        clearance=np.full(len(points),10.)
        near=points[:,:,2].min(1)<171
        if near.any():
            clearance[near]=self.mask.query(points[near].reshape(-1,3),distance_upper_bound=.65)[0].reshape(-1,16).min(1)
        keep=((clearance>.17)&(gap.max(1)<1.97)&(gap.min(1)>.009)&(gap.sum(1)<16.)&(gap.sum(1)>.8))
        if self.trim:
            keep &= (gap.sum(1) < span*1.22) & (clearance>.28)
        keep=keep.reshape(n,k+1).all(1)
        # Base color is linear. Brown-to-copper shift is shared within each
        # lock. The shader receives per-point root/tip pigment and roughness.
        warm=spread(rand(-1,1))+sibling(.24)
        energy=np.exp(spread(jitter(.27))+sibling(.24))
        tint=np.array([.038,.016,.009])*energy*self.richness
        tint*=1.+warm*np.array([.07,.015,-.082])
        radius=spread(rand(.00315,.00465))*(1+sibling(.12))*(.76 if rare else 1)
        if self.flow is not None: radius*=.66
        taper=np.linspace(0.,1.,16)[None,:]
        width=radius*(1-.29*taper-.622*taper**3)
        coords=(points-EYES)[...,[0,2,1]]*np.array([1,1,-1])
        strand=np.concatenate((coords,width[:,:,None]),axis=2)
        block=np.column_stack((tint,strand.reshape(len(points),-1))).reshape(n,k+1,-1)[keep].astype('<f')
        if len(block)==0: raise ValueError(zone)
        self.groups.append(block)
        dist=gap.sum(1).reshape(n,k+1)[keep]
        self.info.append(dict(region=zone,clumps=len(block),rejected=int(n-len(block)),
                              hairs=len(block)*k,length_cm=np.percentile(dist,[1,50,99]).round(3).tolist(),
                              min_mask_sample_cm=round(float(np.minimum(clearance.reshape(n,k+1)[keep],.65).min()),3)))

    def make(self, name):
        for zone,n,k in [('wave',375,36),('edge',293,15),('temple',300,21),
                         ('sides',280,22),('crown',575,27),('loose',109,7)]:
            if self.flow is not None:
                k=dict(wave=8,edge=7,temple=5,sides=6,crown=7,loose=3)[zone]
            for first in range(0,n,110):
                self.locks(zone,min(110,n-first),k)
        merged=[]
        for zone in dict.fromkeys(o['region'] for o in self.info):
            merged.append(np.concatenate([group for group,o in zip(self.groups,self.info) if o['region']==zone]))
        OUT.mkdir(exist_ok=True,parents=True)
        file=OUT/(name+'.wgr')
        with file.open('wb') as f:
            f.write(struct.pack('<4sII',b'WGR1',16,len(merged)))
            for arr in merged:
                assert np.isfinite(arr).all() and arr.shape[2]==67
                f.write(struct.pack('<II',len(arr),arr.shape[1]-1))
                arr.tofile(f)
        summary=dict(name=name,face=SIGNATURE,sha256=hashlib.sha256(file.read_bytes()).hexdigest(),
                     hairs=sum(o['hairs'] for o in self.info),guides=sum(o['clumps'] for o in self.info),
                     rejected=sum(o['rejected'] for o in self.info),eyes=EYES.tolist(),
                     lift=self.lift,richness=self.richness,comb=self.flow is not None,trim=self.trim)
        print(summary)
        summary['groups']=self.info
        (ROOT/(name+'.json')).write_text(json.dumps(summary,indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('name')
    parser.add_argument('--seed',type=int,default=13845)
    parser.add_argument('--lift',type=float,default=1.)
    parser.add_argument('--richness',type=float,default=1.)
    parser.add_argument('--comb',action='store_true')
    parser.add_argument('--trim',action='store_true')
    args=parser.parse_args()
    assert re.fullmatch(r'Oak[A-Za-z0-9]{1,21}',args.name)
    Barber(args.seed,args.lift,args.richness,args.comb,args.trim).make(args.name)
