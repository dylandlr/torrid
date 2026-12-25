"""Self-play: a walker that tries to pass for a person against a critic that tries to catch it.

Each round the critic is trained afresh on real strides against the walker's newest cast, and joins the critics of the
last rounds. Then the walker's settings climb (CMA evolution) until those critics and the judge like it better.
"Real" here means real people's own captured steps put on the same body by the same foot solver (walker.replay), so the critic
has to find what is wrong with the movement, not that the body is Oakum's. The judge on raw captures keeps a smaller say.
Only development people are used. The exam people are opened once, by exam.py.
    python selfplay.py ROUNDS OUT.json [START.json]"""
import json,os,sys,time
os.environ.setdefault('OPENBLAS_NUM_THREADS','1');os.environ.setdefault('OMP_NUM_THREADS','1')
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import capture,people,walker
from capture import J
from judge import Judge,basis
from measure import strides,smooth,vector,SCALARS,CURVES,N

SPEEDS=(.95,1.15,1.35,1.55,1.75)                      # metres a second, inside what the development people walk at
FEEL=['jerk of '+n for n in('head','pelvis','wrist L','wrist R','knee L','knee R','ankle L','ankle R')]+['lopsided '+n for n in('thigh','knee','foot','arm','elbow')]+\
     ['change in '+n for n in('thigh','knee','foot','arm','elbow','lean','shoulder_turn')]
def feel(P,ss):
    """What one tidy average stride can't show: jerk, lopsidedness and change from stride to stride."""
    Q=smooth(P,8.);j=np.diff(Q,3,axis=0);r=.5*(Q[:,J['hip_L']]+Q[:,J['hip_R']]);out=[]
    for k,s in enumerate(ss):
        a,b=s['start'],s['end'];c=s['curves'];lg=lambda x:np.log(np.sqrt(np.mean(np.square(x)))+1e-9)
        unit=s['leg']/((b-a)**3);f=[lg(np.linalg.norm(j[a:b-3,J[n]],axis=1)/unit) for n in('head','pelvis','wrist_L','wrist_R','knee_L','knee_R','ankle_L','ankle_R')]
        f+=[np.log(.5+np.sqrt(np.mean((c[n]-np.roll(c['far_'+n],25))**2))) for n in('thigh','knee','foot','arm','elbow')]
        nxt=[q for q in ss if q['side']==s['side'] and abs(q['start']-b)<=1]
        f+=[np.log(.3+np.sqrt(np.mean((c[n]-nxt[0]['curves'][n])**2))) if nxt else np.nan for n in('thigh','knee','foot','arm','elbow','lean','shoulder_turn')]
        out.append(f)
    return np.array(out)

def _real(a):
    r,ss=a;P,R=capture.glb(people.path(r),turns=True);return people.person(r),ss,walker.channels(P,R,ss),[dict(s,clip=r['id']) for s in judged(walker.replay(P,R,ss)[0])]
def gather(group):
    """of a group of people: strides as captured, movement channels, strides on our body"""
    rows={r['id']:r for r in people.clips()};jobs={}
    for p,ss in group.items():
        for s in ss:jobs.setdefault(s['clip'],[]).append(s)
    st,ch,on={},{},{}
    with ProcessPoolExecutor(4) as x:
        for p,s,c,o in x.map(_real,[(rows[k],v) for k,v in jobs.items()]):st.setdefault(p,[]).extend(s);ch.setdefault(p,[]).extend(c);on.setdefault(p,[]).extend(o)
    return st,ch,on

