"""Capture 408 engine frames from the scripted review route, then encode and verify locally."""
from pathlib import Path
import re,os,time,subprocess,shutil,tempfile
from movies import executable
from PIL import Image
R=Path(__file__).resolve().parents[1]
out=R/'Previews'/'AshWalk.mp4'
log=R/'Saved/Logs/AshMotion.log'
ue=Path(os.getenv('UE_ROOT',r'C:\Program Files\Epic Games\UE_5.9'))/'Engine/Binaries/Win64/UnrealEditor.exe'
cache=R/'Saved/HandPreviewCache'
assert shutil.disk_usage(R).free>555*1024**2,'Need room for temporary captures'
with tempfile.TemporaryDirectory(dir=R/'Saved',prefix='MotionPass_') as folder:
    dest=Path(folder)
    args=[str(ue),str(R/'Torrid.uproject'),'-game','-HandsStudy','-AshStairs','-WideCity','-HandsFilm',
          '-windowed','-ResX=1280','-ResY=720','-ForceRes','-RenderOffscreen','-Unattended',
          '-NoSound','-NoSplash','-NoLiveCoding','-NoP4','-NoScreenMessages','-NoSteam',
          '-benchmark','-fps=24','-DDC=(InstalledEnginePak,ZenLocal(ReadOnly=true),Local)',
          '-LocalDataCachePath='+str(cache),'-UserDir='+str(dest),'-Abslog='+str(log)]
    seq=dest/'Saved/Screenshots'
    tmp=dest/'Review.mp4'
    frames=[seq/('Motion%04d.png'%i) for i in range(408)]
    # Consume lossless source frames from this isolated temp directory in order.
    # Keep only the frames used for inspection, even on a nearly full drive.
    stop=time.monotonic()+420
    keep={54,150,225,302,363}
    with subprocess.Popen([str(executable()),'-v','error','-nostdin','-framerate','24','-f','image2pipe','-vcodec','png','-i','pipe:0','-threads','4','-c:v','libx264','-pix_fmt','yuv420p','-crf','16','-preset','fast','-movflags','+faststart',str(tmp)],stdin=subprocess.PIPE) as enc:
        with subprocess.Popen(args,cwd=R,creationflags=subprocess.CREATE_NO_WINDOW) as play:
            try:
                for i,path in enumerate(frames):
                    while play.poll() is None and (i+3>=len(frames) or not frames[i+3].exists()):
                        if time.monotonic()>stop:raise TimeoutError(path.name)
                        time.sleep(.05)
                    src=path.read_bytes()
                    assert src.endswith(bytes.fromhex('49454e44ae426082')),path.name
                    enc.stdin.write(src)
                    if i not in keep:path.unlink()
                enc.stdin.close()
                if play.wait(timeout=45):raise RuntimeError('Unreal capture failed')
                if enc.wait(timeout=50):raise RuntimeError('Encoder failed')
            finally:
                if play.poll() is None:play.terminate()
                if enc.poll() is None:enc.terminate()
    report=log.read_text(errors='replace')
    for line in report.splitlines():
        if 'TORRID HAND MOTION' in line:print(line.split('TORRID HAND MOTION')[-1],flush=True)
    result=re.search(r'finished mask (\d+) travel ([\d.]+) cm',report)
    assert result and 'missing usage flag SkeletalMesh' not in report and 'Fatal error' not in report and 'Ensure condition failed' not in report
    assert 'TORRID STUDY bind' in report and 'TORRID INSPECTOR built 246836 triangles in 29 parts' in report
    assert report.count('TORRID ASH film ')>=6 and report.count('TORRID ASH loaded Commissions/')==3
    progress=subprocess.check_output([str(executable()),'-hide_banner','-v','error','-progress','pipe:1','-i',str(tmp),'-f','null','-'],text=True)
    assert 'frame=408' in progress,progress[-280:]
    if (int(result.group(1))&121)==121 and float(result.group(2))>110.:
        shutil.copy2(tmp,out)
        print('PASS 408/408 decoded, scripted street tour with seed and listen gestures, 1280x720 at 24 fps')
        for shot,i in [('Mira',54),('Salt',150),('Clay',225),('Wings',302),('Crick',363)]:
            subprocess.run([str(executable()),'-loglevel','error','-nostdin','-y','-i',str(frames[i]),'-q:v','2','-frames:v','1',str(R/'Previews'/('Ash'+shot+'.jpg'))],check=True)
    else:
        shutil.copy2(tmp,R/'Saved/MotionReview.mp4')
        raise ValueError('Study incomplete. See Saved/MotionReview.mp4')
