"""Remove excessive chunk-boundary silence only, leaving ordinary breaths alone."""
from pathlib import Path
import json,wave
import numpy as np
root=Path(__file__).resolve().parents[1]
inventory=root/'Art/SixWardCast.json'
cast=json.loads(inventory.read_text(encoding='utf-8-sig'))
removed=0
for key in cast:
    p=root/f'Content/AudioSource/VO_{key}.wav'
    with wave.open(str(p)) as f:
        data=np.frombuffer(f.readframes(f.getnframes()),'<i2').reshape(-1,2).copy()
    peak=np.abs(data[:len(data)//441*441,0]).reshape(-1,441).max(axis=1)
    loud=np.where(peak>120)[0]
    for a,b in reversed(list(zip(loud[:-1],loud[1:]))):
        if b-a<74:continue
        i,j=(a+25)*441,(b-18)*441
        fade=np.linspace(0,1,441)[:,None]
        data[i-441:i]=(data[i-441:i]*(1-fade)).astype('<i2')
        data[j:j+441]=(data[j:j+441]*fade).astype('<i2')
        data=np.concatenate((data[:i],data[j:]))
        removed+=(j-i)/44100
    with wave.open(str(p),'wb') as f:
        f.setparams((2,2,44100,0,'NONE','NONE'))
        f.writeframes(data.tobytes())
    cast[key]['seconds']=round(len(data)/44100,3)
inventory.write_text(json.dumps(cast,indent=2))
print(len(cast),removed,sum(row['seconds'] for row in cast.values()))
