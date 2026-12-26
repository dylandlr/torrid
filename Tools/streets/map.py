"""Draw Docs/Streets/KettleMileMap.webp: Kettle Mile today and under the trial rules.

Usage: python3 Tools/streets/map.py   (needs Pillow; runs measure_streets.py for the lots)
"""
import json, subprocess, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
HERE=Path(__file__).resolve().parent; W=1000; R=210   # pixels a side, metres from the centre
font=lambda z: ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',z)

def cells(*trial):
    out=subprocess.run([sys.executable,HERE/'measure_streets.py','--dump','0','0',*trial],check=True,capture_output=True,text=True).stdout
    return [json.loads(l) for l in out.splitlines()]

def colour(storeys): return '#c8102e' if storeys>=17 else '#e08a4a' if storeys>=8 else '#3a3a3a'

sheet=Image.new('RGB',(2*W+60,W+150),'#fff'); draw=ImageDraw.Draw(sheet)
for k,(title,data) in enumerate([('Today',cells()),('All five trial rules',cells('--trial','all'))]):
    ox,oy=next(c for c in data if c['i']==0 and c['j']==0)['site']
    to=lambda x,y:((y-oy+R)/(2*R)*W,(R-(x-ox))/(2*R)*W)
    view=Image.new('RGB',(W,W),'#e9e4da'); d=ImageDraw.Draw(view)
    for c in data:
        d.polygon([to(*p) for p in c['kerb']],fill='#cfe0c4' if c['open'] else '#d6cfc0')
        for x,y,a,b,w,depth,storeys,_ in c['lots']:
            d.polygon([to(x+a*u-b*v,y+b*u+a*v) for u,v in((-w/2,0),(w/2,0),(w/2,depth),(-w/2,depth))],fill=colour(storeys),outline='#e9e4da')
    sheet.paste(view,(k*(W+60),60)); draw.text((k*(W+60),12),title,font=font(34),fill='#111')
y=W+85
for i,(c,t) in enumerate([('#3a3a3a','up to 7 storeys'),('#e08a4a','8 to 16'),('#c8102e','17 and over'),('#d6cfc0','bare pavement and yard')]):
    draw.rectangle((i*430,y,i*430+28,y+28),fill=c); draw.text((i*430+40,y-2),t,font=font(26),fill='#111')
draw.text((1760,y-2),'420 m across',font=font(26),fill='#111')
sheet.save(HERE.parents[1]/'Docs/Streets/KettleMileMap.webp',quality=88)