# ---- the walker's settings: one number each, 0 = straight from the captures
KNOBS=[('gain',c,.10) for c in walker.NAMES if c not in('toe','foot_out')]
KNOBS+=[('add',c,.05) for c in('pelvis_pitch','spine_pitch','chest_pitch','neck_pitch','head_pitch','thigh_out','arm','arm_out','fore','fore_out','foot','toe')]
KNOBS+=[('shift',c,.012) for c in('thigh','shank','foot','toe','arm','fore','rise','side','surge','pelvis_yaw','pelvis_roll','chest_yaw')]
KNOBS+=[('how',c,s) for c,s in dict(stance=.02,stance2=.02,width=.1,length=.02,lift=.01,knee=.05,crouch=.003,crouch2=.003,height=.006,give=.3,heel=.1,push=.1,
                                    wobble=.25,uneven=.25,step=.005,tempo=.01,steady=.15,calm=.05,upright=.2,soft=.1,variety=.2,crisp=.1).items()]
def settings(x,mps):
    g={'gain':{},'add':{},'shift':{},'how':{}}
    for (k,c,s),v in zip(KNOBS,x):g[k][c]=float(np.exp(v*s) if k=='gain' else v*s)
    h=g['how'];h.setdefault('crisp',0.);f=(mps-1.35)/.4
    h['stance']+=h.pop('stance2')*f;h['crouch']=.002+abs(.002+h['crouch']+h.pop('crouch2')*f)
    for n in('width','length','heel','push'):h[n]=float(np.exp(h[n]))
    h['give']=float(np.clip(.5+h['give'],0,1))
    for n,b in dict(wobble=.45,uneven=1.,step=.008,tempo=.01,steady=.5,calm=.08,upright=.7,soft=.08).items():h[n]=abs(b+h[n])
    return g,abs(1+h.pop('variety'))
def walk(crowd,x,mps,seed=None,plain=False,cycles=8,**k):
    g,var=settings(x,mps);z=None
    if plain:g['how'].update(wobble=0.,uneven=0.,step=0.,tempo=0.);seed=None;cycles=4
    elif seed is not None:z=np.random.default_rng(seed+10**6).normal(size=len(crowd.kinds))*var
    return walker.synth(crowd,mps=mps,seed=seed,character=z,cycles=cycles,**g,**k)
def judged(P):
    ss=strides(P);return [dict(s,feel=f) for s,f in zip(ss,feel(P,ss))] if ss else []

class Critic:
    """Logistic regression over every part of a stride, each person and each walk counting once."""
    def __init__(self,judge,strength=.02):self.judge=judge;self.C=strength
    def see(self,ss):
        out=[]
        for s in ss:
            x=vector(s);v=s['scalars']['speed'];J_=self.judge;b=basis(v)[0]
            z=(J_.parts(x,b)-J_.mid)/J_.wide;z[0]=0
            lv=((x-b@J_.coef)/J_.sd)[len(SCALARS):].reshape(-1,N).mean(1)
            out.append(np.concatenate([z,lv,s['feel'],[v]]))
        return np.clip(np.array(out),-60,60)
    def fit(self,X,y,group):
        from sklearn.linear_model import LogisticRegression
        self.fill=np.nanmean(X,0);X=np.where(np.isnan(X),self.fill,X)
        n={g:np.sum(group==g) for g in set(group)};w=np.array([1/n[g] for g in group])
        for k in(0,1):w[y==k]/=w[y==k].sum()
        self.m=(w[:,None]*X).sum(0)/2;self.s=np.sqrt((w[:,None]*(X-self.m)**2).sum(0)/2)+1e-3
        Z=np.clip((X-self.m)/self.s,-4,4)
        r=LogisticRegression(alpha=1/self.C,max_iter=400).fit(Z,y,sample_weight=w*len(n));self.w=r.coef_[0];self.b=r.intercept_[0]
        return self
    def score(self,X):return np.clip((np.where(np.isnan(X),self.fill,X)-self.m)/self.s,-4,4)@self.w+self.b
def auc(a,b):
    """chance that a real one (a) scores above one of ours (b)"""
    return float((a[:,None]>b[None]).mean()+.5*(a[:,None]==b[None]).mean())
