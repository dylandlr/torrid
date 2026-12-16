"""Compare controls to the packaged performance and assemble the silent game's cue mix."""
import subprocess,hashlib,re,json,wave
from pathlib import Path
import numpy as np
from PIL import Image
from movies import executable
import studio
R=studio.R;P=R/'Docs/Carillon';S=studio.S/'Carillon'
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,a):p.write_bytes((json.dumps(a,indent=2,allow_nan=False)+'\n').encode())
def blender():
    work=R/'Saved/ImportReview'
    report=read(work/'CarillonVerified.json')
    assert 'review' not in report and report['triangles']==[34332,34332]
    assert report['skin']['weighted_bones']==[17,17] and report['skin']['redistributed_mass']['max']==0
    assert report['changed_material_faces']==report['reversed_faces']==0 and report['uv0_texels']['max']<.001
    rest=None
    for name in ('Rest','Return','Rising','Impact'):
        p=studio.S/f'frames/Blender/Carillon{name}.png'
        im=Image.open(p).convert('RGB')
        im.save(P/f'{name}.webp',lossless=True)
        if name=='Rest':rest=np.float32(im)
        if name=='Return':
            result=np.float32(im)
            region=lambda a:np.abs(a-a[0,0]).max(2)>6
            mask=region(rest)
            report['pixels']=dict(count=int(mask.sum()),changed_mask=int((region(result)!=mask).sum()),mean_absolute_rgb=float(np.abs(rest-result)[mask].mean()))
            assert report['pixels']['mean_absolute_rgb']<3
    save(P/'Transfer.json',report)
def frame(k,f,db):
    p=S/k/'Saved/Screenshots'/f'Chime{f:04d}.png'
    assert sha(p)==db['frames'][str(f)]
    im=Image.open(p).convert('RGB')
    assert list(im.size)==db['size']
    return im
def movie():
    # Rebuild the mix from the verified game sound files. Audio position is
    # defined by the three strike events in the fixed-step review.
    rate=44100;duration=234/24
    mix=np.zeros((round(rate*duration),2))
    def add(name,when,level):
        with wave.open(str(R/'Content/AudioSource'/(name+'.wav'))) as w:
            assert (w.getframerate(),w.getnchannels(),w.getsampwidth())==(rate,2,2)
            buf=np.frombuffer(w.readframes(w.getnframes()),'<i2').reshape(-1,2).astype(float)/32768
        at=round(when*rate);seg=mix[at:at+len(buf)]
        seg+=buf[:len(seg)]*level
    add('StreetSong',0,.23)
    for i in range(3):
        t=i*78/24
        add('Chamber',t+.14,.19)
        add('Chime',t+1.5,.82)
    mix[:2205]*=np.linspace(0,1,2205)[:,None];mix[-19845:]*=np.linspace(1,0,19845)[:,None]
    assert .3<np.abs(mix).max()<.95
    audio=S/'Reel.wav'
    with wave.open(str(audio),'wb') as w:
        w.setparams((2,2,rate,0,'NONE','NONE'))
        w.writeframes(np.rint(mix*32767).astype('<i2').tobytes())
    out=P/'Crossings.mp4'
    subprocess.run([str(executable()),'-y','-v','error','-framerate','24','-i',str(S/'Live/Saved/Screenshots/Chime%04d.png'),
            '-i',str(audio),'-c:v','libx264','-crf','15','-threads','4','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-movflags','+faststart',str(out)],check=True)
    studio.event('Export','Carillon / the crossing bells','Three street crossings in Windows. The mix uses the game chime, detent and street music.',out,'Review')
def windows():
    db={k:read(S/k/'Result.json') for k in ('Live','Control')}
    a,b=db['Control'],db['Live']
    for k in ('size','stops','module'):assert a[k]==b[k]
    assert len(b['stops'])==3 and len(b['frames'])==234 and len(a['frames'])==15
    log=(S/'Live/Run.log').read_text(errors='replace')
    record=dict(binary=b['module'],crossings=b['stops'],size=b['size'],frames=234,controls=15,
        winding=re.findall('CARILLON wind (.*)',log),maps=re.findall('CARILLON maps (.*)',log),strikes=[])
    assert len(record['maps'])==18 and all(row.endswith(('13/13','12/12')) for row in record['maps'])
    assert log.count('CARILLON cue 1.5000')==3
    for i in range(3):
        hit=list(map(float,b['poses'][78*i+36].split()))
        delta=float(np.linalg.norm(np.array(hit[3:])-[27.391,0.,15.131])*13.5)
        assert hit[:3]==[i,36,1.5] and delta<.2
        record['strikes'].append(dict(second=1.5,error_mm=delta))
    for f in range(234):
        pic=frame('Live',f,b)
        if str(f) in a['frames']:
            before=frame('Control',f,a)
            assert np.abs(np.float32(pic)-np.float32(before)).mean()>1.5
            if f%78 in (0,24,36):
                for im,k in [(before,'Old'),(pic,'Live')]:
                    im.save(P/f'{k}{f}.webp',quality=95,method=5)
        if f in (0,24,36):
            crop=np.array(pic.crop((666,130,1480,711)),dtype=np.int16)
            r,g,blue=crop.transpose(2,0,1)
            assert ((g-r>24)&(blue-r>24)&(blue>55)).sum()>2000,'Inspect plumage shader'
    save(P/'Street.json',record)
    print(record)
    movie()
if __name__=='__main__':
    import sys
    if not __debug__:raise RuntimeError('Enable checks')
    P.mkdir(exist_ok=True)
    blender()
    if '--workshop' not in sys.argv:windows()
