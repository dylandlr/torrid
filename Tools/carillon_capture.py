"""Capture the three fixed street crossings with the actual streamed assemblies."""
import os,sys,re,time,subprocess,json,hashlib
from pathlib import Path
from PIL import Image,ImageStat
import studio
R=studio.R
def run(tag):
    assert __debug__ and tag.isalnum()
    editor='--editor' in sys.argv
    plain='--plain' in sys.argv
    film='--film' in sys.argv
    out=studio.S/'Carillon'/tag
    log=out/'Run.log'
    shots=out/'Saved/Screenshots'
    root=Path(os.environ.get('UE_ROOT',r'C:\Program Files\Epic Games\UE_5.9'))
    edition='Westgate' if '--westgate' in sys.argv else 'Docket' if '--docket' in sys.argv else 'Spindle' if '--spindle' in sys.argv else 'Carillon'
    exe=root/'Engine/Binaries/Win64/UnrealEditor.exe' if editor else R/'Builds'/edition/'Windows/Torrid/Binaries/Win64/Torrid.exe'
    res=(1280,720) if editor else (1920,1080)
    cmd=[str(exe)]
    if editor:cmd+=[str(R/'Torrid.uproject'),'-game','-ini:Engine:[DevOptions.Shaders]:bAllowAsynchronousShaderCompiling=False']
    cmd+=['-AshStairs','-WideCity','-CarillonCheck','-NoSteam','-NoScreenMessages','-RenderOffscreen','-windowed',
         f'-ResX={res[0]}',f'-ResY={res[1]}','-ForceRes','-unattended','-NoSound','-NoSplash','-NoLiveCoding','-NoP4',
         '-usefixedtimestep','-fps=24','-NoGamepad','-DisablePlugins=XInputDevice,ModelContextProtocol','-UserDir='+str(out),
         '-Abslog='+str(log),'-ExecCmds=r.DynamicRes.OperationMode 0,r.ScreenPercentage 100']
    if plain:cmd+=['-PlainBells']
    if film:cmd+=['-CarillonFilm']
    wanted=[78*i+n for i in range(3) for n in (range(78) if film else [0,24,36,60,77])]
    seen=set()
    def update():
        for i in (0,24,36,102,192):
            p=shots/f'Chime{i:04d}.png'
            if i in seen or not p.exists():continue
            try:
                with Image.open(p) as im:im.verify()
            except (OSError,SyntaxError):continue
            old=out.parent/('Before' if editor else 'Control')/'Saved/Screenshots'/p.name
            studio.event('Unreal',tag+f' / crossing {i//78+1}',f'Pressure bell, frame {i%78}.',p,'Reference' if plain else 'Review',old if not plain and old.is_file() else None)
            seen.add(i)
        studio.job('Unreal','Carillon / '+tag,'Kettle Mile, Old Chimes and Cold Foundry','running',len(list(shots.glob('Chime*.png'))),len(wanted))
    if '--read' not in sys.argv:
        out.mkdir(parents=True,exist_ok=False);update()
        with subprocess.Popen(cmd,cwd=R if editor else exe.parent,creationflags=subprocess.CREATE_NO_WINDOW) as proc:
            try:
                start=time.monotonic()
                while proc.poll() is None:
                    time.sleep(1);update()
                    if time.monotonic()-start>840:raise TimeoutError(tag)
                assert proc.returncode==0,proc.returncode
            finally:
                if proc.poll() is None:proc.kill()
    update()
    t=log.read_text(errors='replace')
    print('\n'.join(s for s in t.splitlines() if 'CARILLON' in s and 'pose ' not in s)[:1600],flush=True)
    assert 'CARILLON PASS 3 crossings' in t and 'CARILLON fail' not in t
    errors=[l[:240] for l in t.splitlines() if re.search(': Error:|Ensure condition failed|Fatal error|Failed to compile Material|missing usage flag|GetInitialMipData failed for /Game/',l) and 'errors.com.epicgames.httpserver.socket_send_failure' not in l]
    assert not errors,errors[:3]
    poses=re.findall(r'CARILLON pose (.*)',t)
    assert len(poses)==(0 if plain else 234)
    if not plain:
        assert t.count('CARILLON cue ')==3
        assert t.count('M_Tessera_Brass M_Tessera_Pointer M_CrossingBell')==3
        for i in range(3):
            maps=re.findall(rf'CARILLON maps {i} (\w+) (\d+x\d+) (\d+/\d+)',t)
            print('maps',i,maps)
            expected={(name,'4096x4096','13/13') for name in ('AlloyBase','AlloyMasks','AlloyNormal')}
            expected.update({('T_Vey_S07_'+s,'2048x2048','12/12') for s in ('Base','Normal','MR')})
            assert set(maps)==expected
            u=[list(map(float,row.split())) for row in poses[i*78:i*78+78]]
            assert all(p[:2]==[i,j] for j,p in enumerate(u))
            print('impact',min(u,key=lambda p:p[5]),flush=True)
            assert min(p[5] for p in u)<15.3 and max(p[5] for p in u)>27
    assert len(list(shots.glob('Chime*.png')))==len(wanted)
    frames={}
    for i in wanted:
        p=shots/f'Chime{i:04d}.png'
        with Image.open(p) as im:
            assert im.size==res
            if i%12==0:assert ImageStat.Stat(im.convert('L')).stddev[0]>10
        frames[i]=hashlib.sha256(p.read_bytes()).hexdigest()
    record=dict(poses=poses,frames=frames,size=res,stops=re.findall('CARILLON stop (.*)',t),module=hashlib.sha256((R/'Binaries/Win64/UnrealEditor-Torrid.dll' if editor else exe).read_bytes()).hexdigest())
    studio.write(out/'Result.json',json.dumps(record,indent=1))
    studio.job('Unreal','Carillon / '+tag,'Three crossings checked','done',len(wanted),len(wanted))
if __name__=='__main__':run(sys.argv[1])
