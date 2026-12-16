"""Bind the printed survey to the runtime streets and check all walking paths."""
import base64, json, math, re
from pathlib import Path
from PIL import Image
from bs4 import BeautifulSoup
ROOT=Path(__file__).resolve().parents[1]
docs=ROOT/'Docs'
def read(rel): return (ROOT/rel).read_text(encoding='utf-8-sig')
def asset(path,mime):
    return 'data:'+mime+';base64,'+base64.b64encode(path.read_bytes()).decode()
def plate(key):
    src=ROOT/'Saved'/'Survey'/(key+'.webp')
    with Image.open(src) as im:
        assert im.size==((3200,4000) if key=='city' else (1040,1040))
        im.verify()
    return asset(src,'image/webp')
def residents():
    rounds=json.loads(read('Content/Models/Rounds.json'))['rounds']
    voices=json.loads(read('Content/Story/neighbors.json'))['nodes']
    assert len(rounds)==22 and sum(len(r['legs']) for r in rounds)==95
    for i,person in enumerate(rounds):
        name,trade=(s.strip() for s in voices[f'neighbor{i:02}']['speaker'].split('/'))
        assert name==person['name'] and trade
        person['trade']=trade
    return rounds
def upper_rooms(city):
    """Keep the Unreal capture index even after grouping rooms by address."""
    objects=json.loads(read('Content/Story/upstairs.json'))['nodes']
    floors=[[] for h in city['homes']]
    assert len(city['upper'])==19
    for i,room in enumerate(city['upper']):
        home,level=room['home'],room['level']
        assert 0<=home<len(floors) and level==len(floors[home])+1
        assert room['id']==f'loft{home:02d}_{level}'
        item=objects[room['id']]['speaker']
        floors[home].append(dict(index=i,item=item,**{key:room[key] for key in
                            ('id','home','name','level','resident','title')}))
    assert {r['home'] for r in city['landings']}=={i for i,rooms in enumerate(floors) if rooms}
    assert sorted(r['resident'] for rooms in floors for r in rooms if r['resident']>=0)==list(range(16,22))
    return floors
def routes():
    city=json.loads(read('Content/Models/Streets.json'))
    notes=json.loads(read('Docs/Survey.json'))
    floors=upper_rooms(city)
    assert len(city['homes'])==len(notes)==18
    ids=set()
    records=[]
    for i,(home,extra) in enumerate(zip(city['homes'],notes)):
        assert home['id']==extra['id']==f'ward{i:02d}' and len(extra['objects'])==3
        ids.add(home['id'])
        x,y=home['center']
        u,v=home['door']
        j,k,z=home['focus']
        cross=32-32*(i//6)
        points=[[0,-47],[0,cross],[u,cross],[u,v],[j,k-math.copysign(1.13,k-v)]]
        distance=0
        for start,end in zip(points,points[1:]):
            length=math.dist(start,end)
            distance+=length
            n=math.ceil(length*20)
            for t in range(n+1):
                px,py=(a+(b-a)*t/n for a,b in zip(start,end))
                assert not any(a-.23<px<c+.23 and b-.23<py<d+.23 for a,b,c,d in city['walls']), (i,px,py)
        records.append(dict(**home,**{key:value for key,value in extra.items() if key!='id'},ward=city['districts'][i//3],
                        street=['Hospital Reach','Shuttle Row','Fare Street'][i//6],
                        course=points,metres=round(distance),upper=floors[i]))
    assert len(ids)==18
    return records
def frame(im):
    from io import BytesIO
    buf=BytesIO()
    im.convert('RGB').save(buf,'WEBP',quality=88,method=3)
    return 'data:image/webp;base64,'+base64.b64encode(buf.getvalue()).decode()
def capture(series,prefix,i):
    # Only use matching Unreal camera runs. A smaller embedded copy keeps
    # the full survey portable without bundling the original PNGs.
    path=ROOT/f'Saved/TorridQA-{series}/Saved/Screenshots/{prefix}{i:02d}.png'
    assert path.stat().st_mtime >= (ROOT/'Content/Models/Streets.tide').stat().st_mtime,path
    with Image.open(path) as view:
        assert view.width>=1280 and view.width*9==view.height*16,(path,view.size)
        return frame(view.resize((1280,720),Image.Resampling.LANCZOS))
def street_photographs():
    from traces_view import STUDIES
    assert len(STUDIES)==18
    photos=[]
    with Image.open(ROOT/'Previews/InteriorDetails.jpg') as gallery:
        assert gallery.size==(2476,3932),gallery.size
        for i,(name,*_) in enumerate(STUDIES):
            front=capture('Frontages','Front',i)
            x=62+(i%3)*792
            y=192+(i//3)*621
            photos.append(dict(label=name,front=front,object=frame(gallery.crop((x,y,x+768,y+512)))))
    return photos
if __name__=='__main__':
    rows=routes()
    print('PASS 18 routes from the city lift, sampled every 5 cm with player clearance')
    view=read('Tools/atlas.html')
    for key,path in [('SERIF','crimsonpro.ttf'),('SANS','ExchangeSans.ttf')]:
        face=next((ROOT/'Content/Story').glob(path.split('.')[0]+'*.ttf'))
        view=view.replace('@@'+key+'@@',asset(face,'font/ttf'))
    data=json.dumps(rows,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')
    view=view.replace('@@ADDRESSES@@',data)
    rounds=residents()
    people=json.dumps(rounds,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')
    view=view.replace('@@PEOPLE@@',people)
    view=view.replace('@@PLATES@@',json.dumps([plate('city')]+[plate(f'{k:02d}') for k in range(18)]))
    view=view.replace('@@PHOTOS@@',json.dumps(street_photographs(),ensure_ascii=False))
    lofts=[capture('Upstairs','Loft',i) for i in range(sum(len(r['upper']) for r in rows))]
    assert len(set(lofts))==19,'Repeated upstairs frame'
    view=view.replace('@@LOFTS@@',json.dumps(lofts))
    assert '@@' not in view
    soup=BeautifulSoup(view,'html.parser')
    keys=[el['id'] for el in soup.select('[id]')]
    assert len(keys)==len(set(keys))
    assert not soup.select('script[src],link[href],img[src^="http"]')
    (docs/'Atlas.html').write_text(view,encoding='utf-8')
    print('PASS',len(view),'characters, 19 plates, 36 street and object views, 19 upper rooms, 22 residents and 95 stops')
