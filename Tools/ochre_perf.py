"""Measure the packaged game without film mode, simulation locks or PNG readback."""
from pathlib import Path
from PIL import Image
import sys,re,subprocess,tempfile,json,csv,statistics,math,hashlib
ROOT=Path(__file__).resolve().parents[1]
STAGE=ROOT/'Builds/Ochre/Windows'
PRE=ROOT/'Previews/Ochre'
COUNT=1024
WARM=240
TAIL=24  # UE's last row includes the timer but no render counters.

def read_csv(path):
    # Unreal writes metadata and a copy of the field names at the end.
    csv.field_size_limit(4*1024*1024)
    with path.open(encoding='utf-8-sig',errors='replace',newline='') as f:
        lines=csv.reader(f)
        names=next(lines)
        col=names.index('FrameTime')
        frames=[]
        counters={n:[] for n in ['GPUTime','RHI/DrawCalls','RHI/PrimitivesDrawn']}
        for row in lines:
            if col>=len(row) or row==names or row[0].startswith('['):continue
            try: ms=float(row[col])
            except ValueError:continue
            frames.append(ms)
            if WARM<len(frames)<=COUNT-TAIL:
                for n,values in counters.items():values.append(float(row[names.index(n)]))
    assert len(frames)==COUNT,(len(frames),path)
    t=sorted(frames[WARM:-TAIL])
    assert t[0]>0 and math.isfinite(t[-1])
    def percentile(p):
        return round(t[math.ceil(p*len(t))-1],2)
    assert min(counters['RHI/DrawCalls'])>0 and min(counters['RHI/PrimitivesDrawn'])>0
    return dict(median_counters={n:statistics.median(a) for n,a in counters.items()},frames=len(t),average_fps=round(1000/statistics.mean(t),2),
                median_ms=round(statistics.median(t),2),p95_ms=percentile(.95),
                p99_ms=percentile(.99),worst_ms=round(t[-1],2),over_33ms=sum(x>1000/30 for x in t))

def run(who,wide,folder=None):
    tag=who+('4K' if wide else 'HD')
    fresh=folder is None
    if fresh:
        folder=Path(tempfile.mkdtemp(dir=ROOT/'Saved',prefix='PerfOchre'+tag+'_'))
    log=folder/'Run.log'
    launch=STAGE/('Play '+who+(' 4K' if wide else '')+'.cmd')
    cmd=next(s for s in launch.read_text().splitlines() if s.lower().startswith('start '))
    args=re.findall(r'"([^"]*)"|([^\s"]+)',cmd)
    flags=[a or b for a,b in args[3:]]
    assert '-Ochre' in flags and '-RiggerEdition='+who in flags
    assert '-ResX='+('3840' if wide else '1920') in flags and '-ResY='+('2160' if wide else '1080') in flags
    assert not any(t.lower().startswith(('-fps','-usefixed','-benchmark','-riggerfilm','-bellfilm')) for t in flags)
    if fresh:
        if wide:
            flags=[s+f',Shot,csvprofile frames={COUNT}' if s.startswith('-ExecCmds=') else s for s in flags]
        else:
            flags+=[f'-ExecCmds=Shot,csvprofile frames={COUNT}']
        subprocess.run([str(STAGE/'Torrid.exe'),*flags,'-RenderOffscreen','-Unattended','-NoSplash','-NoGamepad',
                        '-DisablePlugins=XInputDevice','-NoSound','-UserDir='+str(folder),'-Abslog='+str(log),
                        '-csvNoProcessingThread','-Seconds=16'],
                        cwd=STAGE,creationflags=subprocess.CREATE_NO_WINDOW,timeout=300,check=True)
    data=log.read_text(encoding='utf-8',errors='replace')
    assert 'RIGGER edition '+who in data and 'RIGGER fitted Ochre 64' in data
    assert 'Capture Ended. Writing CSV' in data and 'LogExit: Game engine shut down' in data and 'LogExit: Exiting.' in data
    shots=list(folder.rglob('ScreenShot*.png'))
    assert len(shots)==1,shots
    with Image.open(shots[0]) as shot:
        assert shot.size==((3840,2160) if wide else (1920,1080)),shot.size
        shot.verify()
    assert not re.search(r'Fatal error:|Assertion failed:|Ensure condition failed:',data)
    files=list(folder.rglob('*.csv'))
    assert len(files)==1,(files,folder)
    result=read_csv(files[0])
    result['resolution_check']=str(shots[0].relative_to(ROOT))
    result['log']=str(log.relative_to(ROOT))
    result['capture']=str(files[0].relative_to(ROOT))
    result['graphics']=next((s.split('GPU: ')[-1].strip() for s in data.splitlines() if 'CPU:' in s and 'GPU: ' in s),None)
    print(tag,result,flush=True)
    return tag,result
if __name__=='__main__':
    items={}
    for wide in (False,True):
        for ed in ('Brine','Marl'):
            key,values=run(ed,wide)
            items[key]=values
    payload=dict(build=hashlib.sha256((STAGE/'Torrid/Binaries/Win64/Torrid.exe').read_bytes()).hexdigest(),
                 method='Normal Ash Stairs starting view, no input. Offscreen, sound disabled. Unreal CSV on the game thread, FrameTime in milliseconds. No fixed time step. One startup screenshot verifies resolution before timing samples.',
                 tail_discarded=TAIL,warmup_discarded=WARM,tests=items)
    (PRE/'FrameTimes.json').write_text(json.dumps(payload,indent=2))

