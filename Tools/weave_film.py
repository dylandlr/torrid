"""Make a silent comparison from lossless Unreal captures. No retiming or grading."""
from pathlib import Path
from movies import executable
import subprocess
from PIL import Image
R=Path(__file__).resolve().parents[1]
out=R/'Previews/Weave.mp4'
ff=str(executable())
# Front performance, rear locomotion, wardrobe, then uncropped camera hands.
segments=[(304,410,True),(225,304,True),(410,446,True),(22,63,False),(82,148,False),(448,480,False)]
total=sum(end-start for start,end,_ in segments)
assert total==360
def frame(edition,n):
    with Image.open(R/'Saved'/(edition+'Play')/'Saved/Screenshots'/('Rigger%04d.png'%n)) as im:
        return im.convert('RGB')
def pair(n):
    result=Image.new('RGB',(1600,900))
    for index,k in enumerate(('Brine','Marl')):
        result.paste(frame(k,n).crop((400,0,1200,900)),(index*800,0))
    return result
args=[ff,'-v','error','-xerror','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1600x900','-r','24','-i','-','-an','-c:v','libx264','-threads','4','-crf','15','-preset','fast','-pix_fmt','yuv420p','-movflags','+faststart',str(out)]
flags=dict(creationflags=subprocess.CREATE_NO_WINDOW)
with subprocess.Popen(args,stdin=subprocess.PIPE,**flags) as process:
    for start,end,split in segments:
        for i in range(start,end):
            rgb=pair(i) if split else frame('Brine',i)
            process.stdin.write(rgb.tobytes())
    process.stdin.close()
    assert process.wait(timeout=180)==0
check=subprocess.run([ff,'-v','error','-xerror','-i',str(out),'-progress','pipe:1','-f','null','-'],capture_output=True,timeout=120,check=True,**flags)
assert b'frame=360' in check.stdout and b'progress=end' in check.stdout
print('PASS 360 frames, 15 seconds',out.stat().st_size)

