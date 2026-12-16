"""Short curls, flyaways and jewellery follow the head in local centimetres."""
import numpy as np
from math import sin,cos,pi
def ornaments(name,c,verts,normals,h,top):
    rng=np.random.default_rng(c['seed'])
    pts=[];ns=[];uv=[];faces=[]
    def unit(v):return v/max(.0001,np.linalg.norm(v))
    def filament(path,r,tone,taper=1,sides=3):
        tangent=np.gradient(np.array(path),axis=0)
        axis=np.array([.13,.74,.57])
        for i,(p,d) in enumerate(zip(path,tangent)):
            t=i/(len(path)-1)
            aim=unit(d);other=unit(np.cross(aim,axis));axis=unit(np.cross(other,aim))
            k=len(pts)
            for j in range(sides):
                theta=j*2*pi/sides
                normal=axis*cos(theta)+other*sin(theta)
                pts.append(p+r*(1-taper*t*t*.98)*normal)
                ns.append(normal);uv.append(((tone+.5)/8,.05+t*.88))
                if i:
                    a=k+j;b=k+(j+1)%sides
                    faces.extend([(a-sides,b-sides,a),(a,b-sides,b)])
    x,y,z=verts[:top].T
    front=(h-z)*20
    roots=np.flatnonzero(((front<126)|((front<213)&(abs(x-(c['center']-300)/20)>5.2))|
        ((front<295)&(abs(x-(c['center']-300)/20)>7.25)))&(normals[:top,2]>-.39))
    for i in rng.choice(roots,min(c.get('hairCount',1140),len(roots)),replace=False):
        centre=verts[i];n=unit(normals[i])
        side=unit(np.cross(n,[.1,-.29,1.]));along=unit(np.cross(side,n))
        phase=rng.uniform(0.,2.*pi);size=rng.uniform(.37,1.03)
        tone=rng.choice([0,1,1,1,2,3] if not c.get('grey') else [0,1,1,2,3,4,4])
        for j in range(rng.choice([1,1,2])):
            path=[]
            for t in np.linspace(0.,1.,10):
                a=t*5.5+phase+j*.127
                path.append(centre+side*size*cos(a)+along*(size*sin(a)+t*1.3)+n*(sin(pi*t)*(.72+j*.126)-.15)-np.array([0,0,t*t*.83]))
            filament(path,rng.uniform(.027,.084),tone)
    if c.get('glasses'):
        # The real rim and bridge stand proud of the painted brass. No flat disk over the eyes.
        x0=(c['center']-300)/20
        z0=h-c['eyes']/20-.40
        for sign in (-1,1):
            mid=x0+sign*2.98
            path=[np.array([mid+1.92*cos(t),-12.37+sign*.48*cos(t),z0+1.67*sin(t)]) for t in np.linspace(0.,2*pi,52)]
            filament(path,.051,5,0,7)
            filament([np.array([x0+sign*(4.9+t*2.55),-11.89+t*.49,z0+.22]) for t in np.linspace(0.,1.,7)],.065,6,0,7)
            filament([np.array([x0+sign*(7.45+.34*sin(t*pi)),-11.4+t*10.15,z0+.22-.35*t]) for t in np.linspace(0.,1.,10)],.057,6,0,7)
        filament([np.array([x0+1.13*t,-12.85-.58*(1.-t*t),z0+.49+.36*(1.-t*t)]) for t in np.linspace(-1.,1.,16)],.074,5,0,8)
    return [np.array(v) for v in (pts,ns,uv,faces)]
