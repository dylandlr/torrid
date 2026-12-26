"""Does putting a person's steps on Oakum's body keep the steps? Compares each captured walk with itself after the foot solver.
    python check_solver.py
The critics can't see a fault here, because the walks they are told are real go through the same solver. A bug that bent every
standing knee 11 degrees too much stayed hidden that way until people looked at the film."""
import numpy as np,people,selfplay as sp
SHOW=dict(knee=1,thigh=1,shank=1,foot=1,elbow=1,arm=1,rise=100)       # degrees, and hundredths of a leg
if __name__=='__main__':
    dev,_=people.split(people.load());st,_,on,_=sp.gather(dev);A,B=({c:np.array([np.mean([s['curves'][c] for s in ss],0)*k for ss in d.values()]) for c,k in SHOW.items()} for d in(st,on))
    print('typical difference over the stride, and the spread between people')
    for c in SHOW:print('  %-6s %5.1f   %5.1f'%(c,np.sqrt(((A[c]-B[c])**2).mean()),A[c].std(0).mean()))
    n=A['knee'].shape[1];f=lambda k:[k[:,0].mean(),k[:,:n//4].max(1).mean(),k[:,n//4:n//2+3].min(1).mean(),k[:,n//2:].max(1).mean()]
    a,b=f(A['knee']),f(B['knee'])
    for t,x,y in zip(('at strike','loading','straightest in stance','swing'),a,b):print('  knee %-22s captured %5.1f  on Oakum %5.1f'%(t,x,y))
    assert abs(a[2]-b[2])<6 and abs(a[1]-b[1])<7,'the solver bends the standing knee'
    print('PASS')
