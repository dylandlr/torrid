"""Compare visible skin tone regions in unmodified stills. Report image-space differences only."""
import json,sys
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
P=Path(__file__).resolve().parents[1]/'Previews'
release='Ochre' if '--ochre' in sys.argv else 'Sienna' if '--sienna' in sys.argv else 'Patina'
prev='Sienna' if release=='Ochre' else 'Patina' if release=='Sienna' else 'Glaze'
D=P/release
def capture(ed,ver):
    x,y,s,ay,span=(1895,916,299,850,372) if ed=='Brine' else (1891,932,332,820,442)
    if ver=='Art':
        path=P.parent/'Art/Player'/ed/'Head.png'
        x,y,s=1024,ay,span
    else:path=P/ver/ed/'PortraitQuiet.png'
    with Image.open(path) as im:
        assert im.size==((2048,2048) if ver=='Art' else (3840,2160))
        box=tuple(round(v+p*s) for v,p in zip([x,y,x,y],[-1.59,-2.0,1.59,2.04]))
        return im.convert('RGB').crop(box).resize((795,1010),Image.Resampling.LANCZOS)

def compare(reference=prev):
    prev=reference
    data={}
    sheet=Image.new('RGB',(2465,2133),(21,21,19))
    title=ImageDraw.Draw(sheet)
    for col,label in enumerate(('Original concept',prev,release)):
        title.text((20+815*col,14),label,font=ImageFont.truetype('georgia.ttf',39),fill=(238,230,215))
    for i,ed in enumerate(('Brine','Marl')):
        fields={}
        for j,rev in enumerate(('Art',prev,release)):
            im=capture(ed,rev)
            sheet.paste(im,(20+815*j,73+i*1040))
            fields[rev]=np.array(im,dtype='f')
        measured={}
        # Rectangles are normalized against the measured interpupillary distance.
        for label,cx,cy,w,h in [('forehead',0,-.58,.54,.23),('left_malar',-.71,.39,.26,.23),
                               ('right_malar',.71,.39,.26,.23),('nasal_bridge',0,.26,.14,.38),('lips',0,1.105,.52,.16)]:
            x,y=round(397.5+250*cx),round(500+250*cy)
            rect=np.s_[y-round(125*h):y+round(125*h),x-round(125*w):x+round(125*w)]
            target=fields['Art'][rect]
            group={}
            for rev,photo in fields.items():
                a=photo[rect]
                light=a@np.array([.2126,.7152,.0722],dtype='f')
                group[rev]=dict(mean_srgb=[round(float(v),2) for v in a.mean((0,1))],
                                  median_luma=round(float(np.median(light)),2),
                                  p95_luma=round(float(np.percentile(light,95)),2),
                                  mean_color_difference=round(float(np.abs(a.mean((0,1))-target.mean((0,1))).mean()),2))
            measured[label]=group
        data[ed]=measured
    prefix='FromGlaze' if prev=='Glaze' and release in ('Sienna','Ochre') else ''
    (D/(prefix+'Regions.json')).write_text(json.dumps(data,indent=2))
    sheet.save(D/(prefix+'Matched.png'))
    for ed,rows in data.items():
        print(ed,[(k,v[prev]['mean_color_difference'],v[release]['mean_color_difference']) for k,v in rows.items()])
if __name__=='__main__':
    compare()
    if release in ('Sienna','Ochre'):compare('Glaze')
