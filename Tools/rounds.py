"""Author civilian rounds, then bake their obstacle-free splines for Unreal.
Blender XY in metres, with the Exchange lift at (0,-47). No changes to collision.
"""
from pathlib import Path
import math, json, sys
import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra
from scipy.ndimage import distance_transform_edt

ROOT=Path(__file__).resolve().parents[1]
path=ROOT/'Content/Models'
city=json.loads((path/'Streets.json').read_text(encoding='utf-8-sig'))
boxes=np.array(city['walls'])
jobs=city['homes']

def desk(i,action,wait=16,side=1):
    a,b,_=jobs[i]['focus']
    back=1 if jobs[i]['door'][1]<b else -1
    dx=(1.11 if i==17 else 1.65)*side
    dy=-back*(1.03 if i in (1,3,7,10,13,14,15,16,17) or side<0 and i in (2,9) else .18)
    return (a+dx,b+dy,math.degrees(math.atan2(-dx,-dy)),wait,action,i)
def post(x,y,head,wait,action):
    return x,y,head,wait,action,-1

# Each line is an individual rather than a random population archetype.
# Start the two coach agents near one another so a new arrival meets the post.
rounds=[
 ('Tovan',118,1.02,0,'Taking the bell tally',[
    post(-1.03,-44.5,0,1.8,'Listening at the ferry steps'),
    desk(6,'Counting the founders’ bells',19),
    post(-2.25,-7.05,84,9,'Taking the time under the great bell'),
    desk(8,'Comparing the sale and ward clocks',12,-1)]),
 ('Della',144,.97,2,'Keeping the paper sunset flat',[
    post(1.03,-30,2,3,'Checking the parcel tie on Fare Street'),
    desk(0,'Delivering a sunset to the linen cupboard',19),
    desk(1,'Waiting for the night medicines',15,-1),
    post(-2.3,2.75,101,6,'Asking after the dyers on Shuttle Row'),
    desk(11,'Collecting the ward sheets',18,-1)]),
 ('Ossa',114,1.05,0,'Taking sheets to the copper',[
    post(-1.93,-22,33,1.3,'Shaking out the ferry linen'),
    (29.35,-7.47,90,22,'Checking the river marks in the cloth',11),
    (10.04,7.38,-83.46,14,'Comparing the dye against a clean hem',9),
    post(2.69,-25.15,-132,8,'Waiting for the ferry load')]),
 ('Bero',107,.94,9,'Checking the shadow of the hour',[
    post(1.9,-29,3,2,'Timing the shadow at Fare Street'),
    desk(8,'Setting the municipal clocks',25),
    desk(7,'Testing an apprentice’s escapement',13),
    post(-3.02,1.4,70,11,'Counting the beats above Shuttle Row')]),
 ('Kelm',103,1,0,'Weighing copper by hand',[
    post(-2.49,-17,82,21,'Checking a copper sample on Bell Street'),
    desk(6,'Grading the new copper',27,-1),
    post(-3.45,-12.8,51,11,'Cooling a casting in the arcade'),
    desk(16,'Tendering a day’s copper at the bank',17)]),
 ('Anet',126,.97,2,'Carrying the spelling slate',[
    post(-31.97,-31.18,90,2,'Calling the roll on Fare Street'),
    desk(12,'Copying the river alphabet',15),
    desk(10,'Teaching letters by the dozen',26),
    desk(17,'Reading the petition names aloud',14)]),
 ('Ludo',118,1.04,4,'Looking for a return fare',[
    post(-29,-33.36,81,1.5,'Taking bookings by the ferry'),
    desk(14,'Checking the list of afternoon fares',19),
    desk(13,'Balancing the ferry slips',21,-1),
    post(-2.53,-39.02,158,9,'Calling a crossing by the steps')]),
 ('Viri',122,1,5,'Taking a colour sample across the ward',[
    post(-33,-1.17,90,1.5,'Inspecting the blue on Shuttle Row'),
    desk(9,'Testing the indigo shuttle',26),
    desk(11,'Checking the rinse on a dyed hem',12,1),
    post(-1.84,-1,-90,7,'Offering swatches on Shuttle Row')]),
 ('Bessa',105,.98,2,'Delivering the thread order',[
    post(-34,1.31,93,2,'Measuring thread on Shuttle Row'),
    desk(7,'Checking an order for winding cord',16,-1),
    desk(10,'Measuring a pupil’s first length',18,-1),
    post(4.17,2.74,155,10,'Offering the last spools at the crossing')]),
 ('Yan',101,1.01,1,'Examining the glass against the sky',[
    post(-31,30.75,93,1.6,'Polishing a lens on Hospital Reach'),
    desk(2,'Checking the glass over the names',19),
    desk(4,'Inspecting a graft through a hand lens',21),
    post(-19.52,34.1,175,7,'Testing the light on Splint Lane')]),
 ('Rem',118,.96,3,'Practising the turn with a bed',[
    post(-33,33.17,90,2,'Counting paces on Hospital Reach'),
    desk(0,'Checking the clearance between beds',17,-1),
    desk(5,'Checking the meal list for the ward',16),
    post(-3.2,33.44,-74,8,'Rehearsing the turn on Hospital Reach')]),
 ('Tess',127,.99,2,'Taking the birth register to the ward',[
    post(-19.5,-39,0,1.4,'Checking the names on Linn Lane'),
    desk(1,'Counting the midwives’ supplies',19),
    desk(15,'Making a second entry for the twins',31,-1),
    post(-19.5,-9.63,43,12,'Resting on Pin Alley')]),
 ('Aren',108,1.07,2,'Testing the lamps along the route',[
    post(19.5,-40,-8,3,'Examining the lamp on Notary’s Cut'),
    desk(3,'Inspecting the lamp over the seeds',20),
    post(2.67,29.91,-126,13,'Looking for the daylight lamp'),
    desk(5,'Trimming the kitchen wick',14,-1)]),
 ('Leni',114,1.03,0,'Taking the latest mail to the ferry',[
    post(2.39,-35.71,-156,43,'Taking the last mail on Bell Street'),
    desk(13,'Stamping the last coach slips',24),
    post(-1.63,-41.03,52,9,'Calling the coaches at the ferry steps'),
    desk(15,'Checking the appeals against the register',17)]),
 ('Marit',99,.96,0,'Carrying the unfinished cuffs',[
    post(2.44,-37.05,-21,18,'Fitting a coat by the coach stand'),
    desk(16,'Counting the relief coats',21,-1),
    desk(4,'Fitting the orchard workers’ gloves',14,-1),
    post(2.89,-28.55,149,10,'Taking a last measure on Fare Street')]),
 ('Osric',91,1.03,0,'Comparing the tickets with the roll',[
    post(2.36,22.5,-88,32,'Questioning passers-by on Bell Street'),
    desk(3,'Checking the missing seed entry',16,-1),
    desk(17,'Reading the unnamed tickets',19,-1),
    post(-1.94,13.86,90,13,'Listening for the bell on Bell Street')]),
 # The next six meet at the opposite end of their district's lane. Their
 # stations are off the central approach to each readable, including the
 # counters already shared by a pair of attendants on the first shift.
 ('Nessa',104,.98,5.8,'Carrying stoppered bottles to the ward',[
    post(-19.43,31.11,94,8,'Counting the blue bottles by Splint Lane'),
    (-10.56,25.36,-154.65,28,'Measuring a night dose by the window',1),
    (13.42,24.79,-149.53,19,'Comparing the orchard bark with a cutting',4),
    post(-6.52,33.14,-58,9,'Holding the tincture up to the light'),
    (-13.4,39.28,45,23,'Leaving the marked bottles on the ward',0)]),
 ('Pavi',131,1.03,4.6,'Picking out pears for the kitchen',[
    post(19.43,33.55,-75,7,'Counting the harvest on Pollen Cut'),
    (28.2,38.57,-25.35,22,'Setting aside fruit for seed',3),
    post(8.41,32.91,15,11,'Sorting windfalls beside the trees'),
    (10.82,24.21,124.99,18,'Checking the new grafts against the fruit',4),
    (25.16,25.27,149.53,25,'Dividing the pears for supper',5)]),
 ('Corin',109,1.04,6.3,'Listening for a fault in the brass',[
    post(-16.36,-1.16,48,8,'Comparing two tuning forks on Pin Alley'),
    (-13.64,6.96,30.47,27,'Taking the note of the cooled casting',6),
    (-13.43,-6.36,149.53,16,'Matching the chime to the inspection clock',8),
    post(-19.46,2.96,174,11,'Letting the lower note die away'),
    (-28.4,10.32,135,21,'Showing an apprentice how a true fork rings',7)]),
 ('Elva',126,.95,18,'Carrying a set of carved print blocks',[
    post(16.19,1.23,-86,10,'Laying out a repeat on Shuttle Row'),
    (10.22,10.17,149.53,25,'Matching the cut block to the dye',9),
    (25.,9.02,90,16,'Printing a practice sheet for the school',10),
    post(19.52,-4.83,142,12,'Checking the edges of the wet pattern'),
    (25.19,-6.6,149.53,19,'Examining a block after the rinse',11)]),
 ('Rusk',94,1.01,8.8,'Mending a net for the next crossing',[
    post(-7.17,-33.09,-95,11,'Tying a loop of cord on Fare Street'),
    (-14.26,-24.4,66.04,24,'Splicing reeds into the float line',12),
    post(-19.64,-35.77,-125,14,'Testing a new knot on Linn Lane'),
    (-28.59,-38.62,149.53,26,'Showing the pilots the repaired net',14),
    (-13.2,-38.75,150.26,18,'Checking the fare against a length of cord',13)]),
 ('Sela',115,1.026,1,'Checking the weight of a salt sample',[
    post(7.58,-30.84,-104,9,'Levelling the balance on Fare Street'),
    (24.49,-23.12,90,22,'Comparing the weights to the registry mark',15),
    (10.7,-38.63,154.65,19,'Measuring a relief ration',16),
    post(19.48,-33.61,-165,10,'Testing the pans in the open air'),
    (25.72,-38.92,150.69,24,'Weighing the salt left for petitioners',17)])
]

