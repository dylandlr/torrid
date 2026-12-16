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
length=558
mode=next((q for q in ['Loupe','Collar','Film'] if '--'+q.lower() in sys.argv),'Portrait')
film=mode=='Film'
W,H=(1920,1080) if film else (3840,2160)
prefix=('Editor' if editor else '')+mode
tag='Loom'+edition+prefix
user=R/'Saved'/tag
if film and '--read' not in sys.argv:
    # Keep transitory sequences out of any prior playthrough or test folder.
    import tempfile
    tmp=tempfile.TemporaryDirectory(dir=R/'Saved',prefix=tag+'_')
    user=Path(tmp.name)
if film and '--read' in sys.argv and '--capture' in sys.argv:
    stem=sys.argv[sys.argv.index('--capture')+1]
    assert re.fullmatch(tag+'_[a-z0-9_]+',stem)
    user=R/'Saved'/stem
out=R/'Previews'/'Loom'/edition
log=R/'Saved/Logs'/(tag+'.log')
user.mkdir(exist_ok=True);out.mkdir(exist_ok=True,parents=True)
ue=Path(os.getenv('UE_ROOT',r'C:\Program Files\Epic Games\UE_5.9'))/'Engine/Binaries/Win64/UnrealEditor.exe'
stage=R/('Builds/Loom/Windows' if weave else 'Builds/Rigger/Windows')
args=[str(ue),str(R/'Torrid.uproject'),'-game'] if editor else [str(stage/'Torrid.exe')]
args+=['-AshStairs','-WideCity','-HandsStudy','-Rigger','-RiggerFilm',f'-RiggerEdition={edition}','-usefixedtimestep','-fps=24','-NoGamepad','-DisablePlugins=XInputDevice','-NoSteam',
       '-NoScreenMessages','-RenderOffscreen','-windowed',f'-ResX={W}',f'-ResY={H}','-ForceRes','-Unattended',
       '-NoSound','-NoSplash','-NoLiveCoding','-NoP4',f'-UserDir={user}',f'-Abslog={log}']
assert weave
args+=['-Weave','-BellFilm','-Iris','-Livery','-Loom']
if not film:args+=['-LoomReview']
if mode in ('Collar','Loupe'):args+=['-Loom'+mode]
flags=dict(check=True,creationflags=subprocess.CREATE_NO_WINDOW)
if '--read' not in sys.argv:
    start=time.time()
    subprocess.run(args,cwd=R if editor else stage,timeout=420,**flags)
else:start=0
txt=log.read_text(errors='replace')
bad=[l[:210] for l in txt.splitlines() if any(t in l for t in (': Error:','Fatal error','Ensure condition failed','Failed to compile Material','missing usage flag SkeletalMesh'))]
assert not bad,bad[:5]
assert 'BELL complete' in txt and 'BELL shapes 38' in txt and 'BELL voice '+edition in txt
assert 'IRIS reply '+edition in txt
assert ('RIGGER fitted '+('LoomBeard' if edition=='Brine' else 'LoomFinish')+' 64') in txt and 'RIGGER fitted Fiber 64' in txt and 'RIGGER fitted LoomCoat 64' in txt and 'LIVERY signal '+edition in txt
assert 'LIVERY action keys 181' in txt
motion=[list(map(float,l.split('LIVERY motion ')[1].split())) for l in txt.splitlines() if 'LIVERY motion ' in l]
assert len(motion)==length and [m[0] for m in motion]==list(range(length))
curves=[dict((k,float(v)) for k,v in re.findall(r'(\w+)=([0-9.]+)',s.split('IRIS curves ')[1])) for s in txt.splitlines() if 'IRIS curves ' in s]
assert len(curves)==length and all(len(c)==38 and all(0<=v<=1 for v in c.values()) for c in curves)
lines=[s.split('BELL frame ')[1] for s in txt.splitlines() if 'BELL frame ' in s]
rows=[list(map(float,re.findall(r'-?\d+(?:\.\d+)?',s))) for s in lines]
assert [r[0] for r in rows]==list(range(length)),len(rows)
files=sorted(f for f in user.rglob('Bell????.png') if f.stat().st_mtime>=start-1)
assert len(files)==(length if film else 14),len(files)
frames={int(f.stem[4:]):f for f in files}
maps={}
for num,slot,name,w,h,res,mips,srgb,fmt in re.findall(r'LOOM map (\d+) (\w+) (\w+) (\d+)x(\d+) mips (\d+)/(\d+) srgb (\d) format (\d+)',txt):
    if slot.startswith('M_Loom_'):
        maps.setdefault(num,{})[name]=dict(slot=slot,w=int(w),h=int(h),resident=int(res),levels=int(mips),srgb=int(srgb),pixel_format=int(fmt))
