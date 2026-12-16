"""Record matched moving approaches and entry views using the local game renderer."""
from studio_streets import R,P,D,digest,surfaces
from pathlib import Path
from movies import executable
from PIL import Image
import os,json,time,re,sys,shutil,subprocess,studio

def run(tag,rooms,main):
    assert __debug__ and re.fullmatch('[A-Za-z]+',tag)
    packaged='--windows' in sys.argv
    project=R if main or packaged else P
    user=D/('Lathe'+tag+('Rooms' if rooms else ''))
    log=user/'Run.log'
    frames=user/'Saved'/('Screenshots' if rooms else 'Lathe')
    count=8 if rooms else 72
    size=(1600,900) if rooms else (1280,720)
    def filename(i):return f'Hall{i+16:02}.png' if rooms else f'Approach{i:03}.jpg'
    exe=Path(os.environ.get('UE_ROOT',r'C:\Program Files\Epic Games\UE_5.9'))/'Engine/Binaries/Win64/UnrealEditor.exe'
    args=['-game','-DisablePlugins=ModelContextProtocol','-AshStairs','-WideCity','-LatheFilm','-usefixedtimestep','-fps=24','-RenderOffscreen','-windowed','-ResX=1280','-ResY=720','-ForceRes','-Unattended','-NoSound','-NoScreenMessages','-NoSplash','-NoP4','-NoLiveCoding','-NoGamepad','-NoSteam','-ini:Engine:[SystemSettings]:r.PSOPrecaching=0','-ini:Engine:[SystemSettings]:r.ShaderCompiler.JobCacheDDC=0','-ini:Engine:[DevOptions.Shaders]:bAllowAsynchronousShaderCompiling=False','-DDC=(InstalledEnginePak,ZenLocal(ReadOnly=true),Local)','-LocalDataCachePath='+str(R/'Saved/HandPreviewCache'),'-UserDir='+str(user),'-AbsLog='+str(log),'-ExecCmds=r.DynamicRes.OperationMode 0,r.ScreenPercentage 100','-LogCmds=LogMaterial Verbose']
    if rooms:args=[a for a in args if not a.startswith('-Res')]+['-LatheRooms','-ResX=1600','-ResY=900']
    args+=['-GuildAudit']
    if '--resident' in sys.argv:
        args.append('-ini:Engine:[SystemSettings]:r.Streaming.FullyLoadUsedTextures=1')
    if '--rapid' in sys.argv:
        args+=['-ini:Engine:[SystemSettings]:r.Streaming.Boost=2.5,[SystemSettings]:r.Streaming.FramesForFullUpdate=1,[SystemSettings]:r.Streaming.MaxTempMemoryAllowed=192']
    if '--detail' in sys.argv:
        args+=['-ini:Engine:[SystemSettings]:r.Streaming.Boost=2.5,[SystemSettings]:r.Streaming.FramesForFullUpdate=2']
    if '--valve' in sys.argv:args+=['-ValveCheck']
    if '--wide' in sys.argv:args+=['-ValveWide']
    name='Lathe / '+tag+(' / eight rooms' if rooms else ' / walk')
    module=project/'Binaries/Win64/UnrealEditor-Torrid.dll'
    command=[str(exe),str(project/'Torrid.uproject'),*args]
    if packaged:
        module=R/'Builds'/('Sluice' if '--sluice' in sys.argv else 'NineWells')/'Windows/Torrid/Binaries/Win64/Torrid.exe'
        command=[str(module),*[a for a in args if a not in ('-game','-DisablePlugins=ModelContextProtocol') and not a.startswith(('-DDC=','-LocalDataCachePath='))]]
    startHash=digest(module)
    def progress():
        while len(got)<count:
            i=len(got);p=frames/filename(i)
            if not p.is_file():break
            try:
                with Image.open(p) as im:
                    im.load()
                    assert im.size==size
            except (SyntaxError,OSError):break
            got.append(p)
            if rooms or i in [0,24,40,48,71]:
                old=D/('TowerLive/Saved/Screenshots' if rooms else 'LatheOriginal/Saved/Lathe')/p.name
                studio.event('Unreal',name+f' / {i+1:02}','Real-time game renderer, fixed camera path.',p,'Review',old if old.exists() and old!=p else None)
        studio.job('Unreal',name,'Inspecting metal, paint and lighting.','running',len(got),count)
    got=[]
    if '--read' not in sys.argv:
        assert shutil.disk_usage(D).free>2000*1024**2
        user.mkdir(parents=True,exist_ok=False)
        studio.job('Unreal',name,'Loading Dunborne.','running',0,count)
        start=time.monotonic()
        with subprocess.Popen(command,cwd=module.parent if packaged else project,creationflags=subprocess.CREATE_NO_WINDOW) as proc:
            try:
                while proc.poll() is None:
                    if time.monotonic()-start>600:raise TimeoutError(name)
                    progress();time.sleep(1)
                assert proc.returncode==0,proc.returncode
            finally:
                if proc.poll() is None:proc.kill()
    progress()
    t=log.read_text(encoding='utf8',errors='replace')
    errors=[r[:220] for r in t.splitlines() if re.search('Fatal error|: Error:|Ensure condition failed|Failed to compile Material|missing usage flag|GetInitialMipData failed for /Game/',r)]
    assert not errors,errors[:3]
    for phrase in ['VEY SIROCCO 15 regional finishes','VEY LATHE ROOMS PASS' if rooms else 'VEY LATHE PASS 72','r.ScreenPercentage = "100"','LogExit: Exiting.']:assert phrase in t,phrase
    assert len(got)==count and digest(module)==startHash
    hashes=[digest(p) for p in got]
    assert len(set(hashes))>=count-2
    out=dict(tag=tag,module=startHash,main=main,packaged=packaged,frames=hashes,run=digest(log),materials=surfaces(project/'Content/Workshop/Sirocco'),geometry=re.findall(r'VEY Room mesh (\d+) (\d+)',t))
    if rooms:
        out['addresses']=re.findall(r'VEY HALL interior (\d+) (.*)',t)
        assert len(out['addresses'])==8
    else:
        out['poses']=re.findall(r'VEY approach (.*?)\n',t)
        assert len(out['poses'])==72
        f=user/'Approach.mp4'
        ff=str(executable())
        subprocess.run([ff,'-y','-loglevel','error','-framerate','24','-i',str(frames/'Approach%03d.jpg'),'-c:v','libx264','-crf','15','-pix_fmt','yuv420p','-movflags','+faststart',str(f)],check=True)
        qc=subprocess.run([ff,'-loglevel','error','-xerror','-i',str(f),'-progress','pipe:1','-f','null','-'],capture_output=True,text=True,check=True)
        assert 'frame=72\n' in qc.stdout
        out['movie']=digest(f)
        studio.event('Export',name,'72 frames captured at 24 fps, 1280 × 720.',f,'Verified')
    studio.write(user/'Proof.json',json.dumps(out,indent=1))
    studio.job('Unreal',name,'Capture complete.','done',count,count)
    print(name,count,out['geometry'])
if __name__=='__main__':run(sys.argv[1],'--rooms' in sys.argv,'--main' in sys.argv)
