"""Check HarbourLife.cpp against the actual shore, crew and utility geometry."""
import json, re, math
from pathlib import Path
import numpy as np
from itertools import pairwise,product

ROOT=Path(__file__).resolve().parents[1]
class Visit:
    def __init__(self,vals):
        self.i,self.start,self.island=map(int,vals[:3])
        self.e,self.n,self.yaw=map(float,vals[3:6])
        self.partner=int(vals[6])
        self.task=vals[7]
        self.centre=np.array([214.+52*(self.island%2),34.-34*(self.island//2)])
        self.point=self.centre+(self.e,self.n)
        self.door=self.centre+(self.e,math.copysign(1.24,self.n)) if abs(self.e)>1.6 and abs(self.n)>1.6 else self.point

def path(a,b):
    points=[a.point]
    def add(pt):
        if np.linalg.norm(pt-points[-1])>.001:points.append(pt)
    def street(end):
        start=points[-1]
        delta=end-start
        n=np.linalg.norm(delta)
        if n>8:
            k=int(abs(delta[1])>abs(delta[0]))
            u=math.copysign(1,delta[k])
            pt=start.copy()
            pt[k]+=u*2
            pt[1-k]=a.centre[1-k]+(u if k else -u)*1.05
            add(pt)
            pt=pt.copy()
            pt[k]=end[k]-u*2
            add(pt)
        add(end)
    if a.island!=b.island:
        add(a.door)
        if a.island%2!=b.island%2 and a.island//2!=b.island//2:
            add(a.centre)
            turn=np.array([a.centre[0],b.centre[1]])
            street(turn)
            add(b.centre)
        else:
            axis=0 if a.island%2==b.island%2 else 1
            if abs(a.door[axis]-a.centre[axis])>1.6:add(a.centre)
            street(b.door if abs(b.door[axis]-b.centre[axis])<=1.6 else b.centre)
        add(b.door)
    elif (max(abs(a.n),abs(b.n))>1.6 and max(abs(a.e),abs(b.e))>1.6 and abs(a.e-b.e)>.05):
        add(a.door)
        if abs(a.e)<=1.6 or abs(b.e)<=1.6:add(a.centre)
        add(b.door)
    add(b.point)
    return np.array(points)

def verify(order='Watch'):
    code=(ROOT/'Source/Torrid/HarbourLife.cpp').read_text(encoding='utf8').replace('\r','')
    def block(name):
        text=code.split("FVisit "+name+"[] =",1)[1].split("};",1)[0]
        matches=re.findall(r'\{(\d+,[^{}]*?TEXT\("[^"\n]*"\))\}',text)
        return [Visit(row.split(',')[:7]+[row.split('"')[1]]) for row in matches]
    base=block('Watch')
    assert len(base)==146
    entries=[[a for a in base if a.i==i] for i in range(22)]
    if order!='Watch':
        changes=block(order)
        assert len(changes)==8
        for i,alt in enumerate(changes):
            assert i==alt.i
            k,=[k for k,r in enumerate(entries[i]) if r.start==alt.start]
            entries[i][k]=alt
    rounds=json.loads((ROOT/'Content/Models/Rounds.json').read_text())['rounds']
    raw=json.loads((ROOT/'Content/Models/Streets.json').read_text())
    survey=next(p for p in raw['passages'] if p['id']=='loft99_1')
    boxes=np.array(survey['walls'])
    low=boxes[:,:2]-.39
    high=boxes[:,2:]+.39
    fails=[]
    duration=360
    distance=0
    span=set()
    for i,route in enumerate(entries):
        assert len(route)>=4,(i,len(route))
        assert all(b.start>a.start for a,b in pairwise(route))
        speed=rounds[i]['speed']*.01
        for a,b in zip(route,route[1:]+route[:1]):
            if a.island!=b.island:span.add((a.island,b.island))
            a.path=path(a,b)
            assert len(a.path)>1,(i,a.task)
            a.dist=np.cumsum([0]+[np.linalg.norm(q-p) for p,q in pairwise(a.path)])
            dist=a.dist[-1]
            distance+=dist
            a.ease=min(.78,.4*dist/speed)
            a.run=dist/speed+a.ease
            a.wait=(b.start-a.start)%duration-a.run
            a.speed=speed
            if a.wait < 3.2:
                fails.append(f'{i:02} t{a.start:03} {a.task} short hold {a.wait:.2f}, next {b.start}, distance {dist:.2f}')
            for first,last in pairwise(a.path):
                d=last-first
                blocked=np.ones(len(low),dtype=bool)
                start=np.zeros(len(low))
                end=np.ones(len(low))
                for k in [0,1]:
                    if abs(d[k])<1e-9:
                        blocked&=(low[:,k]<first[k])&(high[:,k]>first[k])
                    else:
                        t0=(low[:,k]-first[k])/d[k]
                        t1=(high[:,k]-first[k])/d[k]
                        start=np.maximum(start,np.minimum(t0,t1))
                        end=np.minimum(end,np.maximum(t0,t1))
                idx=np.nonzero(blocked&(start<end))[0]
                if idx.size:fails.append(f'{i:02} t{a.start:03} {a.task} collision {first} {last} with {boxes[idx[0]]}')
    social=set()
    for i,route in enumerate(entries):
        for a in route:
            if a.partner<0:continue
            mates=[b for b in entries[a.partner] if b.partner==i and abs(b.start-a.start)<8]
            if len(mates)!=1:
                fails.append(f'{i} at {a.start}: missed meeting');continue
            b=mates[0]
            delta=b.point-a.point
            face=np.array([math.sin(math.radians(a.yaw)),math.cos(math.radians(a.yaw))])
            overlap=min(a.start+a.wait,b.start+b.wait)-max(a.start,b.start)
            if not(1.15<np.linalg.norm(delta)<2.0 and face@delta>1.1 and overlap>4):
                fails.append(f'{i} t{a.start}: appointment {a.partner} offset {delta} yaw {a.yaw} overlap {overlap:.1f}')
            social.add(tuple(sorted((i,a.partner))))
    assert not fails,'\n'.join(fails)
    assert len(social)==17 and len(span)==19
    print('PASS',sum(map(len,entries)),'harbour stops in',len(entries),'routes,',round(distance,2),'metres,',len(social),'paired meetings,',len(span),'distinct interdistrict trips.')
    return entries



def simulate(entries,fps=30):
    # Reuse the public ward steering and contact utilities, but use the
    # island watch's saved shared clock and four contact iterations.
    import test_rounds as physics
    raw=json.loads((ROOT/'Content/Models/Streets.json').read_text())
    survey=next(p for p in raw['passages'] if p['id']=='loft99_1')
    bounds=(np.array(survey['walls'])[:,[1,0,3,2]]*100+[-36.,-36.,36.,36.]).T
    visitor=np.array(survey['spawn'][:2])[::-1]*100
    frames=360*fps
    dt=np.float32(1/fps)
    now=np.float32(0)
    times=np.empty(frames)
    for j in range(frames):
        now=(now+dt)%np.float32(360.)
        times[j]=float(now)
    base=np.full((frames,len(entries),2),np.nan)
    yaw=np.full(base.shape[:2],np.nan)
    busy=np.zeros(yaw.shape,dtype=bool)
    for i,route in enumerate(entries):
        for k,a in enumerate(route):
            old=route[k-1]
            t=(times-a.start)%360.
            leg=dict(xy=a.path[:,::-1]*100,dist=a.dist*100)
            prev=dict(xy=old.path[:,::-1]*100,dist=old.dist*100)
            at=t<a.wait
            facing=physics.turn(physics.heading(prev,prev['dist'][-1]),math.radians(a.yaw),physics.smooth(0,.61,t[at]))
            yaw[at,i]=physics.turn(facing,physics.heading(leg,0.),1.-physics.smooth(0,.53,a.wait-t[at]))
            base[at,i]=leg['xy'][0]
            busy[at,i]=True
            move=(t>=a.wait)&(t<a.wait+a.run)
            u=t[move]-a.wait
            tail=a.run-u
            d=100*np.where(u<a.ease,.5*a.speed*u*u/a.ease,
                 np.where(tail<a.ease,a.dist[-1]-.5*a.speed*tail*tail/a.ease,a.speed*(u-.5*a.ease)))
            yaw[move,i]=physics.heading(leg,d)
            base[move,i]=physics.along(leg,d)
    assert np.isfinite(base).all() and np.isfinite(yaw).all()
    # All six are within a clear straight walk from their own pier for
    # the opening of each watch, including the WaterTour run.
    assert busy[:20*fps,:6].all()
    if entries[0][1].task=='Counting crates bound for market':
        assert busy[:25*fps,:6].all()
    first,second=np.triu_indices(len(entries),1)
    original=physics.VISITOR
    try:
        physics.VISITOR=visitor
        wants,pairs,near=physics.desired_offsets(base,yaw,first,second)
    finally:
        physics.VISITOR=original
    shift=np.zeros_like(base[0])
    crowd=np.empty_like(base)
    for f in range(frames):
        d=wants[f]-shift
        shift+=d*np.minimum(1.,(152./fps)/np.maximum(1.e-10,np.linalg.norm(d,axis=1)))[:,None]
        for i in np.flatnonzero((abs(shift)>.0001).any(axis=1)):
            shift[i]=physics.avoid_walls(base[f,i],shift[i],bounds)
        if near[f] or f in pairs:
            for _ in range(2):
                physics.separate(base[f],shift,bounds,pairs.get(f,[]),visitor if near[f] else None)
        crowd[f]=base[f]+shift
    displaced=crowd[(abs(crowd-base)>.0001).any(axis=2)]
    for x,y,u,v in bounds.T:
        hits=(displaced[:,0]>x)&(displaced[:,1]>y)&(displaced[:,0]<u)&(displaced[:,1]<v)
        assert not hits.any(),displaced[hits][0]
    closest=min((np.linalg.norm(crowd[:,i]-crowd[:,j],axis=1).min(),i,j) for i,j in zip(first,second))
    assert closest[0]>=49.99,closest
    print(f'PASS {frames} frames at {fps} Hz. {len(displaced)} sidesteps. Closest pair {int(closest[1])} and {int(closest[2])} at {closest[0]:.2f} cm.')


def parked(fps=30):
    from test_rounds import smooth
    def roll(fore,sign,speed):
        # One walker crossing a stopped cab at right angles. The integration
        # is expressed in the local cab frame, so the reverse heading and
        # port/starboard approaches use exactly the same capsule.
        dt=1/fps
        shift=np.zeros(2)
        minimum=1e6
        furthest=0
        prior=None
        for step in range(round(1440*fps/speed)):
            side=sign*(720.-step*speed*dt)
            point=np.array([fore,side])
            x,y=point+shift
            wanted=np.zeros(2)
            hand=-1. if y<0 else 1.
            if point@point<680.**2:
                yieldto=1.-smooth(278.,625.,abs(fore))
                if hand*side< -3 and abs(y)<225 and abs(x)<352:
                    end=-1 if x<0 else 1
                    around=smooth(213.,313.,abs(x))
                    wanted=np.array([end*316.-fore,(hand*160.-side)*(1.-around)])
                elif abs(side)<176 and yieldto>0 and abs(x)<605:
                    wanted[1]=hand*max(0.,157.-hand*side)*yieldto
            delta=wanted-shift
            shift+=delta*min(1.,195*dt/max(1e-10,np.linalg.norm(delta)))
            loc=point+shift
            x,y=loc
            sep=np.array([x-min(141.,max(-141.,x)),y])
            d=np.linalg.norm(sep)
            if d<154:
                if d<.0001:
                    sep=np.array([0.,1.])
                    d=1.
                shift+=sep*(155.-d)/d
                loc=point+shift
                x,y=loc
            nearest=math.hypot(x-min(141.,max(-141.,x)),y)
            minimum=min(minimum,nearest)
            if prior is not None:
                furthest=max(furthest,np.linalg.norm(loc-prior)*fps)
            prior=loc
        assert minimum>=153.99,(fore,sign,minimum)
        assert np.linalg.norm(shift)<1.,(fore,sign,speed,shift)
        assert furthest<360.,(fore,sign,speed,furthest)
    for fore in [-300,-275,-212,-125,-2,0,115,245,310]:
        for sign in [-1,1]:
            for speed in [91.,118.,144.]:roll(float(fore),sign,speed)
    print('PASS 54 parked vehicle crossing cases at',fps,'Hz.')

def check_appointments(schedules):
    # An individual owner's destination changes independently of the
    # other five. A mixed decision must not cancel a planned meeting.
    combinations=0
    for owners in product(range(3),repeat=6):
        for duet in (False,True):
            crew=2 if duet else int(owners[5]!=0)
            states=owners+(crew,crew)+(0,)*14
            roster=[schedules[state][i] for i,state in enumerate(states)]
            appointments=0
            for i,route in enumerate(roster):
                for a in route:
                    if a.partner<=i:continue
                    appointments+=1
                    b,=[v for v in roster[a.partner] if v.partner==i and abs(v.start-a.start)<8]
                    common=min(a.start+a.wait,b.start+b.wait)-max(a.start,b.start)
                    assert common>=4.,(owners,duet,a.i,a.partner,common)
                    assert np.linalg.norm(a.point-b.point)<2.,(owners,duet,a.i,a.partner)
            assert appointments==17+int(duet)
            combinations+=1
    print('PASS',combinations,'mixed verdicts and duet states retain every appointment.')

def test_routines(rates=(30,)):
    for fps in rates:parked(fps)
    schedules=[]
    for variation in ('Watch','Day','Night'):
        print(variation,flush=True)
        entries=verify(variation)
        schedules.append(entries)
        for rate in rates:
            simulate(entries,rate)
    check_appointments(schedules)

if __name__=='__main__':
    import sys
    test_routines((17,24,30,60,120) if '--stress' in sys.argv else (30,))
