"""The exam, once: can our walks pass for real ones among people that nothing was ever tuned on?
    python exam.py BEST.json RESULT.json [--rehearse]          (refuses to overwrite a result)
Critics learn on the 18 development people: their captured walks against walks made from them. They are tested on the exam
people: their captured walks against walks made from those same people, moved
up to selfplay.REACH in speed. A second entry also takes on a quarter of someone else's habits.
.5 means a critic can't tell. Beside it, the same people's walks untouched: they must come out near .5, or the
test is broken. These critics have only met walks close to real ones, so they say nothing about a walk that is far off. The plain
judge does: how many walks lie inside the range of 95% of the development people. Oakum's present walk is there as a scale.
--rehearse uses the people of the first exam, which is spent (exam_1_result.json; it also "caught" untouched real people 90% of the
time, since it learnt who was in the cast)."""
import json,os,sys
os.environ.setdefault('OPENBLAS_NUM_THREADS','1')
import numpy as np,oakum,people,selfplay as sp
from concurrent.futures import ProcessPoolExecutor
def run(f,jobs):
    with ProcessPoolExecutor(4) as x:return list(x.map(f,jobs,chunksize=8))
def one(a):
    crowd,tk,x,seed,p,push=a;P,i,m,_=sp.walk(crowd,tk,x,seed,p,push);return sp.judged(P),m
if __name__=='__main__':
    best,out=sys.argv[1:3];dry='--rehearse' in sys.argv;x=np.array(json.load(open(best))['x'])
    if os.path.exists(out):raise SystemExit('the exam has been taken: '+out)
    dev,first=people.split(people.load());rows=None if dry else people.second();who=first if dry else people.load(rows)
    _,ch,on,tk=sp.gather(dev);_,ch2,on2,tk2=sp.gather(who,rows)
    A=sp.walker.Crowd(ch);B=sp.walker.Crowd(ch2);B.coef=A.coef;look=sp.Critic(sp.Judge(on));rng=np.random.default_rng(1);each=6
    def rows_of(crowd,tk,x,names,each,seed,push=0.):
        got=[(ss,m) for ss,m in run(one,[(crowd,tk,x,seed+i,names[i%len(names)],push) for i in range(each*len(names))])];blank=np.full(len(sp.LABEL),np.nan)
        return sp.fill(np.array([sp.middle(look,ss,m) if ss else blank for ss,m in got]),rng),[ss for ss,_ in got if ss]      # a walk with no stride in it is dropped
    n,k=A.names,B.names
    real=sp.fill(sp.seen(look,on2,tk2,k,each,500),rng);copy,_=rows_of(B,tk2,None,k,each,3*10**5);r=dict(people=len(k),walks=each*len(k),people_ids=k);R=sp.seen(look,on,tk,n,each,900)
    for name,push in(('ours',0.),('quarter_mixed',.25)):
        X=np.vstack([sp.fill(R,rng),rows_of(A,tk,x,n,each,10**5,push)[0]]);y=np.r_[np.ones(len(R)),np.zeros(len(X)-len(R))]
        ours,raw=rows_of(B,tk2,x,k,each,2*10**5,push);r[name]={}
        if not push:keep=raw
        for c,m in(('linear',sp.Critic(look.judge).fit(X,y)),('forest',sp.Forest().fit(X,y))):
            s,o=m.score(real).reshape(each,-1),m.score(ours).reshape(each,-1);boot=[sp.auc(s[:,i].ravel(),o[:,i].ravel()) for i in rng.integers(len(k),size=(400,len(k)))]       # people drawn again, not walks
            r[name][c]=dict(told_apart=sp.auc(s.ravel(),o.ravel()),likely=np.percentile(boot,[5,95]).tolist(),untouched=sp.auc(s.ravel(),m.score(copy)))
    lim=np.percentile([np.median([look.judge.both(s) for s in ss],0) for ss in on.values()],95,axis=0)
    q=lambda L:np.array([np.median([look.judge.both(s) for s in ss],0) for ss in L])
    clip=[[s for s in ss if s['clip']==c] for ss in on2.values() for c in dict.fromkeys(s['clip'] for s in ss)]
    for name,v in(('real',q(clip)),('ours',q(keep)),('oakum_now',q([sp.judged(oakum.clip(speed=s)) for s in(154,223)]))):r['judge_'+name]=dict(inside=float((v<=lim).all(1).mean()),middle=np.median(v,0).tolist())
    r['range']=lim.tolist();r['rehearsal']=dry
    json.dump(r,open(out,'w'),indent=1,default=lambda v:v.item());print(json.dumps(r,default=lambda v:v.item(),indent=1))
