"""Check the playable survey, interactions, mesh packets, dialogue branches and voice inventory."""
from pathlib import Path
from ward_lines import prepare
import json, math, struct, wave, zlib
import numpy as np
from scipy.ndimage import label
root=Path(__file__).resolve().parents[1]/'Content'
def read(name):
    return json.loads((root/name).read_text(encoding='utf-8-sig'))
data=read('Models/Streets.json')
records=read('Story/wards.json')['nodes']
locals_=read('Story/neighbors.json')['nodes']
grid=10 # decimetre grid in Blender coordinates
xs=np.arange(-389,390)/grid
ys=np.arange(-490,491)/grid
mask=np.ones((len(ys),len(xs)),dtype=bool)
for x1,y1,x2,y2 in data['walls']:
    assert x1<=x2 and y1<=y2
    mask[np.ix_((ys>y1-.23)&(ys<y2+.23),(xs>x1-.23)&(xs<x2+.23))]=False
regions,_=label(mask)
def zone(x,y):return regions[round(y*grid)+490,round(x*grid)+389]
main=zone(0,-47)
assert main>0
assert len(data['homes'])==len(records)==18 and len(data['districts'])==6
for i,h in enumerate(data['homes']):
    row=records[h['id']]
    assert h['id']==f'ward{i:02}' and h['name']==row['speaker']
    assert row['choices'][0]['set']==[f'read{i:02}']
    assert zone(*h['door'])==main,h
    x,y,z=h['focus']
    dx,dy=h['door']
    sy=math.copysign(1,y-dy)
    assert zone(x,y-sy*1.13)==main,h
    for u in np.linspace(0,1,60):
        assert zone(dx+u*(x-dx),dy+u*(y-sy*1.13-dy))==main,h['name']
for row in [-32,0,32]:
    assert all(zone(x,row)==main for x in range(-35,36))
for column in [-19.5,0,19.5]:
    assert all(zone(column,y)==main for y in range(-44,45))
print('PASS entrance to 18 front doors and desks, central boulevard, both lanes and 3 cross streets.',np.count_nonzero(regions==main)/100,'square metres connected')
for packet in ['Streets','Citizens']:
    with (root/'Models'/(packet+'.tide')).open('rb') as f:
        key,count=struct.unpack('<4si',f.read(8))
        assert key==b'VEY1' and 0<count<=1200
        meshes=set()
        faces=0
        for _ in range(count):
            name,style,*vec,size,packed=struct.unpack('<16si3fii',f.read(40))
            b=zlib.decompress(f.read(packed))
            assert len(b)==size and size>0 and size%216==0 and 0<=style<9
            assert np.isfinite(np.frombuffer(b,'<f4')).all()
            faces+=size//216
            meshes.add(name)
        assert not f.read(1)
        print('PASS',packet,len(meshes),'meshes',count,'sections',faces,'triangles')
cast=read('../Art/SixWardCast.json')
assert set(cast)==set(locals_) and len(cast)==100
rounds=read('Models/Rounds.json')['rounds']
upstairs=read('Story/upstairs.json')['nodes']
assert len(rounds)==22

def check_case(i,group,prefix):
    # Walk every evidence gate and both mutually exclusive follow-ups.
    mark=('00_2','03_1','08_1','10_2','13_2','16_1')[i-16]
    proof='exam'+mark
    assert any(proof in c.get('set',()) for c in upstairs['loft'+mark]['choices'])
    def options(suffix,flags):
        choices=group[prefix+suffix]['choices']
        active=[c for c in choices if set(c.get('need',()))<=flags and flags.isdisjoint(c.get('block',()))]
        assert len(active)<=4 and sum(not c['to'] for c in active)==1,(prefix,suffix,flags)
        return {c['to'][len(prefix):]:flags.union(c.get('set',())) for c in active if c['to']}
    first=options('',set())
    assert set(first)=={'a','b'} and f'case{i}' in first['a']
    assert set(options('b',first['a']))=={'a'}
    for prior in (set(),first['a']):
        flags=prior|{proof}
        assert set(options('',flags))=={'a','b','c'}
        assert set(options('b',flags))=={'a','c'}
        pending=options('',flags)['c']
        assert {f'met{i}',f'case{i}'}<=pending
        outcomes=options('c',pending)
        assert set(outcomes)=={'d','e'}
        for suffix,ending in zip('de',('first','second')):
            solved=outcomes[suffix]
            assert {f'solved{i}',ending+str(i)}<=solved
            assert set(options('',solved))=={'b',suffix}
            assert not options('b',solved) and not options(suffix,solved)

for i,person in enumerate(rounds):
    prefix=f'neighbor{i:02}'
    group={key:row for key,row in locals_.items() if key.startswith(prefix)}
    expected=('', 'a', 'b', 'c') if i<16 else ('', 'a', 'b', 'c', 'd', 'e')
    assert set(group)=={prefix+s for s in expected}
    assert group[prefix]['speaker'].split('/')[0].strip()==person['name']
    if i>=16:check_case(i,group,prefix)
    for key,row in group.items():
        assert row['speaker']==group[prefix]['speaker']==cast[key]['speaker']
        who,style,speed,pitch,line,signature=prepare(key,row)
        assert (who,style,speed,pitch,signature)==(i,cast[key]['style'],cast[key]['speed'],cast[key]['pitch'],cast[key]['hash']),key
        assert 1<=len(row['choices'])<=(6 if key==prefix and i>=16 else 4)
        exits=0
        for c in row['choices']:
            if c['to']:assert c['to'] in group
            else:
                assert c.get('set')==[f'met{i:02}']
                exits+=1
        assert exits==1
        with wave.open(str(root/'AudioSource'/f'VO_{key}.wav')) as w:
            assert abs(w.getnframes()/44100-cast[key]['seconds'])<.001,key
            assert w.getparams()[:3]==(2,2,44100)
            a=np.frombuffer(w.readframes(w.getnframes()),dtype='<i2')
            assert 8000<np.max(abs(a))<32767 and len(a)>44100
print('PASS all 22 neighbors, 100 voiced topics, matched casting, linked choices, 12 case outcomes and exit markers')
