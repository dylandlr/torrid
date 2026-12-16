"""Rehearse Nine Reeds in the packaged game using isolated saves and no audio device."""
from pathlib import Path
import subprocess,sys,re,time,os
from PIL import Image,ImageStat
import studio
editor='--editor' in sys.argv
exe=Path(os.environ.get('UE_ROOT',r'C:\Program Files\Epic Games\UE_5.9'))/'Engine/Binaries/Win64/UnrealEditor.exe' if editor else studio.R/'Builds/Relay/Windows/Torrid/Binaries/Win64/Torrid.exe'
user=studio.S/'Velum'/sys.argv[1]
assert sys.argv[1].isalnum() and not user.exists()
user.mkdir(parents=True)
log=user/'Run.log'
studio.job('Unreal','Nine Reeds / shop','Checking queue, quest interruption, service counters, stairs and exits.','running')
args=[str(exe),'-ListenerTest','-AshStairs','-WideCity','-ReedCheck','-NoSteam','-NoScreenMessages','-RenderOffscreen','-windowed',
    '-ResX=1280','-ResY=720','-ForceRes','-unattended','-NoSound','-NoSplash','-NoLiveCoding','-NoP4',
    '-usefixedtimestep','-fps=24','-NoGamepad','-UserDir='+str(user),'-Abslog='+str(log)]
if editor:args[1:1]=[str(studio.R/'Torrid.uproject'),'-game','-DisablePlugins=XInputDevice,ModelContextProtocol']
folder=user/'Saved/Screenshots'
proc=subprocess.Popen(args,cwd=studio.R if editor else exe.parent,creationflags=subprocess.CREATE_NO_WINDOW)
seen=set()
start=time.monotonic()
while proc.poll() is None:
    if time.monotonic()-start>750:
        proc.kill()
        raise TimeoutError('shop')
    shots=list(folder.glob('Listener????.png'))
    studio.job('Unreal',user.name+' / pressure courier','Moving a pressure reading from the claim station to Sedge.','running',len(shots),144)
    for n in (4,35,65,99,137):
        if len(shots)>n+1 and n not in seen:
            p=folder/f'Listener{n:04}.png'
            with Image.open(p) as im:im.verify()
            studio.event('Unreal',user.name+' / step '+str(n),'Native skeletal mesh and material on the Nine Reeds bench.',p,'Review')
            seen.add(n)
    time.sleep(1)
assert proc.returncode==0,proc.returncode
t=log.read_text(errors='replace')
assert 'REEDS PASS 2 doors 8 floors 3 workers 2 items claim 3' in t
assert 'REEDS check failed' not in t and 'Fatal error' not in t and 'Ensure condition failed' not in t
assert t.count('REEDS playing')>=5 and 'EXCHANGE spoken 1' in t
names=re.findall('VELUM queue (.*)',t)
print('entry cues',names)
assert names and names[0]=='VO_EX_SefQueue'
rows=re.findall(r'LISTENER sample (\d+) ([\d.]+) ([\d.]+) (.*)',t)
assert len(rows)==144 and 'LISTENER ready 19' in t
assert all(i==int(row[0]) for i,row in enumerate(rows))
assert float(rows[-1][1])>47.9 and float(rows[0][1])<8.
assert len(set(r[3] for r in rows))>95 and len(set(r[2] for r in rows))>90
for i in range(144):
    with Image.open(folder/f'Listener{i:04}.png') as im:
        assert im.size==(1280,720)
        if i%12==0:assert ImageStat.Stat(im.convert('L')).stddev[0]>10
print('Listener',rows[0],rows[-1])
for i in range(16):
    p=user/'Saved/Screenshots'/f'Reed{i:02d}.png'
    with Image.open(p) as im:
        assert im.size==(1280,720) and ImageStat.Stat(im.convert('L')).stddev[0]>8
p=user/'Saved/Screenshots/Reed07.png'
studio.event('Unreal','Sef / Nine Reeds','Entry line and numbered claim tested on the shop route.',p,'Keep')
studio.job('Unreal','Nine Reeds / shop','Checked 16 views, eight floors and claim progression.','done',16,16)
