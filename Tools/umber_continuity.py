"""Checks for dropped animation, empty frames and collateral edits in the Windows close-ups."""
import json,subprocess,sys
from pathlib import Path
from movies import executable
from PIL import Image
import numpy as np
R=Path(__file__).resolve().parents[1]
P=R/'Previews'
release='Ochre' if '--ochre' in sys.argv else 'Sienna' if '--sienna' in sys.argv else 'Patina' if '--patina' in sys.argv else 'Glaze' if '--glaze' in sys.argv else 'Umber'
D=P/release
prior='Sienna' if release=='Ochre' else 'Patina' if release=='Sienna' else 'Glaze' if release=='Patina' else 'Flax'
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
    # Compare regions in a fixed camera across lighting and rig changes. This
    # only proves coverage of visible changes, not resemblance to an artwork.
    for name,box in [('eyes',(1625,865,2140,989)),('mouth',(1630,1200,2180,1410)),('forehead',(1540,720,2270,850)),('brow',(1600,835,2190,883) if ed=='Brine' else (1584,783,2220,877)),('hair',(1420,270,2370,684)),('cheek',(1500,965,2288,1210)),('nose',(1735,1035,2045,1230)),('background',(25,110,290,315))]:
        change=np.abs(sample(release,box)-sample(prior,box))
        result[name]=round(float(change.mean()),4)
    assert result['eyes']>.8 and result['brow']>.5,result
    if release=='Ochre':
        # The beard covers much of the original broad lower-face box. Check
        # exposed lip pigment against Sienna on both faces. Keep the full
        # mouth measurement and check cumulative change against Glaze too.
        box=(1790,1230,2010,1308)
        result['exposed_lips']=round(float(np.abs(sample(release,box)-sample(prior,box)).mean()),4)
        lower=(1630,1200,2180,1410)
        result['mouth_from_glaze']=round(float(np.abs(sample(release,lower)-sample('Glaze',lower)).mean()),4)
        assert result['exposed_lips']>.5 and result['mouth_from_glaze']>.5,result
    else:
        assert result['mouth']>.5,result
    if release in ('Patina','Sienna'):assert result['hair']>1 and result['cheek']>1,result
    if release=='Ochre':assert result['hair']>1 and result['nose']>1,result
    return dict(mean_absolute_rgb_delta=result,recording=inspect(D/ed/(release+'.mp4')))
if __name__=='__main__':
    r={ed:check(ed) for ed in ('Brine','Marl')}
    r['comparison']=inspect(D/'Comparison.mp4')
    (D/'Continuity.json').write_text(json.dumps(r,indent=2))
    print('Decoded all frames',r)
