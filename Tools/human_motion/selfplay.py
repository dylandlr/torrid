"""Self-play: a walker that tries to pass for a person against critics that try to catch it.

"Real" means real people's own captured steps put on the same body by the same foot solver (walker.replay), so a critic has to
find what is wrong with the movement, not that the body is Oakum's. Ours are walks by walker.like: one person's run of steps, moved up
to REACH in speed and PUSH of the way to someone else's habits. What the loop found: climbing on 60 joint settings only made walks
easier to catch (.61, .63, .68, .77 in four rounds). What counts is how little is mixed: with PUSH 0 the critics can't tell (.50, .52),
at a quarter they start to (.57, .60), at a half .60 to .65. So best_walk.json is all zeros: the steps as they were captured.
The test keeps the cast the same on both sides. Critics learn on 12 people's walks against walks made from those 12, and are
tested on 6 others the same way. Without that a critic only learns who is in the cast: untouched real walks were "caught" 90% of
the time. With it they score .5 (python selfplay.py control), so anything above .5 is our fault.
Each round new critics are trained and tested, then the settings climb (CMA evolution) against the critics of the last rounds.
Only development people are used. The exam people are opened once, by exam.py.
    python selfplay.py ROUNDS OUT.json [START.json]      python selfplay.py control"""
import json,os,sys,time
os.environ.setdefault('OPENBLAS_NUM_THREADS','1');os.environ.setdefault('OMP_NUM_THREADS','1')
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import capture,people,walker
from capture import J
from judge import Judge,basis
from measure import strides,smooth,vector,SCALARS,CURVES,N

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

CHANGE=slice(13,20)     # the part of FEEL that compares a stride with the next one
def _real(a):
    r,ss=a;P,R=capture.glb(people.path(r),turns=True);Q,i=walker.replay(P,R,ss);on=[dict(s,clip=r['id']) for s in judged(Q)]
    if i['strides']<2:                                   # one stride played over and over says nothing about change
        for s in on:s['feel'][CHANGE]=np.nan
    return people.person(r),ss,walker.channels(P,R,ss),on,dict(walker.take(P,R,ss),clip=r['id'])
def gather(group,rows=None):
    """of a group of people: strides as captured, movement channels, strides on our body, takes"""
    rows={r['id']:r for r in rows or people.clips()};jobs={}
    for p,ss in group.items():
        for s in ss:jobs.setdefault(s['clip'],[]).append(s)
    st,ch,on,tk={},{},{},{}
    with ProcessPoolExecutor(4) as x:
        for p,s,c,o,t in x.map(_real,[(rows[k],v) for k,v in jobs.items()]):
            if not o:continue
            for d,v in((st,s),(ch,c),(on,o),(tk,[t])):d.setdefault(p,[]).extend(v)
    return st,ch,on,tk

# ---- the walker's settings: one number each, 0 = straight from the captures
KNOBS=[('gain',c,.10) for c in walker.NAMES if c not in('toe','foot_out')]
FADE=1.
KNOBS+=[('add',c,.03) for c in('pelvis_pitch','spine_pitch','chest_pitch','neck_pitch','head_pitch','thigh_out','arm','arm_out','fore','fore_out')]
KNOBS+=[('how',c,v) for c,v in dict(stance=.01,width=.05,length=.02,lift=.005,crouch=.002,height=.004,give=.2,heel=.05,push=.05,fade=.3).items()]
def settings(x):
    g={'gain':{},'add':{},'how':{}}
    for (k,c,s),v in zip(KNOBS,x):g[k][c]=float(np.exp(v*s) if k=='gain' else v*s)
    h=g['how'];h['crouch']=.002+abs(.002+h['crouch']);h['give']=float(np.clip(.5+h['give'],0,1))
    for n in('width','length','heel','push'):h[n]=float(np.exp(h[n]))
    return dict(g,fade=abs(FADE+h.pop('fade')))
PUSH=0.         # how far towards someone else's habits
REACH=.3        # how far from the speed the steps were captured at, metres a second
def pick(takes,g):
    long=[t for t in takes if t['strides']>1] or takes;return long[g.integers(len(long))]
def walk(crowd,tk,x,seed,p=None,push=None):
    """Walk number `seed` of the people in this crowd, on Oakum's body: (positions, info, unbroken strides, whose steps)."""
    push=PUSH if push is None else push;g=np.random.default_rng(seed);N_=crowd.names;p=N_[g.integers(len(N_))] if p is None else p;t=pick(tk[p],g);a=N_.index(p)
    if x is None:return *walker.perform(t),t['strides'],p          # the control: untouched
    b=g.integers(len(N_));own=t['froude']*G_;v=float(np.clip(pick(tk[N_[g.integers(len(N_))]],g)['froude']*G_,.75,1.85));v=float(np.clip(v,own-REACH,own+REACH))
    P,i=walker.like(crowd,t,v,push*(crowd.people[b]-crowd.people[a]),push*(crowd.sides[b]-crowd.sides[a]),**settings(x))
    return P,i,t['strides'],p
