"""A 12-second review mix. Read only the mastered game effects and score."""
import wave,json,hashlib
import numpy as np
import studio
D=studio.S/'Pavement/Oriel'
R=studio.R
hz=44100
def main():
    D.mkdir(parents=True,exist_ok=True)
    report=json.loads((R/'Saved/Studio/sound/Masters/Provenance.json').read_text())
    takes=[]
    def source(name):
        file=R/'Content/AudioSource'/(name+'.wav')
        hash=hashlib.sha256(file.read_bytes()).hexdigest()
        if name!='StreetSong':assert hash==report['outputs'][name]['sha256']
        with wave.open(str(file),'rb') as w:
            assert (w.getframerate(),w.getnchannels(),w.getsampwidth())==(hz,2,2)
            return np.frombuffer(w.readframes(w.getnframes()),'<i2').reshape(-1,2).astype(float)/32768
    def rms(a):return np.sqrt(np.mean(a**2))
    track=source('StreetSong')[27*hz:39*hz].copy()
    track*=.043/rms(track)
    def put(name,at,level,pan):
        start=round(at*hz)
        x=source(name)[:len(track)-start-1702].copy()
        x*=level/max(.001,rms(x))
        x*=np.sqrt([1-pan,1+pan])
        fade=min(len(x)//3,13230 if name.startswith('Ward') else 441)
        ramp=np.linspace(0,1,fade)[:,None]
        x[:fade]*=ramp;x[-fade:]*=ramp[::-1]
        track[start:start+len(x)]+=x
        track[start+1702:start+1702+len(x)]+=.123*x[:,::-1]
        takes.append(dict(name=name,start=start,pan=pan,rms=level))
    for i,name in enumerate(['WardHammer','WardBird','WardChime','WardLoom']):
        put(name,max(0,3*i-.55),.028,[.45,-.54,.32,.55][i])
        for j in range(5):
            put('WalkBoot'+str((i*3+j)%4+1),3*i+.22+.58*j,.034,.105*(-1)**j)
    put('PortHorn',4.92,.013,-.4)
    t=np.arange(len(track))/hz
    track*=np.minimum(1,np.minimum(t/.27,(12.-t)/.74))[:,None]
    peak=np.max(np.abs(track))
    track*=min(1,.87/peak)
    assert .02<rms(track)<.18 and np.max(abs(track))<.90
    p=D/'Lantern.wav'
    with wave.open(str(p),'wb') as w:
        w.setnchannels(2);w.setsampwidth(2);w.setframerate(hz)
        w.writeframes(np.rint(track*32767).astype('<i2').tobytes())
    studio.write(D/'Mix.json',json.dumps(dict(events=takes,music='StreetSong',peak=float(np.max(np.abs(track))),rms=float(rms(track))),indent=2))
    studio.event('Audio','Oriel / street sound','Existing ElevenLabs movement cues and the sounds of four trades mixed over StreetSong for the review film. No speech.',p,'Mix')
    print(len(takes),'events, peak',np.max(abs(track)),'RMS',rms(track))
if __name__=='__main__':main()
