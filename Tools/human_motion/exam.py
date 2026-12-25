"""The exam, once: can our best walk pass for one of 12 people that nothing was ever tuned on?
    python exam.py BEST.json RESULT.json          (refuses to overwrite a result)
1. Judge: made only from the exam people's own steps on Oakum's body. Each of them is judged by the other 11, and our walks by all 12.
2. Critic: a new one, trained on some exam people and some of our walks, tested on the rest."""
import json,os,sys
os.environ.setdefault('OPENBLAS_NUM_THREADS','1')
import numpy as np,capture,oakum,people,selfplay as sp,walker
from judge import Judge
from measure import strides
if __name__=='__main__':
    best,out=sys.argv[1:3]
    if os.path.exists(out):raise SystemExit('the exam has been taken: '+out)
    dev,exam=people.split(people.load());_,ch,_=sp.gather(dev);st,_,on=sp.gather(exam)
    x=np.array(json.load(open(best))['x']);crowd=walker.Crowd(ch);judge=Judge(on);raw=Judge(st)
    G_=np.sqrt(9.81*walker.OAKUM.leg);speeds=[float(np.clip(np.median([s['scalars']['speed'] for s in ss])*G_,.75,1.85)) for ss in st.values()]
    ours={s:sp.judged(sp.walk(crowd,x,speeds[s%len(speeds)],seed=5000+s)[0]) for s in range(48)};ours={k:v for k,v in ours.items() if v}
    c=np.array(list(judge.crowd(True).values()));lim=np.percentile(c,95,axis=0)
    mid=lambda j,ss:np.median([j.both(s) for s in ss],0)
    w=np.array([mid(judge,ss) for ss in ours.values()]);look=sp.Critic(judge)
    real={p:look.see(ss) for p,ss in on.items()};fake={k:look.see(ss) for k,ss in ours.items()}
    r=dict(people=len(on),walks=len(ours),real_middle=np.median(c,0),real_95=lim,ours_middle=np.median(w,0),
        ours_inside=float((w<=lim).all(1).mean()),people_inside=float((c<=lim).all(1).mean()),told_apart=sp.caught(look,real,fake),
        chance_ours_closer=[sp.auc(w[:,k],c[:,k]) for k in(0,1)])
    for n,v in(('own speed',None),('game speed',223)):
        ss=sp.judged(oakum.clip(speed=v));r['oakum now, '+n]=mid(judge,ss)
    # the same kind of critic against today's walk, varied only by speed, as a scale for the number above
    old={i:look.see(sp.judged(oakum.clip(speed=v))) for i,v in enumerate(np.linspace(100,200,24))};r['told_apart_oakum_now']=sp.caught(look,real,old)
    json.dump({k:np.round(v,3).tolist() for k,v in r.items()},open(out,'w'),indent=1);print(open(out).read())
