"""Three views at Kettle Mile, by day and under a low test sun, with today's light and with each trial switch.

python -B Tools/LightBench.py [--runs today,sky,lamps_off,lamps,today] [--check]
Needs a built game and the shared `unreal` claim. Pictures and the log go to Saved/LightBench/<time>/<n>-<run>/.
today      the game as it is
sky        -SkyShade=300: looks 3 m, not .94 m, for walls that hide the sky
lamps_off  -LampShadows=0: lamp lights hang .31 m lower, still without shadows (the control for lamps)
lamps      -LampShadows=8: as lamps_off, and the eight nearest cast shadows
The two runs of `today` show how much times and pictures move by themselves.
"""
import argparse,json,os,re,shutil,subprocess,sys
from datetime import datetime
from pathlib import Path
PROJECT=Path(__file__).resolve().parents[1]
SWITCH=dict(today=[],sky=['-SkyShade=300'],lamps_off=['-LampShadows=0'],lamps=['-LampShadows=8'])
ROW=re.compile(r'VEY LIGHT BENCH (Light_\S+) here (\S+) (\S+) look (\S+) (\S+) ao (\S+) lamps (\d+) shaded (\d+) '
    r'frame (\S+) worst (\S+) game (\S+) render (\S+) gpu (\S+) ms')
KEYS='x y pitch yaw ao lamps shaded frame worst game render gpu'.split()
def command(name,folder):
    exe=Path(os.getenv('UE_ROOT','C:/Program Files/Epic Games/UE_5.9'))/'Engine/Binaries/Win64/UnrealEditor.exe'
    return [str(exe),str(PROJECT/'Torrid.uproject'),'-game','-AshStairs','-WideCity','-LightBench',*SWITCH[name],
        '-windowed','-ResX=1600','-ResY=900','-ForceRes','-RenderOffscreen','-Unattended','-NoSound','-NoSplash','-NoLiveCoding','-NoP4',
        '-NoSteam','-NoScreenMessages','-NoGamepad','-NoCrashDialog','-NoAnalytics','-DisablePlugins=ModelContextProtocol,XInputDevice',
        '-ExecCmds=r.DynamicRes.OperationMode 0,r.ScreenPercentage 100,r.VSync 0,t.MaxFPS 0',
        '-UserDir='+str(folder),'-Abslog='+str(folder/'Torrid.log')]
def read(name,text):
    rows={m[0]:dict(zip(KEYS,map(float,m[1:]))) for m in ROW.findall(text)}
    bad=[l[-200:] for l in text.splitlines() if re.search(r'\bError: |Ensure condition failed|Fatal error',l)]
    good='VEY LIGHT BENCH PASS' in text and len(rows)==6
    if name=='sky':good&=all(r['ao']==300 for r in rows.values())
    if name=='lamps':good&=all(r['shaded']==min(8,r['lamps']) for r in rows.values())
    else:good&=all(r['shaded']==0 for r in rows.values())
    return dict(run=name,passed=good,views=rows,errors=bad[:20])
def main():
    p=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--runs',default='today,sky,lamps_off,lamps,today')
    p.add_argument('--check',action='store_true',help='print the commands and start nothing')
    a=p.parse_args();names=a.runs.split(',')
    if set(names)-set(SWITCH):p.error('runs are '+', '.join(SWITCH))
    top=PROJECT/'Saved/LightBench'/datetime.now().strftime('%Y%m%d-%H%M%S')
    out=[]
    for n,name in enumerate(names):
        folder=top/f'{n}-{name}';cmd=command(name,folder)
        if a.check:print(subprocess.list2cmdline(cmd));continue
        if shutil.disk_usage(PROJECT).free<40*2**30:sys.exit('Less than 40 GiB free: stopped.')
        folder.mkdir(parents=True)
        try:code=subprocess.run(cmd,timeout=420).returncode   # on a timeout, run() ends only the game it started
        except subprocess.TimeoutExpired:code='timeout'
        log=folder/'Torrid.log'
        row=read(name,log.read_text(errors='replace') if log.exists() else '');row['exit']=code
        out.append(row);(top/'LightBench.json').write_text(json.dumps(out,indent=1))
        print(n,name,'pass' if row['passed'] else 'FAIL',code,*(f"{k[6:]} {v['frame']:.2f}/{v['gpu']:.2f}" for k,v in row['views'].items()))
    if out:print(top)
    return 0 if all(r['passed'] for r in out) else 1
if __name__=='__main__':sys.exit(main())
