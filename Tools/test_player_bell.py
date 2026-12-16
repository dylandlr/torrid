"""Exercise real player input, body views and camera performances on a clean isolated save path."""
import time,json,subprocess,os,sys,re
from pathlib import Path
from PIL import Image,ImageStat,ImageChops
from movies import executable
R=Path(__file__).resolve().parents[1]
editor='--editor' in sys.argv
edition=sys.argv[sys.argv.index('--edition')+1] if '--edition' in sys.argv else 'Rigger'
assert re.fullmatch('[A-Za-z][A-Za-z0-9_]{1,31}',edition)
weave='--weave' in sys.argv or edition in ('Brine','Marl')
length=348
tag='Bell'+edition+('EditorQA' if editor else 'Play')
user=R/'Saved'/tag
out=R/'Previews'/'Bell'/edition
log=R/'Saved/Logs'/(tag+'.log')
user.mkdir(exist_ok=True);out.mkdir(exist_ok=True,parents=True)
ue=Path(os.getenv('UE_ROOT',r'C:\Program Files\Epic Games\UE_5.9'))/'Engine/Binaries/Win64/UnrealEditor.exe'
stage=R/('Builds/Bell/Windows' if weave else 'Builds/Rigger/Windows')
args=[str(ue),str(R/'Torrid.uproject'),'-game'] if editor else [str(stage/'Torrid.exe')]
args+=['-AshStairs','-WideCity','-HandsStudy','-Rigger','-RiggerFilm',f'-RiggerEdition={edition}','-usefixedtimestep','-fps=24','-NoGamepad','-DisablePlugins=XInputDevice','-NoSteam',
       '-NoScreenMessages','-RenderOffscreen','-windowed','-ResX=1600','-ResY=900','-ForceRes','-Unattended',
       '-NoSound','-NoSplash','-NoLiveCoding','-NoP4',f'-UserDir={user}',f'-Abslog={log}']
assert weave
args+=['-Weave','-BellFilm']
flags=dict(check=True,creationflags=subprocess.CREATE_NO_WINDOW)
if '--read' not in sys.argv:
    start=time.time()
    subprocess.run(args,cwd=R if editor else stage,timeout=420,**flags)
else:start=0
txt=log.read_text(errors='replace')
bad=[l[:210] for l in txt.splitlines() if any(t in l for t in (': Error:','Fatal error','Ensure condition failed','Failed to compile Material','missing usage flag SkeletalMesh'))]
assert not bad,bad[:5]
assert 'BELL complete' in txt and 'BELL shapes 13' in txt and 'BELL voice '+edition in txt
lines=[s.split('BELL frame ')[1] for s in txt.splitlines() if 'BELL frame ' in s]
rows=[list(map(float,re.findall(r'-?\d+(?:\.\d+)?',s))) for s in lines]
assert [r[0] for r in rows]==list(range(length)),len(rows)
files=sorted(f for f in user.rglob('Bell????.png') if f.stat().st_mtime>=start-1)
assert len(files)==length,len(files)
from statistics import mean
def peak(i):return max(abs(r[i]) for r in rows)
report=dict(edition=edition,frames=len(rows),jaw=peak(5),blink=peak(6),gaze=peak(7),press=peak(8),round=peak(9),
            active=peak(10),move=peak(11),sprint=peak(12),elbow=peak(13),knee=peak(14),roll=peak(15),radius_pct=peak(16),
            pad_cm=peak(17),foot_cm=max(peak(18),peak(19)),pelvis_cm=peak(20),reach_error_cm=max(peak(21),peak(22)),
            drape_deg=max(peak(23),peak(24)),separation=max(abs(r[23]-r[24]) for r in rows),contacts=peak(25),residual=peak(26))
print(report,flush=True)
print('Views, fits, actions',[sorted({int(r[i]) for r in rows}) for i in [1,2,3]],flush=True)
assert {r[1] for r in rows}=={0,1,2,3} and {r[2] for r in rows}=={0,1,2}
assert peak(5)>.3 and peak(6)>.93 and peak(10)>=5 and peak(12)>.66
assert peak(13)>70 and peak(14)>60 and peak(16)>1
assert 0<report['foot_cm']<=18 and report['separation']>.05 and report['drape_deg']<32.67
assert report['reach_error_cm']<2.
assert report['residual']<.05,report['residual']
voice=next(int(r[0]) for r in rows if r[4]>=0)
report['voice_frame']=voice
timings={'Quiet':1,'Blink':int(max(rows[:126],key=lambda r:r[6])[0]),'Jaw':int(max(rows[:126],key=lambda r:r[5])[0]),
         'Round':int(max(rows[:126],key=lambda r:r[9])[0]),'Closed':int(max(rows[:126],key=lambda r:r[8])[0]),
         'Inspect':160,'Turn':187,'Extend':217,'Stride':249,'Run':289,'Stop':314,'Layer':330,'Dressed':345}
report['stills']=timings
for label,i in timings.items():
    with Image.open(files[i]) as im:
        assert im.size==(1600,900) and ImageStat.Stat(im.convert('L')).stddev[0]>9
        im.save(out/(('Editor' if editor else '')+label+'.png'))
(out/('Editor.json' if editor else 'Play.json')).write_text(json.dumps(report,indent=2))
if not editor:
    ff=str(executable())
    dst=out/'Bell.mp4'
    subprocess.run([ff,'-v','error','-xerror','-y','-framerate','24','-i',str(files[0].parent/'Bell%04d.png'),
        '-itsoffset',str(voice/24),'-i',str(R/'Content/AudioSource'/('VO_Bell_'+edition+'.wav')),
        '-c:v','libx264','-threads','5','-pix_fmt','yuv420p','-crf','15','-preset','fast','-af','apad','-shortest','-c:a','aac','-b:a','192k','-movflags','+faststart',str(dst)],timeout=280,**flags)
    print('PASS',edition,dst.stat().st_size,flush=True)
