"""Check the Dryhands' geared walk (WinderGait.h): steps join, the planted foot stands still, both feet are down at a strike.
  python -B Tools/test_winder_gait.py        needs g++ and numpy, no Unreal and no captures"""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent/'human_motion'))
import dryhand
from capture import J
f=dryhand.gait();A=np.arange(0,1,1/960);o=np.array([f(a,112.5) for a in A])
jump=np.abs(np.diff(np.vstack([o,o[:1]]),axis=0)).max(0)
assert jump[[0,1,2,3,4,5,6,7]].max()<1.2,('the trunk or an arm jumps',jump.round(2))
for i in(9,11):assert o[:,i].min()==0 and o[:,i].max()==1 and o[:,i+1].min()==0
for a in(0,.5):assert f(a,112.5)[10]==0 and f(a,112.5)[12]==0,'a foot is in the air as the other strikes'
side=o[:,1]+55*np.sin(np.radians(o[:,5]));quick=np.abs(np.diff(np.r_[side,side[:1]])).max()*960*1.12/.945
assert quick<60,('the head is thrown to the side, cm/s',quick)   # 416 when the weight went over on a trip
half=len(A)//2;m=np.array([1,-1,1,1,-1,-1])
assert np.abs(o[:half,:6]*m-o[half:,:6]).max()<1e-9 and np.abs(o[:half,6]-o[half:,7]).max()<1e-9,'the left step is not the mirror of the right'
for v in(.9,1.12,1.3):
    P=dryhand.walk(v);y=100*P[:,J['pelvis'],1];assert np.ptp(y)<2.2,('the hips sink and spring back, cm',np.ptp(y))
for s in 'LR':
    a=P[:,J['ball_'+s]];v=np.linalg.norm(np.diff(a,axis=0),axis=1)*6000;d=(a[1:,1]<a[:,1].min()+1e-6)&(a[:-1,1]<a[:,1].min()+1e-6)
    assert v[d].max()<.01,('a planted foot slides, cm/s',v[d].max())
    leg=np.linalg.norm(P[:,J['hip_'+s]]-P[:,J['ankle_'+s]],axis=1);assert leg.max()<.8631,leg.max()
print('PASS the geared walk: every step alike, no jump, planted feet still')
