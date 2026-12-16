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
W,H=(1920,1080) if film and not {'--sienna','--ochre'}.intersection(sys.argv) else (3840,2160)
control='--nofill' in sys.argv
prefix=('Editor' if editor else '')+('Control' if control else '')+mode
ochre='--ochre' in sys.argv
sienna=ochre or '--sienna' in sys.argv
patina=sienna or '--patina' in sys.argv
glaze=patina or '--glaze' in sys.argv
wick=glaze or '--wick' in sys.argv
release='Ochre' if ochre else 'Sienna' if sienna else 'Patina' if patina else 'Umber' if wick or '--umber' in sys.argv else 'Flax' if '--flax' in sys.argv else 'Silk' if '--silk' in sys.argv else 'Enamel' if '--enamel' in sys.argv else 'Sable'
side=next((q for q in ['Port','Starboard'] if '--'+q.lower() in sys.argv),None)
if side:
    assert release in ('Silk','Flax','Umber','Patina','Sienna','Ochre') and mode=='Portrait' and not control
    prefix=side
coat='SiennaCoat' if sienna else 'PatinaCoat' if patina else 'LoomCoat'
build=release if patina else 'Glaze' if glaze else 'Wick' if wick else release
tag=build+edition+prefix
user=R/'Saved'/tag
if (film or '--scratch' in sys.argv) and '--read' not in sys.argv:
    # Keep transitory sequences out of any prior playthrough or test folder.
    import tempfile
    tmp=tempfile.TemporaryDirectory(dir=R/'Saved',prefix=tag+'_')
    user=Path(tmp.name)
if film and '--read' in sys.argv and '--capture' in sys.argv:
    stem=sys.argv[sys.argv.index('--capture')+1]
    assert re.fullmatch(tag+'_[a-z0-9_]+',stem)
    user=R/'Saved'/stem
out=R/'Previews'/build/edition
log=R/'Saved/Logs'/(tag+'.log')
user.mkdir(exist_ok=True);out.mkdir(exist_ok=True,parents=True)
ue=Path(os.getenv('UE_ROOT',r'C:\Program Files\Epic Games\UE_5.9'))/'Engine/Binaries/Win64/UnrealEditor.exe'
stage=R/'Builds'/build/'Windows'
if release in ('Umber','Patina','Sienna','Ochre') and not editor:
    manifest=stage/'Manifest_UFSFiles_Win64.txt'
    inventory=manifest.read_text(encoding='utf-8-sig')
    for key in ('M_Umber_Cornea','M_Umber_Sclera',('M_Sienna_Iris' if sienna else 'M_Umber_Iris'),'SK_Rigger_'+release)+(('M_'+release+'_Head','SK_Rigger_'+coat,'SK_Rigger_PatinaThread','M_Patina_Leather','M_Patina_Twill','M_Patina_Brass') if patina else ()):
        rel=f'Content/Workshop/Player/{edition}/{key}.uasset'
        assert rel in inventory and (R/rel).stat().st_mtime<manifest.stat().st_mtime,rel
if release=='Flax' and not editor:
    # Prevent stale color comparisons after editing the fitted beard material.
    manifest=stage/'Manifest_UFSFiles_Win64.txt'
    material='Torrid/Content/Workshop/Player/Brine/M_Flax_Whisker.uasset'
    if material not in manifest.read_text(encoding='utf-8-sig') or manifest.stat().st_mtime<(R/material.split('/',1)[1]).stat().st_mtime:
        raise RuntimeError('Restage Flax after changing M_Flax_Whisker')
args=[str(ue),str(R/'Torrid.uproject'),'-game'] if editor else [str(stage/'Torrid.exe')]
args+=['-AshStairs','-WideCity','-HandsStudy','-Rigger','-RiggerFilm',f'-RiggerEdition={edition}','-usefixedtimestep','-fps=24','-NoGamepad','-DisablePlugins=XInputDevice','-NoSteam',
       '-NoScreenMessages','-RenderOffscreen','-windowed',f'-ResX={W}',f'-ResY={H}','-ForceRes','-Unattended',
       '-NoSound','-NoSplash','-NoLiveCoding','-NoP4',f'-UserDir={user}',f'-Abslog={log}']
