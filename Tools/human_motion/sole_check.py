"""Does the real boot stand on the ground without sliding? Lowest point of the boot, and how fast its pressed part moves, for each foot.
    python sole_check.py RIG.npz CLIP.npz [pace in cm/s, for a present clip]"""
import sys
import numpy as np
rig=np.load(sys.argv[1]);names=list(rig['names']);ri=np.linalg.inv(rig['rest']);new=sys.argv[2].endswith('.npz');z=np.load(sys.argv[2]) if new else None
M=z['walk'] if new else rig[sys.argv[2]];stride=float(z['stride']) if new else 144.;K=len(M)-1
v=rig['boots']@rig['bootw'][:3,:3].T+rig['bootw'][:3,3];v1=np.c_[v,np.ones(len(v))]
for s,side in(('_R','left'),('_L','right')):
    k=((v[:,0]>0)==(s=='_R'))&(rig['boottoe'].sum(1)>.98);q=v1[k];w=(rig['boottoe'][k,1]/rig['boottoe'][k].sum(1))[:,None]
    G=M[:-1]@ri;f=lambda b:(q@G[:,names.index(b+s)].transpose(0,2,1))[...,:3];P=f('foot')*(1-w)+f('toe')*w
    low=P[...,2].min(1);world=P-np.arange(K)[:,None,None]/K*stride*np.array([0,1,0]);V=np.diff(np.concatenate([world,world[:1]-[0,stride,0]]),axis=0)
    down=low<.25;slip=[np.linalg.norm(V[t][P[t,:,2]<low[t]+.25][:,:2],axis=1).mean() for t in range(K) if down[t] and down[(t+1)%K]]
    air=low[~down];a=M[:-1,names.index('foot'+s),1,3].argmin();mid=[low[(a-round(x*K))%K] for x in np.arange(.08,.26,.02)]
    print('%-5s boot: lowest %.1f to %.1f cm while standing, clears %.1f cm at the middle of the swing, stands %d%% of the stride, slides %.1f cm a stride in all'%(side,low[down].min(),low[down].max(),min(mid),100*down.mean(),sum(slip)))
