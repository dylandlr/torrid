"""Profile the actual launch flags in a fresh Ash Stairs profile, outside the guided QA route."""
from pathlib import Path
import csv,statistics,subprocess,tempfile,time,shutil
root=Path(__file__).resolve().parents[1]
stage=root/'Builds/AshStairs/Windows'
launcher=(stage/'Play Ash Stairs.cmd').read_text(encoding='utf-8-sig')
flags=launcher.split('"%~dp0Torrid.exe" ')[1].strip().split()
assert flags[:3]==['-AshStairs','-HandsStudy','-WideCity']
log=root/'Saved/Logs/AshProfile.log'
with tempfile.TemporaryDirectory(dir=root/'Saved',prefix='AshProfile-') as d:
    args=[str(stage/'Torrid.exe'),*flags,'-UserDir='+d,'-Abslog='+str(log),
        '-RenderOffscreen','-unattended','-NoSplash','-ForceRes','-AudioMixer',
        '-AudioMixerPlatform=AudioMixerNull','-ExecCmds=CsvProfile frames=600','-csvCompression=0',
        '-ExitAfterCsvProfiling','-seconds=25']
    start=time.time()
    result=subprocess.run(args,cwd=stage,check=False,timeout=110,creationflags=subprocess.CREATE_NO_WINDOW)
    text=log.read_text(errors='replace')
    for marker in ['TORRID ASH start','TORRID STUDY clip seed','TORRID INSPECTOR built']:
        assert marker in text,marker
    assert ': Error:' not in text and 'Ensure condition failed' not in text
    paths=[f for p in (Path(d),stage/'Torrid/Saved') for f in p.rglob('*.csv') if f.stat().st_mtime>=start]
    assert paths,'Missing Unreal CSV profile'
    path=max(paths,key=lambda p:p.stat().st_size)
    local=root/'Saved/AshStandaloneQA/StreetProfile.csv'
    shutil.copyfile(path,local)
    print('Profile',local,'exit',result.returncode,flush=True)
    result.check_returncode()
with local.open(encoding='utf-8-sig',errors='replace') as f:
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
print('Static street at 1600 x 900 offscreen, final',len(warm),'of',len(sample),'frames')
print('Mean fps %.1f, median %.2f ms, p95 %.2f ms, worst %.2f ms, frames over 33.33 ms %d'%(
    1000/statistics.mean(warm),statistics.median(warm),statistics.quantiles(warm,n=100)[94],max(warm),sum(x>1000/30 for x in warm)))
