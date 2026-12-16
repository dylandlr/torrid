"""Verify Vey's eight threshold materials on matched windows walks and the existing city tour."""
from pathlib import Path
from PIL import Image,ImageStat,ImageChops
from movies import executable
import hashlib,subprocess,json,shutil,re,sys
import studio
from studio_inlay import digest
from inlay_print import names
R=studio.R
D=studio.S/'Pavement'
F=D/'Inlay'
out=R/'Docs/Inlay'
def read(file):return json.loads(file.read_text(encoding='utf-8-sig'))
def difference(p,q):
    with Image.open(p) as a, Image.open(q) as b:
        err=ImageChops.difference(a.convert('RGB'),b.convert('RGB'))
        return round(sum(ImageStat.Stat(err).mean)/3,4)
def shot(src,name):
    with Image.open(src) as im:im.convert('RGB').save(out/(name+'.webp'),method=5,quality=95)
def check():
    out.mkdir(parents=True,exist_ok=True)
    baseline=read(D/'InlayControl/Receipt.json')
    expected=re.findall('VEY Wall (.*)',(D/'InlayControl/Run.log').read_text(errors='replace'))
    assert len(expected)==399
    live=R/'Builds/Inlay/Windows/Torrid/Binaries/Win64/Torrid.exe'
    results={}
    for tag in ['InlayControl','InlayFirst','InlayPath','InlayBorder','InlayLive']:
        p=D/tag
        a=read(p/'Receipt.json')
        assert all(a[k]==baseline[k] for k in ('sites','rooms','walkers','room_mesh'))
        assert re.findall('VEY Wall (.*)',(p/'Run.log').read_text(errors='replace'))==expected
        assert len(a['shots'])==28 and a['run']==digest(p/'Run.log')
        for row in a['shots']:assert digest(p/'Saved/Screenshots'/row['name'])==row['hash']
        if tag=='InlayLive':assert a['module']==digest(live)
        results[tag]=dict(module=a['module'],log=a['run'],rooms=a['room_mesh'],floor_faces=a.get('floors'),editor_http_disconnects=a.get('editor_http_disconnects',0))
    paths={}
    for tag in ['Walk','Cut','Plain','Live']:
        t=F/tag
        a=read(t/'Proof.json')
        assert len(a['frames'])==len(a['route'])==384
        if tag in ('Plain','Live'):assert a['module']==digest(live)
        if tag!='Walk':assert a['route']==paths['Walk']
        paths[tag]=a['route']
        assert digest(t/'Run.log')==a['log']
        for i,h in enumerate(a['frames']):assert h==digest(t/f'Saved/Screenshots/Bolt{i:03d}.png')
        results[tag]=dict(module=a['module'],log=a['log'],frames=len(a['frames']),editor_http_disconnects=a.get('editor_http_disconnects',0))
    def frame(tag,i):return F/tag/f'Saved/Screenshots/Bolt{i:03d}.png'
    def hall(tag,i):return D/tag/f'Saved/Screenshots/Hall{i:02d}.png'
    compare={}
    for i,label in enumerate(names):
        at=48*i+34
        shot(frame('Live',at),'After'+str(i))
        shot(frame('Plain',at),'Before'+str(i))
        shot(hall('InlayControl',16+i),'HallOld'+str(i))
        shot(hall('InlayLive',16+i),'Hall'+str(i))
        shot(R/f'Art/Inlay/T_Bolt{i}.png','Design'+str(i))
        diff=difference(frame('Plain',at),frame('Live',at))
        transfer=difference(frame('Cut',at),frame('Live',at))
        print(label,diff,transfer,flush=True)
        assert diff>0 and transfer<diff
        compare[label]=dict(frame=at,original_vs_update=diff,editor_vs_windows=transfer)
    streets=[difference(hall('InlayControl',i),hall('InlayLive',i)) for i in [*range(16),*range(24,28)]]
    for name in ['Press','Weather','Worn','Path']:
        shot(studio.S/f'frames/Blender/Inlay_{name}.png',name)
    return dict(runs=results,comparisons=compare,unchanged_walls=len(expected),exterior_mean_RGB_differences=streets)
def main():
    if not __debug__:raise RuntimeError('Enable review checks')
    proof=check()
    ff=shutil.which('ffmpeg') or str(executable())
    movie=out/'EightFloors.mp4'
    if not movie.exists():
        subprocess.run([ff,'-loglevel','error','-n','-framerate','24','-i',str(F/'Live/Saved/Screenshots/Bolt%03d.png'),'-i',str(F/'Floor.wav'),'-t','16','-c:v','libx264','-threads','3','-crf','16','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-movflags','+faststart',str(movie)],check=True)
    cmd=[ff,'-loglevel','error','-xerror','-i',str(movie)]
    test=subprocess.run(cmd+['-progress','pipe:1','-f','null','-'],capture_output=True,text=True,check=True)
    assert 'frame=384\n' in test.stdout
    audio=subprocess.check_output(cmd+['-map','0:a:0','-ar','44100','-ac','2','-f','s16le','-'])
    import numpy as np
    block=np.frombuffer(audio,dtype='<i2').astype(float)/32768.
    assert 16*44100*2<=len(block)<16.1*44100*2 and np.max(abs(block))<1. and np.sqrt(np.mean(block**2))>.01
    proof['video']=digest(movie)
    proof['audio']=read(F/'Mix.json')
    studio.write(out/'Checks.json',json.dumps(proof,indent=2)+'\n')
    studio.event('Export','Eight floors / Windows','Eight two-second walks through real interiors with a separate mix of existing ElevenLabs effects and StreetSong.',movie,'Keep')
    studio.job('Review','Inlay / Windows','Matched 384 camera positions, eight interior meshes and 399 collision rectangles.','done',384,384)
    print(movie.stat().st_size,'bytes',proof['video'])
if __name__=='__main__':main()
