"""The exam, once: can our best walk pass for one of 12 people that nothing was ever tuned on?
    python exam.py BEST.json RESULT.json          (refuses to overwrite a result)
1. Judge: made only from the exam people's own steps on Oakum's body. Each of them is judged by the other 11, and our walks by all 12.
2. Critic: a new one, trained on some exam people and some of our walks, tested on the rest.
3. Two critics trained on the 18 development people, tested on the 12: the kind the walker played against, and a forest of
   decision trees, a kind it never met. .5 means a critic can't tell.
--rehearse runs it on the development people, to test this script without opening the exam."""
import json,os,sys
os.environ.setdefault('OPENBLAS_NUM_THREADS','1')
import numpy as np,capture,oakum,people,selfplay as sp,walker
from judge import Judge
from measure import strides
if __name__=='__main__':
    best,out=sys.argv[1:3];dry='--rehearse' in sys.argv
    if os.path.exists(out):raise SystemExit('the exam has been taken: '+out)
    dev,exam=people.split(people.load())
    if dry:k=list(dev);exam={p:dev[p] for p in k[::3]};dev={p:dev[p] for p in k if p not in exam}
    dst,ch,don=sp.gather(dev);st,_,on=sp.gather(exam)
    x=np.array(json.load(open(best))['x']);crowd=walker.Crowd(ch);judge=Judge(on);raw=Judge(st)
    G_=np.sqrt(9.81*walker.OAKUM.leg);speeds=[float(np.clip(np.median([s['scalars']['speed'] for s in ss])*G_,.75,1.85)) for ss in st.values()]
    ours={s:sp.judged(sp.walk(crowd,x,speeds[s%len(speeds)],seed=5000+s)[0]) for s in range(48)};ours={k:v for k,v in ours.items() if v}
    c=np.array(list(judge.crowd(True).values()));lim=np.percentile(c,95,axis=0)
    mid=lambda j,ss:np.median([j.both(s) for s in ss],0)
    w=np.array([mid(judge,ss) for ss in ours.values()]);look=sp.Critic(judge)
    real={p:look.see(ss) for p,ss in on.items()};fake={k:look.see(ss) for k,ss in ours.items()}
    r=dict(people=len(on),walks=len(ours),speeds_mps=speeds,real_middle=np.median(c,0),real_95=lim,ours_middle=np.median(w,0),
        ours_inside=float((w<=lim).all(1).mean()),people_inside=float((c<=lim).all(1).mean()),told_apart=sp.caught(look,real,fake),
        chance_ours_closer=[sp.auc(w[:,k],c[:,k]) for k in(0,1)])
    j2=Judge(don);l2=sp.Critic(j2);sv=[float(np.clip(np.median([s['scalars']['speed'] for s in ss])*G_,.75,1.85)) for ss in dst.values()]
    tr={p:l2.see(s) for p,s in don.items()};tf={s:l2.see(q) for s in range(54) if (q:=sp.judged(sp.walk(crowd,x,sv[s%len(sv)],seed=7000+s)[0]))}
    X=np.concatenate([*tr.values(),*tf.values()]);y=np.concatenate([np.ones(sum(map(len,tr.values()))),np.zeros(sum(map(len,tf.values())))]);g=np.concatenate([[f'r{p}']*len(v) for p,v in tr.items()]+[[f'o{p}']*len(v) for p,v in tf.items()])
    c1=l2.fit(X,y,g);tell=lambda score,o:sp.auc(*(np.array([np.median(score(l2.see(s))) for s in d.values()]) for d in(on,o)))
    from sklearn.ensemble import RandomForestClassifier
    n={k:np.sum(g==k) for k in set(g)};w_=np.array([1/n[k] for k in g]);w_[y==1]/=w_[y==1].sum();w_[y==0]/=w_[y==0].sum();full=lambda X:np.where(np.isnan(X),c1.fill,X)
    f=RandomForestClassifier(600,min_samples_leaf=5,max_features=.2,random_state=0,n_jobs=4).fit(full(X),y,sample_weight=w_*len(n));forest=lambda X:f.predict_proba(full(X))[:,1]
    now={i:q for i,v in enumerate(np.linspace(100,200,24)) if (q:=sp.judged(oakum.clip(speed=v)))}
    r.update(played_critic=tell(c1.score,ours),forest=tell(forest,ours),played_critic_oakum_now=tell(c1.score,now),forest_oakum_now=tell(forest,now))
    for n,v in(('own speed',None),('game speed',223)):
        ss=sp.judged(oakum.clip(speed=v));r['oakum now, '+n]=mid(judge,ss)
    # the same kind of critic against today's walk, varied only by speed, as a scale for the number above
    old={i:look.see(q) for i,q in now.items()};r['told_apart_oakum_now']=sp.caught(look,real,old)
    r['rehearsal']=float(dry);json.dump({k:np.round(np.asarray(v,float),3).tolist() for k,v in r.items()},open(out,'w'),indent=1);print(open(out).read())
