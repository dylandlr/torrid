"""Publish matched unretouched native-pixel crops from photographed game frames."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json,sys
P=Path(__file__).resolve().parents[1]/'Previews'
D=P/'Flax'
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
sheet('Quiet',('Enamel','Portrait'),('Flax','Portrait'),(1320,235,2500,910),'Hair',('Enamel','Flax'))
if '--front' not in sys.argv:
    sheet('Quiet',('Flax','Port'),('Flax','Starboard'),(1170,185,2670,1785),'Profiles',('Street    /    +42°','Street    /    −42°'))
    a=Image.new('RGB',(2400,1876),(18,18,17))
    for i,ed in enumerate(('Brine','Marl')):
        x=16+1192*i
        title(a,x,14,ed+'    /    Windows    ·    native pixels',34)
        for j,(file,cx,cy) in enumerate([('LoupeQuiet',1500,1040),('PortraitQuiet',1910,485),('CollarQuiet',1780,1100)]):
            a.paste(crop('Flax',ed,file,(cx-588,cy-292,cx+588,cy+292)),(x,76+j*596))
    a.save(D/'Native.png')
    im=Image.new("RGB",(1944,1644),(18,18,17))
    for j,label in enumerate(('Silk','Flax')):
        x=16+j*964
        title(im,x,16,label)
        for i,(ed,view,box) in enumerate([
          ('Brine','PortraitQuiet',(1450,1260,2398,1630)),
          ('Brine','PortQuiet',(1720,675,2668,1045)),
          ('Marl','PortraitQuiet',(1450,610,2398,980)),
          ('Marl','StarboardQuiet',(1740,987,2688,1357))]):
            im.paste(crop(label,ed,view,box),(x,76+i*390))
    im.save(D/'Refinements.png')
    # Match the art at the eye spacing used in the comparison viewer.
    box=(1535,1110,2255,1630)
    sheet=Image.new('RGB',(1488,1200),(18,18,17))
    for index,label in enumerate(['Concept','Silk','Flax   /   Original shading','Flax   /   Revised shading']):
        x=16+736*(index%2)
        y=16+588*(index//2)
        title(sheet,x,y,label,31)
        if index==0:
            art=P.parent/'Art/Player/Brine/Head.png'
            with Image.open(art) as ref:
                sample=ref.convert('RGB').crop(tuple(round(b+(p-g)*372/299) for b,p,g in zip((1024,850)*2,box,(1895,916)*2))).resize((720,520),Image.Resampling.LANCZOS)
        else:
            sample=crop('Silk' if index==1 else 'Flax','Brine','BeforeSilver' if index==2 else 'PortraitQuiet',box)
        sheet.paste(sample,(x,y+50))
    sheet.save(D/'Silver.png')
print('Native sheets saved')
