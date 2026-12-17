"""Frame time at the Moth Salt Fish counter and at the market centre from the editor launcher.

python -B Tools/moth_perf.py <tag> [--centre] [--phase=Midday]
Writes Saved/Studio/Westgate/Perf/<tag>.json with the warm mean and 95th percentile frame time in ms.
"""
import os,sys,re,csv,json,time,statistics,subprocess
from pathlib import Path
import studio
R=studio.R
def run(tag):
    assert __debug__ and re.fullmatch('[A-Za-z0-9]+',tag)
    centre='--centre' in sys.argv
    phase=next((a.split('=')[1] for a in sys.argv if a.startswith('--phase=')),'Midday')
    out=studio.S/'Westgate/Perf'/tag
    out.mkdir(parents=True,exist_ok=False)
    log=out/'Run.log'
    root=Path(os.environ.get('UE_ROOT',r'C:\Program Files\Epic Games\UE_5.9'))
    exe=root/'Engine/Binaries/Win64/UnrealEditor.exe'
    cmd=[str(exe),str(R/'Torrid.uproject'),'-game','-ini:Engine:[DevOptions.Shaders]:bAllowAsynchronousShaderCompiling=False',
         '-AshStairs','-WideCity','-AtSpindle','-GuildAudit','-NoSteam','-NoScreenMessages','-RenderOffscreen','-windowed',
         '-ResX=1280','-ResY=720','-ForceRes','-unattended','-NoSound','-NoSplash','-NoLiveCoding','-NoP4','-NoGamepad',
         '-DisablePlugins=XInputDevice,ModelContextProtocol','-UserDir='+str(out),'-Abslog='+str(log),
         '-ExecCmds=r.DynamicRes.OperationMode 0,r.ScreenPercentage 100,CsvProfile frames=600','-csvCompression=0','-ExitAfterCsvProfiling','-seconds=90']
    if centre:cmd+=['-SpindleCentre']
    if phase!='Midday':cmd+=['-MarketPhase='+phase]
    start=time.time()
    with subprocess.Popen(cmd,cwd=R,creationflags=subprocess.CREATE_NO_WINDOW) as proc:
        try:
            while proc.poll() is None:
                time.sleep(1)
                if time.monotonic()-start>600:raise TimeoutError(tag)
        finally:
            if proc.poll() is None:proc.kill()
    t=log.read_text(errors='replace')
    assert 'MOTH rig' in t and 'MOTH vendors 15' in t,tag
    if centre:assert 'MOTH centre' in t
    paths=[f for f in out.rglob('*.csv') if f.stat().st_mtime>=start]
    assert paths,'Missing Unreal CSV profile'
    path=max(paths,key=lambda p:p.stat().st_size)
    with path.open(encoding='utf-8-sig',errors='replace') as f:
        csv.field_size_limit(16*1024**2)
        rows=csv.reader(f)
        header=next(rows)
        i=header.index('FrameTime')
        sample=[]
        for row in rows:
            if len(row)<=i or not row[i]:continue
            try:frame=float(row[i])
            except ValueError:continue
            if frame>0:sample.append(frame)
    assert len(sample)>=550,len(sample)
    warm=sample[-450:]
    warm_sorted=sorted(warm)
    record=dict(tag=tag,centre=centre,phase=phase,frames=len(sample),meanMs=round(statistics.fmean(warm),3),
        p95Ms=round(warm_sorted[int(len(warm_sorted)*.95)-1],3),medianMs=round(statistics.median(warm),3),
        vendors=re.findall(r'MOTH vendors (.*)',t),faces=re.findall(r'MOTH vendor (.*) lods (.*)',t)[:2],
        module=studio.sha(R/'Binaries/Win64/UnrealEditor-Torrid.dll') if hasattr(studio,'sha') else None,csv=str(path))
    studio.write(out/'Result.json',json.dumps(record,indent=1))
    print(tag,record['meanMs'],record['p95Ms'],record['vendors'],flush=True)
if __name__=='__main__':run(sys.argv[1])
