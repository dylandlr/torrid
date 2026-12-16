"""Generate a matched public proof from validated game frames and the GLB reimport."""
from pathlib import Path
import subprocess,sys,hashlib,json
from PIL import Image
from movies import executable
import studio
R=studio.R
P=R/'Docs/Velum'
P.mkdir(exist_ok=True)
V=studio.S/'Velum'
B=studio.S/'frames/Blender'
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def encode(inputs,name,filters=[]):
    path=P/name
    subprocess.run([str(executable()),'-v','error','-y',*inputs,*filters,'-an','-threads','3','-c:v','libx264','-pix_fmt','yuv420p','-crf','16','-movflags','+faststart',str(path)],check=True)
    return path
def still(src,target):
    with Image.open(src) as image:image.convert('RGB').save(P/target,quality=95,method=5)
def film():
    assert (B/'ListenerSole29.png').is_file()
    proof=json.loads((R/'Art/Listener/Reimport.json').read_text())
    assert proof['stance_intervals']==90 and proof['max_planted_vertex_delta_m']<.001
    for n in [0,7,21]:still(B/f'ListenerSole{n:02}.png',f'Tripod{n}.webp')
    still(R/'Art/Listener/Listener.png','Concept.webp')
    p=encode(['-framerate','30','-i',str(B/'ListenerSole%02d.png')],'Listener.mp4',['-vf','loop=loop=5:size=30:start=0,setpts=N/(30*TB)','-frames:v','180'])
    studio.event('Export','Cistern Listener / stance','Six repeats of one GLB stride, reimported in Blender.',p,'Review')
def review():
    out={}
    for edition in ('Brine','Marl'):
        tests=[]
        for tag in ('Control','Live'):
            user=V/(edition+tag)
            data=json.loads((user/'Result.json').read_text())
            assert len(data['frames'])==480 and data['log']==sha(user/'Run.log')
            shots=user/'Saved/Screenshots'
            for i in [96,109,126,170,210,464]:
                src=shots/f'Rigger{i:04}.png'
                assert data['frames'][i]==sha(src)
                still(src,edition+tag+str(i)+'.webp')
            tests.append(data)
        a,b=tests
        for key in ['mask','samples','poses']:assert a[key]==b[key]
        assert len(b['samples'])==80
        out[edition]=dict(module=b['module'],control=a['module'],frames=len(b['frames']),samples=len(b['samples']),actions=b['mask'],resident=[m for m in b['maps'] if '4096x4096' in m])
        assert len(out[edition]['resident'])==27
        shots=V/(edition+'Live')/'Saved/Screenshots'
        p=encode(['-framerate','24','-start_number','74','-i',str(shots/'Rigger%04d.png')],edition+'.mp4',['-frames:v','148'])
        studio.event('Export',edition+' / Velum','Inspection, seed and listening from the Windows game at 24 fps.',p,'Keep')
    for n in [51,83,126]:still(B/f'VelumTurnEmber{n}.png',f'Blender{n}.webp')
    (P/'Checks.json').write_bytes((json.dumps(out,indent=2)+'\n').encode())
    studio.event('Review','Velum / changed viewpoint','Skin, brass and leather at full residency. The studio image still has softer light across the nails.',P/'BrineLive126.webp','Review',P/'BrineControl126.webp')
if __name__=='__main__':
    if '--listener' in sys.argv:film()
    else:review()
