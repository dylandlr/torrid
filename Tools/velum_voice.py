"""Convert the three booked Fish Audio takes into the game's stereo PCM format."""
import hashlib, json, subprocess, wave, sys
from pathlib import Path
from movies import executable
import studio

D=studio.R/'Art/Motion'
A=studio.R/'Content/AudioSource'
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def build():
    ledger=json.loads((D/'SefStreet.ledger.json').read_text())
    lines=json.loads((D/'SefStreet.json').read_text(encoding='utf-8-sig'))['lines']
    assert set(ledger)==set(lines)=={'SefQueue','SefTap','SefPail'}
    for key in lines:
        src=D/(key+'.wav')
        assert sha(src)==ledger[key]['sha256']
        target=A/('VO_EX_'+key+'.wav')
        pcm=subprocess.check_output([str(executable()),'-v','error','-i',str(src),
            '-af','loudnorm=I=-19:TP=-2:LRA=7','-ar','44100','-ac','2','-f','s16le','pipe:1'])
        duration=len(pcm)/176400
        assert 2<duration<3.6
        dest=studio.S/'Velum'/target.name
        with wave.open(str(dest),'wb') as w:
            w.setparams((2,2,44100,0,'NONE','not compressed'))
            w.writeframes(pcm)
        assert dest.stat().st_size==44+len(pcm)
        if target.exists():assert sha(target)==sha(dest),target
        else:
            with target.open('xb') as f:f.write(dest.read_bytes())
        print(key,round(duration,3),sha(target))
        studio.event('Audio','Nine Reeds / '+key,lines[key],target,'Fish Audio')
if __name__=='__main__':build()
