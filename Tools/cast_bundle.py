"""Bundle the editable cast and verification evidence. Include only known project assets."""
import hashlib,json,zipfile,re
from pathlib import Path
R=Path(__file__).resolve().parents[1]
P=R/'Previews/Cast'
files=set()
def add(p):
    assert p.is_file() and p.resolve().is_relative_to(R)
    files.add(p)
for f in ['Docs/Cast.md','Docs/Cast.html','Docs/FitCast.html','Art/Cast/Receipts.json','Art/Cast/Roles.json','Art/Cast/MaraBare.png','Previews/Cast/Cast.mp4','Previews/Cast/Parity.json']:
    add(R/f)
for k in ['Sef','Mara']:
    p=R/'Art/Cast'/k
    src=json.loads((p/'Bind.json').read_text())
    receipt=json.loads((p/'Verified.json').read_text())
    assert receipt['hashes']=={**src['maps'],**src['fbx']}
    for f,sig in receipt['hashes'].items():
        assert re.fullmatch(r'[A-Za-z_0-9]+\.(fbx|png)',f) and hashlib.sha256((p/f).read_bytes()).hexdigest()==sig
        add(p/f)
    for suffix in ['.blend','.glb']:add(p/(k+suffix))
    for f in ['Bind.json','Verified.json','FaceCheck.png']:add(p/f)
    for suffix in ['.png','Fit.png']:add(p.parent/(k+suffix))
    for suffix in ['Game','Turn','Counter','Lids','Portrait','Side','Body','Blink']:add(P/(k+suffix+'.png'))
    add(R/'Content/AudioSource'/('VO_'+k.lower()+'.wav'))
for f in ['BuildCast.ps1','PackageCast.ps1','ImportCast.ps1','import_cast.py','test_cast_pipeline.py','check_cast.py','principal_rig.py','works_finish.py','movies.py','test_service.py','test_reeds.py','materials.py','Play Ash Stairs.cmd']:
    add(R/'Tools'/f)
for f in ['gate','source','measure','finish','trim','mesh','groom','rig','studio','reload','bundle']:add(R/'Tools'/('cast_'+f+'.py'))
for f in ['CastRun.inl','ReedRun.inl']:add(R/'Source/Torrid'/f)
for path in (P/'Shop').glob('*.png'):add(path)
for file in ('MaraGame.png','MaraTurn.png','MaraLids.png','MaraCounter.png','Parity.json'):
    add(P/'Auditions/Mara'/file)
dest=R/'Builds/Torrid-Cast.zip'
digest=[]
with zipfile.ZipFile(dest,'w',compression=zipfile.ZIP_STORED) as z:
    for path in sorted(files):
        rel=path.relative_to(R).as_posix()
        data=path.read_bytes()
        digest.append(hashlib.sha256(data).hexdigest()+'  '+rel)
        z.writestr(rel,data,compress_type=zipfile.ZIP_DEFLATED if path.suffix in ['.glb','.blend','.fbx'] else zipfile.ZIP_STORED,compresslevel=2)
    z.writestr('SHA256SUMS.txt','\n'.join(digest)+'\n')
with zipfile.ZipFile(dest) as z:
    assert z.testzip() is None
    assert len(z.namelist())==len(files)+1
    for row in z.read('SHA256SUMS.txt').decode().splitlines():
        sig,key=row.split('  ',1)
        assert hashlib.sha256(z.read(key)).hexdigest()==sig,key
    print(dest,len(files)+1,'files',dest.stat().st_size,'bytes, all CRCs passed')
