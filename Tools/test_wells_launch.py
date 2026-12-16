"""Short development package checks. Reuse the actual launcher flags, with dedicated test saves."""
import studio,subprocess,sys,re,json,os
from studio_streets import D,R,digest

def check(name):
    assert __debug__ and name in ('Brine','Marl')
    base=R/'Builds/NineWells/Windows'
    detail='--detail' in sys.argv
    f=base/('Play '+name+(' Detail.cmd' if detail else '.cmd'))
    flags=f.read_text().split('Torrid.exe" -AshStairs ')[-1].strip().replace('"','').split()
    assert '-WideCity' in flags and '-RiggerEdition='+name in flags
    home=D/('WindowsPlayer'+name+('Detail' if detail else ''))
    log=home/'Play.log'
    if '--read' not in sys.argv:
        home.mkdir(parents=True,exist_ok=False)
        args=['-AshStairs',*flags,'-RenderOffscreen','-Unattended','-NoSplash','-NoGamepad','-NoSound','-Seconds=8',
              '-UserDir='+str(home),'-AbsLog='+str(log)]
        studio.job('Unreal','Windows / '+name,'Testing gameplay startup with isolated saves.','running')
        subprocess.run([str(base/'Torrid/Binaries/Win64/Torrid.exe'),*args],cwd=base,creationflags=subprocess.CREATE_NO_WINDOW,check=True,timeout=270)
    t=log.read_text(encoding='utf-8',errors='replace')
    if detail:assert 'Set CVar [[r.Streaming.Boost:2.5]]' in t and 'Set CVar [[r.Streaming.FramesForFullUpdate:2]]' in t
    errors=[l[:160] for l in t.splitlines() if re.search('Fatal error|: Error:|Ensure condition failed|Failed to compile Material|missing usage flag|GetInitialMipData failed for /Game/',l)]
    assert not errors,errors[:4]
    for value in ['RIGGER edition '+name,'VEY SIROCCO 15 regional finishes','LogExit: Exiting.','Torrid-Windows.pak']:
        assert value in t,value
    frame=int(re.findall(r'\[\s*(\d+)\]LogExit: Exiting\.',t)[-1])
    assert frame>30
    print(name,'startup, city, exit',frame)
    return dict(character=name,exit_frame=frame,log=digest(log),launcher=digest(f))
if __name__=='__main__':
    data=[check(s) for s in ('Marl','Brine')]
    studio.write(studio.D/('WellsDetail.json' if '--detail' in sys.argv else 'WellsLaunch.json'),json.dumps(data,indent=2))
    studio.job('Unreal','Nine Wells / Windows','Marl and Brine started in the packaged city and exited cleanly.','done',2,2)