def caught(critic,real,ours,folds=6):
    """Fair test of a critic: people and walks it was not trained on. One score per person, one per walk. .5 = can't tell."""
    rp,op=sorted(real),sorted(ours);a,b=[],[]
    for f in range(folds):
        tr=[p for i,p in enumerate(rp) if i%folds!=f];to=[p for i,p in enumerate(op) if i%folds!=f]
        X=np.concatenate([real[p] for p in tr]+[ours[p] for p in to]);y=np.concatenate([np.ones(sum(len(real[p]) for p in tr)),np.zeros(sum(len(ours[p]) for p in to))])
        g=np.concatenate([[f'r{p}']*len(real[p]) for p in tr]+[[f'o{p}']*len(ours[p]) for p in to])
        c=Critic(critic.judge,critic.C).fit(X,y,g)
        a+=[np.median(c.score(real[p])) for i,p in enumerate(rp) if i%folds==f];b+=[np.median(c.score(ours[p])) for i,p in enumerate(op) if i%folds==f]
    return auc(np.array(a),np.array(b))

def gap(real,ours):
    """How differently two casts are spread, over every part of a stride. real, ours: [person, part]. A critic alone can be
    beaten by overshooting; this can only be won by being as varied as people are, around the same middle."""
    a,b=np.nanmean(real,0),np.nanmean(ours,0);p,q=np.nanstd(real,0)+.05,np.nanstd(ours,0)+.05
    return float(np.mean(np.minimum(((a-b)/p)**2,9)+.5*np.log(q/p)**2))
ST=None
def _start(s):
    global ST;ST=s
def price(a):
    x,critics,seeds=a;crowd,judge,speeds=ST['crowd'],ST['judge'],ST['speeds'];d,w,sl,raw=[],[],[],[]
    for v in SPEEDS:
        P,i=walk(crowd,x,v,plain=True);ss=judged(P)
        if not ss:return 99.,{}
        q=np.median([judge.both(s) for s in ss],0);d.append(q[0]);w.append(q[1]);raw.append(np.median([ST['raw'].of(s) for s in ss]));sl.append(walker.slide(P,i))
    look=Critic(judge);h=[];seen=[]
    for i,s in enumerate(seeds):
        ss=judged(walk(crowd,x,speeds[i%len(speeds)],seed=s,cycles=5)[0])
        if not ss:return 99.,{}
        X=look.see(ss);seen.append(np.nanmedian(X,0));h.append(np.mean([np.median(c.score(X)) for c in critics]) if critics else 0.)
    parts=dict(distance=float(np.mean(d)),worst=float(np.mean(w)),critic=float(np.mean(np.minimum(h,1.))),slide=float(max(sl)),raw=float(np.mean(raw)),gap=gap(ST['real'],np.array(seen)))
    return parts['distance']+.3*parts['raw']+.3*parts['worst']-.4*parts['critic']+2*parts['gap']+6*max(0,parts['slide']-.03)+.004*float(x@x),parts
def cast(a):
    x,seed=a;ss=judged(walk(ST['crowd'],x,ST['speeds'][seed%len(ST['speeds'])],seed=seed)[0]);return seed,ss

