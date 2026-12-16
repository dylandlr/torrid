"""Rebuild the two water memories from the clean portion of the canal film
and current Unreal camera takes. Run after Tools/Reel.ps1."""
from pathlib import Path
import subprocess,struct
from movies import ROOT,executable
D=ROOT/'Art/Film/Edits'
D.mkdir(exist_ok=True)
ff=str(executable())
def take(idx):
    for j in range(96):
        yield (ROOT/'Saved/Reel'/f'Take{idx*96+j:04d}.jpg').read_bytes()
def clean():
    # The second half contains the unobstructed canal, past the bead wall.
    import io
    from movies import frames
    result=subprocess.check_output([ff,'-loglevel','error','-ss','4','-i',str(ROOT/'Art/Film/Freeze.mp4'),'-an','-vf','crop=iw*.73:ih*.73,fps=24,scale=1920:1080:out_range=full:out_color_matrix=bt601,format=yuvj420p','-frames:v','96','-q:v','2','-f','mjpeg','pipe:1'])
    yield from frames(io.BytesIO(result))
def encode(name,shots):
    path=D/(name+'.mp4')
    n=0
    with subprocess.Popen([ff,'-v','error','-y','-f','mjpeg','-framerate','24','-i','pipe:0','-vf','scale=in_range=full:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,format=yuv420p','-c:v','libx264','-threads','5','-crf','15','-preset','veryfast','-colorspace','bt709',str(path)],stdin=subprocess.PIPE) as p:
        for shot in shots:
            for frame in shot:
                p.stdin.write(frame)
                n+=1
        p.stdin.close()
        assert p.wait()==0 and n==192,n
    print(name,n,flush=True)
encode('Freeze',[clean(),take(4)])
encode('Ferry',[take(7),take(3)])
