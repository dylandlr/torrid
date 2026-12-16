"""Fixed-input first-person Unreal verification with isolated user directories."""
from pathlib import Path
from PIL import Image,ImageStat
import os,sys,re,time,json,hashlib,subprocess,shutil
import studio
R=studio.R
D=studio.S/'Velum'
P=studio.S/'Opal/Preview'
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def check_hand_pixels(frame,im):
    # Only for this fixed route and light. Gray fallback still reports all 13 mips.
    rect={96:(.389,.506,.474,.61),126:(.371,.47,.454,.615)}[frame]
    patch=im.crop(tuple(round(val*im.size[i%2]) for i,val in enumerate(rect)))
    r,g,b=ImageStat.Stat(patch.convert('RGB')).mean
    if r-g<20 or r-b<30:raise ValueError(f'Check fallback shader on frame {frame}: {r:.1f} {g:.1f} {b:.1f}')

def windows_control(edition):
    recorded=D/('BrineHD' if edition=='Brine' else 'MarlRelay')
    if (recorded/'Result.json').is_file():return recorded
    return studio.S/'Nacre'/(edition+'ControlWindows')

def run(tag):
    nacre='--nacre' in sys.argv
    series='Nacre' if nacre else 'Velum'
    folder_root=studio.S/series
    assert __debug__ and re.fullmatch('[a-zA-Z0-9]+',tag)
    edition='Marl' if '--marl' in sys.argv else 'Brine'
    width,height=(1920,1080) if '--hd' in sys.argv else (1280,720)
    windows='--windows' in sys.argv
    old='--control' in sys.argv
    project=R if nacre or '--main' in sys.argv else P
    user=folder_root/tag
    exe=Path(os.environ.get('UE_ROOT',r'C:\Program Files\Epic Games\UE_5.9'))/'Engine/Binaries/Win64/UnrealEditor.exe'
    log=user/'Run.log'
    folder=user/'Saved/Screenshots'
    cmd=[str(exe),str(project/'Torrid.uproject'),'-game','-DDC=(InstalledEnginePak,ZenLocal(ReadOnly=true),Local)','-LocalDataCachePath='+str(R/'Saved/HandPreviewCache')]
    module=project/'Binaries/Win64/UnrealEditor-Torrid.dll'
    if windows:
        module=R/'Builds'/('Nacre' if nacre else 'Oriel' if '--oriel' in sys.argv else 'Relay' if '--relay' in sys.argv else 'Velum')/'Windows/Torrid/Binaries/Win64/Torrid.exe'
        cmd=[str(module)]
    cmd+=['-AshStairs','-WideCity','-HandsStudy','-Rigger','-RiggerFilm','-RiggerEdition='+edition,'-Weave','-Iris','-Livery','-Ochre','-usefixedtimestep','-fps=24','-NoGamepad','-DisablePlugins=XInputDevice,ModelContextProtocol','-NoSteam','-NoScreenMessages','-RenderOffscreen','-windowed',f'-ResX={width}',f'-ResY={height}','-ForceRes','-Unattended','-NoSound','-NoSplash','-NoLiveCoding','-NoP4','-UserDir='+str(user),'-AbsLog='+str(log),'-ExecCmds=r.DynamicRes.OperationMode 0,r.ScreenPercentage 100']
    if nacre and not windows:cmd.insert(-1,'-ini:Engine:[DevOptions.Shaders]:bAllowAsynchronousShaderCompiling=False')
    if '--sharp' in sys.argv:cmd[-1]+=',r.DepthOfFieldQuality 0,r.AntiAliasingMethod 1,r.MotionBlurQuality 0'
    if old:cmd+=['-EmberHands' if nacre else '-LegacyFocus']
    before=D/(edition+('Control' if windows else 'EditorControl'))/'Saved/Screenshots'
    if nacre:
        before=(windows_control(edition) if windows else folder_root/(edition+'Control'))/'Saved/Screenshots'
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
            studio.event('Unreal',tag+' / '+label,'Scripted player input, '+edition+f' at {width} × {height}.',p,'Reference' if old else 'Review',(before/p.name) if not old and (before/p.name).is_file() else None)
        studio.job('Unreal',series+' / '+tag,'Camera inspection, sprint and prop contact. '+edition,'running',len(list(folder.glob('Rigger????.png'))),480)
    if '--read' not in sys.argv:
        assert shutil.disk_usage(R).free>3*1024**3
        user.mkdir(parents=True,exist_ok=False)
        studio.job('Unreal',series+' / '+tag,'Loading fixed-input route','running',0,480)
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
    model,material=('Nacre','M_Nacre') if nacre and not old else ('Ember','M_Palm')
    assert f'RILL HANDS {model} paired bind 51 / {material}' in t
    if not old and '--sharp' not in sys.argv:
        maps=re.findall(r'VELUM map (\d+) (\w+) (\w+) (\d+x\d+) mips (\d+/\d+) srgb (\d)',t)
        for j in ('96','126','464'):
            for mat,base in [(material,''),('M_Patina_Leather','Grain'),('M_Patina_Brass','Alloy')]:
                got={name:(size,mips,srgb) for f,m,name,size,mips,srgb in maps if f==j and m==mat}
                names=['Albedo','Normal','Roughness'] if not base else [base+n for n in ('Base','Normal','Masks')]
                assert got=={n:('4096x4096','13/13',str(int(n==names[0]))) for n in names},(j,mat,got)
    if not old:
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
            assert im.size==(width,height)
            if nacre and i in (96,126):check_hand_pixels(i,im)
            if i in labels:assert max(ImageStat.Stat(im).stddev[:3])>18
    data=dict(size=[width,height],edition=edition,tag=tag,module=module_hash,mask=mask,samples=samples,poses=poses,frames=[digest(p) for p in files],log=digest(log),maps=re.findall(r'VELUM map (.*)',t),models=re.findall(r'RILL HANDS (.*)',t))
    studio.write(user/'Result.json',json.dumps(data,indent=1))
    studio.job('Unreal',series+' / '+tag,'480 frames and 80 input samples checked','done',480,480)
if __name__=='__main__':run(sys.argv[1])
