"""Produce the Inlay or Oriel increment without rebuilding or changing the Mercer archives."""
from pathlib import Path
import json,hashlib,zipfile
from pack_runtime import R,digest
from restore_runtime import target
def make(oriel=False):
    if not __debug__:raise RuntimeError('Enable release checks')
    data=json.loads((R/'Assets.json').read_text(encoding='utf-8-sig'))
    name='Torrid-Runtime-22.zip' if oriel else 'Torrid-Runtime-21.zip'
    tag='oriel-1' if oriel else 'inlay-1'
    assert data['tag']=='mercer-1'
    out=R/'Saved/Publish'/tag
    out.mkdir(parents=True,exist_ok=True)
    old={n for k,item in data['archives'].items() if k!=name for n in item['files']}
    files=sorted(f'Content/Workshop/Inlay/{part}_Bolt{i}.uasset' for i in range(8) for part in ('T','M'))
    if oriel:files=['Content/Workshop/Oriel/'+k+'_Lantern.uasset' for k in ('M','T')]
    assert not old.intersection(files)
    archive=out/name
    table={}
    for key in files:
        raw=target(key).read_bytes()
        assert not any(s in raw for s in (b'fal_sk_',b'github_pat_',b'-----BEGIN PRIVATE KEY',b'.env.local',b'FAL_KEY=',b'FISH_AUDIO_API_KEY=',b'X-Amz-Signature=',b'fal.media',b'Users/',b'Users\\'))
        table[key]=hashlib.sha256(raw).hexdigest()
    if not archive.exists():
        with zipfile.ZipFile(archive.with_suffix('.partial'),'x') as z:
            for key in files:
                z.writestr(zipfile.ZipInfo(key,(2026,1,1,0,0,0)),target(key).read_bytes(),compress_type=zipfile.ZIP_DEFLATED,compresslevel=1)
        archive.with_suffix('.partial').rename(archive)
    with zipfile.ZipFile(archive) as z:
        assert z.namelist()==files
        for key in files:assert hashlib.sha256(z.read(key)).hexdigest()==table[key]
    record=dict(tag=tag,size=archive.stat().st_size,sha256=digest(archive),files=table)
    assert record['size']<100*1024**2
    assert data['archives'].get(name,record)==record
    data['archives'][name]=record
    (out/'Assets.json').write_text(json.dumps(data,indent=2)+'\n',encoding='utf-8',newline='\n')
    print(name,record['size'],record['sha256'])
if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('--oriel',action='store_true')
    make(parser.parse_args().oriel)
