"""Build the interactive market comparison from verified game captures."""
from pathlib import Path
import hashlib,json,sys
from PIL import Image,ImageChops,ImageStat
import studio
R=studio.R
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def export():
    assert __debug__
    out=R/'Docs/Spindle'
    out.mkdir(exist_ok=True)
    edition='Westgate' if '--westgate' in sys.argv else 'Docket' if '--docket' in sys.argv else 'Spindle'
    series=studio.S/edition
    a,b=[read(series/k/'Result.json') for k in ('Control','Live')]
    for key in ('stops','size','module','markets','samples'):
        assert a[key]==b[key],key
    assert b['size']==[1920,1080] and len(b['stops'])==12
    assert len(b['maps'])==36 and not a['maps'] and all(m.endswith('2048x2048 12/12') for m in b['maps'])
    assert sha(R/'Builds'/edition/'Windows/Torrid/Binaries/Win64/Torrid.exe')==b['module']
    shots=[]
    def shot(sub,n,db,name):
        p=series/sub/'Saved/Screenshots'/f'Pitch{n:02d}.png'
        assert sha(p)==db['frames'][str(n)]
        with Image.open(p) as im:
            picture=im.convert('RGB')
            picture.save(out/f'{name}{n}.webp',quality=95,method=5)
            return picture
    for n in range(12):
        old=shot('Control',n,a,'Before')
        cur=shot('Live',n,b,'After')
        delta=sum(ImageStat.Stat(ImageChops.difference(old,cur)).mean)/3
        assert delta>1.,(n,delta)
        shots.append(round(delta,3))
    prior=read(R/'Docs/Carillon/Street.json')
    newest=read(studio.S/'Carillon'/edition/'Result.json')
    assert newest['module']==b['module'] and newest['stops']==prior['crossings']
    original=R/'Docs/Carillon/Live102.webp'
    assert sha(original)=='e337b33a0a56334d7a9dc2a09ff3c5c34195b1ff8bb01d2eb53ae92f30d818c3'
    (out/'Before12.webp').write_bytes(original.read_bytes())
    file=studio.S/'Carillon'/edition/'Saved/Screenshots/Chime0102.png'
    assert sha(file)==newest['frames']['102']
    with Image.open(file) as im:im.convert('RGB').save(out/'After12.webp',quality=95,method=5)
    record={k:b[k] for k in ('size','module','markets','samples','maps','stops')}
    if edition in ('Docket','Westgate'):
        record['survey']=read(studio.S/'Spindle/Survey/Counts.json')
        assert record['survey']['distinctTitles']==record['survey']['pitches']
    record.update(oldCrossing=prior['binary'],crossing=newest['stops'][1],meanDelta=shots)
    studio.write(out/'Street.json',json.dumps(record,indent=2)+'\n')
    print(edition,b['markets'],b['samples'],shots,newest['stops'][1])
if __name__=='__main__':export()