def clear(p,q,margin=.417):
    # Slab intersection, treating parallel segments analytically.
    a=np.array(p);d=np.array(q)-a
    lo=boxes[:,:2]-margin
    hi=boxes[:,2:]+margin
    both=(lo<np.maximum(p,q))&(hi>np.minimum(p,q))
    ix=both.all(1)
    if not ix.any():return True
    d=np.where(abs(d)<1.e-10,1.e-10,d)
    l=(lo[ix]-a)/d;h=(hi[ix]-a)/d
    return not (np.minimum(l,h).max(1)<np.maximum(l,h).min(1)).any()

def streets():
    # Extra clearance in the cost field favours open pavement over tight corners.
    Y,X=np.mgrid[-48:48.01:.20,-38:38.01:.20]
    points=np.stack([X,Y],axis=2)
    open_=np.ones(X.shape,bool)
    for x1,y1,x2,y2 in boxes:
        open_[np.ix_((Y[:,0]>=y1-.5)&(Y[:,0]<=y2+.5),
                     (X[0]>=x1-.5)&(X[0]<=x2+.5))]=False
    cost=1.+.87*np.exp(-distance_transform_edt(open_)*.21)
    rows=[];cols=[];weights=[]
    grid=np.arange(X.size).reshape(X.shape)
    for dx,dy in [(0,1),(1,0),(1,1),(-1,1)]:
        j,i=np.where(open_&np.roll(open_,(-dy,-dx),(0,1)))
        valid=(i+dx>=0)&(i+dx<X.shape[1])&(j+dy<Y.shape[0])
        j=j[valid];i=i[valid]
        a=grid[j,i];b=grid[j+dy,i+dx]
        rows.extend([a,b]);cols.extend([b,a])
        w=(cost[j,i]+cost[j+dy,i+dx])*math.hypot(dx,dy)*.5
        weights.extend([w,w])
    graph=csr_matrix((np.concatenate(weights),(np.concatenate(rows),np.concatenate(cols))),shape=(X.size,X.size))
    return graph,points.reshape(-1,2),open_.ravel()
