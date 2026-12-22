"""Gates for atelier_retarget's pure parts. python -B Tools/test_atelier_retarget.py"""
import sys
from pathlib import Path
import numpy as np
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'Tools'))
import atelier_retarget as ar
def rot(axis,a):
    axis=np.asarray(axis,float)/np.linalg.norm(axis);x,y,z=axis;c,s=np.cos(a),np.sin(a);C=1-c
    return np.array([[c+x*x*C,x*y*C-z*s,x*z*C+y*s],[y*x*C+z*s,c+y*y*C,y*z*C-x*s],[z*x*C-y*s,z*y*C+x*s,c+z*z*C]])
rng=np.random.default_rng(3)
# Names as cast_rig.py and player_body.py build them.
side=lambda s:['clavicle'+s,'upper'+s,'lower'+s,'hand'+s,'thigh'+s,'shin'+s,'foot'+s]+['digit%d_%d%s'%(f,k,s) for f in range(5) for k in range(3)]
core=['root','pelvis','spine','chest','neck','head']
cast=core+side('_L')+side('_R')
player=core+side('_L')+side('_R')+['meta_index_L','meta_index_R','toe_L','toe_R','patella_L','patella_R','flap_L','flap_R']
m,t_only,s_only=ar.bone_map(set(cast),player,'hand')
assert len(m)==2*(1+15) and all(k==v for k,v in m.items()) and 'meta_index_L' in t_only and not s_only
m2,_,_=ar.bone_map(set(cast),player,'arm');assert len(m2)==2*(4+15)
try:ar.bone_map(set(cast)-{'digit1_2_L'},player);raise SystemExit('missing source must fail')
except KeyError:pass
# Identity rests: transfer is the source pose. Rotated target rest: the delta from rest is preserved.
A=np.stack([rot(rng.standard_normal(3),rng.uniform(0,3)) for _ in range(50)])
S=np.stack([rot(rng.standard_normal(3),rng.uniform(0,3)) for _ in range(50)])
T=np.stack([rot(rng.standard_normal(3),rng.uniform(0,3)) for _ in range(50)])
I=np.broadcast_to(np.eye(3),A.shape)
assert np.allclose(ar.transfer(A,I,I),A)
out=ar.transfer(A,S,T)
assert np.allclose(out@np.swapaxes(T,-1,-2),A@np.swapaxes(S,-1,-2))      # same world delta from rest
assert np.allclose(out@np.swapaxes(out,-1,-2),I)                         # still a rotation
assert np.allclose(ar.transfer(S,S,T),T)                                 # source at rest -> target at rest
# Anchor: a forearm swing alone (every bone moved by F) leaves the hand chain at the target rest.
F=rot([.3,.8,-.2],1.1)
assert np.allclose(ar.transfer(F@S,S,T,np.broadcast_to(F,S.shape)),T)
par={n:('lower'+n[-2:] if n.startswith('hand') else 'hand'+n[-2:]) for n in cast if n.startswith(('hand','digit'))}
assert ar.anchor_of(list(m),par)=={'L':'lower_L','R':'lower_R'}
# Local fingers: the source's parent-relative rotation (rest curl included) survives under any target parent.
P0,C0,Q=S[0],S[1],T[2]
out=ar.local_transfer(Q,P0,C0);assert np.allclose(Q.T@out,P0.T@C0)
assert ar.local_bone('digit1_1_L') and not ar.local_bone('digit0_0_R') and not ar.local_bone('hand_L')
print('ATELIER RETARGET PASS',len(m),'hand bones,',len(m2),'arm bones')
