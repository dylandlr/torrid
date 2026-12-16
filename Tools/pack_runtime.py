"""Build reproducible runtime release archives. Does not upload or use Git credentials."""
from pathlib import Path
from png_public import portable_png
import os,hashlib,json,zipfile,sys,re
R=Path(__file__).resolve().parents[1]
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def pack(tag):
    assert __debug__ and re.fullmatch('[a-z0-9-]+',tag)
    out=R/'Saved/Publish'/tag
    out.mkdir(parents=True,exist_ok=True)
    runtime=[p for p in sorted((R/'Content').rglob('*')) if p.is_file() and not {'Developers','Collections'}.intersection(p.parts)]
    runtime.extend(R/'Art'/n for n in ('AshRow.study','Crick.study','Crick.pcm'))
    allowed={'.uasset','.wav','.reel','.tide','.json','.txt','.vis','.png','.face','.rig','.train','.ttf','.bmp','.study','.pcm'}
    assert all(p.suffix.lower() in allowed for p in runtime)
    hand=R/'Art/References/HandR'
    meta=json.loads((hand/'Reference.json').read_text())
    assert set(meta['files'])=={'Hand-R.blend','Hand-R.glb','Studio.png','Palm.png','Detail.png','Open.png','Maps/Albedo.png','Maps/Roughness.png','Maps/Normal.png'}
    batches={'Hand-R':[hand/n for n in meta['files']]}
    total=0;index=1
    for p in runtime:
        size=p.stat().st_size
        if total+size>430*1024**2:
            total=0;index+=1
        batches.setdefault(f'Runtime-{index:02}',[]).append(p)
        total+=size
    manifest={'repository':'dylandlr/torrid','tag':tag,'archives':{}}
    for batch,files in batches.items():
        name='Torrid-'+batch+'.zip'
        f=out/name
        entries={}
        if f.exists():
            with zipfile.ZipFile(f) as z:
                assert z.namelist()==[p.relative_to(R).as_posix() for p in files]
                for p in files:
                    q=p.relative_to(R).as_posix()
                    entries[q]=hashlib.sha256(portable_png(p.read_bytes())).hexdigest() if batch=='Hand-R' and p.parent==hand and p.suffix=='.png' else digest(p)
                    assert entries[q]==hashlib.sha256(z.read(q)).hexdigest()
        else:
            with zipfile.ZipFile(out/(name+'.partial'),'w',compression=zipfile.ZIP_DEFLATED,compresslevel=1) as z:
                for p in files:
                    q=p.relative_to(R).as_posix()
                    assert p.resolve()==p and not p.is_symlink()
                    data=p.read_bytes()
                    assert not any(x in data for x in [b'fal_sk_',b'github_pat_',b'-----BEGIN PRIVATE KEY',b'.env.local',b'FAL_KEY=',b'FISH_AUDIO_API_KEY=',b'X-Amz-Signature=']),q
                    if p.suffix in ('.json','.txt'):assert b'fal.media' not in data and b'Bearer ' not in data,q
                    if batch=='Hand-R':
                        rel=p.relative_to(hand).as_posix()
                        if p.suffix=='.png' and p.parent==hand:data=portable_png(data)
                        else:assert hashlib.sha256(data).hexdigest()==meta['files'][rel]
                    entries[q]=hashlib.sha256(data).hexdigest()
                    info=zipfile.ZipInfo(q,(2026,1,1,0,0,0))
                    store=p.suffix.lower() in ('.png','.reel')
                    z.writestr(info,data,compress_type=zipfile.ZIP_STORED if store else zipfile.ZIP_DEFLATED,compresslevel=1)
            (out/(name+'.partial')).rename(f)
        assert f.stat().st_size<2*1024**3
        manifest['archives'][name]=dict(size=f.stat().st_size,sha256=digest(f),files=entries)
        print(name,len(files),f.stat().st_size,flush=True)
    dest=out/'Assets.json'
    dest.write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf8')
    print('Verified',len(runtime),'runtime files and',len(meta['files']),'reference files')
if __name__=='__main__':pack(sys.argv[1])
