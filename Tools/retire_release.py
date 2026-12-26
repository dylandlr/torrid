"""Draft release retire-2026-12-17: the superseded-asset archives with their SHA-256 manifest.

python -B Tools/retire_release.py                 (files from Saved/Retire/2026-12-17)
python -B Tools/retire_release.py --publish       (same, but not a draft)
python -B Tools/retire_release.py --dir=<path>    (archives elsewhere, e.g. the main checkout
                                                   while this script runs from a worktree)

Companion to Docs/Retire/2026-12-17.md, which lists every archived file and why it was superseded.
dyl chose archive only, delete nothing, so this script never removes anything: it uploads the tars
that already sit on the machine, then re-downloads each asset through the API and checks its digest
against SHA256SUMS.txt. Uses the machine's stored git credential through moth_release.token(); the
token is never printed or written. Writes the record to Saved/Retire/2026-12-17/Release.json, which
is outside git, so the checkout stays clean.
"""
import hashlib,json,sys,urllib.error,urllib.parse,urllib.request
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from moth_release import token,call,REPO,API
R=Path(__file__).resolve().parents[1]
TAG='retire-2026-12-17'
D=next((Path(a.split('=',1)[1]) for a in sys.argv[1:] if a.startswith('--dir=')),R/'Saved/Retire'/TAG.removeprefix('retire-'))
DRAFT='--publish' not in sys.argv

def manifest():
    """(name, path, digest) for every tar in SHA256SUMS.txt, then the manifest itself."""
    lines=[l for l in (D/'SHA256SUMS.txt').read_text(encoding='utf-8').splitlines() if l.strip()]
    files=[]
    for line in lines:
        digest,name=line.split(None,1)
        name=name.strip().lstrip('*')
        assert len(digest)==64 and name.endswith('.tar'),line
        files.append((name,D/name,digest))
    assert files,'empty manifest'
    return files+[('SHA256SUMS.txt',D/'SHA256SUMS.txt',None)]

def fetch(url,secret):
    req=urllib.request.Request(url)
    req.add_header('Authorization','Bearer '+secret)
    req.add_header('Accept','application/octet-stream')
    req.add_header('X-GitHub-Api-Version','2022-11-28')
    digest=hashlib.sha256()
    with urllib.request.urlopen(req,timeout=1800) as r:
        for chunk in iter(lambda:r.read(1<<20),b''):digest.update(chunk)
    return digest.hexdigest()

def main():
    files=manifest()
    for name,path,digest in files:
        assert path.is_file(),f'missing {path}'
        if digest:
            got=hashlib.sha256(path.read_bytes()).hexdigest()
            assert got==digest,(name,got,digest)
            print('local ok',name,path.stat().st_size,flush=True)
    secret=token()
    try:
        release=call('GET',f'{API}/repos/{REPO}/releases/tags/{TAG}',secret)
        print('release exists',release['html_url'],'draft',release['draft'],flush=True)
    except urllib.error.HTTPError as e:
        if e.code!=404:raise
        release=None
    if release is None:
        # A draft release has no tag yet, so the tag lookup above misses it; list instead.
        release=next((r for r in call('GET',f'{API}/repos/{REPO}/releases?per_page=100',secret) if r['tag_name']==TAG),None)
        if release:print('draft exists',release['html_url'],flush=True)
    if release is None:
        body=json.dumps(dict(tag_name=TAG,target_commitish='main',name='Superseded assets, 17 December 2026',draft=DRAFT,prerelease=False,
            body='Archives of the superseded Art/ and Content/ files listed in Docs/Retire/2026-12-17.md: the Rill hand fits, '
                 'the Iris Rig.blend rest meshes and SK_Rigger_Iris, the Cloth motion edition, and the Kohl, Sable and Bell preview '
                 'scenes. Untar at the repository root. SHA-256 digests in SHA256SUMS.txt. Nothing was deleted from the machine: '
                 'this release is a copy, not a move.')).encode()
        release=call('POST',f'{API}/repos/{REPO}/releases',secret,body)
        print('release created',release['html_url'],'draft',release['draft'],flush=True)
    upload=release['upload_url'].split('{')[0]
    have={a['name']:a for a in call('GET',f"{API}/repos/{REPO}/releases/{release['id']}/assets?per_page=100",secret)}
    for name,path,digest in files:
        size=path.stat().st_size
        if name in have and have[name]['size']==size and have[name]['state']=='uploaded':
            print('already',name,flush=True);continue
        if name in have:call('DELETE',f"{API}/repos/{REPO}/releases/assets/{have[name]['id']}",secret,raw=True)
        asset=call('POST',upload+'?name='+urllib.parse.quote(name),secret,path.read_bytes(),
                   'application/x-tar' if name.endswith('.tar') else 'text/plain')
        print('uploaded',name,asset['size'],flush=True)
    assets={a['name']:a for a in call('GET',f"{API}/repos/{REPO}/releases/{release['id']}/assets?per_page=100",secret)}
    checked={}
    for name,path,digest in files:
        a=assets.get(name)
        assert a and a['state']=='uploaded' and a['size']==path.stat().st_size,(name,a and a['size'],path.stat().st_size)
        if not digest:continue
        got=fetch(f"{API}/repos/{REPO}/releases/assets/{a['id']}",secret)
        assert got==digest,(name,got,digest)
        checked[name]=digest
        print('downloaded ok',name,digest,flush=True)
    release=call('GET',f"{API}/repos/{REPO}/releases/{release['id']}",secret)
    record=dict(tag=TAG,url=release['html_url'],draft=release['draft'],prerelease=release['prerelease'],
                target=release['target_commitish'],assets={n:a['size'] for n,a in assets.items()},verified=checked)
    (D/'Release.json').write_text(json.dumps(record,indent=1)+'\n',encoding='utf-8')
    print('RELEASE',json.dumps(record),flush=True)
if __name__=='__main__':main()
