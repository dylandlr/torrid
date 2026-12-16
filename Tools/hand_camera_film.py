"""Capture 276 real engine frames from input events, then encode and verify locally."""
from pathlib import Path
import re,os,time,subprocess,shutil,tempfile
from movies import executable
from PIL import Image
R=Path(__file__).resolve().parents[1]
out=R/'Previews'/'HandCamera.mp4'
log=R/'Saved/Logs/HandMotion.log'
ue=Path(os.getenv('UE_ROOT',r'C:\Program Files\Epic Games\UE_5.9'))/'Engine/Binaries/Win64/UnrealEditor.exe'
cache=R/'Saved/HandPreviewCache'
assert shutil.disk_usage(R).free>585*1024**2,'Need room for temporary captures'
with tempfile.TemporaryDirectory(dir=R/'Saved',prefix='MotionPass_') as folder:
    dest=Path(folder)
    args=[str(ue),str(R/'Torrid.uproject'),'-game','-HandsStudy','-WideCity','-HandsFilm',
          '-windowed','-ResX=1280','-ResY=720','-ForceRes','-RenderOffscreen','-Unattended',
          '-NoSound','-NoSplash','-NoLiveCoding','-NoP4','-NoScreenMessages','-NoSteam',
          '-benchmark','-fps=24','-DDC=(InstalledEnginePak,ZenLocal(ReadOnly=true),Local)',
          '-LocalDataCachePath='+str(cache),'-UserDir='+str(dest),'-Abslog='+str(log)]
    subprocess.run(args,cwd=R,check=True,timeout=420,creationflags=subprocess.CREATE_NO_WINDOW)
    report=log.read_text(errors='replace')
    for line in report.splitlines():
        if 'TORRID HAND MOTION' in line:print(line.split('TORRID HAND MOTION')[-1],flush=True)
    seq=dest/'Saved/Screenshots'
    frames=sorted(seq.glob('Motion*.png'))
    assert len(frames)==276 and all(f.name=='Motion%04d.png'%i for i,f in enumerate(frames)),len(frames)
    result=re.search(r'finished mask (\d+) travel ([\d.]+) cm',report)
    assert result and 'missing usage flag SkeletalMesh' not in report and 'Fatal error' not in report and 'Ensure condition failed' not in report
    assert 'TORRID STUDY bind' in report and 'TORRID INSPECTOR built 246836 triangles in 29 parts' in report
    tmp=dest/'Review.mp4'
    subprocess.run([str(executable()),'-v','error','-nostdin','-framerate','24','-i',str(seq/'Motion%04d.png'),'-c:v','libx264','-pix_fmt','yuv420p','-crf','16','-preset','fast','-movflags','+faststart',str(tmp)],check=True)
    progress=subprocess.check_output([str(executable()),'-hide_banner','-v','error','-progress','pipe:1','-i',str(tmp),'-f','null','-'],text=True)
    assert 'frame=276' in progress,progress[-280:]
    if int(result.group(1))==2047 and float(result.group(2))>110.:
        shutil.copy2(tmp,out)
        print('PASS 276/276 decoded, all 11 gestures from simulated input, 1280x720 at 24 fps')
    else:
        shutil.copy2(tmp,R/'Saved/MotionReview.mp4')
        raise ValueError('Study incomplete. See Saved/MotionReview.mp4')

