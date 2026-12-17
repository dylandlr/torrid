"""Run the Exchange gallery check with Sef and Mara from the editor launcher and keep its frames.

python -B Tools/exchange_check.py <tag>
Matched frames of the same camera go to Saved/Studio/Exchange/<tag>; compare two tags with --against=<tag>.
"""
import os,sys,re,time,json,hashlib,subprocess
from pathlib import Path
from PIL import Image,ImageChops,ImageStat
import studio
R=studio.R
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def run(tag):
    assert __debug__ and re.fullmatch('[A-Za-z0-9]+',tag)
    out=studio.S/'Exchange'/tag
    log=out/'Run.log'
    shots=out/'Saved/Screenshots'
    root=Path(os.environ.get('UE_ROOT',r'C:\Program Files\Epic Games\UE_5.9'))
    exe=root/'Engine/Binaries/Win64/UnrealEditor.exe'
    cmd=[str(exe),str(R/'Torrid.uproject'),'-game','-ini:Engine:[DevOptions.Shaders]:bAllowAsynchronousShaderCompiling=False',
         '-AshStairs','-WideCity','-ExchangeCheck','-NoSteam','-NoScreenMessages','-RenderOffscreen','-windowed',
         '-ResX=1280','-ResY=720','-ForceRes','-unattended','-NoSound','-NoSplash','-NoLiveCoding','-NoP4',
         '-usefixedtimestep','-fps=24','-NoGamepad','-DisablePlugins=XInputDevice,ModelContextProtocol','-UserDir='+str(out),
         '-Abslog='+str(log),'-ExecCmds=r.DynamicRes.OperationMode 0,r.ScreenPercentage 100']
    if '--read' not in sys.argv:
        out.mkdir(parents=True,exist_ok=False)
        start=time.monotonic()
        with subprocess.Popen(cmd,cwd=R,creationflags=subprocess.CREATE_NO_WINDOW) as proc:
            try:
                while proc.poll() is None:
                    time.sleep(1)
                    if time.monotonic()-start>900:raise TimeoutError(tag)
                assert proc.returncode==0,proc.returncode
            finally:
                if proc.poll() is None:proc.kill()
    t=log.read_text(errors='replace')
    done=re.search(r'EXCHANGE complete (\d+)',t)
    assert done and 'EXCHANGE missing asset' not in t,tag
    errors=[l[:240] for l in t.splitlines() if re.search(': Error:|Ensure condition failed|Fatal error|Failed to compile Material',l) and 'httpserver' not in l]
    assert not errors,errors[:3]
    frames={}
    for p in sorted(shots.glob('Exchange*.png')):
        with Image.open(p) as im:
            assert im.size==(1280,720) and ImageStat.Stat(im.convert('L')).stddev[0]>10
        frames[p.stem]=sha(p)
    assert len(frames)==int(done[1]),(len(frames),done[1])
    record=dict(frames=frames,complete=int(done[1]),module=sha(R/'Binaries/Win64/UnrealEditor-Torrid.dll'))
    against=next((a.split('=')[1] for a in sys.argv if a.startswith('--against=')),None)
    if against:
        base=studio.S/'Exchange'/against
        prior=json.loads((base/'Result.json').read_bytes())
        deltas={}
        for name in frames:
            a=base/'Saved/Screenshots'/(name+'.png')
            assert sha(a)==prior['frames'][name]
            with Image.open(a) as x,Image.open(shots/(name+'.png')) as y:
                deltas[name]=round(sum(ImageStat.Stat(ImageChops.difference(x.convert('RGB'),y.convert('RGB'))).mean)/3,3)
        record.update(against=against,meanDelta=deltas)
    studio.write(out/'Result.json',json.dumps(record,indent=1))
    print(tag,record['complete'],record.get('meanDelta'),flush=True)
if __name__=='__main__':run(sys.argv[1])
