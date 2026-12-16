"""Read the historical Keeper cue list or split existing recordings locally."""
from fal_voices import *
from hashlib import sha256
import numpy as np
D=ROOT/'Art'/'Sessions'
NODES=json.loads((STORY.parent/'undercroft.json').read_text(encoding='utf-8-sig'))['nodes']
PAIRS={'cis_ear':'cis_refusal','cis_hands':'cis_key'}

def split(take,a,b,ratio,force=None):
    with wave.open(str(take),'rb') as w:
        x=np.frombuffer(w.readframes(w.getnframes()),'<i2').reshape(-1,2)
    energy=abs(x[:,0].astype(float))
    mid=int(len(x)*ratio)
    if force is not None: k=round(force*RATE)
    else:
        window=int(.6*RATE)
        idx=np.arange(max(RATE,mid-window),min(len(x)-RATE,mid+window),30)
        cs=np.cumsum(energy)
        dist=sum((cs[idx+t]-cs[idx-t])/(2*t) for t in [850,2850,5600])
        k=idx[np.argmin(dist+abs(idx-mid)*.003)]
    print('Cut',a,b,round(k/RATE,3),'of',round(len(x)/RATE,3),flush=True)
    for name,data in [(a,x[:k]),(b,x[k:])]:
        with wave.open(str(AUDIO/('VO_'+name+'.wav')),'wb') as w:
            w.setparams((2,2,RATE,0,'NONE','not compressed'))
            w.writeframes(data.tobytes())

def main():
    p=argparse.ArgumentParser(allow_abbrev=False)
    p.add_argument('--allow-paid',action='store_true')
    args=p.parse_args()
    if args.allow_paid:p.error("Torrid uses Fish Audio for speech. Use Tools/fish_batch.py with a Fish voice brief.")
    endpoint,voice,speed=CAST['Keeper']
    lines=[k for k,row in NODES.items() if row['speaker']=='Keeper' and k not in PAIRS.values()]
    assert len(lines)==21
    for name in lines:
        a=NODES[name]['text']
        b=NODES[PAIRS[name]]['text'] if name in PAIRS else ''
        prompt=a+'\n\n'+b if b else a
        assert len(prompt)<500
        take=(D if b else AUDIO)/('VO_'+name+'.wav')
        receipt=D/(name+'.json')
        print(name, len(prompt), 'characters', 'present' if take.exists() else 'missing')

if __name__=='__main__':
    try: main()
    except Exception as exc: raise SystemExit('Check receipts before retrying: '+type(exc).__name__) from None
