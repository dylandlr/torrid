"""Plan the Salt Exchange in centimetres. Positive Y is into the shop."""
import os,json,random,hashlib,sys,re,math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
ART=ROOT/'Art/Exchange'
PROOF=ROOT/'Previews/Exchange'
BATCH=os.environ.get('TORRID_BLOCK','')
if BATCH:
    if not re.fullmatch('[A-Za-z][A-Za-z0-9_]{1,35}',BATCH):raise ValueError('Invalid block ID')
    ART=ART/'Editions'/BATCH;PROOF=PROOF/'Editions'/BATCH
BAY=292
H=350
TRADES={'fish':('Auction floor','Smoke room','Net loft'),'cloth':('Pattern room','Dye room','Sail loft'),
        'tea':('Tea room','Pantry','Guest rooms'),'repair':('Coil repair','Salvage','Mechanic’s rooms'),
        'lodging':('Reception','Washroom','Boarding rooms'),'water':('Meter hall','Water court','Archive')}
COLORS={'marine':('Ink','Sea','Salt'),'ochre':('Ochre','Ink','Rust'),'rust':('Rust','Ink','Ochre'),
        'jade':('Sea','Rust','Salt'),'ivory':('Salt','Sea','Ochre')}
def compile_set(data):
    plans=[];x=0;last=''
    rng=random.Random(data['seed'])
    for b in data['plots']:
        code=b['id'];n=b['bays'];d=b['depth'];l=b['levels'];w=n*BAY
        assert re.fullmatch('[A-Za-z][A-Za-z0-9_]{1,31}',code)
        assert code not in ('Paving','Street') and not code.startswith('Kit_')
        assert re.fullmatch('[A-Za-z0-9_]+',b['font']) and len(b['sign'])<42
        assert 2<=n<=7 and 2<=l<=8 and 830<=d<=1500
        assert b['front'] in ('arcade','shutters','balcony','iron','tower')
        assert b['crown'] in ('saw','terrace','tower','belvedere')
        assert b['palette'] in COLORS and b['trade'] in TRADES and b['sign'].strip()
        if last:x+=285 if b['district']!=last else rng.choice([35,50,125])
        last=b['district'];door=n//2 if b['trade']=='water' else rng.randrange(n)
        left=door>=n/2
        sx=32 if left else w-268
        ex=door*BAY+BAY/2
        floors=[]
        for f in range(l):
            cut=d-440;roomw=w-312
            rx=286 if left else 26
            halls=['Clerk’s office','Bedchamber','Reading room','Dry store']
            name,service,upper=TRADES[b['trade']]
            # Keep a 130 cm clear aisle from the entry to both stair landings.
            pieces=[]
            def prop(k,u,v,a,z):
                assert 16<=u-a/2 and u+a/2<=w-16 and 20<=v-z/2 and v+z/2<=d-14
                pieces.append([k,u,v,a,z])
            shop={'fish':'ice','tea':'tea','cloth':'loom','water':'gauge','lodging':'desk','repair':'lathe'}[b['trade']]
            for j in range(n):
                if j==door:continue
                prop(('cot' if (j+f)%2 else 'desk') if f else shop,(j+.5)*BAY,182,186,88)
            prop('rack' if f%2==0 else 'cot',rx+roomw/2,d-94,min(214,roomw-12),66)
            floors.append(dict(level=f,z=f*H,public=name if not f else upper,
                rear=service if not f else halls[(f+n)%len(halls)],cut=cut,room=[rx,cut,roomw,424],
                stair=[sx,d-408,236,382],entry=[ex,0] if not f else [sx+177,d-408],
                exit=[sx+59,d-408] if f<l-1 else None,portal=[rx+roomw/2,cut],objects=pieces))
        plan=dict(**b,width=w,x=x,y=rng.choice([0,30,65]),door=door,stairLeft=left,floors=floors)
        plans.append(plan);x+=w
    assert plans
    for key in ['id','sign']:assert len({p[key].casefold() for p in plans})==len(plans),'duplicate '+key
    return dict(seed=data['seed'],span=x,plots=plans,version=1)
def validate(plan):
    # Test a 60 cm body against rectangles in plan, including clearance through each doorway.
    from collections import deque
    checked=0
    for b in plan['plots']:
        for i,f in enumerate(b['floors']):
            w,d=b['width'],b['depth'];sx,sy,sw,sd=f['stair'];rx,cy,rw,rh=f['room'];px,py=f['portal']
            walls=[(sx+sw/2,sy+sd/2,sw,sd),(rx-6 if b['stairLeft'] else rx+rw+6,d-225,12,416)]
            for a,c in [(rx,px-64),(px+64,rx+rw)]:walls.append(((a+c)/2,cy,c-a,13))
            for _,x,y,u,v in f['objects']:walls.append((x,y,u,v))
            def free(x,y):
                return 48<=x<=w-48 and 45<=y<=d-48 and all(abs(x-a)>=u/2+30 or abs(y-c)>=v/2+30 for a,c,u,v in walls)
            def snap(x,y):return round(x/10)*10,round(y/10)*10
            x,y=f['entry'];start=snap(x,y-60 if i else 65)
            assert free(*start),(b['id'],start)
            queue=deque([start]);seen={start}
            while queue:
                x,y=queue.popleft()
                for q in ((x-10,y),(x+10,y),(x,y-10),(x,y+10)):
                    if q not in seen and free(*q):queue.append(q);seen.add(q)
            goals=[snap(px,cy+110)]
            if f['exit']:goals.append(snap(sx+59,sy-60))
            assert all(p in seen for p in goals),(b['id'],i,goals)
            assert not i or b['floors'][i-1]['stair']==f['stair']
            checked+=len(goals)
    return checked
def save(data):
    p=compile_set(data);p['paths']=validate(p)
    ART.mkdir(parents=True,exist_ok=True);PROOF.mkdir(parents=True,exist_ok=True)
    (ART/'Plans.json').write_text(json.dumps(p,ensure_ascii=False,indent=2),encoding='utf8')
    print('EXCHANGE',len(p['plots']),'plots',sum(b['levels'] for b in p['plots']),'floors',p['paths'],'routes')
    return p
if __name__=='__main__':
    if (ART/'Imported.json').exists() or (ART/'Pending.json').exists():raise ValueError('Use a new edition to revise an import')
    src=Path(sys.argv[1]) if len(sys.argv)>1 else ART/'Brief.json'
    cfg=json.loads(src.read_text(encoding='utf-8-sig'))
    if len(sys.argv)>2:
        chosen=set(sys.argv[2:])
        cfg['plots']=[b for b in cfg['plots'] if b['id'] in chosen or b['district'] in chosen]
        assert all(any(k in (b['id'],b['district']) for b in cfg['plots']) for k in chosen)
    save(cfg)
    if BATCH:(ART/'Brief.json').write_text(json.dumps(cfg,indent=2),encoding='utf8')
