"""Matched Vey visits for the inlaid floor collection. Render-only, with an isolated user directory."""
from pathlib import Path
import time,json,hashlib,os,sys,subprocess,shutil,re
from PIL import Image,ImageStat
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
    windows='--windows' in sys.argv
    oriel='--oriel' in sys.argv
    project=R if windows or '--main' in sys.argv else P
    module=R/'Builds'/('Rill' if tag=='InlayControl' else 'Oriel' if oriel else 'Inlay')/'Windows/Torrid/Binaries/Win64/Torrid.exe' if windows else project/'Binaries/Win64/UnrealEditor-Torrid.dll'
    started=digest(module)
    materials=project/'Content/Workshop/Sirocco'
    user=D/tag
    log=user/'Run.log'
    shots=user/'Saved/Screenshots'
    if '--read' not in sys.argv: assert shutil.disk_usage(R).free>(1408 if windows else 2000)*1024**2  # Windows reuses cooked data, reserve 1 GiB plus twice the measured output
    if '--read' not in sys.argv:
        user.mkdir(exist_ok=False,parents=True)
        mats=surfaces(materials)
        (user/'Materials.json').write_text(json.dumps(mats,indent=2))
        exe=Path(os.environ.get('UE_ROOT',r'C:\Program Files\Epic Games\UE_5.9'))/'Engine/Binaries/Win64/UnrealEditor.exe'
        args=['-game','-DisablePlugins=ModelContextProtocol','-AshStairs','-WideCity','-HallCheck','-usefixedtimestep','-fps=24','-RenderOffscreen','-windowed','-ResX=1600','-ResY=900','-ForceRes','-Unattended','-NoSound','-NoScreenMessages','-NoSplash','-NoP4','-NoLiveCoding','-NoGamepad','-NoSteam','-ini:Engine:[SystemSettings]:r.PSOPrecaching=0','-ini:Engine:[SystemSettings]:r.ShaderCompiler.JobCacheDDC=0','-ini:Engine:[DevOptions.Shaders]:bAllowAsynchronousShaderCompiling=False','-DDC=(InstalledEnginePak,ZenLocal(ReadOnly=true),Local)','-LocalDataCachePath='+str(R/'Saved/HandPreviewCache'),'-UserDir='+str(user),'-AbsLog='+str(log),'-ExecCmds=r.DynamicRes.OperationMode 0,r.ScreenPercentage 100','-LogCmds=LogMaterial Verbose']
        args.append('-GuildAudit')
        if oriel:args.append('-OrielAudit')
        args+=['-ini:Engine:[SystemSettings]:r.Streaming.Boost=2.5,[SystemSettings]:r.Streaming.FramesForFullUpdate=1,[SystemSettings]:r.Streaming.MaxTempMemoryAllowed=192']
        command=[str(exe),str(project/'Torrid.uproject'),*args]
        if windows:command=[str(module),*[s for s in args if s not in ('-game','-DisablePlugins=ModelContextProtocol') and not s.startswith(('-DDC=','-LocalDataCachePath='))]]
        studio.job('Unreal','Vey / '+tag,'Opening the street route','running',0,28)
        posted=set();start=time.monotonic()
        def live():
            if not log.exists():return
            t=log.read_text(encoding='utf8',errors='replace')
            names=re.findall(r'VEY HALL (\d+) (.*?) blocks=',t)
            scenes={int(i):n for i,n in names}
            for p in sorted(shots.glob('Hall*.png')):
                if p in posted:continue
                try:
                    with Image.open(p) as im:im.verify()
                except (SyntaxError,OSError):continue
                n=int(p.stem[4:])
                title=scenes.get(n,'Interior '+str(n-15) if n<24 else 'Side street '+str(n-23))
                old=D/('InlayLive' if oriel else 'InlayControl')/'Saved/Screenshots'/p.name if tag!='InlayControl' else None
                studio.event('Unreal',f'{tag} / {n:02d} / {title}','Gameplay camera in the streamed city.',p,'Review',old if old and old.is_file() else None)
                posted.add(p)
            studio.job('Unreal','Vey / '+tag,f'{len(posted)} views from 28 stops. {t.count("Saved shaders for")} material maps compiled.','running',len(posted),28)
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
    # Only the non-shipping editor may receive a disconnected local HTTP client.
    # Keep that transport diagnostic in its receipt. Never exclude a game error.
    http=[x for x in errors if not windows and 'LogHttpConnection: Error: errors.com.epicgames.httpserver.socket_send_failure' in x and '[8000]' in x]
    errors=[x for x in errors if x not in http]
    assert not errors,errors[:3]
    for phrase in ['VEY SIROCCO 15 regional finishes','VEY HALL PASS 16 districts 8 occupancies 4 side streets','r.ScreenPercentage = "100"','LogExit: Exiting.','r.ShaderCompiler.JobCacheDDC:0', 'Set CVar [[r.Streaming.MaxTempMemoryAllowed:192]]']:
        assert phrase in t,phrase
    sites=re.findall(r'VEY HALL (\d+) (.*?) blocks=(\d+) lots=(\d+) infill=(\d+) close=(\d+) triangles=(\d+)',t)
    rooms=re.findall(r'VEY HALL interior (\d+) (.*)',t)
    assert len(sites)==16 and len(rooms)==8
    walkers=re.findall(r'VEY WALKERS (\d+) active=(\d+) visible=(\d+)',t)
    assert len(walkers)==16 and all(int(i)==j and (a,v)==(('0','0') if j==15 else ('22','1')) for j,(i,a,v) in enumerate(walkers))
    assert 'TORRID NATIVE SM_Vey_Cicada 50000 triangles M_Vey_Cicada' in t
    files=sorted(shots.glob('Hall*.png'))
    assert len(files)==28,len(files)
    assert started==digest(module)
    data=dict(editor_http_disconnects=len(http),tag=tag,sites=sites,rooms=rooms,shots=[],module=started,run=digest(log),room_mesh=re.findall(r'VEY Room mesh (\d+) (\d+)',t))
    check=json.loads((R/'Tools/InlayBaseline.json').read_bytes())
    assert [list(q) for q in rooms]==check['rooms']
    assert [list(q) for q in sites]==check['sites']
    walls=re.findall('VEY Wall (.*)',t)
    assert len(walls)==399 and hashlib.sha256('\n'.join(walls).encode()).hexdigest()==check['walls']
    assert [list(q) for q in walkers]==check['walkers']
    assert surfaces(project/'Content/Workshop/Sirocco')==check['materials']
    assert [list(q) for q in data['room_mesh']]==check['room_mesh']
    delta=[(int(a[-1])-int(b[-1]))/int(b[-1]) for a,b in zip(sites,check['prior_sites'])]
    print('triangle changes',list(map(lambda x:round(x,4),delta)))
    assert max(delta)<.10 and min(delta)>=0 and delta[-1]==0
    assert 'VEY textile M_Suncloth' in t
    if tag!='InlayControl':
        tiles=re.findall('VEY INLAY (\\d+) (\\d+) faces',t)
        assert {int(k) for k,n in tiles}==set(range(8)),tiles
        data['floors']=tiles
    if oriel:
        sections=re.findall(r'VEY ORIEL (\d+) faces lod=(\d+)',t)
        assert sections and {lod for n,lod in sections}=={'1','2'}
        data['window_sections']=len(sections)
    data['addedFraction']=delta
    assert len(data['room_mesh'])==8
    data['walkers']=walkers
    for i,p in enumerate(files):
        assert p.stem==f'Hall{i:02d}'
        with Image.open(p) as im:
            assert im.size==(1600,900) and ImageStat.Stat(im.convert('L')).stddev[0]>8
        data['shots'].append(dict(id=i,name=p.name,hash=digest(p)))
    assert len(set(f['hash'] for f in data['shots']))==28
    studio.write(user/'Receipt.json',json.dumps(data,indent=2))
    studio.job('Unreal','Vey / '+tag,'Checked all 28 viewpoints','done',28,28)
    studio.event('Export','Vey / '+tag,'16 districts, eight interiors and four side streets.',user/'Receipt.json','Passed')
    print(tag,len(files),'frames checked.')
if __name__=='__main__':
    try:run(sys.argv[1])
    except Exception as exc:
        studio.job('Unreal','Vey / '+sys.argv[1],str(exc)[:160],'failed')
        raise
