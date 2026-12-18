"""Fetch and verify the free GitHub release archives associated with this checkout."""
import argparse, hashlib, json, os, re, shutil, tempfile, urllib.request, zipfile
from pathlib import Path, PurePosixPath

ROOT=Path(__file__).resolve().parents[1]
REPO='dylandlr/torrid'
# Released files that Tools/VendorLods.ps1 rewrites with reduction LODs (MESHES in
# Tools/vendor_lods.py). It records each rewrite against its released hash in DERIVED.
LODDED={'Content/Workshop/Motion/Editions/Gait/'+n+'.uasset' for n in
    ('SK_EX_Sef','SK_EX_Sef_Boots','SK_EX_Sef_Breeches','SK_EX_Sef_Jacket','SK_EX_Sef_Belt','SK_EX_Sef_Silk','SK_EX_Mara')}
DERIVED=ROOT/'Art/Vendors/derived.json'
LOD_STEP=r'powershell -NoProfile -ExecutionPolicy Bypass -File Tools\VendorLods.ps1'

def sha(f):
    return hashlib.file_digest(f,'sha256').hexdigest()

def valid(p,digest):
    if not p.is_file():return False
    with p.open('rb') as f:
        if sha(f)==digest:return True
    if p.parent==ROOT/'Art/References/HandR' and p.suffix=='.png':
        from png_public import portable_png
        try:
            return hashlib.sha256(portable_png(p.read_bytes())).hexdigest()==digest
        except ValueError:
            # Incomplete local edits should be reported by the same guard.
            return False
    return False

def target(name):
    rel=PurePosixPath(name)
    if (rel.is_absolute() or '..' in rel.parts or ':' in name or '\\' in name
        or not (name.startswith(('Content/','Art/References/HandR/')) or name in ('Art/AshRow.study','Art/Crick.study','Art/Crick.pcm'))):
        raise ValueError('Unsafe path '+name)
    p=ROOT/rel
    if p.resolve()!=p or not p.is_relative_to(ROOT):raise ValueError('Redirected path '+name)
    return p

def fetch(name,info,tag,folder):
    if folder:
        f=folder/name
        if not valid(f,info['sha256']):raise ValueError('Bad local archive '+name)
        return f
    store=ROOT/'Saved/Restore'/tag
    store.mkdir(parents=True,exist_ok=True)
    f=store/name
    if not valid(f,info['sha256']):
        if f.exists():raise FileExistsError('Existing archive differs '+str(f))
        url=f'https://github.com/{REPO}/releases/download/{tag}/{name}'
        with tempfile.NamedTemporaryFile(dir=store,delete=False) as temp:
            tmp=Path(temp.name)
            try:
                with urllib.request.urlopen(url,timeout=180) as response:
                    shutil.copyfileobj(response,temp)
                temp.close()
                if not valid(tmp,info['sha256']):raise ValueError('Download failed verification '+name)
                os.link(tmp,f)
            finally:
                temp.close()
                tmp.unlink(missing_ok=True)
    return f

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--hand-only',action='store_true',help='Only the supplied Hand R reference')
    parser.add_argument('--archives',type=Path,help='Use a directory of downloaded ZIPs')
    parser.add_argument('--verify',action='store_true',help='Check existing files without downloading or modifying them')
    parser.add_argument('--check-archives',action='store_true',help='Check all archive entries without installing them')
    args=parser.parse_args()
    data=json.loads((ROOT/'Assets.json').read_text(encoding='utf-8-sig'))
    tag=data['tag']
    if data['repository']!=REPO or not re.fullmatch('[a-z0-9-]+',tag):raise ValueError('Unknown release')
    total=0
    record=json.loads(DERIVED.read_text(encoding='utf-8')) if DERIVED.is_file() else {}
    derived,pending=[],[]
    for name,info in data['archives'].items():
        if not re.fullmatch(r'Torrid-(?:Hand-R|Runtime-\d+)\.zip',name):raise ValueError(name)
        if args.hand_only and name!='Torrid-Hand-R.zip':continue
        release=info.get('tag',tag)
        if not re.fullmatch('[a-z0-9-]+',release):raise ValueError('Unknown release')
        files=info['files']
        if args.check_archives:
            path=fetch(name,info,release,args.archives)
            with zipfile.ZipFile(path) as z:
                if sorted(z.namelist())!=sorted(files):raise ValueError('Unexpected archive layout '+name)
                for q,h in files.items():
                    target(q)
                    with z.open(q) as entry:
                        if sha(entry)!=h:raise ValueError(q)
        else:
            missing=[]
            for q,h in files.items():
                p=target(q)
                if valid(p,h):
                    if q in LODDED:pending.append(q)
                    continue
                # A file rewritten by the LOD step passes only as the exact bytes that step
                # recorded, and only if it started from this released file.
                d=record.get(q)
                if d and d['source']==h and valid(p,d['sha256']):
                    derived.append(q)
                    continue
                if p.exists():raise FileExistsError('Local edits preserved at '+q)
                if args.verify:raise FileNotFoundError(q)
                if q in LODDED:pending.append(q)
                missing.append(q)
            if missing:
                path=fetch(name,info,release,args.archives)
                with zipfile.ZipFile(path) as z:
                    for q in missing:
                        p=target(q)
                        p.parent.mkdir(exist_ok=True,parents=True)
                        with tempfile.NamedTemporaryFile(dir=p.parent,delete=False) as temp:
                            tmp=Path(temp.name)
                            try:
                                with z.open(q) as entry:shutil.copyfileobj(entry,temp)
                                temp.close()
                                if not valid(tmp,files[q]):raise ValueError(q)
                                os.link(tmp,p)
                            finally:
                                temp.close()
                                tmp.unlink(missing_ok=True)
        total+=len(files)
        print('Verified',name,len(files),flush=True)
    print('Checked',total,'files')
    if derived:print('Of these',len(derived),'carry the recorded vendor LOD pass from',DERIVED.relative_to(ROOT).as_posix())
    if pending:
        print('Required follow-up: the vendor LOD pass has not run on',len(pending),'released street rig files')
        print('Run:',LOD_STEP)
if __name__=='__main__':main()