(out/(prefix+'Textures.json')).write_text(json.dumps(maps,indent=2))
print('Resident',edition,{k:len(v) for k,v in maps.items()},flush=True)
assert 'LOOM fitted 60 SK_Rigger_Fiber 1' in txt and 'LOOM fitted 540 SK_Rigger_Fiber 0' in txt
expected={p+s for p in ('Skin','Grain','Weft','Strand') for s in ('Masks','Normal','Base') if p+s!='StrandBase'}|{'StromaBase'}
for sample in ('1','60','265'):
    assert set(maps[sample])==expected,maps[sample]
    for name,m in maps[sample].items():
        assert m['srgb']==int(name.endswith('Base')) and m['w']==m['h']==4096,(name,m)
        assert m['resident']==m['levels']==13,(name,m)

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
reply=report['reply_frame']=next(int(r[0]) for r in rows if r[4]>=0 and r[0]>121)
signal=report['signal_frame']=next(int(r[0]) for r in rows if r[4]>=0 and r[0]>240)
print('Calls',voice,reply,signal,flush=True)
report['action_weight']=max(r[2] for r in motion)
report['bank']=max(abs(r[3]) for r in motion)
report['acceleration_pitch']=max(abs(r[4]) for r in motion)
assert signal==256 and report['action_weight']>.99
assert report['bank']>.05 and report['acceleration_pitch']>.2
assert all(m[5]==1 for m in motion[256:326]) and motion[540][5]==0
assert max(r[5] for r in rows[257:326])>.42
assert (voice,reply)==(7,127)
report['max_weights']={k:max(c[k] for c in curves) for k in curves[0]}
for k in ('TongueTip','TongueBack','KnitL','NostrilR','CornerL','FrownR','LookNXL','LookNXR','ChinRaise','LipBite','CheekL','SneerL'):
    assert report['max_weights'][k]>.035,(k,report['max_weights'][k])
for c in curves[:252]:
    assert 0.16<(c['LookXL']-c['LookNXL'])-(c['LookXR']-c['LookNXR'])<.22
assert max(r[5] for r in rows[127:238])>.42
timings={'Quiet':1,'Blink':int(max(rows[:126],key=lambda r:r[6])[0]),'Jaw':int(max(rows[:126],key=lambda r:r[5])[0]),
         'Round':int(max(rows[:126],key=lambda r:r[9])[0]),'Closed':int(max(rows[:126],key=lambda r:r[8])[0]),
         'Answer':146,'Reaction':173,'Signal':265,'Listen':280,'Response':302,'Inspect':370,'Turn':397,'Extend':427,'Stride':459,'Run':499,'Stop':524,'Layer':540,'Dressed':555}
report['stills']=timings
if not film:timings={k:i for k,i in timings.items() if i in frames}
report['stills']=timings
for label,i in timings.items():
    with Image.open(frames[i]) as im:
        assert im.size==(W,H) and ImageStat.Stat(im.convert('L')).stddev[0]>9
        if im.mode=='RGBA':assert im.getextrema()[3]==(255,255)
        import shutil
        shutil.copyfile(frames[i],out/(prefix+label+'.png'))
(out/(prefix+'.json')).write_text(json.dumps(report,indent=2))
print('Validated',prefix,edition,flush=True)
if not editor and film:
    ff=str(executable())
    dst=out/('Take.mp4' if '--capture' in sys.argv else 'Loom.mp4')
    import numpy as np,wave,tempfile
    # Materialize exactly one simulation-length stereo track. This avoids
    # endless silence padding under the FFmpeg muxer's -shortest heuristic.
    mixed=np.zeros((round(length/24*44100),2),dtype='<i2')
    for label,cue in zip(('Bell','Below','Signal'),(voice,reply,signal)):
        with wave.open(str(R/'Content/AudioSource'/('VO_'+label+'_'+edition+'.wav'))) as source:
            assert source.getparams()[:3]==(2,2,44100)
            track=np.frombuffer(source.readframes(source.getnframes()),dtype='<i2').reshape(-1,2)
        offset=round(cue*44100/24)
        assert offset+len(track)<=len(mixed)
        mixed[offset:offset+len(track)]=track
    with tempfile.TemporaryDirectory(dir=R/'Saved') as mixdir:
        audio=str(Path(mixdir)/'Take.wav')
        with wave.open(audio,'wb') as wav:
            wav.setparams((2,2,44100,0,'NONE',''));wav.writeframes(mixed.tobytes())
        subprocess.run([ff,'-v','error','-xerror','-y','-framerate','24','-i',str(files[0].parent/'Bell%04d.png'),
            '-i',audio,'-map','0:v','-map','1:a','-c:v','libx264','-threads','5','-pix_fmt','yuv420p','-crf','15',
            '-preset','fast','-c:a','aac','-b:a','192k','-movflags','+faststart',str(dst)],timeout=280,**flags)
    p=subprocess.run([ff,'-v','error','-xerror','-i',str(dst),'-map','0:v:0','-map','0:a:0','-progress','pipe:1','-f','null','-'],capture_output=True,timeout=150,**flags)
    assert b'frame=558' in p.stdout
    if '--read' not in sys.argv:tmp.cleanup()
    print('PASS',edition,dst.stat().st_size,flush=True)
