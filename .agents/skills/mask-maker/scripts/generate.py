#!/usr/bin/env python3
"""Views -> 3D model through a PAID service. Prints the request and the price and stops, unless --pay is given.

  python generate.py viewsdir out.glb --service fal-tripo|fal-meshy [options]            # dry run, free
  python generate.py viewsdir out.glb --service fal-tripo --max-usd 0.60 --pay           # spends money
  python generate.py blockout.glb out.glb --service fal-paint --prompt "worn brass, black rubber"   # textures your own mesh, keeps its shape

viewsdir holds front.png, left.png, back.png, right.png from sheet.py or painted versions of them.
Needs FAL_KEY in the environment for --pay. The key is never printed. The job is stored next to the output before
waiting, so running the same command again picks up the same job and does not pay twice. Prices were read from fal.ai on
25 Dec 2026: read them again before a big run. Meshy's own API is run with the Meshy skill, see references/services.md."""
import argparse, base64, json, os, sys, time, urllib.request, urllib.error, io, hashlib
BASE = os.environ.get('FAL_QUEUE_BASE', 'https://queue.fal.run'); V = ('front', 'left', 'back', 'right')
def req(a):
    if a.service == 'fal-paint':
        if not a.prompt and not a.style: sys.exit('fal-paint needs --prompt (up to 800 characters) or --style picture.png')
        q = {'enable_pbr': True, 'enable_original_uv': False, 'texture_resolution': '2k'}; q.update({'text_style_prompt': a.prompt[:800]} if a.prompt and not a.style else {}); return 'meshy/v6-lite/retexture', q, .3
    if a.service == 'fal-tripo':
        q = {'texture': a.texture != 'none', 'pbr': a.texture != 'none', 'face_limit': a.faces, 'geometry_quality': 'detailed' if a.detailed else 'standard'}
        if a.texture != 'none': q['texture_quality'] = a.texture
        return 'tripo3d/h3.5/multiview-to-3d', q, {'none': .3, 'standard': .4, 'detailed': .5, 'extreme': .6}[a.texture] + (.15 if a.detailed else 0)
    q = {'topology': a.topology, 'target_polycount': min(a.faces, 300000), 'symmetry_mode': 'on', 'should_remesh': True, 'should_texture': a.texture != 'none', 'enable_pbr': a.texture != 'none'}
    return 'fal-ai/meshy/v7.1/multi-image-to-3d', q, .8 if a.texture == 'none' else 1.2
def uri(p, size):
    from PIL import Image
    im = Image.open(p).convert('RGB'); im.thumbnail((size, size)); b = io.BytesIO(); im.save(b, 'PNG'); return 'data:image/png;base64,' + base64.b64encode(b.getvalue()).decode()
def call(url, key, body=None):
    r = urllib.request.Request(url, data=None if body is None else json.dumps(body).encode(), headers={'Authorization': 'Key ' + key, 'Content-Type': 'application/json'})
    try: return json.load(urllib.request.urlopen(r, timeout=120))
    except urllib.error.HTTPError as e: sys.exit(f'{e.code} from the service: {e.read()[:600].decode(errors="replace")}')
def glb(o):
    if isinstance(o, dict):
        if str(o.get('url', '')).split('?')[0].endswith('.glb'): return o['url']
        o = list(o.values())
    if isinstance(o, list):
        for v in o:
            u = glb(v)
            if u: return u
def main(a):
    ep, q, usd = req(a); paint = a.service == 'fal-paint'; im = [a.views] + ([a.style] if a.style else []) if paint else [f'{a.views}/{v}.png' for v in V if os.path.exists(f'{a.views}/{v}.png')]
    if paint and not all(map(os.path.isfile, im)): sys.exit('no such file: ' + ', '.join(im))
    if not paint and (len(im) < 2 or not im[0].endswith('front.png')): sys.exit('need front.png and at least one more view')
    print(f'{ep}\n  {"files" if paint else "views in order"}: {", ".join(os.path.basename(i) for i in im)}\n  {json.dumps(q)}\n  price about ${usd:.2f}'); sig = hashlib.sha256(json.dumps([ep, q]).encode() + b''.join(open(i, 'rb').read() for i in im)).hexdigest()[:16]; J = a.out + '.job.json'
    if not a.pay: print('dry run: nothing sent, nothing spent. Get a yes for this amount, then add --pay --max-usd'); return
    if a.max_usd is None or usd > a.max_usd + 1e-9: sys.exit(f'refused: ${usd:.2f} is over --max-usd {a.max_usd}')
    key = os.environ.get('FAL_KEY') or sys.exit('FAL_KEY is not set')
    j = json.load(open(J)) if os.path.exists(J) else None
    if j and j['sig'] != sig: sys.exit(f'{J} belongs to another request. Use another output name.')
    if j and 'request_id' not in j: sys.exit(f'{J}: an earlier submit ended without an answer. Look in the fal dashboard before paying again, then delete that file.')
    if not j:
        j = dict(sig=sig, endpoint=ep, usd=usd, options=q, at=time.strftime('%FT%TZ', time.gmtime())); json.dump(j, open(J, 'w'), indent=1); r = call(f'{BASE}/{ep}', key, {**q, **({'model_url': 'data:application/octet-stream;base64,' + base64.b64encode(open(a.views, 'rb').read()).decode(), **({'image_style_url': uri(a.style, a.size)} if a.style else {})} if paint else {'image_urls': [uri(i, a.size) for i in im]})}); j.update({k: r[k] for k in ('request_id', 'status_url', 'response_url')}); json.dump(j, open(J, 'w'), indent=1); print('submitted', j['request_id'])
    t = time.time()
    while (s := call(j['status_url'], key))['status'] != 'COMPLETED':
        if time.time() - t > a.wait: sys.exit('still running: run the same command again later to pick it up')
        time.sleep(a.poll)
    r = call(j['response_url'], key); json.dump(r, open(a.out + '.result.json', 'w'), indent=1); u = glb(r) or sys.exit('no GLB in the answer, see ' + a.out + '.result.json'); open(a.out, 'wb').write(urllib.request.urlopen(u, timeout=300).read()); print(f'saved {a.out}, about ${usd:.2f} spent. Next: check.py')
if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('views'); p.add_argument('out'); p.add_argument('--service', default='fal-tripo', choices=['fal-tripo', 'fal-meshy', 'fal-paint']); p.add_argument('--prompt', help='materials, for fal-paint'); p.add_argument('--style', help='a picture of the wanted look, for fal-paint'); p.add_argument('--texture', default='detailed', choices=['none', 'standard', 'detailed', 'extreme']); p.add_argument('--detailed', action='store_true', help='finer geometry on Tripo'); p.add_argument('--faces', type=int, default=200000)
    p.add_argument('--topology', default='quad', choices=['quad', 'triangle']); p.add_argument('--size', type=int, default=2048); p.add_argument('--pay', action='store_true'); p.add_argument('--max-usd', type=float); p.add_argument('--wait', type=float, default=1200); p.add_argument('--poll', type=float, default=8); main(p.parse_args())
