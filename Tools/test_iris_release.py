"""Release checks and synchronized gameplay reel. No voice service calls."""
import json, hashlib, subprocess, wave
from pathlib import Path
import numpy as np
from PIL import Image,ImageStat,ImageChops
from movies import executable
R=Path(__file__).resolve().parents[1]
P=R/'Previews/Iris'
stage=R/'Builds/Iris/Windows'
def read(f):return json.loads(f.read_text(encoding='utf-8-sig'))
def digest(p):
    with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
exe=stage/'Torrid/Binaries/Win64/Torrid.exe'
assert digest(exe)==digest(R/'Binaries/Win64/Torrid.exe')
manifest=(stage/'Manifest_UFSFiles_Win64.txt').read_text(encoding='utf-8-sig')
cooked=max(p.stat().st_mtime for p in (stage/'Torrid/Content/Paks').glob('*.ucas'))
audit={'binary':digest(exe),'editions':{},'parity':{}}
drape=read(R/'Saved/ClothQA/LiveDrape.json')
assert drape['solver_sha256']==digest(R/'Source/Torrid/PlayerDrape.inl')
assert len(drape['samples'])==12
editions=('Brine','Marl')
segments=[('Brine',0,94),('Marl',0,114),('Brine',120,199),('Marl',120,215),('Both',255,437)]
total=sum(b-a for _,a,b in segments)
pcm=np.zeros((round(total/24*44100),2),'<i2')
offset=0
for ed,start,end in segments[:4]:
    take='Below' if start else 'Bell'
    active=P/ed
    folder=R/'Art/Player'/ed
    tag='VO_'+take+'_'+ed+'.wav'
    perf=read(folder/(take+'Performance.json'))
    assert perf['provider']=='Fish Audio'
    assert (active/'Dialogue.blend').stat().st_size>1000000
    assert all(f in manifest for f in ('AudioSource/'+tag,'Models/'+ed+take+'.vis','Workshop/Player/'+ed+'/SK_Rigger_Blend.uasset'))
    assert ed+'Bell.pcm' not in manifest
    assert not (R/'Content/Models'/(ed+'Bell.pcm')).exists()
    path=R/'Content/AudioSource'/tag
    assert digest(path)==perf['waveform_sha256']
    vis=R/'Content/Models'/(ed+take+'.vis')
    assert digest(vis)==perf['curves_sha256']
    assert max(path.stat().st_mtime,vis.stat().st_mtime)<cooked
    assert (stage/('Play '+ed+'.cmd')).exists()
    report=read(active/'Play.json')
    assert (active/'Iris.mp4').stat().st_mtime>exe.stat().st_mtime
    assert report['frames']==468 and report['residual']<.05
    assert report['foot_cm']>12 and report['reach_error_cm']<.2
    assert report['elbow']>99 and report['knee']>89
    assert report['active']>=7 and report['blink']>.93
    assert len(read(folder/'Blend.json')['shapes'])==38
    assert read(folder/'BlendImport.json')['sha256']==digest(folder/'SK_Rigger_Blend.fbx')
    for name in ('Iris','Cornea','Sclera','Head','VeyFace'):
        assert '/Player/'+ed+'/M_Orbit_'+name+'.uasset' in manifest
    with wave.open(str(path)) as w:
        assert w.getparams()[:3]==(2,2,44100)
        begin=round((report['reply_frame' if start else 'voice_frame']-start+offset)*44100/24)
        samples=np.frombuffer(w.readframes(w.getnframes()),'<i2').reshape(-1,2)
        assert begin+len(samples)<=round((offset+end-start)*44100/24)
        pcm[begin:begin+len(samples)]=samples
    offset+=end-start
    audit['editions'].setdefault(ed,dict(runtime=report))[take]=dict(Fish=perf['credits'],source_sha256=perf['source_sha256'])
    print('PASS',ed,report['residual'],report['foot_cm'])
editor=read(P/'Brine/Editor.json')
assert editor['stills']==audit['editions']['Brine']['runtime']['stills']
for label in editor['stills']:
    with Image.open(P/'Brine'/('Editor'+label+'.png')) as a,Image.open(P/'Brine'/(label+'.png')) as b:
        d=ImageChops.difference(a.convert('RGB'),b.convert('RGB')).crop((340,68,1260,890))
        audit['parity'][label]=round(sum(ImageStat.Stat(d).mean)/3,4)
print('Frame differences',audit['parity'],flush=True)
assert max(audit['parity'].values())<8
audio=R/'Saved/IrisMix.wav'
with wave.open(str(audio),'wb') as w:
    w.setparams((2,2,44100,0,'NONE',''));w.writeframes(pcm.tobytes())
ff=str(executable());flags=dict(creationflags=subprocess.CREATE_NO_WINDOW)
out=P/'Below.mp4'
def frame(ed,n):
    f=R/'Saved'/('Iris'+ed+'Play')/'Saved/Screenshots'/('Bell%04d.png'%n)
    assert f.stat().st_mtime>exe.stat().st_mtime
    with Image.open(f) as im:return im.convert('RGB')
args=[ff,'-v','error','-xerror','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1600x900','-r','24','-i','-','-i',str(audio),'-c:v','libx264','-threads','6','-crf','15','-preset','fast','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-movflags','+faststart',str(out)]
with subprocess.Popen(args,stdin=subprocess.PIPE,**flags) as proc:
    for actor,start,end in segments:
        for i in range(start,end):
            if actor=='Both':
                rgb=Image.new('RGB',(1600,900))
                for j,k in enumerate(editions):rgb.paste(frame(k,i).crop((400,0,1200,900)),(800*j,0))
            else:rgb=frame(actor,i)
            proc.stdin.write(rgb.tobytes())
    proc.stdin.close()
    assert proc.wait(timeout=180)==0
for f,n in [(out,total)]+[(P/k/'Iris.mp4',468) for k in editions]:
    result=subprocess.run([ff,'-v','error','-xerror','-i',str(f),'-map','0:v:0','-map','0:a:0','-progress','pipe:1','-f','null','-'],check=True,timeout=120,capture_output=True,**flags)
    assert ('frame=%d'%n).encode() in result.stdout
audit['reel_sha256']=digest(out)
(P/'Audit.json').write_text(json.dumps(audit,indent=2))
print('PASS',total,'frames and four Fish Audio performances')
