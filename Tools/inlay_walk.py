"""Repeatable walking inspection of first-person entry floors. Render-only, with an isolated user directory."""
from pathlib import Path
import time,json,hashlib,os,sys,subprocess,shutil,re
from PIL import Image,ImageStat
import studio
from inlay_print import names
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
    module=R/'Builds'/('Rill' if tag=='InlayControl' else 'Inlay')/'Windows/Torrid/Binaries/Win64/Torrid.exe' if windows else project/'Binaries/Win64/UnrealEditor-Torrid.dll'
    started=digest(module)
    materials=project/'Content/Workshop/Sirocco'
    user=D/'Inlay'/tag
    log=user/'Run.log'
    shots=user/'Saved/Screenshots'
    if '--read' not in sys.argv: assert shutil.disk_usage(R).free>(1408 if windows else 2000)*1024**2  # Windows reuses cooked data, reserve 1 GiB plus twice the measured output
    if '--read' not in sys.argv:
        user.mkdir(exist_ok=False,parents=True)
        mats=surfaces(materials)
        (user/'Materials.json').write_text(json.dumps(mats,indent=2))
        exe=Path(os.environ.get('UE_ROOT',r'C:\Program Files\Epic Games\UE_5.9'))/'Engine/Binaries/Win64/UnrealEditor.exe'
        args=['-game','-DisablePlugins=ModelContextProtocol','-AshStairs','-WideCity','-HallCheck','-InlayWalk','-usefixedtimestep','-fps=24','-RenderOffscreen','-windowed','-ResX=1280','-ResY=720','-ForceRes','-Unattended','-NoSound','-NoScreenMessages','-NoSplash','-NoP4','-NoLiveCoding','-NoGamepad','-NoSteam','-ini:Engine:[SystemSettings]:r.PSOPrecaching=0','-ini:Engine:[SystemSettings]:r.ShaderCompiler.JobCacheDDC=0','-ini:Engine:[DevOptions.Shaders]:bAllowAsynchronousShaderCompiling=False','-DDC=(InstalledEnginePak,ZenLocal(ReadOnly=true),Local)','-LocalDataCachePath='+str(R/'Saved/HandPreviewCache'),'-UserDir='+str(user),'-AbsLog='+str(log),'-ExecCmds=r.DynamicRes.OperationMode 0,r.ScreenPercentage 100','-LogCmds=LogMaterial Verbose']
        args.append('-GuildAudit')
        if plain:args.append('-PlainRun')
        args+=['-ini:Engine:[SystemSettings]:r.Streaming.Boost=2.5,[SystemSettings]:r.Streaming.FramesForFullUpdate=1,[SystemSettings]:r.Streaming.MaxTempMemoryAllowed=192']
        command=[str(exe),str(project/'Torrid.uproject'),*args]
        if windows:command=[str(module),*[s for s in args if s not in ('-game','-DisablePlugins=ModelContextProtocol') and not s.startswith(('-DDC=','-LocalDataCachePath='))]]
        studio.job('Unreal','Inlay / '+tag,'Walking the service corridors.','running',0,384)
        posted=set();start=time.monotonic()
        def live():
            files=sorted(shots.glob('Bolt*.png'))
            for i in range(0,384,48):
                p=shots/f'Bolt{i+37:03d}.png'
                if p in posted or not p.is_file():continue
                try:
                    with Image.open(p) as im:im.verify()
                except (SyntaxError,OSError):continue
                old=D/'Inlay/Plain/Saved/Screenshots'/p.name
                studio.event('Unreal',tag+' / '+names[i//48],'Looking down from the player camera inside the entrance.',p,'Original' if plain else 'Review',old if old.is_file() and not plain else None)
                posted.add(p)
            studio.job('Unreal','Inlay / '+tag,'Walking the entry aisles of eight buildings.','running',len(files),384)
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
    assert 'VEY INLAY PASS 384' in t
    assert 'r.ScreenPercentage = "100"' in t and 'LogExit: Exiting.' in t
    assert digest(module)==started
    paths=re.findall('VEY INLAY FRAME (.*)',t)
    assert len(paths)==384
    meshes=re.findall('VEY Room mesh (.*)',t)
    expected=json.loads((R/'Tools/InlayBaseline.json').read_bytes())
    assert [m.split() for m in meshes]==expected['room_mesh']
    assert len(re.findall(r'VEY INLAY [0-7] \d+ faces',t))==(0 if plain else 8)
    walls=re.findall('VEY Wall (.*)',t)
    assert len(walls)==399 and hashlib.sha256('\n'.join(walls).encode()).hexdigest()==expected['walls']
    if not plain and windows:
        original=json.loads((D/'Inlay/Plain/Proof.json').read_text())
        assert original['route']==paths
    files=sorted(shots.glob('Bolt*.png'))
    assert len(files)==384
    hashes=[]
    for i,p in enumerate(files):
        assert p.name==f'Bolt{i:03d}.png'
        c,f,x,y,pitch=paths[i].split()
        assert (int(c),int(f))==divmod(i,48)
        assert abs(float(y)-1.6-1.24*int(f)/47)<.001
        with Image.open(p) as im:
            assert im.size==(1280,720)
            if i%12==0:assert ImageStat.Stat(im.convert('L')).stddev[0]>9
        hashes.append(digest(p))
    assert len(set(hashes))==384
    studio.write(user/'Proof.json',json.dumps(dict(editor_http_disconnects=len(http),module=started,tag=tag,log=digest(log),route=paths,frames=hashes),indent=1))
    studio.job('Unreal','Inlay / '+tag,'All movement samples, walls and 384 frames checked.','done',384,384)
    print(tag,'verified')
if __name__=='__main__':run(sys.argv[1])
