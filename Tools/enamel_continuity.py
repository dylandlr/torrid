"""Checks for dropped animation, empty frames and collateral edits in the Windows close-ups."""
import json,subprocess
from pathlib import Path
from movies import executable
from PIL import Image
import numpy as np
R=Path(__file__).resolve().parents[1]
P=R/'Previews'
D=P/'Enamel'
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
    # Native 3840 x 2160. Same pose, same light, same lens.
    def shot(release,tag):
        with Image.open(P/release/ed/(tag+'Jaw.png')) as f:
            assert f.size==(3840,2160)
            return np.asarray(f.crop((1601,804,2169,1350)).convert('RGB'),dtype=np.int16)
    difference=np.abs(shot('Enamel','ControlPortrait')-shot('Sable','Portrait'))
    eyes=float(difference[:210].mean())
    mouth=float(difference[-210:].mean())
    assert eyes<.3 and mouth>1.,(eyes,mouth)
    return dict(mean_absolute_rgb_delta=dict(eyes=round(eyes,4),lip_area=round(mouth,4)),recording=inspect(D/ed/'Enamel.mp4'))
if __name__=='__main__':
    r={ed:check(ed) for ed in ('Brine','Marl')}
    r['comparison']=inspect(D/'Comparison.mp4')
    (D/'Continuity.json').write_text(json.dumps(r,indent=2))
    print('Decoded all frames',r)
