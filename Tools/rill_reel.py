"""Make an offline A/B viewer of the same gesture, pose and camera."""
import json,subprocess,shutil,hashlib
from PIL import Image
import studio
from movies import executable
from rill_capture import D,digest
out=studio.R/'Docs/HandR/Rill'
def read(p):return json.loads(p.read_text())
def main():
    assert __debug__
    out.mkdir(parents=True,exist_ok=True)
    poses=[96,109,126,170,210,464]
    rows={}
    controls=read(D/'Control/Result.json')
    for name in ['Control','Ember',*(['Portable'] if (D/'Portable/Result.json').exists() else []),'WindowsControl','Windows']:
        data=read(D/name/'Result.json')
        assert all(data[k]==controls[k] for k in ['samples','mask'])
        if name.startswith('Windows'):
            assert data['poses']==read(D/'WindowsControl/Result.json')['poses']
            assert [p.split(' impulse ')[0] for p in data['poses']]==[p.split(' impulse ')[0] for p in controls['poses']]
        else:assert data['poses']==controls['poses']
        assert len(data['frames'])==480
        folder=D/name/'Saved/Screenshots'
        for i,h in enumerate(data['frames']):assert digest(folder/f'Rigger{i:04d}.png')==h
        rows[name]=dict(module=data['module'],frames=len(data['frames']),models=data['models'],log=data['log'])
        if name in ('Control','Ember'):
            for i in poses:
                with Image.open(folder/f'Rigger{i:04d}.png') as im:
                    im.convert('RGB').save(out/f'{name}{i}.webp',quality=97,method=5)
    for i in (44,77,122):
        with Image.open(studio.S/f'frames/Blender/RillEmber{i}.png') as im:
            im.convert('RGB').save(out/f'Study{i}.webp',quality=97)
    ff=shutil.which('ffmpeg') or str(executable())
    movie=out/'Hands.mp4'
    if not movie.exists():
        subprocess.run([ff,'-n','-v','error','-framerate','24','-i',str(folder/'Rigger%04d.png'),'-frames:v','480','-c:v','libx264','-crf','16','-threads','4','-pix_fmt','yuv420p','-movflags','+faststart',str(movie)],check=True)
    test=subprocess.run([ff,'-loglevel','error','-xerror','-i',str(movie),'-progress','pipe:1','-f','null','-'],capture_output=True,text=True,check=True)
    assert 'frame=480\n' in test.stdout
    full=read(D/'EmberFull.json')
    assert sum(map(len,full.values()))==632 and not any(y for x in full.values() for y in x.values())
    evidence=dict(runs=rows,frames={k:len(v) for k,v in full.items()},self_intersections=0,mask=controls['mask'],input_samples=len(controls['samples']),movie=digest(movie),fit=read(studio.R/'Art/Rill/Ember/Fit.json'))
    studio.write(out/'Proof.json',json.dumps(evidence,indent=2)+'\n')
    studio.event('Export','Rill / Windows','Twenty seconds from the packaged game. Fixed input at 24 fps, silent for movement review.',movie,'Verified')
    studio.event('Review','Rill / seed contact','Compare the thumb web, contact on the seed and the cuff opening.',D/'Ember/Saved/Screenshots/Rigger0170.png','Keep',D/'Control/Saved/Screenshots/Rigger0170.png')
    print('Reviewed',rows.keys(),movie.stat().st_size)
if __name__=='__main__':main()
