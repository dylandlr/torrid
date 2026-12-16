"""Measure Ochre at portrait distance between still captures, in real time."""
import csv,statistics,subprocess,tempfile,re,math,json,hashlib
from ochre_perf import ROOT, STAGE, PRE, Image, Path
TOTAL=600
# BELL action frames start at engine frame 80. Select clean intervals
# between 75 and 146, and between 173 and 252 (the next camera change).
WINDOWS=[(94,128),(192,236)]

def stats(rows):
    ms=sorted(float(x['FrameTime']) for x in rows)
    def report(k):
        values=[float(x[k]) for x in rows]
        assert min(values)>0
        return round(statistics.median(values),3)
    return dict(frames=len(ms),mean_fps=round(1000/statistics.mean(ms),2),
                median_frame_ms=report('FrameTime'),p95_ms=ms[math.ceil(.95*len(ms))-1],
                slowest_ms=max(ms),median_gpu_ms=report('GPUTime'),median_draws=report('RHI/DrawCalls'),
                median_primitives=report('RHI/PrimitivesDrawn'))

def profile(ed,wide):
    tag=ed+('4K' if wide else 'HD')
    folder=Path(tempfile.mkdtemp(dir=ROOT/'Saved',prefix='PortraitTime'+tag+'_'))
    log=folder/'Run.log'
    launch=STAGE/('Play '+ed+(' 4K' if wide else '')+'.cmd')
    cmd=next(s for s in launch.read_text().splitlines() if s.lower().startswith('start '))
    tokens=re.findall(r'"([^"]*)"|([^\s"]+)',cmd)
    flags=[a or b for a,b in tokens[3:] if not (a or b).startswith('-ExecCmds=')]
    assert '-Ochre' in flags and '-RiggerEdition='+ed in flags
    assert not any(t.lower().startswith(('-fps','-usefixed','-benchmark')) for t in flags)
    flags+=['-RiggerFilm','-BellFilm','-LoomReview','-RenderOffscreen','-Unattended',
            '-NoSplash','-NoGamepad','-DisablePlugins=XInputDevice','-NoSound',
            '-UserDir='+str(folder),'-Abslog='+str(log),'-csvNoProcessingThread',
            f'-ExecCmds=r.DynamicRes.OperationMode 0,r.ScreenPercentage 100,csvprofile frames={TOTAL}']
    subprocess.run([str(STAGE/'Torrid.exe'),*flags],cwd=STAGE,creationflags=subprocess.CREATE_NO_WINDOW,
                   timeout=240,check=True)
    data=log.read_text(encoding='utf-8',errors='replace')
    assert 'RIGGER fitted Ochre 64' in data and 'BELL complete' in data
    assert 'Capture Ended. Writing CSV' in data and 'LogExit: Exiting.' in data
    assert 'r.ScreenPercentage = "100"' in data and 'r.DynamicRes.OperationMode = "0"' in data
    assert not re.search(r': Error:|Fatal error:|Assertion failed:|Ensure condition failed:',data)
    camera={int(f):(int(engine),int(view)) for engine,f,view in re.findall(r'\[\s*(\d+)\]LogTemp: Display: BELL frame (\d+) view (\d+)',data)}
    screens=list(folder.rglob('Bell*.png'))
    assert len(screens)==14
    saved=[int(x.stem[4:]) for x in screens]
    assert all(Image.open(p).size==((3840,2160) if wide else (1920,1080)) for p in screens)
    files=list(folder.rglob('*.csv'))
    assert len(files)==1
    csv.field_size_limit(4*1024*1024)
    with files[0].open(encoding='utf-8-sig',errors='replace',newline='') as f:
        rows=list(csv.DictReader(f))
    valid=rows[:TOTAL]
    assert len(valid)==TOTAL and all(float(x['FrameTime'])>=0 for x in valid)
    # ExecCmds starts after initial setup. Use frame 80 as the reference
    # with a two-frame allowance on each side for profiler dispatch.
    result={}
    chosen=[]
    for start,stop in WINDOWS:
        assert all(camera[i]==(i+80,3) for i in range(start,stop))
        assert min(abs(n-i) for i in range(start,stop) for n in saved)>12
        segment=valid[80+start:80+stop]
        result[f'{start}-{stop-1}']=stats(segment)
        chosen+=segment
    record=dict(combined=stats(chosen),intervals=result,log=str(log.relative_to(ROOT)),
                csv=str(files[0].relative_to(ROOT)),capture=str(next(p for p in screens if p.stem=='Bell0146').relative_to(ROOT)))
    print(tag,record['combined'],flush=True)
    return tag,record

if __name__=='__main__':
    replay={}
    for wide in (True,False):
        for ed in ('Brine','Marl'):
            name,record=profile(ed,wide)
            replay[name]=record
    (PRE/'PortraitTimes.json').write_text(json.dumps(dict(
        build=hashlib.sha256((STAGE/'Torrid/Binaries/Win64/Torrid.exe').read_bytes()).hexdigest(),
        method='Short offscreen real-time sample in the Ash Stairs portrait. Screen percentage 100, dynamic resolution off, no sound. The review drives camera inputs. Selected intervals are separated from screenshot readbacks. No fixed time step. The CSV profiler runs inline. This measures the selected camera only.',
        windows_exclusive_end=WINDOWS,runs=replay),indent=2))