def climb(pool,x,critics,rng,gens=24,pop=28,size=.2):
    """CMA-ES, all settings together"""
    n=len(x);mu=pop//2;w=np.log(mu+.5)-np.log(np.arange(1,mu+1));w/=w.sum();me=1/(w**2).sum()
    cs=(me+2)/(n+me+5);ds=1+cs+2*max(0,np.sqrt((me-1)/(n+1))-1);cc=(4+me/n)/(n+4+2*me/n);c1=2/((n+1.3)**2+me);cm=min(1-c1,2*(me-2+1/me)/((n+2)**2+me))
    C=np.eye(n);ps=np.zeros(n);pc=np.zeros(n);chi=np.sqrt(n)*(1-1/(4*n))
    seeds=list(rng.integers(1,10**6,18));best=(*pool.map(price,[(x,critics,seeds)]).__next__(),x.copy());first=best
    for g in range(gens):
        ev,B=np.linalg.eigh(C);D=np.sqrt(np.maximum(ev,1e-12));Y=(rng.normal(size=(pop,n))*D)@B.T;X=x+size*Y
        got=list(pool.map(price,[(q,critics,seeds) for q in X],chunksize=2));o=np.argsort([q[0] for q in got])
        if got[o[0]][0]<best[0]:best=(*got[o[0]],X[o[0]].copy())
        yw=w@Y[o[:mu]];x=x+size*yw
        ps=(1-cs)*ps+np.sqrt(cs*(2-cs)*me)*(B@((B.T@yw)/D));up=np.linalg.norm(ps)<(1.4+2/(n+1))*chi*np.sqrt(1-(1-cs)**(2*g+2))
        pc=(1-cc)*pc+up*np.sqrt(cc*(2-cc)*me)*yw
        C=(1-c1-cm)*C+c1*np.outer(pc,pc)+cm*(Y[o[:mu]].T*w)@Y[o[:mu]];size*=np.exp(cs/ds*(np.linalg.norm(ps)/chi-1))
    last=(*pool.map(price,[(x,critics,seeds)]).__next__(),x)
    return first,min((best,last),key=lambda q:q[0])

if __name__=='__main__':
    rounds=int(sys.argv[1]);out=sys.argv[2];rng=np.random.default_rng(7+len(sys.argv));t0=time.time()
    dev,_=people.split(people.load());st,ch,on=gather(dev);raw=Judge(st);judge=Judge(on);crowd=walker.Crowd(ch)
    G_=np.sqrt(9.81*walker.OAKUM.leg);speeds=[float(np.clip(np.median([s['scalars']['speed'] for s in ss])*G_,.75,1.85)) for ss in st.values()]
    x=np.zeros(len(KNOBS));log=[]
    c=np.array(list(judge.crowd(True).values()));print('real people on this body, each judged by the others: middle',np.median(c,0).round(2),'95% under',np.percentile(c,95,axis=0).round(2),flush=True)
    if len(sys.argv)>3:q=json.load(open(sys.argv[3]));x=np.array(q['x']);log=q['log']
    look=Critic(judge);real={p:look.see(ss) for p,ss in on.items()};critics=[]
    with ProcessPoolExecutor(4,initializer=_start,initargs=(dict(real=np.array([np.nanmedian(v,0) for v in real.values()]),raw=raw,crowd=crowd,judge=judge,speeds=speeds),)) as pool:
        for r in range(rounds+1):
            ours={s:look.see(ss) for s,ss in pool.map(cast,[(x,int(s)) for s in rng.integers(1,10**6,54)]) if ss}
            tell=caught(look,real,ours)
            X=np.concatenate([*real.values(),*ours.values()]);y=np.concatenate([np.ones(sum(map(len,real.values()))),np.zeros(sum(map(len,ours.values())))])
            g=np.concatenate([[f'r{p}']*len(v) for p,v in real.items()]+[[f'o{p}']*len(v) for p,v in ours.items()])
            critics=(critics+[Critic(judge).fit(X,y,g)])[-8:]
            c=critics[-1];names=SCALARS+['size '+k for k in CURVES]+['shape '+k for k in CURVES]+['jerk '+k for k in CURVES]+['level '+k for k in CURVES]+FEEL+['v']
            fill=lambda v:np.where(np.isnan(v),c.fill,v).mean(0);mo=np.mean([fill(v) for v in ours.values()],0);mr=np.mean([fill(v) for v in real.values()],0)
            pull=c.w*(mr-mo)/c.s;why=[(names[k],round(float(pull[k]),2)) for k in np.argsort(-pull)[:6]]
            row=dict(round=len(log),told_apart=round(tell,3),why=why,x=[round(float(v),4) for v in x])
            if r<rounds:
                a,b=climb(pool,x,critics,rng);row.update(before=a[1],after=b[1]);x=b[2]
            log.append(row);print(round(time.time()-t0),json.dumps({k:v for k,v in row.items() if k!='x'}),flush=True)
            json.dump(dict(x=list(map(float,x)),log=log),open(out,'w'))
