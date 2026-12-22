"""In-editor captures of the quay heron, skinned rebuild beside the fal shell, same test shots.

python -B Tools/heron_frames.py [--shots Market Alarm]
Runs the editor game for each TideTest shot twice: once as shipped (-HeronShell keeps the .tide
shell) and once with SK_Heron. Stills go to Previews/Heron/Shell_<Shot>.png and Editor_<Shot>.png
with a Frames.json of log facts (bones, clips, timings). The Alarm shot raises the market alert so
the eye fills.
"""
import os,sys,json,time,shutil,subprocess
from pathlib import Path
root=Path(__file__).resolve().parents[1]
out=root/'Previews/Heron';out.mkdir(parents=True,exist_ok=True)
exe=Path(os.getenv('UE_ROOT',r'C:\Program Files\Epic Games\UE_5.9'))/'Engine/Binaries/Win64/UnrealEditor.exe'
shots=sys.argv[sys.argv.index('--shots')+1:] if '--shots' in sys.argv else ['Market','Alarm']
facts={}
for shot in shots:
    for label,extra in (('Shell',['-HeronShell']),('Editor',[])):
        log=root/'Saved/Logs'/('Heron_%s_%s.log'%(label,shot))
        user=root/'Saved'/('HeronFrames_'+label)
        user.mkdir(exist_ok=True)
        args=[str(exe),str(root/'Torrid.uproject'),'-game','-TideTest='+shot,'-windowed','-ResX=1600','-ResY=900','-ForceRes','-RenderOffscreen',
              '-Unattended','-NoSound','-NoSplash','-NoLiveCoding','-NoP4','-NoScreenMessages','-NoSteam','-usefixedtimestep','-fps=24',
              '-DDC=(InstalledEnginePak,ZenLocal(ReadOnly=true),Local)','-LocalDataCachePath='+str(root/'Saved/HandPreviewCache'),
              '-UserDir='+str(user),'-Abslog='+str(log)]+extra
        start=time.time()
        subprocess.run(args,cwd=root,check=False,timeout=420)
        text=log.read_text(errors='replace')
        bad=[l[:200] for l in text.splitlines() if any(t in l for t in (': Error:','Fatal error','Ensure condition failed'))]
        found=sorted([q for q in list(user.rglob(shot+'.png'))+list((root/'Saved/Screenshots').rglob(shot+'.png')) if q.stat().st_mtime>=start-1],key=lambda q:q.stat().st_mtime)
        src=found[-1] if found else root/'Saved/Screenshots'/(shot+'.png')
        ok=src.exists() and src.stat().st_mtime>=start-1
        dest=out/('%s_%s.png'%(label,shot))
        if ok:shutil.copyfile(src,dest)
        heron=[l.split('TORRID HERON',1)[1].strip() for l in text.splitlines() if 'TORRID HERON' in l]
        facts['%s_%s'%(label,shot)]=dict(captured=ok,seconds=round(time.time()-start,1),heron=heron[:3],errors=bad[:5],
                                        figure=[l.split('TORRID FIGURE',1)[1].strip()[:60] for l in text.splitlines() if 'TORRID FIGURE Heron' in l][:1])
        print('HERON_FRAME',label,shot,ok,heron[:1],bad[:2],flush=True)
(out/'Frames.json').write_text(json.dumps(facts,indent=2))
print('HERON_FRAMES_OK')
