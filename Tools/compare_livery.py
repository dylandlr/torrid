"""Compare old and new Windows builds at corresponding camera frames."""
from pathlib import Path
import subprocess,tempfile
from PIL import Image
from movies import executable
R=Path(__file__).resolve().parents[1]
P=R/'Previews/Livery'
ff=str(executable())
dst=P/'Comparison.mp4'
flags=dict(check=True,creationflags=subprocess.CREATE_NO_WINDOW,timeout=240)
cmd=[ff,'-y','-v','error','-xerror','-f','rawvideo','-pix_fmt','rgb24','-s','1600x900','-r','24','-i','-',
     '-i',str(R/'Saved/LiveryMix.wav'),'-af','atrim=end_sample=382200','-c:v','libx264','-threads','4','-pix_fmt','yuv420p',
     '-crf','15','-preset','fast','-c:a','aac','-b:a','192k','-movflags','+faststart',str(dst)]
with tempfile.TemporaryDirectory(dir=R/'Saved') as tmp,subprocess.Popen(cmd,stdin=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW) as p:
    for ed,frames in [('Brine',94),('Marl',114)]:
        sources=[R/'Previews'/version/ed/(version+'.mp4') for version in ('Iris','Livery')]
        halves=[]
        for i,src in enumerate(sources):
            target=Path(tmp)/('LiverySide'+str(i)+'.rgb')
            subprocess.run([ff,'-y','-v','error','-xerror','-i',str(src),'-frames:v',str(frames),'-vf','crop=800:900:400:0','-pix_fmt','rgb24','-f','rawvideo',str(target)],**flags)
            halves.append(target)
        with halves[0].open('rb') as a,halves[1].open('rb') as b:
            for frame in range(frames):
                pair=Image.new('RGB',(1600,900))
                for index,source in enumerate((a,b)):
                    im=Image.frombytes('RGB',(800,900),source.read(800*900*3))
                    pair.paste(im,(800*index,0))
                p.stdin.write(pair.tobytes())

    p.stdin.close()
    assert p.wait(timeout=150)==0
res=subprocess.run([ff,'-v','error','-xerror','-i',str(dst),'-map','0:v','-map','0:a','-progress','pipe:1','-f','null','-'],capture_output=True,**flags)
assert b'frame=208' in res.stdout
for name,src,wh in [('Portraits','Quiet',(800,900)),('Studio','Act',(960,960))]:
    canvas=Image.new('RGB',(wh[0]*2,wh[1]))
    for i,ed in enumerate(('Brine','Marl')):
        with Image.open(P/ed/(src+'.png')) as f:
            xx=(f.width-wh[0])//2
            canvas.paste(f.crop((xx,0,xx+wh[0],wh[1])),(i*wh[0],0))
    canvas.save(P/(name+'.png'))
print('MATCHED PASS',dst.stat().st_size)
