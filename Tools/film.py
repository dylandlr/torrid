"""Render specific original silent shots using fal. Never auto-repeat a POST."""
from pathlib import Path
from urllib.parse import urlsplit
import argparse, sys, json, re
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from fal_voices import ROOT, load_key

D = ROOT / 'Art' / 'Film'
MODEL = 'fal-ai/veo3.1'
PLAN = json.loads((ROOT/'Art'/'Shots.json').read_text(encoding='utf-8-sig'))
def price(options):
    assert options['generate_audio'] is False
    assert options['duration'] in ('8s','6s','4s')
    assert options['resolution'] in ('4k','1080p')
    return Decimal(options['duration'][0]) * Decimal('0.40' if options['resolution']=='4k' else '0.20')

def shot(name):
    import fal_client, httpx
    from fal_client import client as api
    if api.QUEUE_URL_FORMAT!='https://queue.fal.run/': raise RuntimeError('Origin')
    api.MAX_ATTEMPTS=1
    receipt = D/(name+'.json')
    target = D/(name+'.mp4')
    if target.is_file(): return
    if receipt.exists():
        ticket=json.loads(receipt.read_text())
        job=fal_client.SyncClient().get_handle(MODEL,ticket['request_id'])
    else:
        args=PLAN[name]
        ticket={'model':MODEL,'parameters':args,'estimated_usd':float(price(args))}
        with receipt.open('x') as f: json.dump(ticket,f,indent=2)
        job=fal_client.submit(MODEL,arguments=args)
        ticket['request_id']=job.request_id
        receipt.write_text(json.dumps(ticket,indent=2))
    print(name,job.request_id,flush=True)
    for url in (job.status_url,job.response_url):
        parsed=urlsplit(url)
        if parsed.scheme!='https' or parsed.netloc!='queue.fal.run': raise RuntimeError('Origin')
    url=job.get()['video']['url']
    parsed=urlsplit(url)
    if parsed.scheme!='https' or not (parsed.hostname=='fal.media' or (parsed.hostname or '').endswith('.fal.media')):
        raise RuntimeError('Asset host')
    with httpx.stream('GET',url,timeout=180,follow_redirects=False) as r:
        r.raise_for_status()
        body=bytearray()
        for b in r.iter_bytes():
            body.extend(b)
            if len(body)>320*1024**2: raise RuntimeError('File too large')
    if body[4:8]!=b'ftyp': raise RuntimeError('Movie format')
    with target.open('xb') as f: f.write(body)
    print(name,len(body),'bytes',flush=True)

def run(name):
    try:
        shot(name)
        return True
    except Exception as e:
        print(name,'Stopped',type(e).__name__,getattr(getattr(e,'response',None),'status_code',None),flush=True)
        return False

if __name__=='__main__':
    p=argparse.ArgumentParser(allow_abbrev=False)
    p.add_argument('shots',nargs='+',choices=list(PLAN))
    p.add_argument('--allow-paid',action='store_true')
    args=p.parse_args()
    names=list(dict.fromkeys(args.shots))
    assert all(re.fullmatch('[A-Za-z0-9]+',n) for n in names)
    booked=sum(Decimal(str(json.loads(r.read_text())['estimated_usd'])) for r in D.glob('*.json'))
    new=sum(price(PLAN[n]) for n in names if not (D/(n+'.json')).exists() and not (D/(n+'.mp4')).exists())
    print(f'Veo 3.1 | booked ${booked} | new ${new}',flush=True)
    if booked+new>Decimal('46.40'): p.error('Cinematic budget exceeded')
    if args.allow_paid:
        if not load_key(): p.error('Missing FAL_KEY')
        D.mkdir(exist_ok=True)
        sys.path.append(str(ROOT/'.deps'))
        import fal_client
        with ThreadPoolExecutor(max_workers=2) as pool:
            if not all(pool.map(run,names)): raise SystemExit('Review failed receipts before continuing.')