G_=np.sqrt(9.81*walker.OAKUM.leg)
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
    def fit(self,X,y):
        from sklearn.linear_model import LogisticRegression
        self.m=X.mean(0);self.s=X.std(0)+1e-3
        r=LogisticRegression(alpha=1/self.C,max_iter=400).fit(np.clip((X-self.m)/self.s,-4,4),y);self.w=r.coef_[0];self.b=r.intercept_[0]
        return self
    def score(self,X):return np.clip((X-self.m)/self.s,-4,4)@self.w+self.b
def auc(a,b):
    """chance that a real one (a) scores above one of ours (b)"""
    return float((a[:,None]>b[None]).mean()+.5*(a[:,None]==b[None]).mean())
class Forest:
    """The other kind of critic: decision trees. It finds links between parts, not only single parts."""
    def fit(self,X,y):
        from sklearn.ensemble import RandomForestClassifier
        self.f=RandomForestClassifier(300,min_samples_leaf=2,max_features=.15,random_state=0).fit(X[:,:-1],y);return self
    def score(self,X):return 3*(self.f.predict_proba(X[:,:-1])[:,1]-.5)
def folds(names,times=2,k=3):
    """[people kept out]: each person is out once in every round of k"""
    out=[]
    for t in range(times):
        q=list(np.random.default_rng(t).permutation(sorted(names)));out+=[q[i::k] for i in range(k)]
    return out
CH_=slice(CHANGE.start-len(FEEL)-1,CHANGE.stop-len(FEEL)-1)
def middle(look,ss,strides):
    """one walk as one row. A single stride played over and over says nothing about change."""
    q=np.nanmedian(look.see(ss),0)
    if strides<2:q[CH_]=np.nan
    return q
def fill(M,rng):
    """what is missing in a row comes from another row of the same side, on both sides alike"""
    M=M.copy();ok=M[np.isfinite(M).all(1)]
    for i in np.flatnonzero(~np.isfinite(M).all(1)):bad=~np.isfinite(M[i]);M[i,bad]=ok[rng.integers(len(ok))][bad]
    return M
def seen(look,on,tk,names,each,seed):
    """real walks of these people, one captured walk a row"""
    out=[]
    for i in range(each*len(names)):
        g=np.random.default_rng(seed+i);p=names[i%len(names)];t=pick(tk[p],g);out.append(middle(look,[s for s in on[p] if s['clip']==t['clip']],t['strides']))
    return np.array(out)

def gap(real,ours):
    """How differently two casts are spread, over every part of a stride. real, ours: [person, part]. A critic alone can be
    beaten by overshooting; this can only be won by being as varied as people are, around the same middle."""
    a,b=np.nanmean(real,0),np.nanmean(ours,0);p,q=np.nanstd(real,0)+.05,np.nanstd(ours,0)+.05
    return float(np.mean(np.minimum(((a-b)/p)**2,9)+.5*np.log(q/p)**2))
ST=None
def _start(s):
    global ST;ST=s
def made(a):
    """one of our walks as a fold's judge sees it: made from the people it learns on, or from the ones kept out"""
    x,f,held,seed,i=a;F=ST['folds'][f];n=F['names'][held]
    P,q,m,p=walk(F['crowd'][held],ST['tk'],x,seed,n[i%len(n)]);ss=judged(P);return middle(F['look'],ss,m) if ss else None
