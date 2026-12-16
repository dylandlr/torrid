"""Matched Vey visits on the existing preview executable. Render-only, with an isolated user directory."""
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
    tower=tag.startswith('Tower')
    project=R if tag in ('Production','MainGame','GuildGame','TowerGame','TowerLive','TowerWells') else P
    materials=project/'Content/Workshop/Sirocco'
    user=D/tag
    log=user/'Run.log'
    shots=user/'Saved/Screenshots'
    if '--read' not in sys.argv: assert shutil.disk_usage(D.parent).free>2000*1024**2
    if '--read' not in sys.argv:
        user.mkdir(exist_ok=False,parents=True)
        mats=surfaces(materials)
        (user/'Materials.json').write_text(json.dumps(mats,indent=2))
        exe=Path(os.environ.get('UE_ROOT',r'C:\Program Files\Epic Games\UE_5.9'))/'Engine/Binaries/Win64/UnrealEditor.exe'
        args=['-game','-DisablePlugins=ModelContextProtocol','-AshStairs','-WideCity','-HallCheck','-usefixedtimestep','-fps=24','-RenderOffscreen','-windowed','-ResX=1600','-ResY=900','-ForceRes','-Unattended','-NoSound','-NoScreenMessages','-NoSplash','-NoP4','-NoLiveCoding','-NoGamepad','-NoSteam','-ini:Engine:[SystemSettings]:r.PSOPrecaching=0','-ini:Engine:[SystemSettings]:r.ShaderCompiler.JobCacheDDC=0','-ini:Engine:[DevOptions.Shaders]:bAllowAsynchronousShaderCompiling=False','-DDC=(InstalledEnginePak,ZenLocal(ReadOnly=true),Local)','-LocalDataCachePath='+str(R/'Saved/HandPreviewCache'),'-UserDir='+str(user),'-AbsLog='+str(log),'-ExecCmds=r.DynamicRes.OperationMode 0,r.ScreenPercentage 100','-LogCmds=LogMaterial Verbose']
        if tower or tag in ('GuildFit','GuildGame','GuildTrial'):args.append('-GuildAudit')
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
                old=D/('TowerLive' if tag in ('TowerKiln','TowerWells') else 'GuildGame' if tower else 'MainGame' if tag.startswith('Guild') else 'Original')/'Saved/Screenshots'/p.name
                studio.event('Unreal',f'{tag} / {n:02d} / {title}','Gameplay camera in the streamed city.',p,'Baseline' if tag=='Original' else 'Review',None if tag=='Original' else old)
                posted.add(p)
            studio.job('Unreal','Vey / '+tag,f'{len(posted)} views from 28 stops. {t.count("Saved shaders for")} material maps compiled.','running',len(posted),28)
        with subprocess.Popen([str(exe),str(project/'Torrid.uproject'),*args],cwd=project,creationflags=subprocess.CREATE_NO_WINDOW) as proc:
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
    assert not errors,errors[:3]
    for phrase in ['VEY SIROCCO 15 regional finishes','VEY HALL PASS 16 districts 8 occupancies 4 side streets','r.ScreenPercentage = "100"','LogExit: Exiting.','r.ShaderCompiler.JobCacheDDC:0','M_Dust_Flags','M_Dust_Setts']:
        assert phrase in t,phrase
    sites=re.findall(r'VEY HALL (\d+) (.*?) blocks=(\d+) lots=(\d+) infill=(\d+) close=(\d+) triangles=(\d+)',t)
    rooms=re.findall(r'VEY HALL interior (\d+) (.*)',t)
    assert len(sites)==16 and len(rooms)==8
    walkers=re.findall(r'VEY WALKERS (\d+) active=(\d+) visible=(\d+)',t)
    assert len(walkers)==16 and all(int(i)==j and (a,v)==(('0','0') if j==15 else ('22','1')) for j,(i,a,v) in enumerate(walkers))
    assert 'TORRID NATIVE SM_Vey_Cicada 50000 triangles M_Vey_Cicada' in t
    files=sorted(shots.glob('Hall*.png'))
    assert len(files)==28,len(files)
    data=dict(tag=tag,sites=sites,rooms=rooms,shots=[])
    if tag!='Original':
        base=json.loads((D/('GuildGame' if tower else 'MainGame' if tag.startswith('Guild') else 'Original')/'Receipt.json').read_text())
        assert [list(q) for q in rooms]==base['rooms']
        if tower:
            assert [list(q) for q in sites]==base['sites']
            assert json.loads((user/'Materials.json').read_text())==json.loads((D/'GuildGame/Materials.json').read_text())
            data['module']=digest(project/'Binaries/Win64/UnrealEditor-Torrid.dll')
            data['room_mesh']=re.findall(r'VEY Room mesh (\d+) (\d+)',t)
            assert len(data['room_mesh'])==8
        elif tag.startswith('Guild') or tag in ('Castings','Finished','Production','MainGame'):
            assert [list(q[:-1]) for q in sites]==[q[:-1] for q in base['sites']]
            data['triangle_increase']=[int(a[-1])-int(b[-1]) for a,b in zip(sites,base['sites'])]
            assert all(0<=delta<int(site[-1])*.075 for delta,site in zip(data['triangle_increase'],base['sites']))
            if tag.startswith('Guild'):assert sum(data['triangle_increase'])>0
            else:assert all(d>0 for d in data['triangle_increase'][:15])
            assert json.loads((user/'Materials.json').read_text())==json.loads((D/'OchreWash/Materials.json').read_text())
            data['module']=digest(project/'Binaries/Win64/UnrealEditor-Torrid.dll')
            assert data['module']!=digest(D/'Original/EditorModule/UnrealEditor-Torrid.dll')
        else:
            assert [list(q) for q in sites]==base['sites']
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
