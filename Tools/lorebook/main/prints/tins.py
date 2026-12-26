# six kitchen tins, unrolled labels and tins seen from the front, on tar
from lib import *
LG='league-gothic';BS='big-shoulders-display-b';ZB='zilla-slab-b';OI='old-standard-tt-i';OS='old-standard-tt';OB='old-standard-tt-b';RZ='rozha-one'
def P(d,f='none',k='none',w=0,ex=''): return f'<path d="{d}" fill="{f}" stroke="{k}" stroke-width="{w}" stroke-linejoin="round" stroke-linecap="round" {ex}/>'
def C(x,y,r,f,k='none',w=0): return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{f}" stroke="{k}" stroke-width="{w}"/>'
def tin(n,W,H,bg,art,band=None,lid=1,dents=()):
    """cylinder tin W x H seen front on: label with curved shading, rolled rims"""
    e=13;r=22
    d=f'M0 {r}V{H-r}Q0 {H-r+e} {W/2} {H-r+e}T{W} {H-r}V{r}Q{W} {r+e} {W/2} {r+e}T0 {r}Z'
    g=f'''<defs><clipPath id="c"><path d="{d}"/></clipPath>
<linearGradient id="s"><stop offset="0" stop-color="#000" stop-opacity=".72"/><stop offset=".10" stop-color="#000" stop-opacity=".30"/><stop offset=".24" stop-color="#fff" stop-opacity=".16"/><stop offset=".33" stop-color="#fff" stop-opacity=".04"/><stop offset=".62" stop-color="#000" stop-opacity=".06"/><stop offset=".86" stop-color="#000" stop-opacity=".42"/><stop offset="1" stop-color="#000" stop-opacity=".8"/></linearGradient>
<linearGradient id="m"><stop offset="0" stop-color="#2b2a28"/><stop offset=".14" stop-color="#7d7a72"/><stop offset=".27" stop-color="#e6e2d4"/><stop offset=".40" stop-color="#8f8b80"/><stop offset=".7" stop-color="#6a675f"/><stop offset="1" stop-color="#1d1c1b"/></linearGradient>
<linearGradient id="l" x2="0" y2="1"><stop offset="0" stop-color="#8f8b80"/><stop offset="1" stop-color="#4a4843"/></linearGradient>
<filter id="ru" x="-20%" y="-20%" width="140%" height="140%"><feTurbulence type="fractalNoise" baseFrequency=".07" numOctaves="3" seed="{len(n)+int(W)}"/><feDisplacementMap in="SourceGraphic" scale="16"/></filter></defs>'''
    b=f'<g clip-path="url(#c)"><rect width="{W}" height="{H}" fill="{bg}"/>{art}'
    rr=random.Random(n)
    b+='<g filter="url(#ru)">'+''.join(f'<ellipse cx="{x:.0f}" cy="{y:.0f}" rx="{q*1.5:.0f}" ry="{q:.0f}" fill="#5f2f17"/><ellipse cx="{x:.0f}" cy="{y:.0f}" rx="{q:.0f}" ry="{q*.55:.0f}" fill="#24150e"/>' for x,y,q in[(rr.uniform(0,W),rr.choice([r+4,H-r+6]),rr.uniform(4,11)) for _ in range(9)])+'</g>'
    b+=f'<rect width="{W}" height="{H}" fill="url(#s)"/></g>'
    b+=P(f'M0 {H-r}Q0 {H-r+e} {W/2} {H-r+e}T{W} {H-r}v7Q{W} {H-r+e+7} {W/2} {H-r+e+7}T0 {H-r+7}z','url(#m)','#1a1918',1)
    b+=f'<ellipse cx="{W/2}" cy="{r-4}" rx="{W/2}" ry="{e+4}" fill="url(#m)" stroke="#1a1918"/><ellipse cx="{W/2}" cy="{r-6}" rx="{W/2-6}" ry="{e+.5}" fill="url(#l)"/>'
    b+=(f'<ellipse cx="{W/2}" cy="{r-6}" rx="{W/2-26}" ry="{e-4}" fill="none" stroke="#c9c4b5" stroke-width="1.6" opacity=".7"/>' if lid else f'<ellipse cx="{W/2}" cy="{r-5}" rx="{W/2-9}" ry="{e-1.5}" fill="#0f0d0c"/>')
    b+=P(f'M0 {r-3}Q0 {r+e} {W/2} {r+e}T{W} {r-3}v6Q{W} {r+e+7} {W/2} {r+e+7}T0 {r+3}z','url(#m)','#1a1918',1)
    sheet(n,W,H,f'<svg width="{W}" height="{H}">{g}{b}</svg>',scale=3)
