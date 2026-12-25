"""How captured people turn while walking, against the game's own formulas for Oakum.
  python turning.py        downloads the walks on first use; about 15 seconds after that
Every angle is signed so that plus is into the turn. One number a person, then the median over people."""
import collections,re
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from scipy.ndimage import gaussian_filter1d as smooth
import capture,people
J=capture.J
ACTED=re.compile(r'dribbl|basket|soccer|ball|danc|jump|climb|sneak|zombie|mickey|drunk|limp|injur|crouch|playground|terrain|stairs|swim|box|martial|'
    r'hop|skip|stiff|robot|cat|chicken|bear|monkey|dinosaur|ghost|march|tiptoe|crawl|blind|carry|wounded|exagger|swagger|creep|hobbl|backward|'
    r'sideway|macho|sexy|old|elderly|cool|rooster|duck|penguin|prince|clumsy|sad|angry|depress|vignette',re.I)
wrap=lambda a:(a+np.pi)%(2*np.pi)-np.pi
way=lambda d:np.arctan2(d[:,0],d[:,2])
def rows():
    return [r for r in people.index() if re.search('walk',r['title'],re.I) and not ACTED.search(r['title']+r.get('subcategory','')) and r['subject'] not in people.LEFT_OUT and r['seconds']<90]
def read(r):
    """a row a frame: speed, turn rate of the path, then hips, shoulders and face ahead of the path, trunk lean, and whether it counts"""
    P=capture.glb(people.path(r))
    if len(P)<120:return None
    soft=lambda a,k:smooth(a,k,axis=0,mode='nearest');at=lambda n:P[:,J[n]]
    v=np.gradient(soft(at('pelvis'),24),axis=0)*60;speed=np.hypot(v[:,0],v[:,2]);path=np.unwrap(way(v));rate=np.gradient(path)*60
    ahead=lambda a:soft(np.unwrap(wrap(a-path)),18)
    line=lambda a,b:way(at(a)-at(b))-np.pi/2
    left=np.stack([np.cos(path),0*path,-np.sin(path)],1);up=at('neck')-(at('hip_L')+at('hip_R'))/2
    ok=(speed>.8)&(speed<1.9);ok[:30]=ok[-30:]=False
    return people.person(r),np.stack([speed,rate,wrap(ahead(line('hip_L','hip_R'))),wrap(ahead(line('shoulder_L','shoulder_R'))),wrap(ahead(way(at('face')-at('head')))),
        soft(np.arctan2((up*left).sum(1),up[:,1]),18),ok],1)
def real():
    q=rows();people.fetch(q);by=collections.defaultdict(list)
    with ProcessPoolExecutor() as x:
        for g in x.map(read,q):
            if g:by[g[0]].append(g[1])
    print('people | turn rate | hips, shoulders, face ahead of the path | trunk leans in | half the balance angle')
    for lo,hi in((15,30),(30,50),(50,80),(80,120)):
        out=[]
        for A in map(np.concatenate,by.values()):
            w=np.degrees(np.abs(A[:,1]));still=(A[:,6]>0)&(w<8);m=(A[:,6]>0)&(w>=lo)&(w<hi)
            if m.sum()<45 or still.sum()<60:continue                 # each person against their own straight walk
            X=wrap(A[m,2:6]-np.median(A[still,2:6],0))*np.sign(A[m,1])[:,None]
            out.append([*np.degrees(np.median(X,0)),np.degrees(np.median(np.arctan(A[m,0]*np.abs(A[m,1])/9.81)))/2])
        print(len(out),'|',f'{lo} to {hi} deg/s |',*np.median(out,0).round(1))
    best=[]
    for A in by.values():
        t=[abs(a[k+60]-a[k]) for B in A for a in[np.cumsum(B[:,1])/60] for k in range(30,len(B)-90,5) if B[k:k+60,6].all()]
        if t:best.append(np.degrees(max(t)))
    print('most turned in one second while walking on, the five sharpest people:',*np.sort(best)[::-1][:5].round())
def game(yaw,want,seconds=3.,dt=1/60):
    """Travel in PlayerRigger.inl on flat ground, walking: turn rate of the body, lean, how far the view is ahead of the body, body"""
    near=lambda a,b:(b-a+180)%360-180;unit=lambda a:np.array([np.cos(np.radians(a)),np.sin(np.radians(a))])
    v=unit(want(0))*150;body=want(0);lean=0;out=[]
    for k in range(int(seconds/dt)):
        t=k*dt;v=v+(unit(want(t))*150-v)*min(1,13*dt);to=np.degrees(np.arctan2(v[1],v[0]))
        lean+=(np.clip(near(body,to)*.53,-8,8)-lean)*(1-np.exp(-9*dt));step=near(body,to)*(1-np.exp(-15*dt));body+=step
        out.append([step/dt,lean,near(body,yaw(t)),body])
    return np.array(out)
if __name__=='__main__':
    real();print('\nOakum, turning with the mouse')
    for w in(22,40,65,100):
        R=game(lambda t:w*t,lambda t:w*t)[-1];print(f'{w} deg/s: leans in {R[1]:.1f}, view ahead of the body {R[2]:.1f}')
    for a in(45,90):
        R=game(lambda t:0,lambda t:0 if t<.5 else a);b=R[:,3];print(f'Oakum, another key, {a} degrees: turns at up to {R[:,0].max():.0f} deg/s, 10 to 90% in {(np.argmax(b>.9*a)-np.argmax(b>.1*a))/60:.2f} s')
