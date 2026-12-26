# The same formulas as Pose, to find the largest turn in one 60th of a second and the attitude at landing
import math, numpy as np
def q_axis(a,t): a=np.array(a,float); return np.r_[math.cos(t/2),a*math.sin(t/2)]
def mul(a,b):
    w,x,y,z=a;W,X,Y,Z=b
    return np.array([w*W-x*X-y*Y-z*Z,w*X+x*W+y*Z-z*Y,w*Y-x*Z+y*W+z*X,w*Z+x*Y-y*X+z*W])
def from_zx(d,up):
    z=d/np.linalg.norm(d); y=np.cross(z,up); y/=np.linalg.norm(y); x=np.cross(y,z); m=np.c_[x,y,z]
    K=np.array([[m[0,0]+m[1,1]+m[2,2],m[2,1]-m[1,2],m[0,2]-m[2,0],m[1,0]-m[0,1]],[0,m[0,0]-m[1,1]-m[2,2],m[0,1]+m[1,0],m[0,2]+m[2,0]],[0,0,m[1,1]-m[0,0]-m[2,2],m[1,2]+m[2,1]],[0,0,0,m[2,2]-m[0,0]-m[1,1]]])
    K=K+np.triu(K,1).T; return np.linalg.eigh(K)[1][:,-1]
ang=lambda a,b:2*math.acos(min(1,abs(a@b)))
def step(a,b,dt,rate):
    if a@b<0:b=-b
    t=ang(a,b)
    if t<1e-6:return b
    f=min(1,rate*dt/t);h=t/2
    if math.sin(h)<1e-9:return b
    o=(math.sin((1-f)*h)*a+math.sin(f*h)*b)/math.sin(h);return o/np.linalg.norm(o)
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(min(max((x-a)/(b-a),0),1))
def path(n,u,site,H,Tr,Cl,G):
    lead=n<2;row=n//2;T=2*math.pi*min(max(u,0),1);sp=.5-.5*math.cos(T);out=ss(0,.13,u)*ss(0,.13,1-u);w=u*13+site
    lane=(0 if lead else (1 if row%2 else -1)*(.082+row*.049)*(1+.4*(min(G,4)-1)))+.052*math.sin(row*2.54+u*21)
    lev=(1.96 if lead else 1.96+.19*math.cos(row*2.4+u*9))+.27*math.sin(w+.9)+.31*math.cos(T)
    return np.array([-(Tr*(1-row*.004)*sp+out*(1.46+.19*math.sin(w))),Cl*.76*math.sin(T)+out*(lane+.19*math.cos(w)),(H+(lev-H)*out)-H])
C=q_axis((0,0,1),math.pi);worst=late=0
for site in(0,-280,290,277):
  for H,Tr,Cl in((6.81,12,2.5),(11.39,9,1.5),(5.3,12,.7),(6.36,10,2)):
    for G in(1,5):
      for n in range(12):
        gap=.33 if G>1 else 0;st=(n%2)*.16+(n//2)*(.047+gap);span=9.52-(n//2)*(.092+gap);q=C
        for f in range(601):
            u=(f/60-st)/span
            if not 0<u<1:
                if u>=1: late=max(late,ang(q,C)); break
                continue
            d=path(n,u+.002,site,H,Tr,Cl,G)-path(n,u-.002,site,H,Tr,Cl,G)
            b=.43*math.sin(2*math.pi*u+.36)+.087*math.sin(n+u*19)
            aim=mul(from_zx(d,np.array([0,0,1.])),q_axis((0,0,1),b)) if .01<u<.93 else C
            p=q;q=step(q,aim,1/60,6);worst=max(worst,ang(p,q))
print('largest turn in one frame %.1f degrees, off by %.1f degrees when it lands'%(math.degrees(worst),math.degrees(late)))
