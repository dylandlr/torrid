"""Oakum helmet: run one fal Tripo multiview job, once, under a hard $4 cap and a 4-try limit.
Pattern from Art/PowerArmor/Studio/fal_run.py (ledger row written before the request; a job id is never resent).

  python -I fal_helmet.py quote jobs/try1.json
  python -I fal_helmet.py run   jobs/try1.json      submit, wait, download into fal/<id>/
  python -I fal_helmet.py fetch jobs/try1.json      collect a job already submitted
  python -I fal_helmet.py total

The key is read from the main checkout's .env.local and never printed or written.
Prices are fal's list prices for tripo3d/h3.5/multiview-to-3d, read 2026-12-23:
no texture $0.30, standard $0.40, detailed $0.50, extreme $0.60; detailed geometry +$0.15.
"""
import argparse, base64, json, sys, time, urllib.error, urllib.request
from pathlib import Path
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent
ENV = Path(r'C:\Users\delar\Documents\ChatGPT\torrid\.env.local')
LEDGER = HERE / 'fal' / 'ledger.json'
CAP, MAX_TRIES = 4.00, 4
ENDPOINT = 'tripo3d/h3.5/multiview-to-3d'
ORDER = ('front', 'left', 'back', 'right')        # fal's documented order; 'left' = camera at the wearer's left


def price(job):
    a = job['input']
    if job['endpoint'] != ENDPOINT:
        sys.exit('Only ' + ENDPOINT + ' is priced here')
    textured = a.get('texture', True) or a.get('pbr', True)
    base = {'standard': .40, 'detailed': .50, 'extreme': .60}[a.get('texture_quality', 'standard')] if textured else .30
    return round(base + (.15 if a.get('geometry_quality') == 'detailed' else 0), 3)


def ledger():
    return json.loads(LEDGER.read_text('utf-8')) if LEDGER.exists() else {'currency': 'USD', 'cap': CAP, 'jobs': {}}


def save(book):
    LEDGER.parent.mkdir(parents=True, exist_ok=True)
    t = LEDGER.with_suffix('.tmp'); t.write_text(json.dumps(book, indent=2), 'utf-8'); t.replace(LEDGER)


def key():
    for line in ENV.read_text('utf-8-sig').splitlines():
        if line.strip().startswith('FAL_KEY='):
            return line.split('=', 1)[1].strip().strip('"\'')
    sys.exit('FAL_KEY is missing')


def call(url, secret, body=None):
    u = urlsplit(url)
    if u.scheme != 'https' or u.hostname != 'queue.fal.run':
        sys.exit('Refusing to send the key to ' + str(u.hostname))
    req = urllib.request.Request(url, data=None if body is None else json.dumps(body).encode(),
        headers={'Authorization': 'Key ' + secret, 'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=180) as r:
        return json.loads(r.read())


def inline(v):
    if isinstance(v, list):
        return [inline(x) for x in v]
    if isinstance(v, str) and v.startswith('file:'):
        p = (HERE / v[5:]).resolve()
        if HERE not in p.parents or p.suffix.lower() not in ('.png', '.jpg', '.jpeg'):
            sys.exit('Input must be an image inside Saved/OakumHelmet: ' + v)
        mime = 'image/png' if p.suffix.lower() == '.png' else 'image/jpeg'
        return f'data:{mime};base64,' + base64.b64encode(p.read_bytes()).decode()
    return v


def urls(node, trail=''):
    if isinstance(node, dict):
        if isinstance(node.get('url'), str) and node['url'].startswith('https://'):
            yield trail.strip('_') or 'file', node
        for k, v in node.items():
            yield from urls(v, f'{trail}_{k}')
    elif isinstance(node, list):
        for i, v in enumerate(node):
            yield from urls(v, f'{trail}_{i}')


def collect(job, book):
    row = book['jobs'][job['id']]
    if not row.get('response_url'):
        sys.exit('No request id was saved. Check the fal dashboard. Do not resubmit.')
    secret, wait, end = key(), 3, time.time() + 1800
    while time.time() < end:
        if call(row['status_url'], secret)['status'] == 'COMPLETED':
            break
        time.sleep(wait); wait = min(20, wait * 1.4)
    else:
        sys.exit('Still running. Use fetch later.')
    try:
        reply = call(row['response_url'], secret)
    except urllib.error.HTTPError as e:
        row.update(state='failed', error=e.read().decode('utf-8', 'replace')[:1500]); save(book)
        sys.exit('fal reported failure: ' + row['error'])
    out = HERE / 'fal' / job['id']; out.mkdir(parents=True, exist_ok=True)
    seen, files = set(), []
    for trail, f in urls(reply):
        if f['url'] in seen:
            continue
        seen.add(f['url'])
        ext = Path(urlsplit(f['url']).path).suffix or '.bin'
        target = out / f"{trail}{ext}"
        with urllib.request.urlopen(f['url'], timeout=300) as r:
            target.write_bytes(r.read())
        files.append({'file': target.relative_to(HERE).as_posix(), 'bytes': target.stat().st_size})
    row.update(state='done', files=files, task_id=reply.get('task_id')); save(book)
    print('DONE', job['id'], json.dumps(files, indent=1))


p = argparse.ArgumentParser(); p.add_argument('verb', choices=('quote', 'run', 'fetch', 'total')); p.add_argument('job', nargs='?')
a = p.parse_args(); book = ledger()
spent = round(sum(r['usd'] for r in book['jobs'].values()), 3); tries = len(book['jobs'])
if a.verb == 'total':
    print(f'{tries} tries, ${spent:.2f} of ${CAP:.2f} at list price'); sys.exit()
job = json.loads((HERE / a.job).read_text('utf-8')); cost = price(job)
assert len(job['input']['image_urls']) == 4 and job['input']['image_urls'][0].endswith('front.jpeg'), 'views must be [front, left, back, right]'
payload = {k: inline(v) for k, v in job['input'].items()}
print(f'{job["id"]}: ${cost:.2f}; ledger {tries} tries ${spent:.2f}; payload {len(json.dumps(payload))/1e6:.1f} MB')
if a.verb == 'fetch':
    collect(job, book)
elif a.verb == 'run':
    if job['id'] in book['jobs']:
        sys.exit('Already in the ledger. Use fetch. Nothing sent.')
    if spent + cost > CAP + 1e-9 or tries >= MAX_TRIES:
        sys.exit(f'Over the ${CAP:.2f} cap or {MAX_TRIES} tries. Nothing sent.')
    secret = key()
    book['jobs'][job['id']] = {'endpoint': ENDPOINT, 'usd': cost, 'state': 'sending',
        'time': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'input': job['input'], 'why': job.get('why', '')}
    save(book)
    try:
        r = call('https://queue.fal.run/' + ENDPOINT, secret, payload)
    except urllib.error.HTTPError as e:
        text = e.read().decode('utf-8', 'replace')[:1500]
        book['jobs'][job['id']].update(state='rejected', error=f'{e.code} {text}'); save(book)
        sys.exit(f'fal rejected it: {e.code} {text}')
    book['jobs'][job['id']].update(state='submitted', request_id=r['request_id'],
        status_url=r['status_url'], response_url=r['response_url']); save(book)
    collect(job, book)
