"""Matched Windows gameplay shots. Keep native pixels, color and timing."""
from pathlib import Path
import subprocess
from movies import executable
from PIL import Image
R=Path(__file__).resolve().parents[1]
P=R/'Previews/Iris'
ff=str(executable())
dst=P/'Comparison.mp4'
flags=dict(check=True,creationflags=subprocess.CREATE_NO_WINDOW,timeout=240)
cmd=[ff,'-y','-v','error','-xerror','-f','rawvideo','-pix_fmt','rgb24','-s','1600x900','-r','24','-i','-',
     '-i',str(R/'Saved/IrisMix.wav'),'-af','atrim=end_sample=382200','-c:v','libx264','-threads','4','-pix_fmt','yuv420p',
     '-crf','15','-preset','fast','-c:a','aac','-b:a','192k','-movflags','+faststart',str(dst)]
with subprocess.Popen(cmd,stdin=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW) as p:
    for ed,frames in [('Brine',94),('Marl',114)]:
        sources=[R/'Saved'/(version+ed+'Play')/'Saved/Screenshots' for version in ('Bell','Iris')]
        for frame in range(frames):
            pair=Image.new('RGB',(1600,900))
            for index,source in enumerate(sources):
                with Image.open(source/('Bell%04d.png'%frame)) as im:
                    pair.paste(im.crop((400,0,1200,900)),(800*index,0))
            p.stdin.write(pair.tobytes())
    p.stdin.close()
    assert p.wait(timeout=150)==0
res=subprocess.run([ff,'-v','error','-xerror','-i',str(dst),'-map','0:v','-map','0:a','-progress','pipe:1','-f','null','-'],capture_output=True,**flags)
assert b'frame=208' in res.stdout
canvas=Image.new('RGB',(1280,640))
for i,ed in enumerate(['Brine','Marl']):
    with Image.open(P/ed/'Quiet.png') as f:
        canvas.paste(f.crop((480,50,1120,690)),(i*640,0))
canvas.save(P/'Portraits.png')
print('MATCHED PASS',dst.stat().st_size)
