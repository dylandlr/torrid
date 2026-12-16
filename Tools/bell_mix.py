"""Mix the UE gameplay event track into the 32-second cut point."""
import re,wave
from pathlib import Path
import numpy as np
root=Path(__file__).resolve().parents[1]
hz=44100
def pcm(file):
    with wave.open(str(file),'rb') as f:
        assert f.getparams()[:3]==(2,2,hz)
        return np.frombuffer(f.readframes(f.getnframes()),'<i2').reshape(-1,2).astype('float32')/32768
def mix_bell():
    track=pcm(root/'Art/Trailer.wav')
    fight=np.zeros((12*hz,2),np.float32)
    cues=re.findall(r'NINTH SYNC (\d+) (\w+)',(root/'Art/NinthTiming.txt').read_text())
    assert ('0','BellDrive') in cues and any(name=='BreakWing' for _,name in cues)
    for frame,name in cues:
        if name.startswith('Trial'): continue
        start=round(int(frame)*hz/24)
        clip=pcm(root/'Content/AudioSource'/(name+'.wav'))[:len(fight)-start]
        level=dict(BellDrive=.13,Shard=.25,MothCall=.38,Starshot=.55,BreakWing=.56).get(name,.56)
        fight[start:start+len(clip)]+=clip*level
    # Stereo reflections off the Exchange dome, followed by the orchestral rise.
    direct=fight.copy()
    for i in range(1,17):
        delay=int((.037*i+.008*np.sin(i))*hz)
        fight[delay:]+=direct[:-delay,::(-1 if i%2 else 1)]*.146*np.exp(-.145*i)
    split=32*hz
    swell=track[32*hz:36*hz].copy()
    swell[-4000:]*=np.linspace(1,0,4000)[:,None]
    fight[:4*hz]+=swell*.81
    fight[4*hz:]+=track[44*hz:52*hz]*.76
    ramp=np.linspace(0,1,8000)[:,None]
    track[split-len(ramp):split]*=1-ramp*.19
    track[split:split+len(ramp)]*=ramp
    fight[:64]*=np.linspace(0,1,64)[:,None]
    fight[-len(ramp):]*=1-ramp
    out=root/'Saved/Score84.wav'
    with wave.open(str(out),'wb') as f:
        f.setparams((2,2,hz,0,'NONE','NONE'))
        for a in [track[:split],np.tanh(fight),track[split:]]:
            f.writeframes((a*32767).astype('<i2').tobytes())
    return out
