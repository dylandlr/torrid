"""Publish matched unretouched native-pixel crops from photographed game frames."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json,sys
P=Path(__file__).resolve().parents[1]/'Previews'
release='Ochre' if '--ochre' in sys.argv else 'Sienna' if '--sienna' in sys.argv else 'Patina' if '--patina' in sys.argv else 'Glaze' if '--glaze' in sys.argv else 'Umber'
D=P/release
prior='Sienna' if release=='Ochre' else 'Patina' if release=='Sienna' else 'Glaze' if release=='Patina' else 'Flax'
ink=(237,225,209)
def crop(edition,ed,file,box):
    with Image.open(P/edition/ed/(file+'.png')) as f:
        assert f.size==(3840,2160)
        return f.convert('RGB').crop(box)
def title(a,x,y,s,size=36):
    ImageDraw.Draw(a).text((x,y),s,font=ImageFont.truetype('georgia.ttf',size),fill=ink)
def sheet(file,prev,after,box,name,labels):
    w,h=box[2]-box[0],box[3]-box[1]
    a=Image.new('RGB',(2*w+48,2*h+110),(18,18,17))
    for j,b in enumerate([prev,after]):
        x=16+j*(w+16)
        title(a,x,16,labels[j])
        for i,ed in enumerate(('Brine','Marl')):
            p,kind=b
            a.paste(crop(p,ed,kind+file,box),(x,78+(h+16)*i))
    a.save(D/(name+'.png'))
sheet('Quiet',(prior,'Portrait'),(release,'Portrait'),(1430,622,2370,1062),'Refinements',(prior,release))
if release in ('Patina','Sienna','Ochre'):
    start='Glaze' if release in ('Sienna','Ochre') else prior
    hardware=Image.new('RGB',(2768,1748),(18,18,17))
    for col,version in enumerate((start,release)):
        x=16+col*1376
        title(hardware,x,14,version)
        for row,(ed,left,top) in enumerate((('Brine',1100,578),('Marl',125,428))):
            hardware.paste(crop(version,ed,'CollarQuiet',(left,top,left+1360,top+818)),(x,76+row*834))
    hardware.save(D/'Fastenings.png')
    for fname,box in [('Hairline',(1420,270,2370,684)),('Weathering',(1500,965,2288,1210))]:
        sheet('Quiet',(prior,'Portrait'),(release,'Portrait'),box,fname,(prior,release))
def mouths():
    canvas=Image.new('RGB',(2*756+16,4*412+88),(18,18,17))
    for j,v in enumerate((prior,release)):
        x=16+j*756
        title(canvas,x,16,v)
        for i,ed in enumerate(('Brine','Marl')):
            for k,pose in enumerate(('Quiet','Jaw')):
                canvas.paste(crop(v,ed,'Portrait'+pose,(1520,1100,2260,1496)),(x,76+(2*i+k)*412))
    canvas.save(D/'Mouths.png')
def study():
    # Keep game pixels native. Scale only the source art with a single
    # similarity transform determined by the pupils, no local retouching.
    canvas=Image.new('RGB',(2576,1616),(18,18,17))
    for col,label in enumerate(('Illustration',prior+'    /    game',release+'    /    game')):
        x=16+852*col
        title(canvas,x,14,label)
        for i,ed in enumerate(('Brine','Marl')):
            gx,gy,gspan,ay,aspan=((1895,916,299,850,372) if i==0 else (1891,932,332,820,442))
            for j,dy in enumerate((-222,213)):
                box=(gx-418,gy+dy,gx+418,gy+dy+366)
                if col:
                    sample=crop(prior if col==1 else release,ed,'PortraitQuiet',box)
                else:
                    with Image.open(P.parent/'Art/Player'/ed/'Head.png') as src:
                        roi=tuple(round(v+(a-g)*aspan/gspan) for a,g,v in zip(box,(gx,gy)*2,(1024,ay)*2))
                        sample=src.convert('RGB').crop(roi).resize((836,366),Image.Resampling.LANCZOS)
                canvas.paste(sample,(x,77+i*768+j*382))
    canvas.save(D/'Study.png')
study()
mouths()
if '--front' not in sys.argv:
    sheet('Quiet',(release,'Port'),(release,'Starboard'),(1170,185,2670,1785),'Profiles',('Street    /    +42°','Street    /    −42°'))
    a=Image.new('RGB',(2400,1876),(18,18,17))
    for i,ed in enumerate(('Brine','Marl')):
        x=16+1192*i
        title(a,x,14,ed+'    /    Windows    ·    native pixels',34)
        for j,(file,cx,cy) in enumerate([('LoupeQuiet',1500,1040),('PortraitQuiet',1910,485),('CollarQuiet',1780,1100)]):
            a.paste(crop(release,ed,file,(cx-588,cy-292,cx+588,cy+292)),(x,76+j*596))
    a.save(D/'Native.png')
print('Native sheets saved')
