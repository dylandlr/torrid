"""Compare the same rendered eye under three light treatments."""
from pathlib import Path
from PIL import Image,ImageFont,ImageDraw
import numpy as np,json
P=Path(__file__).resolve().parents[1]/'Previews'
canvas=Image.new('RGB',(2312,1160),(18,18,17))
font=ImageFont.truetype('georgia.ttf',34)
draw=ImageDraw.Draw(canvas)
stats={}
for j,(version,label) in enumerate([('Umber','Broad sources'),('Wick','Added point light'),('Glaze','Window reflection')]):
    left=16+764*j
    draw.text((left,18),label,font=font,fill=(231,218,199))
    stats[version]={}
    for i,ed in enumerate(('Brine','Marl')):
        with Image.open(P/version/ed/'PortraitQuiet.png') as f:
            assert f.size==(3840,2160)
            a=f.convert('RGB')
            canvas.paste(a.crop((1518,736,2266,1000)),(left,85+i*538))
            cx,cy=(1745,916) if ed=='Brine' else (1725,932)
            tile=a.crop((cx-124,cy-42,cx+125,cy+42))
            canvas.paste(tile.resize((747,252),Image.Resampling.NEAREST),(left,360+538*i))
            results=[]
            for x in (cx,2045 if ed=='Brine' else 2057):
                iris=np.asarray(a.crop((x-24,cy-15,x+24,cy+13)).convert('L'))
                results.append({'peak':int(iris.max()),'median':round(float(np.median(iris)),2),'bright_pixels':int((iris>=155).sum())})
            stats[version][ed]=results
canvas.save(P/'Glaze/Reflection.png')
(P/'Glaze/Reflection.json').write_text(json.dumps(stats,indent=2))
print(stats)

