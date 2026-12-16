"""Intercut matched Windows builds at corresponding frames, from source gameplay recordings."""
from pathlib import Path
import subprocess, numpy as np, wave, tempfile,json,hashlib
from movies import executable
R=Path(__file__).resolve().parents[1]
import sys
edition='Ochre' if '--ochre' in sys.argv else 'Sienna' if '--sienna' in sys.argv else 'Patina' if '--patina' in sys.argv else 'Glaze' if '--glaze' in sys.argv else 'Umber' if '--umber' in sys.argv else 'Flax' if '--flax' in sys.argv else 'Silk' if '--silk' in sys.argv else 'Enamel' if '--enamel' in sys.argv else 'Sable'
P=R/'Previews'/edition
ff=str(executable())
flags=dict(creationflags=subprocess.CREATE_NO_WINDOW,check=True,timeout=300)
reference='Sienna' if edition=='Ochre' else 'Patina' if edition=='Sienna' else 'Glaze' if edition=='Patina' else 'Flax' if edition in ('Glaze','Umber') else 'Enamel' if edition in ('Silk','Flax') else 'Loom'
editions=['Brine','Marl']
segments=[(0,0,94,'Bell'),(1,0,114,'Bell'),(0,120,199,'Below'),(1,120,215,'Below'),(0,253,338,'Signal'),(1,253,338,'Signal')]
frames=sum(end-start for _,start,end,_ in segments)
tracks=np.zeros((frames*44100//24,2),dtype='<i2')
inputs=[]
filters=[]
for i,ed in enumerate(editions):
    for k,name in enumerate([reference,edition]):
        inputs+=['-i',str(P.parent/name/ed/(name+'.mp4'))]
        filters.append(f'[{2*i+k}:v]scale=1920:1080:flags=lanczos,crop=960:1080:480:0,setsar=1,split=3[v{i}{k}0][v{i}{k}1][v{i}{k}2]')
offset=0
for j,(ed,start,end,label) in enumerate(segments):
    for side in [0,1]:
        filters.append(f'[v{ed}{side}{j//2}]trim=start_frame={start}:end_frame={end},setpts=PTS-STARTPTS[x{j}{side}]')
    filters.append(f'[x{j}0][x{j}1]hstack=inputs=2[s{j}]')
    actor=editions[ed]
    game=json.loads((P/actor/'Film.json').read_text())
    prev=json.loads((P.parent/reference/actor/'Film.json').read_text())
    field={'Bell':'voice_frame','Below':'reply_frame','Signal':'signal_frame'}[label]
    assert game[field]==prev[field]
    cue=(offset+game[field]-start)*44100//24
    with wave.open(str(R/'Content/AudioSource'/('VO_'+label+'_'+actor+'.wav'))) as src:
        assert src.getparams()[:3]==(2,2,44100)
        fragment=np.frombuffer(src.readframes(src.getnframes()),dtype='<i2').reshape(-1,2)
    offset+=end-start
    assert cue+len(fragment)<=offset*44100//24
    tracks[cue:cue+len(fragment)]=fragment
filters.append(''.join(f'[s{j}]' for j in range(6))+'concat=n=6:v=1:a=0[out]')
output=P/'Comparison.mp4'
with tempfile.TemporaryDirectory(dir=R/'Saved') as folder:
    file=str(Path(folder)/'Fish.wav')
    with wave.open(file,'wb') as f:
        f.setparams((2,2,44100,0,'NONE',''));f.writeframes(tracks.tobytes())
    subprocess.run([ff,'-y','-v','error','-xerror',*inputs,'-i',file,'-filter_complex_threads','3','-filter_complex',';'.join(filters),'-map','[out]','-map','4:a','-c:v','libx264','-pix_fmt','yuv420p','-crf','14','-threads','4','-preset','fast','-c:a','aac','-b:a','192k','-movflags','+faststart',str(output)],**flags)
result=subprocess.run([ff,'-v','error','-xerror','-i',str(output),'-map','0:v','-map','0:a','-progress','pipe:1','-f','null','-'],capture_output=True,**flags)
assert ('frame='+str(frames)).encode() in result.stdout
print('COMPARISON PASS',frames,sha:=hashlib.sha256(output.read_bytes()).hexdigest())
