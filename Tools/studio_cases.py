"""Record matched moving approaches and entry views using the local game renderer."""
from studio_streets import R,P,D,digest,surfaces
from pathlib import Path
from movies import executable
from PIL import Image
import os,json,time,re,sys,shutil,subprocess,studio

def run(tag,main):
    assert __debug__ and re.fullmatch('[A-Za-z]+',tag)
    packaged='--windows' in sys.argv
    project=R if main or packaged else P
    user=D/'Cases'/tag
    log=user/'Run.log'
    frames=user/'Saved/Cabinet'
    count=384
    size=(1280,720)
    def filename(i):return f'Shop{i:03}.jpg'
    exe=Path(os.environ.get('UE_ROOT',r'C:\Program Files\Epic Games\UE_5.9'))/'Engine/Binaries/Win64/UnrealEditor.exe'
    args=['-game','-DisablePlugins=ModelContextProtocol','-AshStairs','-WideCity','-CabinetFilm','-usefixedtimestep','-fps=24','-RenderOffscreen','-windowed','-ResX=1280','-ResY=720','-ForceRes','-Unattended','-NoSound','-NoScreenMessages','-NoSplash','-NoP4','-NoLiveCoding','-NoGamepad','-NoSteam','-ini:Engine:[SystemSettings]:r.PSOPrecaching=0','-ini:Engine:[SystemSettings]:r.ShaderCompiler.JobCacheDDC=0','-ini:Engine:[DevOptions.Shaders]:bAllowAsynchronousShaderCompiling=False','-DDC=(InstalledEnginePak,ZenLocal(ReadOnly=true),Local)','-LocalDataCachePath='+str(R/'Saved/HandPreviewCache'),'-UserDir='+str(user),'-AbsLog='+str(log),'-ExecCmds=r.DynamicRes.OperationMode 0,r.ScreenPercentage 100','-LogCmds=LogMaterial Verbose']
    args+=['-GuildAudit']
    args+=['-ini:Engine:[SystemSettings]:r.Streaming.Boost=2.5,[SystemSettings]:r.Streaming.FramesForFullUpdate=1,[SystemSettings]:r.Streaming.MaxTempMemoryAllowed=192']
    name='Shop windows / '+tag
    if packaged:args.append('-AtMercer')
    module=project/'Binaries/Win64/UnrealEditor-Torrid.dll'
    command=[str(exe),str(project/'Torrid.uproject'),*args]
    if packaged:
        module=R/'Builds'/'Mercer'/'Windows/Torrid/Binaries/Win64/Torrid.exe'
        command=[str(module),*[a for a in args if a not in ('-game','-DisablePlugins=ModelContextProtocol') and not a.startswith(('-DDC=','-LocalDataCachePath='))]]
    startHash=digest(module)
    titles=['Physic','Books','Produce','Casks','Candles','Tea','Dye','Pantry']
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
            if i%48==23:
                old=D/'Cases/Control/Saved/Cabinet'/p.name
                studio.event('Unreal',name+' / '+titles[i//48],'Walkable pavement, on axis and from either side.',p,'Review',old if old.exists() and old!=p else None)
        studio.job('Unreal',name,'Testing merchandise and lantern clearance.','running',len(got),count)
    got=[]
    if '--read' not in sys.argv:
        assert shutil.disk_usage(D).free>(1408 if packaged else 2000)*1024**2  # Windows reuses cooked data, reserve 1 GiB plus twice the measured output
        user.mkdir(parents=True,exist_ok=False)
        studio.job('Unreal',name,'Loading the shopping streets.','running',0,count)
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
    for phrase in ['VEY SIROCCO 15 regional finishes','VEY CABINET PASS','r.ScreenPercentage = "100"','LogExit: Exiting.']:assert phrase in t,phrase
    if packaged:assert 'VEY interactive counter 3368791 The Green Market' in t
    assert len(got)==count and digest(module)==startHash
    hashes=[digest(p) for p in got]
    assert len(set(hashes))==count
    out=dict(tag=tag,module=startHash,frames=hashes,run=digest(log),shops=re.findall(r'VEY showcase (.*?)\n',t),poses=re.findall(r'VEY cabinet pose (.*?)\n',t))
    assert len(out['shops'])==8 and len(out['poses'])==384
    if tag!='Control':
        b=json.loads((D/'Cases/Control/Proof.json').read_text())
        for k in ['poses','shops']:assert b[k]==out[k],k
    print(out['shops'])
    f=user/'Pavement.mp4'
    ff=str(executable())
    if not f.exists():subprocess.run([ff,'-n','-loglevel','error','-framerate','24','-i',str(frames/'Shop%03d.jpg'),'-c:v','libx264','-crf','15','-pix_fmt','yuv420p','-movflags','+faststart',str(f)],check=True)
    qc=subprocess.run([ff,'-loglevel','error','-xerror','-i',str(f),'-progress','pipe:1','-f','null','-'],capture_output=True,text=True,check=True)
    assert 'frame=384\n' in qc.stdout
    out['movie']=digest(f)
    studio.event('Export',name,'Eight passes, 24 fps, 1280 × 720.',f,'Verified')
    studio.write(user/'Proof.json',json.dumps(out,indent=1))
    studio.job('Unreal',name,'Eight passes recorded.','done',count,count)
if __name__=='__main__':run(sys.argv[1],'--main' in sys.argv)
