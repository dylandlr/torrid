"""Stage a code-only Mercer build using the unchanged cooked Canopy archives."""
from pathlib import Path
import json, os, shutil
from studio_streets import R, D, digest
import studio
src=R/'Builds/Canopy/Windows'
dst=R/'Builds/Mercer/Windows'
game=Path('Torrid/Binaries/Win64/Torrid.exe')
assert __debug__ and not dst.exists()
assert digest(R/'Binaries/Win64/Torrid.exe')!=digest(src/game)
assert "Result: Succeeded" in (D/'Cases/Game.log').read_text(encoding="utf-8-sig",errors="replace")
assert json.loads((D/'CasesMain/Receipt.json').read_text())['sites']==json.loads((D/'CasesFit/Receipt.json').read_text())['sites']
assert json.loads((D/'CasesMain/Paths.json').read_text())['rooms']==json.loads((D/'CasesFit/Paths.json').read_text())['rooms']
assert json.loads((D/'Cases/Main/Proof.json').read_text())['poses']==json.loads((D/'Cases/Seal/Proof.json').read_text())['poses']
for n,h in json.loads((D/'Cases/Source.json').read_text()).items():assert digest(R/'Source/Torrid'/n)==h
# Private executable and libraries cost about 450 MiB. Reserve another
# 256 MiB for all packaged captures and at least a GiB of free space.
assert shutil.disk_usage(R).free>1776*1024**2
manifest=json.loads((studio.D/'CanopyAudio.json').read_text())
assert digest(src/'Torrid/Content/Paks/Torrid-Windows.pak')==manifest['pak']
assert not any(p.is_symlink() or getattr(p,'is_junction',lambda: False)() for p in src.rglob('*'))
def wanted(q):
    if len(q.parts)==1:
        return q.suffix in ('.cmd','.txt','.exe') and not q.name.startswith('Manifest_')
    return q.parts[0] in ('Engine','Torrid') and 'Saved' not in q.parts and q.suffix.lower()!='.sav'
files=[p.relative_to(src) for p in src.rglob('*') if p.is_file() and wanted(p.relative_to(src))]
assert game in files and Path('Torrid.exe') in files
dst.mkdir(parents=True,exist_ok=False)
shared={}; total=0
for q in files:
    file=src/q
    out=dst/q
    out.parent.mkdir(parents=True,exist_ok=True)
    assert not out.exists()
    if q.parent==Path('Torrid/Content/Paks') and q.suffix in ('.pak','.ucas','.utoc'):
        os.link(file,out)
        assert out.samefile(file)
        shared[q.as_posix()]=digest(file)
        continue
    if q==game:file=R/'Binaries/Win64/Torrid.exe'
    with file.open('rb') as a,out.open('xb') as b:shutil.copyfileobj(a,b)
    assert digest(out)==digest(file)
    total+=file.stat().st_size
launcher=(src/'Walk the Exchanges.cmd').read_text().replace('-WideCity','-WideCity -AtMercer').replace('ExchangeVisit','ShopVisit')
assert '-AtMercer' in launcher and 'ShopVisit' in launcher
with (dst/'Walk the Shops.cmd').open('x') as f:f.write(launcher)
with (dst/'Controls.txt').open('a') as f:
    f.write('\nWalk the Shops starts at the Green Market with a separate ShopVisit folder.\nMercer shares immutable cooked files with Canopy via NTFS hard links. Replace whole files when upgrading. Editing a shared file in place will affect both builds.\n')
assert shared
studio.write(D/'Cases/Stage.json',json.dumps(dict(binary=digest(dst/game),old=digest(src/game),shared=shared,new_bytes=total,launcher=digest(dst/'Walk the Shops.cmd')),indent=2))
print(len(files),'files staged,',total,'private bytes,',len(shared),'shared archives')
studio.event('Export','Mercer / Windows','Fresh game executable with unchanged Canopy archives. Testing the package now.',D/'Cases/Stage.json','Testing')

