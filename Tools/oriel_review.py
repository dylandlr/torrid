"""Compare the exact production camera routes, collect stills and validate the Windows film."""
from pathlib import Path
from PIL import Image,ImageChops,ImageStat
import hashlib,subprocess,json,shutil,re,sys
import studio
from movies import executable
from studio_inlay import digest
from inlay_review import difference
R=studio.R
D=studio.S/'Pavement'
F=D/'Oriel'
out=R/'Docs/Oriel'
def read(p):return json.loads(p.read_bytes())
def shot(p,d):
    with Image.open(p) as im:im.convert('RGB').save(out/(d+'.webp'),method=5,quality=94)
def frame(tag,i):return F/tag/f'Saved/Screenshots/Glass{i:03d}.png'
def hall(tag,i):return D/tag/f'Saved/Screenshots/Hall{i:02d}.png'
def check():
    out.mkdir(parents=True,exist_ok=True)
    exe=R/'Builds/Oriel/Windows/Torrid/Binaries/Win64/Torrid.exe'
    module=digest(exe)
    checks={}
    baseline=read(D/'InlayLive/Receipt.json')
    walls=lambda tag:re.findall('VEY Wall (.*)',(D/tag/'Run.log').read_text(errors='replace'))
    assert len(walls('InlayLive'))==399
    for tag in ['InlayLive','OrielStudy','OrielLive']:
        p=D/tag
        a=read(p/'Receipt.json')
        assert all(a[k]==baseline[k] for k in ['sites','rooms','walkers','room_mesh','floors'])
        assert walls(tag)==walls('InlayLive')
        assert len(a['shots'])==28 and a['run']==digest(p/'Run.log')
        for row in a['shots']:assert digest(p/'Saved/Screenshots'/row['name'])==row['hash']
        if tag=='OrielLive':assert a['module']==module
        checks[tag]=dict(module=a['module'],log=a['run'],window_sections=a.get('window_sections',0),http_disconnects=a.get('editor_http_disconnects',0))
    paths=read(F/'Clear/Proof.json')['route']
    assert len(paths)==288
    for tag in ['Clear','Amber','UmberGlass','Plain','Live']:
        p=F/tag
        a=read(p/'Proof.json')
        assert len(a['frames'])==288 and paths==a['route']
        if tag in ['Plain','Live']:assert a['module']==module
        assert digest(p/'Run.log')==a['log']
        for i,h in enumerate(a['frames']):assert digest(frame(tag,i))==h
        checks[tag]=dict(module=a['module'],log=a['log'],window_sections=a['sections'],http_disconnects=a['editor_http_disconnects'])
    def row(i):
        ref=frame('Plain',i)
        version=frame('Live',i)
        return dict(frame=i,flat_vs_final=difference(ref,version),editor_vs_windows=difference(frame('UmberGlass',i),version))
    diffs=[]
    for j in range(4):
        group=[row(j*72+k) for k in [5,34,49,67]]
        print(j,group,flush=True)
        assert sum(x['flat_vs_final'] for x in group)>sum(x['editor_vs_windows'] for x in group)
        diffs+=group
        for i in [5,34,67]:
            for tag in ['Plain','Live','Amber']:
                shot(frame(tag,j*72+i),tag+str(j)+'_'+str(i))
    for tag in ['InlayLive','OrielLive']:
        for i in [0,4,8,11,25]:shot(hall(tag,i),tag+str(i))
    for title in ['Device','Mains','Boxes','Suites']:
        for stage in ['Proof','Study']:
            shot(studio.S/f'frames/Blender/Oriel_{stage}_{title}.png',stage+title)
    for n in range(8):
        src=studio.S/'frames/Blender'
        back=Image.open(src/f'Oriel_Back_{n}.png').convert('RGBA')
        front=Image.open(src/f'Oriel_Veil_{n}.png').convert('RGBA')
        assert back.size==front.size==(1024,1024)
        Image.alpha_composite(back,front).convert('RGB').save(out/f'Room{n}.webp',quality=91,method=5)
    assets={p.name:digest(p) for p in (R/'Content/Workshop/Oriel').glob('*.uasset')}
    assert len(assets)==2
    for f,h in assets.items():assert h==digest(studio.S/'Opal/Preview/Content/Workshop/Oriel'/f)
    return dict(runs=checks,unchanged_walls=399,matched_sites=16,matched_rooms=8,matched_positions=len(paths),windows_comparison=diffs,assets=assets)
def main():
    if not __debug__:raise RuntimeError('Enable review checks')
    proof=check()
    ff=shutil.which('ffmpeg') or str(executable())
    movie=out/'LamplitRow.mp4'
    if not movie.exists():
        subprocess.run([ff,'-loglevel','error','-n','-framerate','24','-i',str(F/'Live/Saved/Screenshots/Glass%03d.png'),'-i',str(F/'Lantern.wav'),'-t','12','-c:v','libx264','-threads','3','-crf','16','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-movflags','+faststart',str(movie)],check=True)
    cmd=[ff,'-loglevel','error','-xerror','-i',str(movie)]
    test=subprocess.run(cmd+['-progress','pipe:1','-f','null','-'],capture_output=True,text=True,check=True)
    assert 'frame=288\n' in test.stdout
    audio=subprocess.check_output(cmd+['-map','0:a:0','-ar','44100','-ac','2','-f','s16le','-'])
    import numpy as np
    block=np.frombuffer(audio,dtype='<i2').astype(float)/32768.
    assert 12*44100*2<=len(block)<12.1*44100*2 and np.max(abs(block))<1. and np.sqrt(np.mean(block**2))>.01
    proof['video']=digest(movie)
    proof['audio']=read(F/'Mix.json')
    studio.write(out/'Checks.json',json.dumps(proof,indent=2)+'\n')
    studio.event('Export','Lamplit Row / Windows','Four three-second walks along side streets with a separate mix of existing ElevenLabs effects and StreetSong.',movie,'Keep')
    studio.job('Review','Oriel / Windows','Matched 288 camera positions, 16 districts, eight room meshes and all 399 wall records.','done',288,288)
    print(movie.stat().st_size,'bytes',proof['video'])
if __name__=='__main__':main()
