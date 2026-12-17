"""Publish the Old Chimes benchmark films to a GitHub release with their SHA-256 manifest.

python -B Tools/moth_release.py <tag> [--edition=Chimes]
Uses the machine's stored git credential for github.com through `git credential fill`;
the token is never printed or written. Re-downloads every asset and checks its digest.
"""
import hashlib,json,os,subprocess,sys,urllib.request,urllib.error
from pathlib import Path
import studio
R=studio.R
REPO='dylandlr/torrid'
API='https://api.github.com'
def token():
    out=subprocess.run(['git','credential','fill'],input='protocol=https\nhost=github.com\n\n',capture_output=True,text=True,check=True).stdout
    fields=dict(line.split('=',1) for line in out.splitlines() if '=' in line)
    secret=fields.get('password')
    if not secret:raise RuntimeError('No stored GitHub credential')
    return secret
def call(method,url,secret,data=None,content_type='application/json',raw=False):
    req=urllib.request.Request(url,data=data,method=method)
    req.add_header('Authorization','Bearer '+secret)
    req.add_header('Accept','application/vnd.github+json')
    req.add_header('X-GitHub-Api-Version','2022-11-28')
    if data is not None:req.add_header('Content-Type',content_type)
    with urllib.request.urlopen(req,timeout=600) as r:
        body=r.read()
    return body if raw else json.loads(body or b'{}')
def main():
    tag=sys.argv[1]
    edition=next((a.split('=')[1] for a in sys.argv if a.startswith('--edition=')),None)
    manifest=json.loads((R/'Docs/Spindle'/('Films'+(edition or '')+'.json')).read_text(encoding='utf-8'))
    assert manifest['release']==tag and manifest['repository']==REPO
    secret=token()
    try:
        release=call('GET',f'{API}/repos/{REPO}/releases/tags/{tag}',secret)
        print('release exists',release['html_url'])
    except urllib.error.HTTPError as e:
        if e.code!=404:raise
        body=json.dumps(dict(tag_name=tag,target_commitish='main',name=f'Old Chimes benchmark films ({tag})',
            body='Five-minute benchmark route through the Old Chimes market in three phases, 1280 x 720 at 12 fps, '
                 'captured from the editor launcher. SHA-256 digests are in SHA256SUMS.txt; the per-stop records are in Docs/Spindle on the project branch.',
            draft=False,prerelease=True)).encode()
        release=call('POST',f'{API}/repos/{REPO}/releases',secret,body)
        print('release created',release['html_url'])
    upload=release['upload_url'].split('{')[0]
    have={a['name']:a for a in release.get('assets',[])}
    folder=studio.S/'Westgate/Bench'/(edition or '')
    files=[(r['name'],R/r['source'],r['sha256']) for r in manifest['films']]+[('SHA256SUMS.txt',folder/'SHA256SUMS.txt',None)]
    for name,path,digest in files:
        if digest:assert hashlib.sha256(path.read_bytes()).hexdigest()==digest,name
        if name in have:print('already uploaded',name);continue
        data=path.read_bytes()
        asset=call('POST',f'{upload}?name={name}',secret,data,'video/mp4' if name.endswith('.mp4') else 'text/plain')
        print('uploaded',name,asset['size'])
    release=call('GET',f'{API}/repos/{REPO}/releases/tags/{tag}',secret)
    checked=[]
    for name,path,digest in files:
        if not digest:continue
        url=f'https://github.com/{REPO}/releases/download/{tag}/{name}'
        with urllib.request.urlopen(url,timeout=900) as r:
            got=hashlib.sha256(r.read()).hexdigest()
        assert got==digest,(name,got,digest)
        checked.append(name)
    record=dict(tag=tag,url=release['html_url'],assets=[a['name'] for a in release['assets']],verified=checked)
    studio.write(R/'Docs/Spindle'/('Release'+(edition or '')+'.json'),json.dumps(record,indent=1)+'\n')
    print('verified',checked,release['html_url'])
if __name__=='__main__':main()
