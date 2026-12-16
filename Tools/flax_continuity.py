"""Checks for dropped animation, empty frames and collateral edits in the Windows close-ups."""
import json,subprocess
from pathlib import Path
from movies import executable
from PIL import Image
import numpy as np
R=Path(__file__).resolve().parents[1]
P=R/'Previews'
D=P/'Flax'
def inspect(clip):
    raw=subprocess.check_output([str(executable()),'-v','error','-xerror','-threads','3','-i',str(clip),'-map','0:v:0',
        '-vf','scale=240:135','-fps_mode','passthrough','-f','rawvideo','-pix_fmt','gray','-'],creationflags=subprocess.CREATE_NO_WINDOW,timeout=120)
    a=np.frombuffer(raw,dtype=np.uint8).reshape((-1,135,240))
    n=552 if clip.stem=='Comparison' else 558
    assert len(a)==n
    contrast=a.std(axis=(1,2))
    assert contrast.min()>7
    motion=np.any(a[1:]!=a[:-1],axis=(1,2))
    frozen=int(max(np.diff(np.flatnonzero(np.r_[True,motion,True]))))
    assert frozen<12,(clip,frozen)
    return dict(decoded_frames=len(a),lowest_frame_stddev=round(float(contrast.min()),3),max_identical_run=frozen)
def check(ed):
    def sample(stage,region):
        with Image.open(P/stage/ed/'PortraitQuiet.png') as photo:
            assert photo.size==(3840,2160)
            return np.array(photo.crop(region).convert("RGB")).astype('f')
    result={}
    # Compare regions in a fixed camera with identical illumination. This
    # only proves coverage of visible changes, not resemblance to an artwork.
    for name,box in [('hair',(1520,305,2270,580)),('brow',(1540,720,2270,850)),('background',(25,110,290,315))]:
        change=np.abs(sample('Flax',box)-sample('Enamel',box))
        result[name]=round(float(change.mean()),4)
    assert result['hair']>.8 and result['brow']>.5, result
    return dict(mean_absolute_rgb_delta=result,recording=inspect(D/ed/'Flax.mp4'))
if __name__=='__main__':
    r={ed:check(ed) for ed in ('Brine','Marl')}
    r['comparison']=inspect(D/'Comparison.mp4')
    (D/'Continuity.json').write_text(json.dumps(r,indent=2))
    print('Decoded all frames',r)
