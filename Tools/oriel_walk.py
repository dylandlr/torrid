"""Repeatable walking inspection of the upper window lights. Render-only, with an isolated user directory."""
from pathlib import Path
import time,json,hashlib,os,sys,subprocess,shutil,re
from PIL import Image,ImageStat,ImageChops
import studio

R=studio.R
D=studio.S/'Pavement'
P=studio.S/'Opal/Preview'
M=P/'Content/Workshop/Sirocco'
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def surfaces(directory=M):
    return {p.name:digest(p) for p in sorted(directory.glob('M_Dust_*.uasset'))}
def run(tag):
    assert __debug__ and re.fullmatch('[A-Za-z]+',tag)
    plain='--plain' in sys.argv
    windows='--windows' in sys.argv
    project=R if windows or '--main' in sys.argv else P
    module=R/'Builds'/'Oriel'/'Windows/Torrid/Binaries/Win64/Torrid.exe' if windows else project/'Binaries/Win64/UnrealEditor-Torrid.dll'
    started=digest(module)
    materials=project/'Content/Workshop/Sirocco'
    user=D/'Oriel'/tag
    log=user/'Run.log'
    shots=user/'Saved/Screenshots'
    if '--read' not in sys.argv: assert shutil.disk_usage(R).free>(1408 if windows else 2000)*1024**2  # Windows reuses cooked data, reserve 1 GiB plus twice the measured output
    if '--read' not in sys.argv:
        user.mkdir(exist_ok=False,parents=True)
        mats=surfaces(materials)
        (user/'Materials.json').write_text(json.dumps(mats,indent=2))
        exe=Path(os.environ.get('UE_ROOT',r'C:\Program Files\Epic Games\UE_5.9'))/'Engine/Binaries/Win64/UnrealEditor.exe'
        args=['-game','-DisablePlugins=ModelContextProtocol','-AshStairs','-WideCity','-HallCheck','-GlassWalk','-usefixedtimestep','-fps=24','-RenderOffscreen','-windowed','-ResX=1280','-ResY=720','-ForceRes','-Unattended','-NoSound','-NoScreenMessages','-NoSplash','-NoP4','-NoLiveCoding','-NoGamepad','-NoSteam','-ini:Engine:[SystemSettings]:r.PSOPrecaching=0','-ini:Engine:[SystemSettings]:r.ShaderCompiler.JobCacheDDC=0','-ini:Engine:[DevOptions.Shaders]:bAllowAsynchronousShaderCompiling=False','-DDC=(InstalledEnginePak,ZenLocal(ReadOnly=true),Local)','-LocalDataCachePath='+str(R/'Saved/HandPreviewCache'),'-UserDir='+str(user),'-AbsLog='+str(log),'-ExecCmds=r.DynamicRes.OperationMode 0,r.ScreenPercentage 100','-LogCmds=LogMaterial Verbose']
        args.append('-OrielAudit')
        if plain:args.append('-FlatPanes')
        args+=['-ini:Engine:[SystemSettings]:r.Streaming.Boost=2.5,[SystemSettings]:r.Streaming.FramesForFullUpdate=1,[SystemSettings]:r.Streaming.MaxTempMemoryAllowed=192']
        command=[str(exe),str(project/'Torrid.uproject'),*args]
        if windows:command=[str(module),*[s for s in args if s not in ('-game','-DisablePlugins=ModelContextProtocol') and not s.startswith(('-DDC=','-LocalDataCachePath='))]]
        studio.job('Unreal','Oriel / '+tag,'Walking four side streets.','running',0,288)
        posted=set();start=time.monotonic()
        def live():
            files=sorted(shots.glob('Glass*.png'))
            for i in range(0,288,72):
                p=shots/f'Glass{i+37:03d}.png'
                if p in posted or not p.is_file():continue
                try:
                    with Image.open(p) as im:im.verify()
                except (SyntaxError,OSError):continue
                old=D/'Oriel'/('Plain' if windows else 'Clear')/'Saved/Screenshots'/p.name
                studio.event('Unreal',tag+' / side street '+str(i//72+1),'Looking up as the player walks along the street.',p,'Original' if plain else 'Review',old if old.is_file() and not plain else None)
                posted.add(p)
            studio.job('Unreal','Oriel / '+tag,'Comparing windows in motion.','running',len(files),288)
        with subprocess.Popen(command,cwd=module.parent if windows else project,creationflags=subprocess.CREATE_NO_WINDOW) as proc:
            try:
                while proc.poll() is None:
                    if time.monotonic()-start>810:raise TimeoutError(tag)
                    live();time.sleep(1.5)
                live()
                assert proc.returncode==0
            finally:
                if proc.poll() is None:proc.kill()
        assert surfaces(materials)==mats
    t=log.read_text(encoding='utf8',errors='replace')
    errors=[r[:220] for r in t.splitlines() if re.search('Fatal error|: Error:|Ensure condition failed|Failed to compile Material|missing usage flag',r)]
    # A disconnected editor client is recorded separately from rendering failures.
    http=[x for x in errors if not windows and 'LogHttpConnection: Error: errors.com.epicgames.httpserver.socket_send_failure' in x and '[8000]' in x]
    errors=[x for x in errors if x not in http]
    assert not errors,errors[:3]
    assert 'VEY GLASS PASS 288' in t
    assert 'r.ScreenPercentage = "100"' in t and 'LogExit: Exiting.' in t
    assert digest(module)==started
    paths=re.findall('VEY GLASS FRAME (.*)',t)
    assert len(paths)==288
    counts=re.findall('VEY ORIEL (\\d+) faces lod=(\\d+)',t)
    assert (not counts if plain else len(counts)>0)
    if not plain:
        original=json.loads((D/'Oriel'/('Plain' if windows else 'Clear')/'Proof.json').read_text())
        assert original['route']==paths
    files=sorted(shots.glob('Glass*.png'))
    assert len(files)==288
    hashes=[]
    for i,p in enumerate(files):
        assert p.name==f'Glass{i:03d}.png'
        c,f,x,y,pitch,yaw=paths[i].split()
        assert (int(c),int(f))==divmod(i,72)
        u=int(f)/71
        assert abs(float(pitch)-14.-13*u*u*(3-2*u))<.001
        if int(f)>0:
            prior=paths[i-1].split()
            assert .012<((float(x)-float(prior[2]))**2+(float(y)-float(prior[3]))**2)**.5<.051
        with Image.open(p) as im:
            assert im.size==(1280,720)
            if i%12==0:assert ImageStat.Stat(im.convert('L')).stddev[0]>9
        hashes.append(digest(p))
    for i in range(0,288,72):
        with Image.open(files[i]) as first,Image.open(files[i+71]) as last:
            delta=ImageChops.difference(first.convert('L'),last.convert('L'))
            assert ImageStat.Stat(delta).mean[0]>10,('Camera does not traverse street',i)
    assert len(set(hashes))==288
    studio.write(user/'Proof.json',json.dumps(dict(sections=len(counts),editor_http_disconnects=len(http),module=started,tag=tag,log=digest(log),route=paths,frames=hashes),indent=1))
    studio.job('Unreal','Oriel / '+tag,'All movement samples and 288 frames checked.','done',288,288)
    print(tag,'verified')
if __name__=='__main__':run(sys.argv[1])
