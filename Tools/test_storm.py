"""Exercise all four roosts in a packaged copy. Film the same movement from Kettle Mile."""
from pathlib import Path
import sys,re,time,subprocess,hashlib,json,wave,shutil
from PIL import Image, ImageChops, ImageStat
from movies import executable
root=Path(__file__).resolve().parents[1]
film='--film' in sys.argv
folder=root/'Art/Flight'
stage=(Path(sys.argv[sys.argv.index('--standalone')+1]).resolve() if '--standalone' in sys.argv else root/'Builds/AshStairs/Windows')
rows=json.loads((folder/'Native/Index.json').read_text())
verified=json.loads((folder/'Native/Verified.json').read_text())
assert len(verified)==len(rows)==4
for row in rows:
    code=row['code']
    assert hashlib.sha256((folder/row['source']).read_bytes()).hexdigest()==verified[code]['glb']
    for file,digest in row['files'].items():
        assert hashlib.sha256((folder/'Native'/file).read_bytes()).hexdigest()==digest
    assert (root/f'Content/Workshop/Flight/SM_Vey_{code}.uasset').is_file()
assert 50000<=sum(k['triangles'] for k in rows if k['code']!='Roost')<52000
assert next(k['triangles'] for k in rows if k['code']=='Roost')==50000
from city_budget import flight, LEADERS
issues=[]
leader,scout,count=flight(issues)
assert not issues,issues
assert count==12 and LEADERS==2 and (count-LEADERS)*(leader-scout)>=380000
wav=root/'Content/AudioSource/StormWings.wav'
with wave.open(str(wav),'rb') as w:
    assert w.getnchannels()==2 and w.getsampwidth()==2 and w.getframerate()==44100 and w.getnframes()==441000
mode='StormFilm' if film else 'StormCheck'
user=root/'Saved'/mode
log=root/'Saved/Logs'/(mode+'.log')
args=[str(stage/'Torrid.exe'),'-AshStairs','-HandsStudy','-WideCity','-'+mode,'-usefixedtimestep','-fps=30','-NoSteam','-NoScreenMessages',
      '-RenderOffscreen','-windowed','-ResX=1600','-ResY=900','-ForceRes','-unattended','-NoSplash','-NoP4','-NoLiveCoding',
      '-AudioMixer','-AudioMixerPlatform=AudioMixerNull','-UserDir='+str(user),'-Abslog='+str(log)]
start=time.time()
subprocess.run(args,cwd=stage,check=True,timeout=300,creationflags=subprocess.CREATE_NO_WINDOW)
s=log.read_text(errors='replace')
assert log.stat().st_mtime>=start-1 and 'VEY swarm pass '+('0' if film else '4') in s
assert not any(x in s for x in ['VEY swarm fail','VEY scout fallback','Fatal error','Ensure condition failed','Torrid audio could not load',': Error:'])
assert 'VEY flight audio 10.00' in s
assert 'TORRID NATIVE SM_Vey_Roost 50000 triangles M_Vey_Roost' in s
if not film:
    assert s.count('VEY swarm interior pass')==4 and s.count('VEY swarm 12 over')==4
    for i in (0,-280,290,277):
        for tag in (f'VEY flight depart {i} cycle 1',f'VEY flight depart {i} cycle 2',f'VEY flight dock {i} next'):
            assert tag in s,tag
    print('PASS 4 roosts, 12 airborne automata each, docking, repeat flights, indoor transitions and PCM')
else:
    assert s.count('VEY flight depart')==s.count('VEY flight dock')==1
    path=next(p.parent for p in user.rglob('Flight0000.png') if p.stat().st_mtime>=start-1)
    def frame(i):return path/('Flight%04d.png'%i)
    assert all(frame(i).stat().st_mtime>=start-1 for i in range(360))
    for i in (6,50,95,165,221,285,337):
        with Image.open(frame(i)) as im:assert im.size==(1600,900) and ImageStat.Stat(im.convert('L')).stddev[0]>13
    dest=root/'Previews/City/Flight.mp4'
    # With an offscreen accelerated clock the game audio device does not
    # run in sync. Lay in the exact in-game cue at the departure frame.
    args=[str(executable()),'-nostdin','-v','error','-y','-framerate','30','-i',str(path/'Flight%04d.png'),
          '-i',str(wav),'-af','adelay=1000:all=1,apad','-t','12','-c:a','aac','-b:a','192k','-c:v','libx264',
          '-crf','15','-pix_fmt','yuv420p','-movflags','+faststart',str(dest)]
    subprocess.run(args,check=True)
    subprocess.run([str(executable()),'-v','error','-xerror','-i',str(dest),'-map','0:v','-map','0:a','-f','null','-'],check=True)
    for i,name in [(6,'Dock'),(103,'Launch'),(163,'Flight'),(274,'Return'),(337,'Drive')]:
        shutil.copyfile(frame(i),root/'Previews/Flight'/(name+'.png'))
    print('PASS 360 frames and sound',dest)
