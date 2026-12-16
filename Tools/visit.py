"""Encode the continuous first visit. Record with Tools/Reel.ps1 -Walkthrough.
Use the game's PCM masters at their action times because offscreen renders
run independently of the audio device's wall clock.
"""
from movies import ROOT, executable
import subprocess

def main():
    folder=ROOT/'Saved/Visit'
    for n in range(89*24):
        if not (folder/f'Take{n:04d}.jpg').is_file(): raise SystemExit(f'Missing frame {n}')
    audio=ROOT/'Content/AudioSource'
    inputs=[str(executable()),'-loglevel','error','-y','-nostdin','-framerate','24','-i',str(folder/'Take%04d.jpg'),'-i',str(audio/'Eclipse.wav')]
    filters=["[1:a]volume='0.90-0.53*clip(min((t-22.6)/0.4,(71.3-t)/0.6),0,1)':eval=frame[bed]"]
    events=[('Select',s,.65) for s in (3,9,15,23,40,59,71,74,79)]
    events+=[('Pulse',16,.65),('Pulse',59,.46)]
    for i,t in enumerate([19.55,20.1,82.6,83.13,83.66,84.19,84.72,85.25,85.78]):
        events.append((['Step','StepCourt2','StepCourt3'][i%3],t,.48))
    events.extend([('VO_iona',23,1.36),('VO_summons',40,1.36),('VO_seal',59,1.36)])
    streams='[bed]'
    for j,(name,start,gain) in enumerate(events,2):
        inputs+=['-i',str(audio/(name+'.wav'))]
        tube='highpass=f=68,lowpass=f=9950,aecho=0.95:0.98:32|47:0.04|0.03,' if name.startswith('VO_') else ''
        filters.append(f'[{j}:a]{tube}volume={gain},adelay={round(start*1000)}:all=1[c{j}]')
        streams+=f'[c{j}]'
    filters.append(streams+f'amix=inputs={1+len(events)}:duration=first:normalize=0,alimiter=limit=0.90:level=0:latency=1,afade=t=out:st=87:d=2[a]')
    dest=ROOT/'Previews/FirstVisit.mp4'
    subprocess.run(inputs+['-filter_complex',';'.join(filters),'-map','0:v','-map','[a]',
        '-vf','scale=in_range=full:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,format=yuv420p,fade=t=out:st=88:d=1',
        '-metadata','title=TORRID | A first visit to the Exchange','-metadata','comment=Continuous scripted Unreal gameplay | Remixed game audio',
        '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-c:v','libx264','-crf','16','-threads','6','-preset','fast',
        '-c:a','aac','-b:a','256k','-ar','48000','-movflags','+faststart','-t','89',str(dest)],check=True)
    print(dest,dest.stat().st_size)
if __name__=='__main__': main()