def mid(W): return W/2
# 1 mutton fat, for feet
W,H=360,420;a=f'<rect y="52" width="{W}" height="14" fill="#f2e6c8"/><rect y="352" width="{W}" height="14" fill="#f2e6c8"/>'
a+=T(180,118,'GOBLE’S',LG,54,'#f2e6c8','middle',4)+C(180,212,76,'#f2e6c8')
a+=P('M146 158q26 -12 30 22l4 38q28 14 50 20q13 6 8 17h-86q-9 -4 -8 -20z','#17120f')+''.join(C(x,y,r,'#17120f') for x,y,r in((236,242,5.5),(240,248,4)))+P('M140 262h96','none','#a92f22',4)
a+=T(180,325,'MUTTON FAT','big-shoulders-display-b',37,'#f2e6c8','middle',1)+T(180,347,'for the feet. Not for the pan.',OI,17,'#f2e6c8','middle')+T(180,384,'Good for three weeks, then change to another animal.',OS,12.5,'#f2e6c8','middle')
tin('k1',W,H,'#a92f22',a)
# 2 pear flavour, tall narrow
W,H=230,470;a=f'<rect y="40" width="{W}" height="76" fill="#1f3b2c"/>'+T(115,92,'PEARS',LG,56,'#e9d98a','middle',5)
a+=P('M116 166c22 0 26 26 30 52c6 30 34 44 30 84c-3 34 -28 52 -60 52s-57 -18 -60 -52c-4 -40 24 -54 30 -84c4 -26 8 -52 30 -52z','#b9b13c')+P('M116 354c32 0 57 -18 60 -52c4 -40 -24 -54 -30 -84c-4 -26 -8 -52 -30 -52c26 60 30 140 0 188z','#7c7d24')+P('M116 168q-4 -22 8 -36','none','#4a3018',6)+P('M122 146q30 -22 50 0q-26 16 -50 0z','#1f3b2c')
a+=T(115,388,'FLAVOUR','big-shoulders-display-b',30,'#1f3b2c','middle',2)+L(115,410,['Vinegar. Oil. Burnt sugar.','A pear has been shown to it.'],OI,15,18,'#1f3b2c','middle')
tin('k2',W,H,'#e9d98a',a)
# 3 flat dough powder, wide
W,H=430,340;a=''.join(P(f'M{x} 0V{H}','none','#d9a441',22) for x in range(20,W,48))+f'<rect x="0" y="84" width="{W}" height="176" fill="#1b2f4a"/>'+f'<rect x="0" y="92" width="{W}" height="2" fill="#f1ead6"/><rect x="0" y="250" width="{W}" height="2" fill="#f1ead6"/>'
a+=T(215,166,'NEVER RISE',LG,82,'#f1ead6','middle',4)+T(215,196,'FLOUR FOR FLAT DOUGH',ZB,20,'#d9a441','middle',1)+T(215,222,'Uses a fifth of a cup. Bread wants a whole one.',OI,17,'#f1ead6','middle')+T(215,242,'No holes in it. You are not paying for holes.',OI,17,'#f1ead6','middle')
tin('k3',W,H,'#f1ead6',a)
# 4 white crab, low
W,H=330,250;a=T(165,84,'HARBOUR CRAB',LG,46,'#f3ead5','middle',3)
a+='<g transform="translate(165 134)">'+P('M-44 0q0 -32 44 -32t44 32q-6 24 -44 24t-44 -24z','#f3ead5')+''.join(P(f'M{s*36} {y}q{s*28} {-14+i*8} {s*46} {6+i*12}','none','#f3ead5',5) for s in(-1,1) for i,y in enumerate((-2,6,12)))+''.join(P(f'M{s*34} -14q{s*24} -10 {s*34} -28q{s*18} -2 {s*12} 16q{s*-10} -2 {s*-6} -8','none','#f3ead5',6) for s in(-1,1))+C(-12,-10,3.4,'#0f4a57')+C(12,-10,3.4,'#0f4a57')+'</g>'
a+=T(165,194,'WHITE ALL THE WAY THROUGH',ZB,15.5,'#f3ead5','middle',.5)+T(165,213,'Six in each tin, or parts of six.',OI,16,'#f3ead5','middle')
tin('k4',W,H,'#0f4a57',a)
# 5 onions
W,H=300,370;a=C(150,196,96,'#e07a2c')+''.join(P(f'M150 104C{150+q} 130 {150+q} 262 150 290','none','#8f3f14',2.4) for q in(-118,-78,-38,0,38,78,118))+P('M150 104q-14 -26 -6 -46M150 104q4 -28 18 -40','none','#8f3f14',5)
a+=f'<rect y="172" width="{W}" height="58" fill="#1b1512"/>'+T(150,217,'ONIONS',LG,56,'#f2e2c0','middle',5)+T(150,318,'QUARTERED, IN OWN TEARS',ZB,15.5,'#1b1512','middle')+T(150,338,'Drink the water. It is on the bill.',OI,16,'#1b1512','middle')
tin('k5',W,H,'#f2d9a0',a)
# 6 scouring sand
W,H=260,440;a=P(f'M0 0H{W}V170L0 300z','#26222a')+T(130,80,'THE DEPUTY’S',ZB,22,'#efe7d3','middle',1)+T(130,164,'SAND',LG,88,'#efe7d3','middle',5)
a+='<g transform="translate(130 262)">'+P('M-84 24q24 -44 58 -20t54 -14t60 6q6 22 -18 24t-46 16t-60 4t-48 -16z','#6f8791','#26222a',3)+C(-70,20,9,'#26222a')+'</g>'
a+=T(130,346,'FOR PANS',LG,38,'#26222a','middle',3)+L(130,370,['Passed once by','the Harbourmaster.','Rinse, if you are rich.'],OI,16.5,18.5,'#26222a','middle')
tin('k6',W,H,'#d8cfae',a,lid=1)
render()
o=lambda **k:dict(dict(gap=2.5,paper=.008,wave=.01,lift=1.5),**k)
lay('tins','tar1',[('k1',2.55,3.2,3.3,0,o()),('k2',5.75,3.05,2.15,0,o()),('k3',3.35,7.55,4.5,0,o()),('k4',9.75,8.0,3.5,0,o()),('k5',9.55,3.45,3.05,0,o()),('k6',12.75,4.5,2.7,0,o())])
