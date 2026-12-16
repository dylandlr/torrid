from pathlib import Path
import json,hashlib
import numpy as np
from scipy.io import wavfile
from scipy.signal import correlate,resample_poly
R=Path(__file__).resolve().parents[1]
D=R/'Saved/Studio/Mixer'
wav=D/'Saved/BouncedWavFiles/FourCues.wav'
rate,y=wavfile.read(wav)
y=y.mean(axis=1)/32768
changes={}
for name,delay in zip(['Select','BellCall','BellMiss','BellThree'],[.5,1.2,6.7,10.5]):
    path=R/'Content/AudioSource'/(name+'.wav')
    assert (D/'Content/AudioSource'/path.name).read_bytes()==path.read_bytes()
    orig,x=wavfile.read(path)
    x=resample_poly(x.mean(axis=1)/32768,rate,orig)
    cor=correlate(y,x,mode='valid',method='fft')
    lo=int((delay-.18)*rate);hi=int((delay+.18)*rate);start=lo+int(cor[lo:hi].argmax())
    chunk=y[start:start+len(x)]
    match=float(np.dot(x,chunk)/(np.linalg.norm(x)*np.linalg.norm(chunk)+1e-10))
    print(name,start/rate,match,np.max(abs(chunk)))
    changes[name]=dict(at=start/rate,correlation=match,sha256=hashlib.sha256(path.read_bytes()).hexdigest(),timing_error=start/rate-delay)
print(rate,len(y)/rate,np.max(abs(y)))

assert rate==48000 and len(y)>14*rate and np.max(abs(y))<.985
for name,row in changes.items():
    assert row['correlation']>.98 and abs(row['timing_error'])<.06,(name,row)
for ext in ('h','cpp'):
    rel='Source/Torrid/TideAudio.'+ext
    assert (R/rel).read_bytes()==(D/rel).read_bytes()
log=(D/'mixer.log').read_text(encoding='utf8',errors='replace')
assert "Game class is 'MixerGame'" in log and 'LogAudioMixer: Display: Using Audio Hardware Device' in log
errors=[s for s in log.splitlines() if ': Error:' in s or 'Fatal error' in s]
if errors:raise RuntimeError(errors)
out=R/'Previews/Studio'
(out/'AudioProof.json').write_text(json.dumps(dict(sample_rate=rate,recording=hashlib.sha256(wav.read_bytes()).hexdigest(),cues=changes),indent=2))
print('Matched all four engine recordings to the active game sources.')
