from pathlib import Path
from supertonic import TTS
import numpy as np,soundfile as sf
base=Path(__file__).resolve().parents[1]
tmp=base/'Saved'/'Casting'
tmp.mkdir(exist_ok=True)
m=TTS(model_dir=base/'.deps/supertonic-3',auto_download=False,intra_op_num_threads=4,inter_op_num_threads=1)
np.random.seed(995)

import sys,json,re
from collections import OrderedDict
nodes={}
for file in ('story','undercroft','quay'):
    nodes.update(json.loads((base/'Content/Story'/(file+'.json')).read_text(encoding='utf-8-sig'))['nodes'])
cast={'Iona':('F3',1.045),'Sef':('M5',1.045),'Mara':('F2',1.02),'Keeper':('F5',.96)}
styles={s:m.get_voice_style(voice_name=s) for s,_ in cast.values()}
takes={
 'ionaprice':('Iona','The hospital bids its silver. The keys bid the weight of that silver... in copper.'),
 'salt':('Keeper','There is fresh water below the salt.'),
 'rain':('Iona','Everything caught in the rain... stays there.'),
 'blink':('Iona','Yesterday... I saw your mother blink.')}
order=['iona','mara','sef','keeper','summons','seal','stay','confession','cis_roots']
for key in dict.fromkeys(order+list(nodes)):
    row=nodes[key]
    if row['speaker'] in cast:
        text=row['text'].replace('quays','keys').replace('quay','key').replace('Quay','Key').replace('Vey','Vay').replace('Mrs.','Missus').replace('Orel','Oh-rell')
        text=text.replace('You were six.', 'You were six...').replace('Yesterday I saw','Yesterday... I saw').replace('A dead heat and an eclipse.', 'A dead heat. And an eclipse.').replace('This is Mara, fever ward.', 'This is Mara. Fever ward.').replace("Hang on.", "Hang on!")
        takes[key]=(row['speaker'],text)
dest=base/'Art/LocalCast'
dest.mkdir(exist_ok=True)
for key,(who,line) in takes.items():
    f=dest/(key+'.wav')
    if len(sys.argv)>1 and key not in sys.argv[1:]: continue
    if len(sys.argv)==1 and f.exists():continue
    name,speed=cast[who]
    y,d=m.synthesize(line,styles[name],lang='en',total_steps=10,speed=speed,max_chunk_length=178,silence_duration=.23)
    m.save_audio(y,str(f))
    print(who,key,float(d[0]),flush=True)

