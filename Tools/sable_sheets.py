"""Prepare side-by-side views using crops only. Never repaint, relight or sharpen a game frame."""
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import sys
R=Path(__file__).resolve().parents[1]
edition='Ochre' if '--ochre' in sys.argv else 'Sienna' if '--sienna' in sys.argv else 'Patina' if '--patina' in sys.argv else 'Glaze' if '--glaze' in sys.argv else 'Umber' if '--umber' in sys.argv else 'Flax' if '--flax' in sys.argv else 'Silk' if '--silk' in sys.argv else 'Enamel' if '--enamel' in sys.argv else 'Sable'
P=R/'Previews'/edition
def fit(path,size,crop=None):
    with Image.open(path) as f:
        img=f.convert('RGB')
        if crop:img=img.crop(crop)
        return img.resize(size,Image.Resampling.LANCZOS)
def pair():
    canvas=Image.new('RGB',(2592,1496),(18,18,17))
    board=Image.new('RGB',(2112,2188),(18,18,17))
    ink=(231,218,199)
    draw=ImageDraw.Draw(board)
    ft=ImageFont.truetype('georgia.ttf',50)
    for k,title in enumerate(['Original concept','Windows game']):
        draw.text((24+1040*k,22),title,font=ft,fill=ink)
    for i,ed in enumerate(['Brine','Marl']):
        frame=P/ed/'PortraitQuiet.png'
        canvas.paste(fit(frame,(1280,1496),(1130,130,2710,1977)),(1312*i,0))
        art=R/'Art/Player'/ed/'Head.png'
        board.paste(fit(art,(1024,1024)),(24,100+i*1040))
        board.paste(fit(frame,(1024,1024),(1060,170,2780,1890)),(1064,100+i*1040))
    canvas.save(P/'Portraits.png')
    board.save(P/'Concepts.png')
def detail(name,bbox):
    panel=Image.new('RGB',(1920,1320),(18,18,17))
    for i,ed in enumerate(['Brine','Marl']):
        panel.paste(fit(P/ed/(name+'Quiet.png'),(1920,648),bbox),(0,672*i))
    panel.save(P/(name+'s.png'))
pair()
if '--portrait' not in sys.argv:
    detail('Collar',(640,564,3200,1428))
    detail('Loupe',(640,630,3200,1494))

    for ed in ('Brine','Marl'):
        proof=Image.new('RGB',(2016,1376),(18,18,17))
        draw=ImageDraw.Draw(proof)
        for j,edition in enumerate(['Sienna' if P.name=='Ochre' else 'Patina' if P.name=='Sienna' else 'Glaze' if P.name=='Patina' else 'Flax' if P.name in ('Glaze','Umber') else 'Enamel' if P.name in ('Silk','Flax') else 'Loom',P.name]):
            col=16+1000*j
            draw.text((col,15),edition+'    /    '+ed,font=ImageFont.truetype('georgia.ttf',39),fill=(231,218,199))
            for i,m in enumerate(('Quiet','Blink')):
                proof.paste(fit(P.parent/edition/ed/('Loupe'+m+'.png'),(984,632),(940,458,2908,1722)),(col,78+i*644))
        proof.save(P/ed/'Compare.png')