assert weave
args+=['-Weave','-BellFilm','-Iris','-Livery','-Loom','-Kohl','-Sable']
if release in ('Enamel','Silk','Flax','Umber','Patina','Sienna','Ochre'):args+=['-Enamel']
if release in ('Silk','Flax','Umber','Patina','Sienna','Ochre'):args+=['-Silk']
if release in ('Umber','Patina','Sienna','Ochre'):args+=['-Umber']
if patina:args+=['-Patina']
if ochre:args+=['-Ochre']
if sienna:args+=['-Sienna','-ExecCmds=r.DynamicRes.OperationMode 0,r.ScreenPercentage 100']
if wick:args+=['-Wick']
if glaze:
    args+=['-Glaze']
    assert 'M_Glaze_Window.uasset' in inventory
if release=='Flax':args+=['-Flax']
if side:args+=['-SilkAngle='+('42' if side=='Port' else '-42')]
if control:
    assert mode=='Portrait' and release in ('Silk','Enamel','Flax','Umber','Patina','Sienna','Ochre')
    args+=['-NoPortraitFill']
if not film:args+=['-LoomReview']
if mode in ('Collar','Loupe'):args+=['-Loom'+mode]
flags=dict(check=True,creationflags=subprocess.CREATE_NO_WINDOW)
if '--read' not in sys.argv:
    start=time.time()
    subprocess.run(args,cwd=R if editor else stage,timeout=1500 if sienna and film else 420,**flags)
else:start=0
txt=log.read_text(errors='replace')
bad=[l[:210] for l in txt.splitlines() if any(t in l for t in (': Error:','Fatal error','Ensure condition failed','Failed to compile Material','missing usage flag SkeletalMesh'))]
assert not bad,bad[:5]
if wick:assert 'WICK window 84.0' in txt
if glaze:assert 'GLAZE film ' in txt
assert 'BELL complete' in txt and 'BELL shapes 38' in txt and 'BELL voice '+edition in txt
assert 'IRIS reply '+edition in txt
assert ('RIGGER fitted '+release+' 64') in txt and 'RIGGER fitted Fiber 64' in txt and ('RIGGER fitted '+coat+' 64') in txt and 'LIVERY signal '+edition in txt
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
    if slot.startswith(('M_Loom_','M_Kohl_','M_Sable_','M_Umber_','M_Patina_','M_Sienna_','M_Ochre_')):
        maps.setdefault(num,{})[name]=dict(slot=slot,w=int(w),h=int(h),resident=int(res),levels=int(mips),srgb=int(srgb),pixel_format=int(fmt))
(out/(prefix+'Textures.json')).write_text(json.dumps(maps,indent=2))
print('Resident',edition,{k:len(v) for k,v in maps.items()},flush=True)
assert 'LOOM fitted 60 SK_Rigger_Fiber 1' in txt and 'LOOM fitted 540 SK_Rigger_Fiber 0' in txt
expected={p+s for p in ('Fold','Skin','Grain','Weft','Strand') for s in ('Masks','Normal','Base') if p+s!='StrandBase'}|{'StromaBase','VeilBase'}
if patina:
    assert 'RIGGER fitted PatinaThread 64' in txt
    for piece in ('PatinaThread',coat):
        assert f'LOOM fitted 60 SK_Rigger_{piece} 1' in txt and f'LOOM fitted 540 SK_Rigger_{piece} 0' in txt
    expected.update('Alloy'+t for t in ('Masks','Normal','Base'))
