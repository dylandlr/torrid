"""Reconcile the Cycles animation with Unreal rigid transforms and check tooth clearance."""
import math,json,sys
from pathlib import Path
from math import pi,cos,sin,acos,tan
import numpy as np
from studio_streets import R,D,digest
import studio
def profile(n):
    pitch=.006*n;base=pitch*cos(pi*25/180)
    root=pitch-.015;outer=pitch+.011
    def flank(r):
        a=acos(min(1,base/r));p=pi*25/180
        return pi/(2*n)+tan(p)-p-tan(a)+a-.00065/pitch
    radii=[root]+list(np.linspace(base,outer,6))
    for k in range(n):
        for side,rs in ((-1,radii),(1,radii[::-1])):
            for r in rs:
                t=k*2*pi/n+side*flank(r)
                yield complex(cos(t),sin(t))*r
def clearance():
    parent=np.array(list(profile(26)))
    child=np.array(list(profile(13)))
    # Only segments in the common contact window can touch. Check strict
    # intersections before solving the closest point on both edges.
    def edges(q):
        e=np.roll(q,-1)-q
        sel=(np.minimum(q.real,(q+e).real)<.175)&(np.maximum(q.real,(q+e).real)>.140)
        return q[sel],e[sel]
    def dist(p,u,q,v):
        w=p-q
        foot=np.clip((w*v.conjugate()).real/abs(v)**2,0,1)
        return min(np.min(abs(w-foot*v)),np.min(abs(w+u-np.clip(((w+u)*v.conjugate()).real/abs(v)**2,0,1)*v)))
    def cross(a,b):return (a.conjugate()*b).imag
    gaps=[]
    for t in np.linspace(0,2*pi/26,181):
        p,u=edges(parent*np.exp(t*1j));p=p[:,None];u=u[:,None]
        q,v=edges(.234+child*np.exp(-2*t*1j))
        a,b=cross(u,q-p),cross(u,q+v-p)
        c,d=cross(v,p-q),cross(v,p+u-q)
        assert not np.any((a*b<0)&(c*d<0)),t
        gaps.append(min(dist(p,u,q,v),dist(q,v,p,u)))
    print('Minimum planar clearance in 181 positions, mm',min(gaps)*1000)
    assert min(gaps)>.0001
    return float(min(gaps)*1000)
def check(tag):
    folder=D/('Lathe'+tag)
    data=json.loads((folder/'Proof.json').read_text())
    assert data['run']==digest(folder/'Run.log')
    assert data['movie']==digest(folder/'Approach.mp4')
    assert len(data['frames'])==72
    for i,h in enumerate(data['frames']):assert h==digest(folder/f'Saved/Lathe/Approach{i:03}.jpg')
    log=(folder/'Run.log').read_text(errors='replace')
    rows=np.array([[float(x) for x in l.split('VEY valve ')[1].split()] for l in log.splitlines() if 'VEY valve ' in l])
    ref=np.array(json.loads((R/'Art/Lathe/ValveMotion.json').read_text()))
    assert rows.shape==(72,11) and ref.shape==(72,5)
    t=ref[:,1];theta=ref[:,2];phi=ref[:,3]
    expected=np.array([ref[:,0],t,np.cos(theta),np.sin(theta),np.cos(phi),np.sin(phi),ref[:,4],np.rint(t*9),t]).T
    errors=np.abs(rows[:,[0,1,2,3,4,5,6,7,9]]-expected).max(0)
    print(tag,'channel max error',errors,'lit',set(rows[:,7]),'rod offset cm',rows[:,8].max())
    assert errors.max()<1e-5 and rows[:,8].max()<.001 and rows[:,10].min()>9
    assert rows[:,1].min()<.42 and rows[71,1]>.62 and len(set(rows[:,7]))>=3
    f=np.array([[float(x) for x in l.split('VEY float ')[1].split()] for l in log.splitlines() if 'VEY float ' in l])
    assert f.shape==(72,4)
    def ease(x):
        a=np.clip(x,0,1)
        return a*a*(3-2*a)
    age=(ref[:,0]-9.)/24
    a=-2.35*(ease(age/.18)-ease((age-.86)/.25))
    delta=np.abs(f-np.array([ref[:,0],50.1+136*t,100+13.8*np.cos(a),108.5+13.8*np.sin(a)]).T)
    assert delta.max()<.001,delta.max()
    matrices=np.array(json.loads((R/'Art/Lathe/SluiceMatrices.json').read_text()))
    assert matrices.shape==(72,11)
    bench=np.abs(matrices-np.column_stack((rows[:,:8],f[:,1:])))
    assert bench[:,:8].max()<.00001 and bench[:,8:].max()<.001,bench.max(0)
    print('Blender saved scene vs rendered transforms',bench.max(0))
    return dict(blender_error=bench.max(0).tolist(),fit_error_cm=float(delta.max()),module=data['module'],movie=data['movie'],high=float(t.max()),low=float(t.min()),lamps=sorted(set(map(int,rows[:,7]))),
                channel_error=errors.tolist(),rod_error_cm=float(rows[:,8].max()),triangles=int(data['geometry'][0][1]))
if __name__=='__main__':
    assert __debug__
    result=dict(clearance_mm=clearance(),captures={v:check(v) for v in sys.argv[1:]})
    if len(result['captures'])>=4:studio.write(studio.D/'ValveProof.json',json.dumps(result,indent=2))
