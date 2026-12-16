"""Rehearse Nine Reeds in the packaged game using isolated saves and no audio device."""
from pathlib import Path
import subprocess,sys,hashlib,re
from PIL import Image,ImageStat
import studio
exe=studio.R/'Builds/Velum/Windows/Torrid/Binaries/Win64/Torrid.exe'
user=studio.S/'Velum'/sys.argv[1]
assert sys.argv[1].isalnum() and not user.exists()
user.mkdir(parents=True)
log=user/'Run.log'
studio.job('Unreal','Nine Reeds / shop','Checking queue, quest interruption, service counters, stairs and exits.','running')
args=[str(exe),'-AshStairs','-WideCity','-ReedCheck','-NoSteam','-NoScreenMessages','-RenderOffscreen','-windowed',
    '-ResX=1280','-ResY=720','-ForceRes','-unattended','-NoSound','-NoSplash','-NoLiveCoding','-NoP4',
    '-usefixedtimestep','-fps=24','-NoGamepad','-UserDir='+str(user),'-Abslog='+str(log)]
subprocess.run(args,cwd=exe.parent,check=True,timeout=650,creationflags=subprocess.CREATE_NO_WINDOW)
t=log.read_text(errors='replace')
assert 'REEDS PASS 2 doors 8 floors 3 workers 2 items claim 3' in t
assert 'REEDS check failed' not in t and 'Fatal error' not in t and 'Ensure condition failed' not in t
assert t.count('REEDS playing')>=5 and 'EXCHANGE spoken 1' in t
names=re.findall('VELUM queue (.*)',t)
print('entry cues',names)
assert names and names[0]=='VO_EX_SefQueue'
for i in range(16):
    p=user/'Saved/Screenshots'/f'Reed{i:02d}.png'
    with Image.open(p) as im:
        assert im.size==(1280,720) and ImageStat.Stat(im.convert('L')).stddev[0]>8
p=user/'Saved/Screenshots/Reed07.png'
studio.event('Unreal','Sef / Nine Reeds','Entry line and numbered claim tested on the packaged route.',p,'Keep')
studio.job('Unreal','Nine Reeds / shop','Checked 16 views, eight floors and claim progression.','done',16,16)
