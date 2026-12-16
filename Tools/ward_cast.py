"""Offline citizens of Vey. Each performance is keyed to the subtitle + casting."""
from pathlib import Path
import json, wave
from fractions import Fraction
import numpy as np
import sys
sys.path.append(str(Path(sys.base_prefix)/'Lib/site-packages'))
from scipy.signal import resample_poly,butter,sosfilt
from supertonic import TTS
root=Path(__file__).resolve().parents[1]
out=root/'Content/AudioSource'
nodes=json.loads((root/'Content/Story/neighbors.json').read_text(encoding='utf-8-sig'))['nodes']
from ward_lines import prepare
if '--dock' in sys.argv:
    nodes=json.loads((root/'Content/Story/waterfront.json').read_text(encoding='utf-8-sig'))['nodes']
model=TTS(model_dir=root/'.deps/supertonic-3',auto_download=False,intra_op_num_threads=3,inter_op_num_threads=1)
recipe=root/('Art/IslandCast.json' if '--dock' in sys.argv else 'Art/SixWardCast.json')
index=json.loads(recipe.read_text()) if recipe.exists() else {}
for node,row in sorted(nodes.items(),key=lambda item:(len(item[0]),item[0])):
    person,name,speed,register,line,key=prepare(node,row)
    target=out/('VO_'+node+'.wav')
    if index.get(node,{}).get('hash')==key and target.exists():continue
    np.random.seed(int(key[:7],16))
    y,seconds=model.synthesize(line,model.get_voice_style(voice_name=name),lang='en',total_steps=10,speed=speed,max_chunk_length=155,silence_duration=.258)
    x=np.ravel(y).astype(float)
    if not np.isfinite(x).all() or abs(x).max()<.0001:raise ValueError(node)
    # Supertonic output uses the rate defined in its local model configuration.
    sr=model.sample_rate
    nz=np.flatnonzero(abs(x)>.012*abs(x).max())
    x=x[max(0,nz[0]-int(sr*.065)):nz[-1]+int(sr*.165)]
    ratio=Fraction(44100/(sr*register)).limit_denominator(1024)
    x=resample_poly(x,ratio.numerator,ratio.denominator)
    x=sosfilt(butter(2,72,fs=44100,btype='high',output='sos'),x)
    x+=.13*sosfilt(butter(2,480+90*(person%4),fs=44100,output='sos'),x)
    x*=.148/np.sqrt(np.mean(x*x)+1e-9)
    y=np.stack([x+.047*np.pad(x[:-k],(k,0)) for k in (932,1370)],axis=-1)
    y=np.tanh(y)*.93
    y[:441]*=np.linspace(0,1,441)[:,None];y[-441:]*=np.linspace(1,0,441)[:,None]
    with wave.open(str(target),'wb') as f:
        f.setparams((2,2,44100,0,'NONE','NONE'));f.writeframes(np.round(y*32767).astype('<i2').tobytes())
    index[node]=dict(speaker=row['speaker'],hash=key,style=name,speed=speed,pitch=register,seconds=round(len(y)/44100,3))
    recipe.write_text(json.dumps(index,indent=2))
    print(node,row['speaker'],len(y)/44100,flush=True)