def price(a):
    x,critics,seeds=a;rows=[];h=[];sl=[]
    for i,s in enumerate(seeds):
        f=i%len(ST['folds']);F=ST['folds'][f];n=F['names'][0];P,q,m,p=walk(F['crowd'][0],ST['tk'],x,int(s),n[(i//len(ST['folds']))%len(n)]);ss=judged(P)
        if not ss:return 99.,{}
        r=middle(F['look'],ss,m);r=np.where(np.isfinite(r),r,F['mid']);rows.append(r);sl.append(walker.slide(P,q));h+=[c.score(r[None])[0] for old in critics for c in old[f]]
    d=dict(critic=float(np.mean(np.minimum(h,1.))) if h else 0.,gap=gap(ST['real'],np.array(rows)),slide=float(np.percentile(sl,90)))
    return -d['critic']+3*d['gap']+3*max(0,d['slide']-.05)+.03*float(x@x),d
def learn(a):
    X,y,C,D,look=a;c=Critic(look.judge,look.C).fit(X,y);w=Forest().fit(X,y);return (auc(c.score(C),c.score(D)),auc(w.score(C),w.score(D))),[c,w]
def test(pool,F,x,seed,each=4):
    """[linear, forest] for every fold, and the critics. Chance that a real walk looks more real than ours, on people the critics
    never saw. .5 = can't tell."""
    jobs=[(x,f,h,seed+1000*f+100*h+i,i) for f in range(len(F)) for h in(0,1) for i in range(each*len(F[f]['names'][h]))]
    got={};rng=np.random.default_rng(seed)
    for j,r in zip(jobs,pool.map(made,jobs,chunksize=8)):
        if r is not None:got.setdefault(j[1:3],[]).append(r)
    todo=[]
    for f,q in enumerate(F):
        B,D=(fill(np.array(got[f,h]),rng) for h in(0,1));A,C=q['real'];todo.append((np.vstack([A,B]),np.r_[np.ones(len(A)),np.zeros(len(B))],C,D,q['look']))
    r=list(pool.map(learn,todo));return np.array([q[0] for q in r]),[q[1] for q in r],todo
def prepare(ch,on,tk,out,each=4):
    """per fold: the names, crowds, judge and real walks of the people learnt on [0] and kept out [1]"""
    F=[];rng=np.random.default_rng(5)
    for o in out:
        n=[p for p in on if p not in o],list(o);c=[walker.Crowd({p:ch[p] for p in k}) for k in n];c[1].coef=c[0].coef      # how people change with speed is known from the others only
        look=Critic(Judge({p:on[p] for p in n[0]}));real=[fill(seen(look,on,tk,k,each,900+i),rng) for i,k in enumerate(n)]
        F.append(dict(names=n,crowd=c,look=look,real=real,mid=real[0].mean(0)))
    return F

def climb(pool,x,critics,rng,gens=8,pop=20,size=.12):
    """CMA-ES, all settings together"""
    n=len(x);mu=pop//2;w=np.log(mu+.5)-np.log(np.arange(1,mu+1));w/=w.sum();me=1/(w**2).sum()
    cs=(me+2)/(n+me+5);ds=1+cs+2*max(0,np.sqrt((me-1)/(n+1))-1);cc=(4+me/n)/(n+4+2*me/n);c1=2/((n+1.3)**2+me);cm=min(1-c1,2*(me-2+1/me)/((n+2)**2+me))
    C=np.eye(n);ps=np.zeros(n);pc=np.zeros(n);chi=np.sqrt(n)*(1-1/(4*n))
    seeds=list(rng.integers(1,10**6,36));best=(*pool.map(price,[(x,critics,seeds)]).__next__(),x.copy());first=best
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

LABEL=SCALARS+[a+k for a in('size ','shape ','jerk ','level ') for k in CURVES]+FEEL+['v']
if __name__=='__main__':
    t0=time.time();dev,_=people.split(people.load());st,ch,on,tk=gather(dev);F=prepare(ch,on,tk,folds(on));control=sys.argv[1]=='control'
    rounds=0 if control else int(sys.argv[1]);x=np.zeros(len(KNOBS));log=[];critics=[];rng=np.random.default_rng(11);best=(9.,x);exam=int(rng.integers(10**6))
    if len(sys.argv)>3:q=json.load(open(sys.argv[3]));x=np.array(q['x']);log=q['log']
    with ProcessPoolExecutor(4,initializer=_start,initargs=(dict(folds=F,tk=tk,real=np.vstack([f['real'][0] for f in F])),)) as pool:
        if control:a=test(pool,F,None,1)[0];print('untouched real walks: told apart',a.mean(0).round(3),'error',(a.std(0)/len(a)**.5).round(3))
        for r in range(rounds+1 if not control else 0):
            a,c,todo=test(pool,F,x,exam,6);critics=(critics+[c])[-3:]
            tell=np.mean([[auc(C[:,k],D[:,k]) for k in range(len(LABEL)-1)] for _,_,C,D,_ in todo],0);why=[(LABEL[k],round(float(tell[k]),2)) for k in np.argsort(-abs(tell-.5))[:6]]
            row=dict(round=len(log),told_apart=a.mean(0).round(3).tolist(),error=(a.std(0)/len(a)**.5).round(3).tolist(),why=why,x=[round(float(v),4) for v in x])
            row['kept']=bool(a.mean()<best[0]-.005)                       # a round that tests worse is thrown away, but its critics stay
            if row['kept']:best=(float(a.mean()),x)
            x=best[1]
            if r<rounds:b,e=climb(pool,x,critics,rng);row.update(before=b[1],after=e[1]);x=e[2]
            log.append(row);print(round(time.time()-t0),json.dumps({k:v for k,v in row.items() if k!='x'}),flush=True);json.dump(dict(x=list(map(float,best[1])),told_apart=best[0],log=log),open(sys.argv[2],'w'))
