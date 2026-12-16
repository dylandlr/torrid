"""Install only auditioned ElevenLabs effects into the open project and its final review.
Default is a dry run. Supply --apply followed by the exact effect names.
"""
from pathlib import Path
import json, subprocess, sys, os, uuid, hashlib, argparse
import eleven_master as m

R=m.ROOT
VAULT=m.TAKES/'Legacy'
RECEIPTS=m.TAKES/'Releases'
PREVIEW=R/'Saved/Studio/Final/Preview'
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def safe(root,rel):
    path=root/rel
    if path.resolve()!=path or not path.is_file():raise ValueError(path)
    return path

def write(path,data):
    if path.resolve()!=path:raise ValueError(path)
    path.parent.mkdir(exist_ok=True,parents=True)
    temp=path.with_name('.'+uuid.uuid4().hex+'.part')
    with temp.open('xb') as fp:fp.write(data)
    os.replace(temp,path)

def wavs(root):
    return {p.stem:sha(p) for p in (root/'Content/AudioSource').glob('*.wav')}

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--apply', action='store_true')
    ap.add_argument('names',nargs='+',choices=sorted(m.NAMES))
    args=ap.parse_args()
    if not __debug__:raise RuntimeError('Use normal Python with checks enabled')
    subprocess.run([sys.executable,'-B',str(R/'Tools/eleven_master.py'),'--verify'],check=True)
    evidence=json.loads(m.REPORT.read_text())
    plan=sorted(set(args.names))
    roots=[R]+[p for p in (PREVIEW,R/'Saved/Studio/Opal/Preview') if (p/'Torrid.uproject').is_file()]
    pre={rt:wavs(rt) for rt in roots}
    for d in pre.values():
        assert len(d)==345 and len(set(d)-m.NAMES)==240
        assert sum(n.startswith(('Trial','VO_')) for n in d)==233
    jobs=[]
    for name in plan:
        info=evidence['outputs'][name]
        assert info['takes'] and name in m.GROUPS[info['group']]
        src=m.destination(name)
        assert src.name==info['file'] and sha(src)==info['sha256']
        m.stats(name,src.read_bytes())
        rel=Path('Art' if name=='Crick' else 'Content/AudioSource')/src.name
        for rt in roots:
            target=safe(rt,rel)
            if sha(target)==sha(src):continue
            if target.stat().st_size!=src.stat().st_size:raise ValueError('Length changed '+name)
            backup=VAULT/sha(target)/target.name
            if backup.exists() and sha(backup)!=sha(target):raise ValueError('Backup conflict')
            jobs.append((target,src,backup,sha(target),sha(src)))
    print('Ready:',len(jobs),'file updates for',plan)
    if not args.apply or not jobs:return
    completed=[]
    for target,_,backup,old,_ in jobs:
        if not backup.exists():write(backup,target.read_bytes())
        assert sha(backup)==old
    before={name:digest for name,digest in pre[R].items() if name not in m.NAMES}
    try:
        for target,src,backup,old,new in jobs:
            assert sha(target)==old
            write(target,src.read_bytes())
            completed.append((target,backup))
            assert sha(target)==new
        for root in roots:
            after=wavs(root)
            assert set(after)==set(pre[root])
            assert {name for name in after if after[name]!=pre[root][name]}<=set(plan)
        report={'protected':before,'master_provenance':evidence,'changes':[
          dict(target=str(t.relative_to(R)),backup=str(b.relative_to(R)),old=old,new=new) for t,_,b,old,new in jobs]}
        receipt=RECEIPTS/(uuid.uuid4().hex+'.json')
        write(receipt,json.dumps(report,indent=2).encode())
        print('Verified 233 voices and 7 music files unchanged.',receipt)
    except BaseException:
        for target,backup in reversed(completed):write(target,backup.read_bytes())
        raise
if __name__=='__main__':main()
