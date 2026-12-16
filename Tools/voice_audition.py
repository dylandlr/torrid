from pathlib import Path
from supertonic import TTS
import numpy as np,soundfile as sf
base=Path(__file__).resolve().parents[1]
tmp=base/'Saved'/'Casting'
tmp.mkdir(exist_ok=True)
m=TTS(model_dir=base/'.deps/supertonic-3',auto_download=False,intra_op_num_threads=4,inter_op_num_threads=1)
np.random.seed(995)
for style in sorted((base/'.deps/supertonic-3/voice_styles').glob('*.json')):
    name=style.stem
    line="A dead heat. And an eclipse. I could do with a little less theatre from the heavens." if name[0]=='F' else "Hang on. Got half the quay trying to listen down this pipe."
    y,d=m.synthesize(line,m.get_voice_style(voice_name=name),lang='en',total_steps=8,speed=.97)
    m.save_audio(y,str(tmp/(name+'.wav')))
    print(name,d,flush=True)
