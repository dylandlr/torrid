"""A 16-second review mix. Read only the mastered game effects and score."""
import wave,json,hashlib
import numpy as np
import studio
D=studio.S/'Pavement/Inlay'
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
    track=source('StreetSong')[9*hz:25*hz].copy()
    track*=.069/rms(track)
    def put(name,at,level,pan):
        start=round(at*hz)
        x=source(name)[:len(track)-start].copy()
        x*=level/max(.001,rms(x))
        x*=np.sqrt([1-pan,1+pan])
        ramp=np.linspace(0,1,441)[:,None]
        x[:441]*=ramp;x[-441:]*=ramp[::-1]
        track[start:start+len(x)]+=x
        track[start+1702:start+1702+len(x)]+=.123*x[:,::-1]
        takes.append(dict(name=name,start=start,pan=pan,rms=level))
    layers=['Tick1','Ledger1','Copper2','Seal1','Rinse2','Ticket1','Spool2','Clasp1']
    feet=['Soft','Cloth','Boot','Soft','Heel','Cloth','Boot','Soft']
    for i,action in enumerate(layers):
        put('Walk'+action,2*i+.21,.043,(-.39,.27,.46,-.21,.25,-.43,.35,-.22)[i])
        for j in range(2):
            put('Walk'+feet[i]+str(1+(2*i+j+i//2)%4),2*i+.57+.88*j,(.044,.037)[j],.13 if j else -.13)
    t=np.arange(len(track))/hz
    track*=np.minimum(1,np.minimum(t/.27,(16.-t)/.74))[:,None]
    peak=np.max(np.abs(track))
    track*=min(1,.87/peak)
    assert .02<rms(track)<.18 and np.max(abs(track))<.90
    p=D/'Floor.wav'
    with wave.open(str(p),'wb') as w:
        w.setnchannels(2);w.setsampwidth(2);w.setframerate(hz)
        w.writeframes(np.rint(track*32767).astype('<i2').tobytes())
    studio.write(D/'Mix.json',json.dumps(dict(events=takes,music='StreetSong',peak=float(np.max(np.abs(track))),rms=float(rms(track))),indent=2))
    studio.event('Audio','Inlay / room sound','Existing ElevenLabs movement cues and eight workplace sounds mixed over StreetSong for the review film. No speech.',p,'Mix')
    print(len(takes),'events, peak',np.max(abs(track)),'RMS',rms(track))
if __name__=='__main__':main()
