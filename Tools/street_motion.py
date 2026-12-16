"""Capture five walking shots with the staged game and encode the ungraded frames."""
from pathlib import Path
from movies import executable
import time,subprocess,sys
trades='--trades' in sys.argv
prefix='Trade' if trades else 'Street'
shots=4 if trades else 5
from PIL import Image,ImageStat,ImageChops
root=Path(__file__).resolve().parents[1]
exe=root/'Builds/AshStairs/Windows/Torrid.exe'
user=root/'Saved'/(prefix+'Tour')
log=root/'Saved/Logs'/(prefix+'Tour.log')
dst=root/'Previews/City'/('Meetings.mp4' if trades else 'Walk.mp4')
dst.parent.mkdir(exist_ok=True,parents=True)
start=time.time()
args=[str(exe),'-AshStairs','-WideCity','-'+prefix+'Film','-usefixedtimestep','-fps=24','-NoSteam','-NoScreenMessages','-RenderOffscreen','-windowed',
       '-ResX=1600','-ResY=900','-ForceRes','-unattended','-NoSound','-NoSplash','-NoP4','-NoLiveCoding',
       '-UserDir='+str(user),'-Abslog='+str(log)]
subprocess.run(args,cwd=exe.parent,check=True,timeout=330,creationflags=subprocess.CREATE_NO_WINDOW)
assert ('VEY TRADE PASS' if trades else 'VEY FILM PASS') in log.read_text(errors='replace')
folder=next(p.parent for p in user.rglob(prefix+'0000.png') if p.stat().st_mtime>start-1)
def frame(i):return folder/(prefix+'%04d.png'%i)
assert all(frame(i).stat().st_mtime>start-1 for i in range(96*shots))
for n,length in [(i*96,96) for i in range(shots)]:
    ims=[Image.open(frame(i)).convert('RGB') for i in (n+5,n+length//2)]
    delta=ImageStat.Stat(ImageChops.difference(*ims)).mean
    print(n,delta)
    assert sum(delta)>1.5
subprocess.run([str(executable()),'-nostdin','-v','error','-y','-framerate','24','-i',str(folder/(prefix+'%04d.png')),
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
