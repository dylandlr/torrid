"""Curate an offline production handoff. Exclude provider ledgers and machine configuration."""
from pathlib import Path
import json,hashlib,zipfile,re
R=Path(__file__).resolve().parents[1]
files=set()
def add(path):
    f=R/path
    assert f.is_file() and f.resolve().is_relative_to(R) and 'ledger' not in str(f)
    files.add(f)
for f in ['Docs/Exchange.md','Docs/Exchange.html','Source/Torrid/ExchangeRun.inl','Source/Torrid/ReedRun.inl','Content/Models/Exchange.txt']:add(f)
for x in ['BuildExchange.ps1','BuildPerformance.ps1','ImportExchange.ps1','ImportMotion.ps1','PackageExchange.ps1','Explore Exchange.cmd','Play Ash Stairs.cmd',
          'exchange_plan.py','exchange_mesh.py','exchange_layout.py','exchange_studio.py','exchange_bundle.py','import_exchange.py','test_exchange.py','test_exchange_shop.py',
          'test_exchange_plan.py','test_performance.py','motion_tailor.py','motion_build.py','motion_studio.py','import_motion.py','materials.py','movies.py','test_service.py','fish_catalog.py','fish_batch.py']:
    add('Tools/'+x)
for n in ['Brief.json','Plans.json','Imported.json','Meshes.json','SaltExchange.blend','Editions/Solo/SaltExchange.blend','Editions/Solo/Plans.json','Editions/Port/Plans.json']:
    add('Art/Exchange/'+n)
catalog=json.loads((R/'Art/Exchange/Meshes.json').read_text())
for k,row in catalog['assets'].items():
    p=R/('Art/Exchange/Native/SM_EX_'+k+'.fbx')
    assert hashlib.sha256(p.read_bytes()).hexdigest()==row['sha']
    add(p)
for key in set(t[0] for t in catalog['surfaces'].values()):
    for suffix in ['B','N','ORM']:add('Art/Sirocco/T_Dust_'+key+'_'+suffix+'.png')
for f in (R/'Art/Motion/Editions/Atelier').iterdir():
    if f.suffix.lower() in ['.json','.blend','.wav','.fbx']:add(f)
for f in (R/'Previews/Exchange').glob('*'):
    if f.suffix.lower() in ['.png','.mp4','.json']:add(f)
for f in (R/'Previews/Motion/Editions/Atelier').glob('*.png'):add(f)
for f in (R/'Content/AudioSource').glob('VO_EX_Atelier_*.wav'):add(f)
for n in ('Sef','Mara'):
    for f in (R/'Art/Cast'/n).glob('T_*.png'):add(f)
    for suff in ['Fitted.npz',n+'.blend']:add(R/'Art/Cast'/n/suff)
for f in ['Docs/Exchange.html','Docs/Exchange.md']:
    for x in re.findall(r'(?:href="|src="|\]\()([^")]+)',(R/f).read_text(encoding='utf-8-sig')):
        if x.startswith('../') or x.endswith(('.md','.html')):assert (R/'Docs'/x).resolve() in files,x
dest=R/'Builds/Torrid-Salt-Exchange.zip'
digests=[]
with zipfile.ZipFile(dest,'w') as z:
    for f in sorted(files):
        rel=f.relative_to(R).as_posix()
        data=f.read_bytes();digests.append(hashlib.sha256(data).hexdigest()+'  '+rel)
        z.writestr(rel,data,compress_type=zipfile.ZIP_DEFLATED if f.suffix=='.fbx' else zipfile.ZIP_STORED,compresslevel=2)
    z.writestr('SHA256SUMS.txt','\n'.join(digests)+'\n')
with zipfile.ZipFile(dest) as z:
    assert z.testzip() is None
    for row in z.read('SHA256SUMS.txt').decode().splitlines():
        digest,key=row.split('  ',1)
        assert hashlib.sha256(z.read(key)).hexdigest()==digest
    print('Archive verified',len(files)+1,'files',dest.stat().st_size,'bytes')

