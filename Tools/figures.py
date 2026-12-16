"""Generate Vey's original meshes with fal. Default is an offline manifest."""
import argparse, json, sys, base64, hashlib
from urllib.parse import urlsplit
from fal_voices import ROOT, load_key

D = ROOT / 'Art' / 'Figures'
MODEL = 'fal-ai/trellis-2'
NAMES = ['Iona','Sef','Mara','Mother','Lemon','Lion','Heron','Keeper']
def figure(name, paid):
    image = D / (name+'.png')
    receipt = D / (name+'.json')
    target = D / (name+'.glb')
    print(name, 'cached' if target.exists() else 'submitted' if receipt.exists() else 'new', flush=True)
    if not paid or target.exists(): return
    if not load_key(): raise ValueError("FAL_KEY missing")
    sys.path.append(str(ROOT/'.deps'))
    import fal_client, httpx
    from fal_client import client as api
    if api.QUEUE_URL_FORMAT != 'https://queue.fal.run/': raise ValueError('Origin')
    api.MAX_ATTEMPTS = 1
    if receipt.exists():
        ticket = json.loads(receipt.read_text())
        if not ticket.get('request_id'): raise RuntimeError('Check request history')
        job = fal_client.SyncClient().get_handle(MODEL, ticket['request_id'])
    else:
        if image.is_symlink(): raise ValueError('Invalid input')
        data = image.read_bytes()
        settings = dict(resolution='1536',texture_size='2048',seed=17407+NAMES.index(name),
                        decimation_target=98000 if name in NAMES[:3] else 165000)
        ticket = dict(model=MODEL,parameters=settings,sha256=hashlib.sha256(data).hexdigest(),estimated_usd=.35)
        with receipt.open('x') as f: json.dump(ticket,f,indent=2)
        job = fal_client.submit(MODEL, arguments=dict(**settings,image_url='data:image/png;base64,'+base64.b64encode(data).decode('ascii')))
        ticket['request_id'] = job.request_id
        receipt.write_text(json.dumps(ticket,indent=2))
    print(name,job.request_id,flush=True)
    for url in (job.status_url,job.response_url):
        parsed=urlsplit(url)
        if parsed.scheme != 'https' or parsed.netloc != 'queue.fal.run': raise ValueError('Origin')
    result = job.get()
    url = result['model_glb']['url']
    parsed=urlsplit(url)
    if parsed.scheme != 'https' or not (parsed.hostname=='fal.media' or (parsed.hostname or '').endswith('.fal.media')):
        raise ValueError('Model host')
    with httpx.stream('GET',url,timeout=100,follow_redirects=False) as stream:
        stream.raise_for_status()
        data=bytearray()
        for block in stream.iter_bytes():
            data.extend(block)
            if len(data)>128*1024*1024: raise ValueError('Model size')
    if data[:4]!=b'glTF' or int.from_bytes(data[8:12],'little')!=len(data): raise ValueError('Not GLB')
    with target.open('xb') as f: f.write(data)
    print(name, len(data),'bytes',flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser(allow_abbrev=False)
    p.add_argument('names',nargs='+',choices=NAMES)
    p.add_argument('--allow-paid',action='store_true')
    args=p.parse_args()
    for name in args.names:
        try: figure(name,args.allow_paid)
        except Exception as e:
            status=getattr(getattr(e,'response',None),'status_code',None)
            raise SystemExit(f'{name} failed ({type(e).__name__}, {status}). Inspect receipt and fal queue before retrying.') from None

