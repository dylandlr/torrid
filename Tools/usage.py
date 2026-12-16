"""Local request inventory. With --reconcile, read existing queue-result billing
headers only. Does not create a job, retry a submission, or log signed URLs."""
import argparse,json,sys,os
from decimal import Decimal as D
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlsplit
from fal_voices import ROOT, load_key
ART=ROOT/'Art'
RATES={
    'fal-ai/kokoro/american-english':D('.02'),
    'fal-ai/kokoro/british-english':D('.02'),
    'fal-ai/veo3.1':D('.40'),
    'fal-ai/trellis-2':D('.05')
}
def receipts():
    for old in json.loads((ART/'OriginalVoiceRequests.json').read_text(encoding='utf-8-sig')):
        yield ('Exchange',old['endpoint_id'],old['request_id'],D('.02'))
    for directory in ('Sessions','Film','Figures'):
        for p in sorted((ART/directory).glob('*.json')):
            job=json.loads(p.read_text(encoding='utf-8-sig'))
            yield (p.stem,job['model'],job.get('request_id',''),D(str(job['estimated_usd'])))

def check(entry):
    name,model,rid,estimate=entry
    try:
        import httpx,fal_client
        assert rid and model in RATES
        url=fal_client.SyncClient().get_handle(model,rid).response_url
        parsed=urlsplit(url)
        if parsed.netloc!='queue.fal.run' or parsed.scheme!='https': raise ValueError('Unexpected queue')
        with httpx.stream('GET',url,headers={'Authorization':'Key '+os.environ['FAL_KEY']},timeout=25,follow_redirects=False) as response:
            response.raise_for_status()
            units=D(response.headers['x-fal-billable-units'])
            return {'name':name,'model':model,'request_id':rid,'units':str(units),'usd':str(units*RATES[model])}
    except Exception as e:
        return {'name':name,'model':model,'request_id':rid,'error':type(e).__name__}

def main():
    p=argparse.ArgumentParser(allow_abbrev=False)
    p.add_argument('--reconcile',action='store_true')
    args=p.parse_args()
    rows=list(receipts())
    for model in RATES:
        costs=[cost for _,m,_,cost in rows if model==m]
        print(model,len(costs),f'planned USD {sum(costs):.2f}')
    print(len(rows),'receipts, planned USD',sum((r[3] for r in rows),D(0)))
    if not args.reconcile: return
    if not load_key(): p.error('FAL_KEY required')
    sys.path.append(str(ROOT/'.deps'))
    with ThreadPoolExecutor(max_workers=3) as pool:
        settled=list(pool.map(check,rows))
    total=sum(D(r.get('usd','0')) for r in settled)
    errors=[r for r in settled if 'error' in r]
    for r in errors: print(r['name'],r['error'])
    print('Verified',len(rows)-len(errors),'unverified',len(errors),'verified USD',total)
    if not errors:
        (ART/'Usage.json').write_text(json.dumps({'total_usd':str(total),'requests':settled},indent=2))
    else: raise SystemExit(1)

if __name__=='__main__': main()
