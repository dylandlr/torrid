from pathlib import Path
from supertonic import TTS
import numpy as np,soundfile as sf
base=Path(__file__).resolve().parents[1]
tmp=base/'Saved'/'Casting'
tmp.mkdir(exist_ok=True)
m=TTS(model_dir=base/'.deps/supertonic-3',auto_download=False,intra_op_num_threads=4,inter_op_num_threads=1)
np.random.seed(995)
lines={
 'TrialIntro':('F3','Your trial begins. Keep the moths away from the clock.'),
 'TrialRise':('F3','Look up! The second flight.'),
 'TrialBoss':('F3','The great one. Stop time, while you still can.'),
 'TrialWin':('F3','The bell is yours. Vey will remember.'),
 'TrialFall':('F3','Breathe. We have time for one more try.')}
for name,(voice,text) in lines.items():
    y,d=m.synthesize(text,m.get_voice_style(voice_name=voice),lang='en',total_steps=10,speed=1.045)
    m.save_audio(y,str(tmp/(name+'.wav')))
    print(name,d,flush=True)

