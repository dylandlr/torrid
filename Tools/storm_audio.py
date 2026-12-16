"""Bake the keeper's recorded wing assembly into the stereo PCM game format."""
from pathlib import Path
from movies import executable
import subprocess,wave,numpy as np
root=Path(__file__).resolve().parents[1]
original=root/'Art/Flight/Flight.mp3'
data=subprocess.check_output([str(executable()),'-nostdin','-v','error','-i',str(original),'-ac','2','-ar','44100','-f','f32le','-'])
v=np.frombuffer(data,dtype='<f4').reshape(-1,2).copy()
assert 9*44100<len(v)<11*44100
v-=v.mean(axis=0)
v*=.88/np.max(abs(v))
v[:1300]*=np.linspace(0,1,1300)[:,None]
v[-5200:]*=np.linspace(1,0,5200)[:,None]
dst=root/'Content/AudioSource/StormWings.wav'
with wave.open(str(dst),'wb') as f:
    f.setparams((2,2,44100,0,'NONE','not compressed'))
    f.writeframes(np.rint(v*32767).astype('<i2').tobytes())
print('Stereo PCM',len(v)/44100, 'seconds',np.round([np.sqrt(np.mean(piece**2)) for piece in np.array_split(v,10)],3))
assert dst.stat().st_size==44+len(v)*4
