"""Publish local A/B monitoring for the verified submix sessions."""
from pathlib import Path
import hashlib, json, wave
import studio
R=studio.R
D=studio.D
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def audio(p,version):
    if p.suffix=='.pcm':
        src=p.read_bytes()
        assert len(src)==1152000
        p=D/('Crick'+version+'.wav')
        with wave.open(str(p),'wb') as w:
            w.setparams((2,2,48000,0,'NONE','NONE'))
            w.writeframes(src)
    return studio.rel(p)
def main():
    records=[]
    sessions=[('OpalAudioProof','details','OpalAudition'),('AudioProof','cues','FourCues')]
    for path in sorted((studio.S/'Mixer').glob('*.txt')):
        if (D/(path.stem+'Proof.json')).exists() and (path.with_suffix('.json')).exists():
            sessions.append((path.stem+'Proof','details',path.stem))
    for proof,field,recording in sessions:
        cues=json.loads((D/(proof+'.json')).read_text())
        submix=studio.S/'Mixer/Saved/BouncedWavFiles'/(recording+'.wav')
        assert digest(submix)==cues['recording']
        for name,cue in cues[field].items():
            path=R/'Art/Crick.pcm' if name=='Crick' else R/'Content/AudioSource'/(name+'.wav')
            assert digest(path)==(cue.get('original') or cue['sha256']),name
            old,=(R/'Art/ElevenEffects/Legacy').glob('*/'+path.name)
            assert digest(old)==old.parent.name
            records.append(dict(name=name,old=audio(old,'Old'),current=audio(path,'New'),
                                mix=studio.rel(submix),start=cue['at']+cue.get('observed_delay',0)))
    assert len({r['name'] for r in records})==len(records) and len(records)>=33
    studio.write(D/'listen.js','const cues='+json.dumps(records)+';')
    print('Verified',len(records),'matched originals, masters and mixer offsets.')
if __name__=='__main__':main()
