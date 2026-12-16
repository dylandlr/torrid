"""Capture five walking shots with the staged game and encode the ungraded frames."""
from pathlib import Path
from movies import executable
import time,subprocess,sys
trades='--trades' in sys.argv
prefix='Trade' if trades else 'Street'
shots=4 if trades else 5
from PIL import Image,ImageStat,ImageChops
root=Path(__file__).resolve().parents[1]
import studio,re,json,shutil
from studio_streets import D,digest
edition=sys.argv[1]
assert __debug__ and edition in ('Sluice','Canopy') and not trades
exe=root/f'Builds/{edition}/Windows/Torrid/Binaries/Win64/Torrid.exe'
user=D/(edition+'Crossing')
log=user/'Run.log'
dst=studio.D/(edition+'Crossing.mp4')
initial=digest(exe)
if '--read' not in sys.argv:
    assert not dst.exists() and shutil.disk_usage(root).free>3*1024**3
    user.mkdir(exist_ok=False)
start=time.time() if '--read' not in sys.argv else 0
args=[str(exe),'-AshStairs','-WideCity','-'+prefix+'Film','-usefixedtimestep','-fps=24','-NoSteam','-NoScreenMessages','-RenderOffscreen','-windowed',
       '-ResX=1600','-ResY=900','-ForceRes','-unattended','-NoSound','-NoSplash','-NoP4','-NoLiveCoding',
       '-UserDir='+str(user),'-Abslog='+str(log)]
args+=['-ini:Engine:[SystemSettings]:r.Streaming.Boost=2.5,[SystemSettings]:r.Streaming.FramesForFullUpdate=1,[SystemSettings]:r.Streaming.MaxTempMemoryAllowed=192','-ExecCmds=r.DynamicRes.OperationMode 0,r.ScreenPercentage 100']
if '--read' not in sys.argv:
    studio.job('Unreal',edition+' / walking tour','Walking five tram halls at eye height.','running',0,480)
    n=0
    with subprocess.Popen(args,cwd=exe.parent,creationflags=subprocess.CREATE_NO_WINDOW) as task:
        while task.poll() is None:
            if time.time()-start>480:
                task.kill();raise TimeoutError(edition)
            current=len(list((user/'Saved/Screenshots').glob('Street*.png')))
            while n<current-1 and n<480:
                if n%96==49:
                    p=user/f'Saved/Screenshots/Street{n:04d}.png'
                    old=D/'SluiceCrossing/Saved/Screenshots'/p.name
                    studio.event('Unreal',edition+' / '+['Kettle Mile','The Rushes','Cold Foundry','Glass Hill','High Narrows'][n//96],'Walking the covered rail bed.',p,'Review',old if edition=='Canopy' else None)
                n+=1
            studio.job('Unreal',edition+' / walking tour','Checking fabric, fixtures and sky gaps.','running',current,480)
            time.sleep(1)
        assert task.returncode==0
cfg=log.read_text(errors='replace')
assert 'LogExit: Exiting.' in cfg and not re.search('Fatal error|: Error:|Ensure condition failed|Failed to compile Material',cfg)
assert 'Set CVar [[r.Streaming.MaxTempMemoryAllowed:192]]' in cfg
assert initial==digest(exe)
assert ('VEY TRADE PASS' if trades else 'VEY FILM PASS') in log.read_text(errors='replace')
folder=next(p.parent for p in user.rglob(prefix+'0000.png') if p.stat().st_mtime>start-1)
def frame(i):return folder/(prefix+'%04d.png'%i)
assert all(frame(i).stat().st_mtime>start-1 for i in range(96*shots))
for n,length in [(i*96,96) for i in range(shots)]:
    ims=[Image.open(frame(i)).convert('RGB') for i in (n+5,n+length//2)]
    delta=ImageStat.Stat(ImageChops.difference(*ims)).mean
    print(n,delta)
    assert sum(delta)>1.5
if not dst.exists():subprocess.run([str(executable()),'-nostdin','-v','error','-n','-framerate','24','-i',str(folder/(prefix+'%04d.png')),
    '-frames:v',str(96*shots),'-c:v','libx264','-crf','16','-pix_fmt','yuv420p','-movflags','+faststart',str(dst)],check=True)
# A missing frame, a flash of a loading screen or the wrong capture interval
# can introduce a cut inside a walk. Check the encoded output as well.
import re
decode=subprocess.run([str(executable()),'-hide_banner','-xerror','-i',str(dst),
    '-vf',r'select=gt(scene\,0.115),showinfo','-an','-f','null','-'],
    capture_output=True,check=True,creationflags=subprocess.CREATE_NO_WINDOW)
cuts=[float(t) for t in re.findall('pts_time:([0-9.]+)',decode.stderr.decode(errors='replace'))]
assert cuts==[4.*k for k in range(1,shots)],cuts
print(dst,dst.stat().st_size)
assert len(list(folder.glob('Street*.png')))==480
hashes=[digest(frame(i)) for i in range(480)]
assert len(set(hashes))==480
studio.write(user/'Checks.json',json.dumps(dict(module=initial,frames=hashes,cuts=cuts,log=digest(log),video=digest(dst))))
studio.job('Unreal',edition+' / five walks','Five uninterrupted four-second passes.','done',480,480)
studio.event('Export',edition+' / walking tour','Five real-time engine views. Silent comparison at 24 fps.',dst,'Verified')
