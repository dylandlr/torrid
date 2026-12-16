"""Publish matched unretouched native-pixel crops from photographed game frames."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json,sys
P=Path(__file__).resolve().parents[1]/'Previews'
D=P/'Enamel'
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
sheet('Jaw',('Sable','Portrait'),('Enamel','ControlPortrait'),(1460,1010,2340,1550),'Speech',('Sable','Enamel  /  same light'))
sheet('Quiet',('Enamel','ControlPortrait'),('Enamel','Portrait'),(1300,340,2540,1660),'Light',('Street portrait','With reflected light'))
if '--portrait' not in sys.argv:
    a=Image.new('RGB',(2400,1876),(18,18,17))
    for i,ed in enumerate(('Brine','Marl')):
        x=16+1192*i
        title(a,x,14,ed+'    /    Windows    ·    native pixels',34)
        for j,(file,cx,cy) in enumerate([('LoupeQuiet',1500,1040),('PortraitJaw',1905,1280),('CollarQuiet',1780,1100)]):
            a.paste(crop('Enamel',ed,file,(cx-588,cy-292,cx+588,cy+292)),(x,76+j*596))
    a.save(D/'Native.png')
print('Native sheets saved')
