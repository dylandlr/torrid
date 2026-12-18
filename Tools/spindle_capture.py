"""Capture the twelve market views and verify the displayed stock and walkable paths.

--run=<Name> keeps Run.log and Result.json as <Edition><Tag>.log/.json, with run.json (commit, dirty paths,
build, engine, times, contention, digests), in Docs/Spindle/Logs/<Name>/.
"""
import os,sys,re,time,subprocess,json,hashlib
from pathlib import Path
from PIL import Image,ImageStat
import studio,run_manifest
R=studio.R
def run(tag):
    assert __debug__ and tag.isalnum()
    edition='Westgate' if '--westgate' in sys.argv else 'Docket' if '--docket' in sys.argv else 'Spindle'
    name=edition+tag
    with run_manifest.Run('Tools/spindle_capture.py',keep=[name+'.log',name+'.json'],launched='--read' not in sys.argv) as m,m.keeping(studio.S/edition/tag/'Run.log',name+'.log',fresh='--read' not in sys.argv):
        capture(tag,edition,name,m)
def capture(tag,edition,name,m):
    editor='--editor' in sys.argv
    plain='--plain' in sys.argv
    out=studio.S/edition/tag
    log=out/'Run.log'
    shots=out/'Saved/Screenshots'
    root=Path(os.environ.get('UE_ROOT',r'C:\Program Files\Epic Games\UE_5.9'))
    exe=root/'Engine/Binaries/Win64/UnrealEditor.exe' if editor else R/'Builds'/edition/'Windows/Torrid/Binaries/Win64/Torrid.exe'
    res=(1280,720) if editor else (1920,1080)
    cmd=[str(exe)]
    if editor:cmd+=[str(R/'Torrid.uproject'),'-game','-ini:Engine:[DevOptions.Shaders]:bAllowAsynchronousShaderCompiling=False']
    cmd+=['-AshStairs','-WideCity','-SpindleCheck','-GuildAudit','-NoSteam','-NoScreenMessages','-RenderOffscreen','-windowed',
         f'-ResX={res[0]}',f'-ResY={res[1]}','-ForceRes','-unattended','-NoSound','-NoSplash','-NoLiveCoding','-NoP4',
         '-usefixedtimestep','-fps=24','-NoGamepad','-DisablePlugins=XInputDevice,ModelContextProtocol','-UserDir='+str(out),
         '-Abslog='+str(log),'-ExecCmds=r.DynamicRes.OperationMode 0,r.ScreenPercentage 100']
    if plain:cmd+=['-BareGardens']
    if '--plain-towers' in sys.argv:cmd+=['-PlainTowers']
    phase=next((a.split('=')[1] for a in sys.argv if a.startswith('--phase=')),'Midday')
    assert phase in ('Morning','Midday','Evening')
    if phase!='Midday':cmd+=['-MarketPhase='+phase]
    # Moth's trays hold three fish until evening leaves one, plus the pear weights on his balance.
    fish={'Morning':3,'Midday':3,'Evening':1}[phase]
    wanted=range(14)
    seen=set()
    def update():
        for i in (0,3,4,6,8,9,10,11,12,13):
            p=shots/f'Pitch{i:02d}.png'
            if i in seen or not p.exists():continue
            try:
                with Image.open(p) as im:im.verify()
            except (OSError,SyntaxError):continue
            old=out.parent/('Before' if editor else 'Control')/'Saved/Screenshots'/p.name
            studio.event('Unreal',tag+(' / tram approach' if i==13 else ' / proprietor' if i==12 else ' / water station' if i>=10 else ' / stalls'),f'Old Chimes, view {i+1}.',p,'Reference' if plain else 'Review',old if not plain and old.is_file() else None)
            seen.add(i)
        studio.job('Unreal',edition+' / '+tag,'Old Chimes, the four trades','running',len(list(shots.glob('Pitch*.png'))),len(wanted))
    m.module(R/'Binaries/Win64/UnrealEditor-Torrid.dll' if editor else exe)
    if '--read' not in sys.argv:
        out.mkdir(parents=True,exist_ok=False);update()
        m.launch(cmd)
        with subprocess.Popen(cmd,cwd=R if editor else exe.parent,creationflags=subprocess.CREATE_NO_WINDOW) as proc:
            m.own(proc.pid)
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
    print('\n'.join(s for s in t.splitlines() if 'SPINDLE' in s and 'maps ' not in s)[:1600],flush=True)
    assert 'SPINDLE PASS receipts' in t and 'SPINDLE fail' not in t
    errors=[l[:240] for l in t.splitlines() if re.search(': Error:|Ensure condition failed|Fatal error|Failed to compile Material|missing usage flag|GetInitialMipData failed for /Game/',l) and 'errors.com.epicgames.httpserver.socket_send_failure' not in l]
    assert not errors,errors[:3]
    routes=re.search(r'SPINDLE routes (\d+) samples (\d+)',t)
    assert routes and int(routes[1])>=4 and int(routes[2])==58*int(routes[1])
    assert 'SPINDLE PASS receipts '+('0' if plain else '4') in t
    maps=re.findall(r'SPINDLE maps (.*)',t)
    moth=re.findall(r'MOTH maps (.*)',t)
    vendors=re.findall(r'MOTH vendors (.*)',t)
    rig=re.findall(r'MOTH rig (.*)',t)
    if not plain:
        goods={k:int(v) for k,v in re.findall(r'SPINDLE goods (\d) (\d+)',t)}
        assert goods.get('0')==fish+1 and len(maps)==3*sum(goods.values()),(len(maps),goods)
        assert all(m.endswith('2048x2048 12/12') for m in maps),[m for m in maps if not m.endswith('2048x2048 12/12')]
        assert 'VEY textile M_Suncloth' in t
        # Orso Moth stands at his counter with every skin and oilskin map resident.
        assert rig and 'MOTH greeting' in t and 'MOTH failed' not in t,rig
        assert moth and all(m.split()[-1].split('/')[0]==m.split()[-1].split('/')[1] for m in moth),[m for m in moth if m.split()[-1].split('/')[0]!=m.split()[-1].split('/')[1]]
        assert re.search(r'MOTH dressing phase \d+ faces \d+ castings \d+',t)
        assert vendors and vendors[-1].startswith('15 ') and 'MOTH vendors failed' not in t,vendors
        assert t.count('MOTH tally read')==1 and 'MOTH porter failed' not in t
        porter=re.search(r'MOTH porter (.+?) speed ([\d.]+) path (\d+) samples clear (\d+)',t)
        if phase=='Morning':assert porter and porter[3]==porter[4],porter and porter.groups()
        else:assert not porter
        # Each house lays out one row of DressPitch's shared Plans[12][3] (Spindle.inl):
        # the trade's own casting (0) or its other goods (1, 2) in each place. An empty
        # pear tray and the potter's straw crate carry no cast stock.
        rows=[(0,1,2),(0,0,1),(1,0,2),(0,2,0),(0,1,1),(0,0,2),(1,0,1),(0,2,1),(0,1,0),(0,2,2),(2,0,2),(0,0,0)]
        plans=[[['S02']*fish+['S10']]]+[[[k[g] for g in r if k[g]] for r in rows] for k in (('S10','S03',None),('S01','S03',None),('S07','S05','S09'))]
        for index,options in enumerate(plans):
            names=sorted(s.split()[1] for s in maps if s.startswith(str(index)+' '))
            assert any(names==sorted(f'T_Vey_{v}_{j}' for v in ids for j in ('Base','Normal','MR')) for ids in options),names
    else:assert not rig and not moth and not vendors,rig
    frames={}
    assert len(list(shots.glob('Pitch*.png')))==len(wanted)
    for i in wanted:
        p=shots/f'Pitch{i:02d}.png'
        with Image.open(p) as im:
            assert im.size==res and ImageStat.Stat(im.convert('L')).stddev[0]>10
        frames[i]=hashlib.sha256(p.read_bytes()).hexdigest()
    record=dict(phase=phase,crowns=re.findall(r'SPINDLE crowns (.*)',t),porter=re.findall(r'MOTH porter (.*)',t),tally=t.count('MOTH tally read'),plainTowers='--plain-towers' in sys.argv,geometry=re.findall(r'SPINDLE geometry (.*)',t),dressing=re.findall(r'MOTH dressing (.*)',t),vendors=vendors,vendorMaps=re.findall(r'MOTH vendor map (.*)',t),vendorMips=re.findall(r'MOTH vendor mips (.*)',t),frames=frames,size=res,stops=re.findall('SPINDLE frame (.*)',t),markets=re.findall('SPINDLE block (.*)',t),maps=maps,moth=moth,rig=rig,samples=int(routes[2]),module=hashlib.sha256((R/'Binaries/Win64/UnrealEditor-Torrid.dll' if editor else exe).read_bytes()).hexdigest())
    studio.write(out/'Result.json',json.dumps(record,indent=1))
    m.keep(out/'Result.json',name+'.json')
    studio.job('Unreal',edition+' / '+tag,'Fourteen views checked','done',14,14)
if __name__=='__main__':run(sys.argv[1])