def simplify(path):
    result=[path[0]]
    k=0
    while k<len(path)-1:
        j=k+1
        assert clear(path[k],path[j],.385),path[k:j+1]
        while j+1<len(path) and clear(path[k],path[j+1],.456):j+=1
        result.append(path[j])
        k=j
    # Round each corner with a quadratic arc, reducing its radius near a jamb.
    out=[result[0]]
    for a,b,c in zip(result,result[1:],result[2:]):
        size=min(1.21,.4*np.linalg.norm(a-b),.4*np.linalg.norm(c-b))
        for _ in range(9):
            p=b+(a-b)*size/np.linalg.norm(a-b);q=b+(c-b)*size/np.linalg.norm(c-b)
            arc=[p*(1-t)**2+b*(2*t-2*t*t)+q*t*t for t in np.linspace(0,1,7)]
            if all(clear(u,v,.396) for u,v in zip(arc,arc[1:])): break
            size*=.54
        out.extend(arc)
    out.append(result[-1])
    return [np.round(p,4).tolist() for i,p in enumerate(out) if i==0 or np.linalg.norm(p-out[i-1])>.0005]

def bake():
    graph,pts,mask=streets()
    def point(p):
        ds=((pts-p)**2).sum(1);ds[~mask]=np.inf
        i=np.argmin(ds); assert ds[i]<.27 and clear(p,pts[i],.394),(p,ds[i])
        return i
    def route(a,b):
        ia,ib=point(a),point(b)
        _,pred=dijkstra(graph,indices=ib,return_predecessors=True)
        batch=[a]
        while ia!=ib:
            assert pred[ia]>=0,(a,b)
            ia=pred[ia]
            if ia!=ib:batch.append(pts[ia])
        batch.append(b)
        return simplify(batch)
    rows=[]
    for name,speed,size,lead,travel,stops in rounds:
        legs=[]
        for old,new in zip(stops,stops[1:]+stops[:1]):
            track=route(np.array(old[:2]),np.array(new[:2]))
            legs.append(dict(wait=old[3],yaw=old[2],work=old[4],home=old[5],path=track))
        rows.append(dict(name=name,speed=speed,scale=size,lead=lead,travel=travel,legs=legs))
    return dict(version=1,rounds=rows)

