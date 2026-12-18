"""Draft release aaa-character-1: the AAA character, heron and Marl archives with SHA256SUMS (dyl approved, 2026-12-18).

python -B Tools/aaa_release.py   (files from Builds/Release/aaa-character-1)
Uses the stored git credential through moth_release.token(); the token is never printed or written. Creates the
release as a draft (not published, not a prerelease) on the project branch, uploads missing assets, then checks
every asset's size against the local file and writes Saved/AAA/Release.json."""
import json,sys,urllib.error,urllib.parse
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from moth_release import token,call,REPO,API
R=Path(__file__).resolve().parents[1]
TAG='aaa-character-1';BRANCH='claude/project-thread-rah3mb'
D=R/'Builds/Release'/TAG
files=sorted(p for p in D.iterdir() if p.suffix=='.gz')+[D/'SHA256SUMS']
assert len(files)==9 and all(p.stat().st_size<2_000_000_000 for p in files)
secret=token()
drafts=[r for r in call('GET',f'{API}/repos/{REPO}/releases?per_page=100',secret) if r['tag_name']==TAG]
if drafts:release=drafts[0];print('release exists',release['html_url'],'draft',release['draft'],flush=True)
else:
    body=json.dumps(dict(tag_name=TAG,target_commitish=BRANCH,name='AAA character: Oakum, Bistre (Brine, Marl), heron',draft=True,prerelease=False,
        body='Art and Unreal Content for the AAA character pass: Oakum (player edition), Bistre Brine and Marl heads with their '
             'hair-pipeline outputs and strand grooms, the quay heron. Untar at the repository root. SHA-256 digests in SHA256SUMS. '
             'Built on '+BRANCH+'; see Saved/AAA/STATUS.md there.')).encode()
    release=call('POST',f'{API}/repos/{REPO}/releases',secret,body);print('release created',release['html_url'],'draft',release['draft'],flush=True)
assert release['draft'] and not release['prerelease']
upload=release['upload_url'].split('{')[0]
have={a['name']:a for a in call('GET',f"{API}/repos/{REPO}/releases/{release['id']}/assets?per_page=100",secret)}
for p in files:
    if p.name in have and have[p.name]['size']==p.stat().st_size and have[p.name]['state']=='uploaded':print('already',p.name,flush=True);continue
    if p.name in have:call('DELETE',f"{API}/repos/{REPO}/releases/assets/{have[p.name]['id']}",secret,raw=True)
    a=call('POST',upload+'?name='+urllib.parse.quote(p.name),secret,p.read_bytes(),'application/octet-stream' if p.suffix=='.gz' else 'text/plain')
    print('uploaded',p.name,a['size'],flush=True)
assets=call('GET',f"{API}/repos/{REPO}/releases/{release['id']}/assets?per_page=100",secret)
got={a['name']:(a['size'],a['state']) for a in assets}
check={p.name:dict(local=p.stat().st_size,remote=got.get(p.name,(None,None))[0],state=got.get(p.name,(None,None))[1]) for p in files}
ok=all(v['local']==v['remote'] and v['state']=='uploaded' for v in check.values())
rel=call('GET',f"{API}/repos/{REPO}/releases/{release['id']}",secret)
rec=dict(tag=TAG,url=rel['html_url'],draft=rel['draft'],prerelease=rel['prerelease'],target=rel['target_commitish'],assets=check,sizes_match=ok)
(R/'Saved/AAA/Release.json').write_text(json.dumps(rec,indent=2))
print('RELEASE',json.dumps(rec),flush=True)
