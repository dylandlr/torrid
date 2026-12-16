"""Cut original cinematics together with the UE camera rig and A Day of Rain.
Run Tools/Reel.ps1 first. Requires all 1,440 gameplay frames at 1920 x 1080.
This operates entirely on local files.
"""
from pathlib import Path
import struct
import subprocess
from movies import ROOT, OUTPUT, frame_count, executable

# source (numbers index the in-engine rig), first frame, length in seconds
CUT = [
    ('City',0,8), ('Freeze',0,4), ('Horse',45,4),
    (0,0,2), (11,6,2), (1,0,4), (2,0,4), (3,0,4), (12,0,12), (4,0,4),
    ('Descent',16,4), (5,0,4), (6,0,4), ('Ferry',0,4),
    ('Heart',54,2), ('Herald',69,2), (8,0,4), ('Childhood',54,4),
    (9,0,8)
]
# All time offsets are in seconds, measured on the original takes.
# Character, line, in, out, edit point, gain, English caption.
LINES = [
    ('Iona','rain',0,3.166,8.35,1.43,'Everything caught in the rain stays there.'),
    ('Iona','iona',0,5.06,20.02,1.38,'The hospital bids its silver.\nThe quays bid the weight of that silver in copper.'),
    ('Iona','TrialRise',0,2.99,39.208,1.42,'Look up! The second flight.'),
    ('Keeper','salt',0,2.05,52.86,1.37,'There is fresh water below the salt.'),
    ('Iona','blink',0,3.047,60.45,1.43,'Yesterday I saw your mother blink.'),
]
SAVED = ROOT/'Saved'
OUTPUT_FILE = ROOT/'Previews'/'Torrid.mp4'
def clock(t):
    m,s = divmod(round(t*1000),60000)
    return f'00:{m:02d}:{s//1000:02d},{s%1000:03d}'

def frames():
    for take,start,seconds in CUT:
        count=24*seconds
        print('Cut',take,start,count,flush=True)
        if isinstance(take,int):
            for i in range(start+96*take,start+96*take+count):
                yield (SAVED/'Reel'/f'Take{i:04d}.jpg').read_bytes()
        else:
            with (OUTPUT/(take+'.reel')).open('rb') as f:
                n=frame_count(f)
                assert start+count<=n
                f.seek(-4*(n+1),2)
                offsets=struct.unpack(f'<{n+1}I',f.read())
                f.seek(offsets[start])
                for i in range(start,start+count):
                    yield f.read(offsets[i+1]-offsets[i])

def mix():
    from bell_mix import mix_bell
    inputs=['-i',str(mix_bell())]
    filters=[]
    voices=[]
    dips=[]
    subs=[]
    for i,(person,node,a,b,at,gain,line) in enumerate(LINES,1):
        if node=='TrialRise': inputs+=['-i',str(ROOT/'Content/AudioSource/TrialRise.wav')]
        else: inputs+=['-i',str(ROOT/('Content/AudioSource' if node=='iona' else 'Art/LocalCast')/f'VO_{node}.wav')]
        tag=f'[v{i}]'
        end=at+b-a
        subs.append(f'{i}\n{clock(at)} --> {clock(end)}\n{person}  ·  {line}\n')
        dips.append(f'clip(min((t-{at-.36})/.32,({end+.45}-t)/.54),0,1)')
        filters.append(f'[{i+1}:a]atrim=start={a}:end={b},asetpts=PTS-STARTPTS,'
                       f'highpass=f=65,lowpass=f=10500,volume={gain},'
                       'afade=t=in:st=0:d=0.016,'
                       f'afade=t=out:st={b-a-.03:.4f}:d=0.03,'
                       f'aecho=0.94:0.97:41|102:0.048|0.025,adelay={round(at*1000)}:all=1{tag}')
        voices.append(tag)
    duck='+'.join(dips)
    filters.append(f"[1:a]volume='1-0.61*({duck})':eval=frame[bed]")
    filters.append('[bed]'+''.join(voices)+f'amix=inputs={len(LINES)+1}:normalize=0:duration=first,'
                   'alimiter=limit=0.90:attack=5:release=50:level=0:latency=1[a]')
    OUTPUT_FILE.with_suffix('.srt').write_text('\n'.join(subs),encoding='utf8')
    return inputs,';'.join(filters)

def main():
    args,audio=mix()
    vf=('scale=1920:1080:in_range=full:out_range=tv:in_color_matrix=bt601:'
        'out_color_matrix=bt709,setsar=1,format=yuv420p,'
        'fade=t=in:st=0:d=0.67,fade=t=out:st=82.45:d=1.48')
    temp=SAVED/'Torrid-edit.mp4'
    command=[str(executable()),'-y','-hide_banner','-loglevel','error','-nostdin',
             '-f','mjpeg','-framerate','24','-i','pipe:0',*args,
             '-filter_complex',audio,'-map','0:v','-map','[a]','-vf',vf,
             '-metadata','title=TORRID | The Last Rain',
             '-metadata','comment=Unreal Engine gameplay and original story cinematics',
             '-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709',
             '-c:v','libx264','-preset','fast','-threads','7','-crf','16',
             '-c:a','aac','-b:a','256k','-ar','48000','-t','84',
             '-movflags','+faststart',str(temp)]
    n=0
    with subprocess.Popen(command,stdin=subprocess.PIPE) as proc:
        for frame in frames():
            proc.stdin.write(frame)
            n+=1
        proc.stdin.close()
        if proc.wait() or n!=2016: raise RuntimeError('Incomplete trailer')
    temp.replace(OUTPUT_FILE)
    print(OUTPUT_FILE,n,'frames',OUTPUT_FILE.stat().st_size,'bytes')
if __name__=='__main__': main()

