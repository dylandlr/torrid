"""Make the Driver's metals and bone with fal's PATINA (from Tools/streets/surfaces/fal_surfaces.py). Without --go it only prints the price and sends nothing.

  python driver_surfaces.py drafts                       price of four small drafts of each surface
  python driver_surfaces.py drafts --go --cap 10         make them (needs FAL_KEY in the environment)
  python driver_surfaces.py finals --pick Copper=2 ...   2K maps from the chosen drafts

The ledger is written before each request, so a request that may have been charged is never sent again.
Prices: https://fal.ai/models/fal-ai/patina/material (read 25 Dec 2026).
"""
import argparse,json,os,sys,time,urllib.request
from pathlib import Path
HERE=Path(__file__).resolve().parent
URL='https://fal.run/fal-ai/patina/material'
MAPS=['basecolor','normal','roughness','height']
def price(size,maps,images=1): return images*(.01+size*size/1e6*(.02+.01*len(maps)))
def main():
    a=argparse.ArgumentParser(); a.add_argument('stage',choices=['drafts','finals']); a.add_argument('--only',nargs='*'); a.add_argument('--pick',nargs='*',default=[],help='Surface=1..4, or Surface=b2 for draft 2 of the try named b, or Surface=Brass:b3 to borrow another surface\'s draft')
    a.add_argument('--out',type=Path,default=Path('Saved/Driver/Surfaces')); a.add_argument('--cap',type=float,default=0.); a.add_argument('--go',action='store_true'); a.add_argument('--again',default='',help='a name for a second try, such as b'); a=a.parse_args()
    data=json.loads((HERE/'driver_surfaces.json').read_text()); known={s['id']:s for s in data['surfaces']}
    pick=dict(p.split('=') for p in a.pick); want=a.only or (list(pick) if a.stage=='finals' and pick else list(known))
    bad=[w for w in want if w not in known]
    if bad: sys.exit('unknown surface: '+', '.join(bad))
    if a.stage=='finals' and a.go and set(want)-set(pick): sys.exit('no draft picked for '+', '.join(sorted(set(want)-set(pick))))
    book=a.out/'ledger.json'; led=json.loads(book.read_text()) if book.exists() else []
    spent=sum(r['dollars'] for r in led); total=0.; jobs=[]
    for w in want:
        key=f'{a.stage}:{w}{":"+a.again if a.again else ""}'
        if any(r['key']==key for r in led): print('already sent, skipped:',key); continue
        body={'prompt':known[w]['prompt']+'. '+data['every'],'enable_prompt_expansion':False,'output_format':'png'}
        if a.stage=='drafts': body.update(image_size={'width':1024,'height':1024},num_images=4,maps=[]); cost=price(1024,[],4)
        else:
            body.update(image_size={'width':2048,'height':2048},maps=MAPS,strength=.35); cost=price(2048,MAPS)
            if a.go:
                whose,_,pick_=pick[w].rpartition(':'); turn=pick_[:-1]; row=[r for r in led if r['key']=='drafts:'+(whose or w)+(':'+turn if turn else '') and r.get('urls')]
                if not row: sys.exit('no draft on record for '+w)
                body['image_url']=row[0]['urls'][int(pick_[-1])-1]; body['prompt']=row[0]['prompt']
        total+=cost; jobs.append((key,w,body,cost)); print(f'{key:28s} ${cost:.3f}')
    print(f'this run ${total:.2f}, spent before ${spent:.2f}')
    if not a.go: print('nothing sent'); return
    if spent+total>a.cap: sys.exit(f'would pass the cap of ${a.cap:.2f}, nothing sent')
    token=os.environ.get('FAL_KEY') or sys.exit('FAL_KEY is not set')
    a.out.mkdir(parents=True,exist_ok=True)
    for key,w,body,cost in jobs:
        row={'key':key,'dollars':round(cost,4),'at':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),'prompt':body['prompt'],'state':'sent'}; led.append(row); book.write_text(json.dumps(led,indent=1))
        q=urllib.request.Request(URL,json.dumps(body).encode(),{'Authorization':'Key '+token,'Content-Type':'application/json'})
        with urllib.request.urlopen(q,timeout=300) as r: got=json.load(r)
        row.update(state='done',seed=got.get('seed'),urls=[i['url'] for i in got['images']]); book.write_text(json.dumps(led,indent=1))
        for n,i in enumerate(got['images'],1):
            name=f'{w}{a.again}_{a.stage[:-1]}_{i.get("map_type") or n}.png'
            with urllib.request.urlopen(i['url'],timeout=120) as r:(a.out/name).write_bytes(r.read())
        print('done',key)
if __name__=='__main__': main()
