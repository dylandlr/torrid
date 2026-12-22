"""Offline model of UTidePhysics for tuning Config/TidePhysics.json without Unreal.

A line-for-line port of UTidePhysics::Simulate and SelfTest (Source/Torrid/TidePhysics.cpp):
mount springs, boiler and safety valve, exhaust timing, vent, burst and drip emission,
puff budgets and lifetimes. It leaves out puff positions, wind and sound, which the
pass criteria do not read. The C++ -PhysicsCheck stays authoritative: change both together.

python -B Tools/physics_model.py [Config/TidePhysics.json]
"""
import json
import math
import random
import sys
from pathlib import Path

TAU = 2 * math.pi
SUB = 1 / 240
G = 9.81
PUFF = 96
DRIP = 40


def clamp(x, a, b):
    return max(a, min(b, x))


def clamp(x,a,b): return max(a,min(b,x))
def run(P, rate, seed):
    rnd=random.Random(seed)
    m=P['mount']; b=P['boiler']
    K,C,Lim,Bob=m['stiffness'],m['damping'],m['limit'],m['bob']
    Fi,Id,Lk,Ld,BA,BT,Bu,Am=(b[k] for k in ('firing','idle','leak','load','burstAt','burstTo','burst','ambient'))
    ports=[dict(kind=q['kind'],rate=q.get('rate',4.),life=q.get('life',1.6),sync=q.get('sync',-1.),acc=0.,last=-1.,fire=-10.) for q in P['ports']]
    S=dict(pitch=0.,roll=0.,pr=0.,rr=0.,bob=0.,br=0.,p=BT*.55,temp=.3,valve=False,sec=0.,pend=0.,bursts=0,strokes=0,drips=0,crank=0.)
    puffs=[]  # [age,life,kind]
    dt=1/rate; frames=round(240*rate); mx=dict(pitch=0,roll=0,pmax=0,pmin=1e9,puffs=0)
    pulse_ports=any(q['kind']=='exhaust' and q['sync']<0 for q in ports)
    def emit(port,n,drop):
        have=sum(1 for x in puffs if (x[2]==1)==drop); bud=DRIP if drop else PUFF
        for _ in range(n):
            if have>=bud:
                cand=[(x[0]/x[1],i) for i,x in enumerate(puffs) if (x[2]==1)==drop]
                if not cand: return
                puffs.pop(max(cand)[1]); have-=1
            puffs.append([0.,port['life']*rnd.uniform(.8,1.25),1 if drop else 0]); have+=1
    for F in range(frames):
        T=F*dt; cyc=math.fmod(T,19.)
        work=1. if 6<cyc<11 else 0.
        mot=1.1 if cyc<6 else (-1.1 if 11<cyc<17 else 0.)
        S['crank']+=dt*(.9+2*abs(mot))
        ax=2.6 if cyc<.4 else (-2.6 if 5.6<cyc<6 else 0.); ay=1.8 if 13<cyc<13.5 else 0.; az=.9 if F%97==0 else 0.
        if pulse_ports and F%int(rate*.45)==0: S['pend']=1.
        # simulate
        S['sec']+=dt; steps=max(1,math.ceil(dt/SUB)); h=dt/steps; L=math.radians(Lim)
        pr,rr=math.radians(S['pitch']),math.radians(S['roll']); prr,rrr=math.radians(S['pr']),math.radians(S['rr'])
        opened=False; strokes=0; vented=0.
        pt=-clamp(ax/G,-.6,.6); rt=clamp(ay/G,-.6,.6); heave=-clamp(az/G,-1,1)*Bob*2; lean=.35*L*work; trem=min(1,abs(mot))*.004
        for i in range(steps):
            t=S['sec']-dt+h*(i+1); sh=trem*math.sin(t*23.1)*math.cos(t*7.3)
            def spring(x,v,tg):
                v+=h*(K*(tg-x)-C*v); x+=h*v
                if x>L: x=L; v=min(v,0)*.5
                if x<-L: x=-L; v=max(v,0)*.5
                return x,v
            pr,prr=spring(pr,prr,pt*L*2.2+lean+sh); rr,rrr=spring(rr,rrr,rt*L*2.2+sh*.6)
            S['br']+=h*(K*1.6*(heave-S['bob'])-C*1.3*S['br']); S['bob']+=h*S['br']; S['bob']=clamp(S['bob'],-Bob*3,Bob*3)
            gain=(Id+Fi*work)*max(0.,1-S['p']/(BA*2.5)); flow=Lk*S['p']
            if S['valve']:
                flow+=(BA-BT)/.55
                if S['p']<=BT: S['valve']=False
            S['p']=clamp(S['p']+h*(gain-flow),0,BA*1.2); vented+=h*flow
            if not S['valve'] and S['p']>=BA:
                S['valve']=True; opened=True; S['bursts']+=1; prr+=Bu*.9*L; S['br']+=Bu*Bob*9
            S['temp']=clamp(S['temp']+h*((clamp(S['p']/BA,0,1)*(.55+.45*work)-S['temp'])*.07),0,1)
        S['pitch'],S['roll'],S['pr'],S['rr']=map(math.degrees,(pr,rr,prr,rrr))
        phase=math.fmod(math.fmod(S['crank']/TAU,1)+1,1); head=clamp(S['p']/BA,0,1); cond=Am*(1-S['temp'])*math.sqrt(head)
        pn=S['pend']; S['pend']=0.
        for q in ports:
            k=q['kind']
            if k=='vent':
                q['acc']+=dt*q['rate']*head**.7*(2.5 if S['valve'] else 1)
                n=math.floor(q['acc'])
                if n>0: emit(q,n,False); q['acc']-=n
            elif k=='exhaust':
                fire=False
                if q['sync']>=0:
                    if q['last']>=0:
                        A,B,Sy=q['last'],phase,q['sync']; fire=(Sy>A and Sy<=B) if B>=A else (Sy>A or Sy<=B)
                    q['last']=phase
                if pn>0: fire=True
                if fire and S['sec']-q['fire']>.07:
                    q['fire']=S['sec']; st=(pn if pn>0 else 1)*(.35+.65*head)
                    S['p']=max(0.,S['p']-Ld*(.5+.5*head)); strokes+=1
                    emit(q,max(1,round(q['rate']*st)),False)
            elif k=='burst':
                if opened: emit(q,max(1,round(q['rate'])),False)
            elif k=='drip':
                q['acc']+=dt*q['rate']*cond; n=math.floor(q['acc'])
                if n>0: emit(q,n,True); q['acc']-=n; S['drips']+=n
        S['strokes']+=strokes
        for x in list(puffs):
            x[0]+=dt
            if x[0]>=x[1]: puffs.remove(x)
        mx['pitch']=max(mx['pitch'],abs(S['pitch'])); mx['roll']=max(mx['roll'],abs(S['roll']))
        mx['pmax']=max(mx['pmax'],S['p']); mx['pmin']=min(mx['pmin'],S['p']); mx['puffs']=max(mx['puffs'],len(puffs))
        ok=all(math.isfinite(v) for v in (S['pitch'],S['roll'],S['p'],S['temp'],S['bob'])) and abs(S['pitch'])<=Lim*1.5+1e-6 and abs(S['roll'])<=Lim*1.5+1e-6 and 0<=S['p']<=BA*1.25 and len(puffs)<=PUFF+DRIP
        if not ok: return False,f"unhealthy frame {F} {S}"
    fails=[]
    if S['bursts']<1: fails.append(f"never opened valve (max {mx['pmax']:.2f} of {BA})")
    if mx['pitch']<.05: fails.append('mount never moved')
    if abs(S['pitch'])>Lim*.5 and mot==0: fails.append('did not settle')
    if any(q['kind']!='drip' for q in ports) and mx['puffs']<1: fails.append('made no steam')
    return not fails, f"{P['model']:14s} {rate:>3} Hz pitch<={mx['pitch']:.2f} roll<={mx['roll']:.2f} pressure {mx['pmin']:.2f}..{mx['pmax']:.2f} bursts={S['bursts']} strokes={S['strokes']} drips={S['drips']} puffs<={mx['puffs']} {'; '.join(fails)}"


def self_test(path):
    data = json.loads(Path(path).read_text())
    passed = True
    for index, profile in enumerate(data['profiles']):
        for rate in (30, 60, 144):
            ok, message = run(profile, rate, 17 + index)
            passed &= ok
            print('ok  ' if ok else 'FAIL', message)
    print('PASS' if passed else 'FAIL')
    return passed


if __name__ == '__main__':
    default = Path(__file__).resolve().parents[1] / 'Config/TidePhysics.json'
    sys.exit(0 if self_test(sys.argv[1] if len(sys.argv) > 1 else default) else 1)
