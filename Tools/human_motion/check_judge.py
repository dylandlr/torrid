"""Can the judge tell a person's plain walk from a bad one? Run before trusting any score.

Real walks are judged by people other than the walker. Then the same captures are spoiled the way animation goes wrong,
and captures of people told to walk oddly are added. A useful judge puts all of these further away than nearly all real walks."""
import re
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import capture,people,oakum
from capture import J
from judge import Judge
from measure import strides,smooth
ODD=re.compile(r'zombie|drunk|limp|sneak|stealth|march|old man|robot|gorilla|chicken|mummy|exaggerated|crouch|strut|swagger|macho|moonwalk|sad|depressed|cat.?walk|tiptoe|tip-toe',re.I)
def limbs(P):return {s:[J[n+'_'+s] for n in('shoulder','elbow','wrist','hand')] for s in 'LR'}
def spoil(P,how):
    P=smooth(P,8.);k=np.arange(len(P));r=.5*(P[:,J['hip_L']]+P[:,J['hip_R']])
    if how=='1.4 times too fast':
        t=np.arange(0,len(P)-1.01,1.4);i=t.astype(int);f=(t-i)[:,None,None];return P[i]*(1-f)+P[i+1]*f
    if how=='eight poses a stride, straight between':
        t=np.arange(0,len(P)-8,8);i=(k[:t[-1]]//8)*8;f=((k[:t[-1]]-i)/8)[:,None,None];return P[i]*(1-f)+P[i+8]*f
    if how=='arms swing with their own leg':
        Q=P.copy();c=.5*(P[:,J['shoulder_L']]+P[:,J['shoulder_R']]);A=limbs(P)
        shift=30
        for s in 'LR':
            for j in A[s]:Q[:-shift,j]=P[:-shift,J['shoulder_'+s]]+(P[shift:,j]-P[shift:,J['shoulder_'+s]])
        return Q[:-shift]
    if how=='arms held still':
        Q=P.copy()
        for s in 'LR':
            for j in limbs(P)[s][1:]:Q[:,j]=P[:,J['shoulder_'+s]]+[0,(P[:,j,1]-P[:,J['shoulder_'+s],1]).mean(),0]
        return Q
    if how=='body slides level, no rise or sway':
        Q=P.copy();up=[J[n] for n in('pelvis','waist','thorax','neck','head','face','chest','shoulder_L','shoulder_R','elbow_L','elbow_R','wrist_L','wrist_R','hand_L','hand_R','hip_L','hip_R')]
        Q[:,up,1]-=(r[:,1]-r[:,1].mean())[:,None];return Q
    if how=='knees bend 60% as much':
        Q=P.copy()
        for s in 'LR':
            h,n,a=(P[:,J[x+'_'+s]] for x in('hip','knee','ankle'));w=(np.linalg.norm(n-h,axis=1)/(np.linalg.norm(n-h,axis=1)+np.linalg.norm(a-n,axis=1)))[:,None]
            Q[:,J['knee_'+s]]=(h+(a-h)*w)*.4+n*.6
        return Q
SPOILS=['1.4 times too fast','eight poses a stride, straight between','arms swing with their own leg','arms held still','body slides level, no rise or sway','knees bend 60% as much']
def _odd(r):
    try:return r['title'],strides(capture.glb(people.path(r)))
    except Exception as e:return r['title'],[]
def _spoil(a):
    r,h=a;return h,people.person(r),strides(spoil(capture.glb(people.path(r)),h))
if __name__=='__main__':
    dev,_=people.split(people.load());judge=Judge(dev);real=np.array(list(judge.crowd(True).values()));bar=np.percentile(real,95,axis=0)
    print(f'{len(real)} real people, each judged by the others: distance {np.median(real[:,0]):.2f}, 95% under {bar[0]:.2f}; worst parts {np.median(real[:,1]):.2f}, 95% under {bar[1]:.2f}; called odd: {np.mean((real>bar).any(1)):.0%}\n')
    rows=[r for r in people.clips() if people.person(r) in dev]
    pick={}
    for r in rows:pick.setdefault(people.person(r),r)
    with ProcessPoolExecutor() as x:
        bad=list(x.map(_spoil,[(r,h) for h in SPOILS for r in pick.values()]))
        odd=[r for r in people.index() if ODD.search(r['title']) and re.search('walk|zombie|march|strut|sneak|limp',r['title'],re.I)]
        odd=[r for r in odd if not re.search('run|jump|sit|danc|pick',r['title'],re.I)][:60];people.fetch(odd);acts=list(x.map(_odd,odd))
    caught=lambda d:'{:4.0%} by distance, {:4.0%} by worst parts, {:4.0%} by either'.format(*(np.array(d)>bar).mean(0),(np.array(d)>bar).any(1).mean())
    mid=lambda ss:np.median([judge.both(s) for s in ss],0)
    print('spoiled captures (caught = further off than 95% of real people)')
    for h in SPOILS:
        d=[]
        for hh,p,ss in bad:
            if hh==h and ss:judge.fit(judge.who!=p);d.append(mid(ss))
        print(f'  {h:42s} {len(d):2d} walks  middle {np.median(d,0).round(2)}  caught {caught(d)}' if d else f'  {h:42s} no stride could be read at all')
    judge.fit(judge.who!=None)
    print('people told to walk oddly');d=[]
    for t,ss in acts:
        if len(ss)>=1:d.append((mid(ss),t))
    print(f'  {len(d)} walks  middle {np.median([a for a,_ in d],0).round(2)}  caught {caught([a for a,_ in d])}; closest:',[(a.round(2).tolist(),t) for a,t in sorted(d,key=lambda q:q[0][0])[:4]])
    for n,k in(('Oakum today, at the clip\'s own speed',{}),('Oakum today, as the game plays it',dict(speed=223.))):
        s=strides(oakum.clip(**k));x=mid(s);print(f'{n}: distance {x[0]:.2f}, worst parts {x[1]:.2f}; nearer than {np.mean(real[:,0]>x[0]):.0%} of real people;',[(a,float(b)) for a,b in judge.report(s,6)],[(a,float(b)) for a,b in judge.oddest(s,6)])
