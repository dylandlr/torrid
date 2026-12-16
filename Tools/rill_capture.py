"""Fixed-input first-person Unreal verification with isolated user directories."""
from pathlib import Path
from PIL import Image,ImageStat
import os,sys,re,time,json,hashlib,subprocess,shutil
import studio
R=studio.R
D=studio.S/'Rill'
P=studio.S/'Opal/Preview'
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def run(tag):
    assert __debug__ and re.fullmatch('[a-zA-Z0-9]+',tag)
    edition='Marl' if '--marl' in sys.argv else 'Brine'
    windows='--windows' in sys.argv
    old='--original' in sys.argv
    project=R if '--main' in sys.argv else P
    user=D/tag
    exe=Path(os.environ.get('UE_ROOT',r'C:\Program Files\Epic Games\UE_5.9'))/'Engine/Binaries/Win64/UnrealEditor.exe'
    log=user/'Run.log'
    folder=user/'Saved/Screenshots'
    cmd=[str(exe),str(project/'Torrid.uproject'),'-game','-DDC=(InstalledEnginePak,ZenLocal(ReadOnly=true),Local)','-LocalDataCachePath='+str(R/'Saved/HandPreviewCache')]
    module=project/'Binaries/Win64/UnrealEditor-Torrid.dll'
    if windows:
        module=R/'Builds'/'Rill'/'Windows/Torrid/Binaries/Win64/Torrid.exe'
        cmd=[str(module)]
    cmd+=['-AshStairs','-WideCity','-HandsStudy','-Rigger','-RiggerFilm','-RiggerEdition='+edition,'-Weave','-Iris','-Livery','-Ochre','-usefixedtimestep','-fps=24','-NoGamepad','-DisablePlugins=XInputDevice,ModelContextProtocol','-NoSteam','-NoScreenMessages','-RenderOffscreen','-windowed','-ResX=1280','-ResY=720','-ForceRes','-Unattended','-NoSound','-NoSplash','-NoLiveCoding','-NoP4','-UserDir='+str(user),'-AbsLog='+str(log),'-ini:Engine:[SystemSettings]:r.Streaming.Boost=2.5,[SystemSettings]:r.Streaming.FramesForFullUpdate=1,[SystemSettings]:r.Streaming.MaxTempMemoryAllowed=192','-ExecCmds=r.DynamicRes.OperationMode 0,r.ScreenPercentage 100']
    if old:cmd+=['-OriginalHands']
    before=D/('MarlControl' if edition=='Marl' else 'WindowsControl' if windows else 'Control')/'Saved/Screenshots'
    labels={34:'Look down',45:'Stride',96:'Open hand',109:'Close',126:'Knuckles',170:'Seed',210:'Listen',263:'Run',328:'Body check',464:'Reach'}
    seen=set()
    module_hash=digest(module)
    def report():
        for i,label in labels.items():
            p=folder/f'Rigger{i:04d}.png'
            if i in seen or not p.exists():continue
            try:
                with Image.open(p) as im:im.verify()
            except (OSError,SyntaxError):continue
            seen.add(i)
            studio.event('Unreal',tag+' / '+label,'Scripted player input, '+edition+' at 1280 × 720.',p,'Reference' if old else 'Review',(before/p.name) if not old and (before/p.name).is_file() else None)
        studio.job('Unreal','Rill / '+tag,'Camera inspection, sprint and prop contact. '+edition,'running',len(list(folder.glob('Rigger????.png'))),480)
    if '--read' not in sys.argv:
        assert shutil.disk_usage(R).free>3*1024**3
        user.mkdir(parents=True,exist_ok=False)
        studio.job('Unreal','Rill / '+tag,'Loading fixed-input route','running',0,480)
        start=time.monotonic()
        with subprocess.Popen(cmd,cwd=module.parent if windows else project,creationflags=subprocess.CREATE_NO_WINDOW) as proc:
            try:
                while proc.poll() is None:
                    report();time.sleep(2)
                    if time.monotonic()-start>1200:raise TimeoutError(tag)
                assert proc.returncode==0,proc.returncode
            finally:
                if proc.poll() is None:proc.kill()
    report()
    t=log.read_text(errors='replace')
    bad=[l[:216] for l in t.splitlines() if re.search(': Error:|Fatal error|Ensure condition failed|Failed to compile Material|missing usage flag|GetInitialMipData failed for /Game/',l) and 'LogHttpConnection: Error: errors.com.epicgames.httpserver.socket_send_failure' not in l]
    assert not bad,bad[:3]
    assert f'RIGGER edition {edition}' in t
    mask=int(re.search(r'RIGGER complete 480 mask (\d+)',t)[1])
    samples=re.findall('RIGGER frame (.*)',t)
    poses=re.findall('WEAVE sample (.*)',t)
    print('mask',mask,'samples',len(samples),'fits',len(poses),flush=True)
    if old:assert 'RILL HANDS' not in t
    if not old:
        assert 'RILL HANDS Ember paired bind 51 / M_Palm' in t
        ref=json.loads((before.parents[1]/'Result.json').read_text())
        assert mask==ref['mask'] and samples==ref['samples'] and poses==ref['poses']
    assert len(samples)==len(poses)==80 and all(mask&(1<<k) for k in [0,1,2,6,11,12])
    assert {int(x.split()[4]) for x in samples}=={0,1,2}
    assert {int(x.split()[2]) for x in poses}=={0,1,2}
    files=sorted(folder.glob('Rigger????.png'))
    assert len(files)==480 and module_hash==digest(module)
    for i,p in enumerate(files):
        assert p.name==f'Rigger{i:04d}.png'
        with Image.open(p) as im:
            assert im.size==(1280,720)
            if i in labels:assert max(ImageStat.Stat(im).stddev[:3])>18
    data=dict(edition=edition,tag=tag,module=module_hash,mask=mask,samples=samples,poses=poses,frames=[digest(p) for p in files],log=digest(log),models=re.findall(r'RILL HANDS (.*)',t))
    studio.write(user/'Result.json',json.dumps(data,indent=1))
    studio.job('Unreal','Rill / '+tag,'480 frames and 80 input samples checked','done',480,480)
if __name__=='__main__':run(sys.argv[1])
