"""Compare two finished Windows runs at the same tracking camera, without interpolation."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import subprocess
from movies import executable
R=Path(__file__).resolve().parents[1]
output=R/'Previews/Gait'
output.mkdir(exist_ok=True,parents=True)
def paths(task):
    d=next((R/'Saved'/task).rglob('Exchange0132.png')).parent
    return [d/('Exchange%04d.png'%i) for i in range(132,216)]
before,after=map(paths,['ExchangeFilm','GaitFilm'])
def font(n):return ImageFont.truetype('C:/Windows/Fonts/bahnschrift.ttf',n)
def label(im,x,y,title,size,ink):
    ImageDraw.Draw(im).text((x,y),title,font=font(size),fill=ink,anchor='lm')
brass=(222,182,124);chalk=(238,233,220);ink=(17,20,23)
def compare(a,b,slow):
    canvas=Image.new('RGB',(1444,1080),ink)
    for x,source,caption in [(0,a,'Earlier build'),(724,b,'Revised rig')]:
        with Image.open(source) as frame:
            assert frame.size==(1920,1080)
            canvas.paste(frame.crop((600,60,1320,1080)),(x,60))
        label(canvas,x+24,31,caption,28,chalk)
        label(canvas,x+540,31,'HALF SPEED' if slow else 'REAL TIME',20,brass)
    return canvas
layers=Image.new('RGB',(2120,1080),ink)
for i,name in enumerate(['Work shirt','Storm jacket','Meter belt','Cicada silk']):
    with Image.open(R/f'Previews/Motion/Editions/Gait/Layer_{i}.png') as im:
        layers.paste(im.crop((96,0,624,1002)),(530*i,78))
    label(layers,530*i+24,39,f'0{i+1}',21,brass)
    label(layers,530*i+75,39,name,29,chalk)
layers.save(output/'Fitting.jpg',quality=97,subsampling=0)
movie=output/'Sef.mp4'
ff=str(executable())
proc=subprocess.Popen([ff,'-v','error','-y','-f','rawvideo','-pixel_format','rgb24','-video_size','1444x1080','-framerate','24','-i','-',
    '-c:v','libx264','-crf','14','-preset','fast','-pix_fmt','yuv420p','-movflags','+faststart',str(movie)],stdin=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW)
for copies in [1,2]:
    for i,(a,b) in enumerate(zip(before,after)):
        im=compare(a,b,copies==2)
        if copies==1 and i==12:im.save(output/'Comparison.jpg',quality=96)
        proc.stdin.write(im.tobytes()*copies)
proc.stdin.close()
assert proc.wait()==0
out=subprocess.check_output([ff,'-v','error','-xerror','-i',str(movie),'-progress','pipe:1','-f','null','-'],creationflags=subprocess.CREATE_NO_WINDOW)
assert b'frame=252' in out and b'progress=end' in out
print('PASS 252 frames. Matching cameras from two Windows runs.')