for sample in ('1','60','265')+(('540',) if patina else ()):
    if release in ('Umber','Patina','Sienna','Ochre'):
        assert maps[sample]['StromaBase']['slot']==('M_Sienna_Iris' if sienna else 'M_Umber_Iris')
        assert maps[sample]['VeilBase']['slot']=='M_Umber_Sclera'
    if patina:
        for group,tag in [('Weft','Twill'),('Grain','Leather'),('Alloy','Brass')]:
            assert all(maps[sample][group+k]['slot']=='M_Patina_'+tag for k in ('Base','Masks','Normal'))
        assert all(maps[sample]['Skin'+k]['slot']=='M_'+release+'_Head' for k in ('Base','Masks','Normal'))
    if ochre:assert all(maps[sample]['Fold'+s]['slot']=='M_Ochre_Fold' for s in ('Base','Normal','Masks'))
    assert set(maps[sample])==expected,maps[sample]
    for name,m in maps[sample].items():
        assert m['srgb']==int(name.endswith('Base')) and m['w']==m['h']==4096,(name,m)
        assert m['resident']==m['levels']==13,(name,m)

from statistics import mean
def peak(i):return max(abs(r[i]) for r in rows)
report=dict(edition=edition,dimensions=[W,H],frames=len(rows),jaw=peak(5),blink=peak(6),gaze=peak(7),press=peak(8),round=peak(9),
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
    convergence=(c['LookXL']-c['LookNXL'])-(c['LookXR']-c['LookNXR'])
    if release in ('Umber','Patina','Sienna','Ochre'):assert .1159<convergence<.1161,convergence
    else:assert 0.16<convergence<.22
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
        # Keep native crops and the extreme poses for comparisons. The
        # continuous film carries the later camera moves, run and layer changes.
        if release not in ('Enamel','Silk','Flax','Umber','Patina','Sienna','Ochre') or '--scratch' not in sys.argv or film or label in (
            ('Quiet','Blink','Jaw','Round','Signal','Answer','Reaction') if prefix=='Portrait'
            else ('Quiet','Blink','Jaw','Signal','Round')):
            shutil.copyfile(frames[i],out/(prefix+label+'.png'))
(out/(prefix+'.json')).write_text(json.dumps(report,indent=2))
print('Validated',prefix,edition,flush=True)
if not editor and film:
    ff=str(executable())
    dst=out/('Take.mp4' if '--capture' in sys.argv else build+'.mp4')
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
    if sienna:
        for frame in files:
            with Image.open(frame) as im:assert im.size==(3840,2160),frame
    with tempfile.TemporaryDirectory(dir=R/'Saved') as mixdir:
        audio=str(Path(mixdir)/'Take.wav')
        with wave.open(audio,'wb') as wav:
            wav.setparams((2,2,44100,0,'NONE',''));wav.writeframes(mixed.tobytes())
        subprocess.run([ff,'-v','error','-xerror','-y','-framerate','24','-i',str(files[0].parent/'Bell%04d.png'),
            '-i',audio,'-map','0:v','-map','1:a','-c:v','libx264','-threads','5','-pix_fmt','yuv420p','-crf','15',
            '-preset','veryfast' if sienna else 'fast','-c:a','aac','-b:a','192k','-movflags','+faststart',str(dst)],timeout=650 if sienna else 280,**flags)
    p=subprocess.run([ff,'-v','error','-xerror','-i',str(dst),'-map','0:v:0','-map','0:a:0','-progress','pipe:1','-f','null','-'],capture_output=True,timeout=150,**flags)
    assert b'frame=558' in p.stdout
    if sienna:
        probe=subprocess.run([ff,'-hide_banner','-i',str(dst),'-frames:v','1','-f','null','-'],capture_output=True,timeout=45,**flags)
        assert b'3840x2160' in probe.stderr and b'24 fps' in probe.stderr
    if '--read' not in sys.argv:tmp.cleanup()
    print('PASS',edition,dst.stat().st_size,flush=True)
if not film and '--scratch' in sys.argv and '--read' not in sys.argv:tmp.cleanup()
