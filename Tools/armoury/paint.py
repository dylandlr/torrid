"""Run image jobs on fal under a hard spending cap. Standard library only.

python Tools/armoury/paint.py JOBS.json --out DIR --env PATH/.env.local --ledger PATH.json [--cap 3.00] [--dry]

JOBS.json is {"model", "shared", "input", "jobs": [{"name", "prompt"?, "refs"?, "model"?, "input"?, "price"?}]}.
A job without a prompt is a mesh job: it saves a .glb, and "price" is its list price.
A job whose picture already exists is skipped. The request id is written to the
ledger before waiting, so a rerun collects a paid picture and never buys it twice.
The key is read from the env file, sent only to fal, and never printed.
"""
import argparse, base64, json, mimetypes, os, sys, time, urllib.error, urllib.request

HOLD = {'1K': .12, '2K': .20, '4K': .30, '8K': .60}      # dollars set aside until the real cost is known


def call(url, key, body=None):
    q = urllib.request.Request(url, None if body is None else json.dumps(body).encode(), {'Authorization': f'Key {key}', 'Content-Type': 'application/json'})
    with urllib.request.urlopen(q, timeout=120) as r: return json.load(r)


def secret(path):
    for line in open(path, encoding='utf-8-sig'):
        k, _, v = line.strip().partition('=')
        if k.replace('export ', '').strip() == 'FAL_KEY': return v.strip().strip('"\'')
    sys.exit('FAL_KEY is not in the env file')


def inline(path):
    return f'data:{mimetypes.guess_type(path)[0]};base64,' + base64.b64encode(open(path, 'rb').read()).decode()


def spent(ledger): return sum(e['cost'] if e.get('cost') is not None else e['hold'] for e in ledger)


def main():
    p = argparse.ArgumentParser(); p.add_argument('jobs'); p.add_argument('--out', required=True); p.add_argument('--env', required=True)
    p.add_argument('--ledger', required=True); p.add_argument('--cap', type=float, default=3.0); p.add_argument('--dry', action='store_true'); a = p.parse_args()
    spec = json.load(open(a.jobs, encoding='utf-8')); here = os.path.dirname(os.path.abspath(a.jobs)); os.makedirs(a.out, exist_ok=True)
    ledger = json.load(open(a.ledger)) if os.path.exists(a.ledger) else []
    def save():
        with open(a.ledger + '.tmp', 'w') as f: json.dump(ledger, f, indent=1)
        os.replace(a.ledger + '.tmp', a.ledger)
    key = None if a.dry else secret(a.env); failed = 0
    for job in spec['jobs']:
        body = {**spec.get('input', {}), **job.get('input', {})}
        mesh = 'prompt' not in job
        if not mesh: body['prompt'] = job['prompt'] + '\n\n' + spec.get('shared', '')
        model = job.get('model', spec['model']); kind = body.get('output_format', 'png'); ext = 'glb' if mesh else {'jpeg': 'jpg'}.get(kind, kind); path = os.path.join(a.out, f"{job['name']}.{ext}")
        if os.path.exists(path): print('have', job['name']); continue
        hold = job['price'] if mesh else HOLD[body.get('resolution', '1K')] * body.get('num_images', 1)
        entry = next((e for e in ledger if e['name'] == job['name'] and e.get('urls') and not e.get('failed')), None)
        if not entry and spent(ledger) + hold > a.cap: sys.exit(f"cap: ${spent(ledger):.3f} used, {job['name']} needs up to ${hold:.2f}, cap ${a.cap:.2f}")
        if a.dry: print('would run', job['name'], model, f'hold ${hold:.2f}', len(body.get('prompt', '')), 'characters'); ledger.append({'name': job['name'], 'hold': hold}); continue
        if not entry:
            if job.get('refs'): body['image_urls'] = [inline(os.path.join(here, r)) for r in job['refs']]
            entry = {'name': job['name'], 'model': model, 'hold': hold, 'cost': None, 'at': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}; ledger.append(entry); save()
            try: r = call(f'https://queue.fal.run/{model}', key, body)
            except urllib.error.HTTPError as e: entry.update(failed=f'{e.code} {e.read()[:300]!r}', cost=0); save(); failed += 1; print('refused', job['name'], entry['failed']); continue
            entry['urls'] = [r['status_url'], r['response_url']]; save()
        end = time.time() + (1800 if mesh else 600)
        while time.time() < end:
            s = call(entry['urls'][0], key)['status']
            if s == 'COMPLETED': break
            time.sleep(4)
        else: failed += 1; print('still running, rerun to collect', job['name']); continue
        try: r = call(entry['urls'][1], key)
        except urllib.error.HTTPError as e: entry['failed'] = f'{e.code} {e.read()[:300]!r}'; entry['cost'] = 0 if e.code >= 500 else None; save(); failed += 1; print('failed', job['name'], entry['failed']); continue      # fal does not bill server errors
        entry['cost'] = job['price'] if mesh else (r.get('usage') or {}).get('cost'); save()       # None keeps the full hold counted
        link = ((r.get('model_urls') or {}).get('glb') or r['model_mesh'])['url'] if mesh else r['images'][0]['url']
        with urllib.request.urlopen(link, timeout=300) as f: data = f.read()      # public link, no key sent
        with open(path + '.part', 'wb') as f: f.write(data)
        os.replace(path + '.part', path); print('made', job['name'], len(data), 'bytes, cost', entry['cost'])
    print(f'total ${spent(ledger):.4f} of ${a.cap:.2f}'); sys.exit(1 if failed else 0)


if __name__ == '__main__': main()