def validate(doc):
    names=json.loads((ROOT/'Content/Story/neighbors.json').read_text(encoding='utf-8-sig'))['nodes']
    assert len(doc['rounds'])==len(rounds)==22
    visits=set()
    total=0
    for i,r in enumerate(doc['rounds']):
        assert names[f'neighbor{i:02}']['speaker'].split()[0]==r['name']
        legs=r['legs']
        for old,new in zip(legs,legs[1:]+legs[:1]):
            way=old['path']
            assert len(way)>1 and way[-1]==new['path'][0],(r['name'],way[-1],new['path'][0])
            if old['home']!=-1:visits.add(old['home'])
            for a,b in zip(way,way[1:]):
                assert clear(a,b,.387),(r['name'],a,b)
                total+=math.dist(a,b)
    assert visits==set(range(18))
    print(f'PASS 22 closed trade rounds, {len(visits)} interiors, {sum(len(r["legs"]) for r in doc["rounds"])} stops, {total:.1f} metres walked.')
if __name__=='__main__':
    name=path/'Rounds.json'
    data=bake()
    validate(data)
    if '--check' in sys.argv:assert data==json.loads(name.read_text(encoding='utf-8'))
    else:name.write_text(json.dumps(data,ensure_ascii=False,indent=1),encoding='utf-8')
