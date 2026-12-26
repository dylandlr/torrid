"""Run a round of fal images with a hard cap. Usage: python run_fal.py round.json outdir cap_usd
Reads FAL_KEY from the environment or the file named by TORRID_ENV. Never prints it. Never resubmits an id that has a ledger line."""
import json,sys,os,time,urllib.request,urllib.error
job,out,cap=json.load(open(sys.argv[1],encoding='utf-8')),sys.argv[2],float(sys.argv[3])
os.makedirs(out,exist_ok=True); led=os.path.join(out,'ledger.jsonl')
rows=[json.loads(l) for l in open(led,encoding='utf-8')] if os.path.exists(led) else []
seen={r['id'] for r in rows}; spent=sum(r.get('cost') or 0 for r in rows)
if not os.environ.get('FAL_KEY'):
    for row in open(os.environ.get('TORRID_ENV','.env.local'),encoding='utf-8'):
        if row.startswith('FAL_KEY='): os.environ['FAL_KEY']=row.split('=',1)[1].strip().strip('\'"')
H={'Authorization':'Key '+os.environ['FAL_KEY'],'Content-Type':'application/json'}
def call(u,b=None):
    r=urllib.request.Request(u,data=json.dumps(b).encode() if b is not None else None,headers=H)
    return json.load(urllib.request.urlopen(r,timeout=120))
WORST={'1K':.10,'2K':.11,'4K':.18,'8K':.55}
def log(r):
    with open(led,'a',encoding='utf-8') as f: f.write(json.dumps(r)+'\n')
for it in job['items']:
    if it['id'] in seen: print('skip',it['id']); continue
    b={**job['defaults'],**{k:v for k,v in it.items() if k not in('id','endpoint')}}
    w=WORST.get(b.get('resolution'),.55)
    if spent+w>cap: print('CAP reached at',round(spent,3)); break
    ep=it.get('endpoint',job['endpoint'])
    q=call('https://queue.fal.run/'+ep,b)
    log({'id':it['id'],'request_id':q['request_id'],'cost':w,'state':'submitted'}) # counted at worst price until known
    while True:
        s=call(q['status_url'])
        if s['status']=='COMPLETED': break
        time.sleep(3)
    try: r=call(q['response_url'])
    except urllib.error.HTTPError as e: print(it['id'],'FAILED',e.code,e.read()[:300]); spent+=w; continue
    im=r['images'][0]; p=os.path.join(out,it['id']+'.'+b.get('output_format','png'))
    urllib.request.urlretrieve(im['url'],p)
    u=r.get('usage') or {}; c=next((v for k,v in u.items() if 'cost' in k.lower() and isinstance(v,(int,float))),None)
    c=c if c is not None else w
    log({'id':it['id'],'request_id':q['request_id'],'cost':c-w,'state':'done','usage':u}); spent+=c
    try:
        from PIL import Image; Image.open(p).convert('RGB').save(os.path.join(out,it['id']+'.webp'),quality=91,method=6)
    except ImportError: print('no Pillow, webp skipped')
    print(it['id'],im.get('width'),im.get('height'),'cost',c,'total',round(spent,4))
print('TOTAL',round(spent,4))
