# war-office survey: hills hachured from a height field, the river dry, the sea gone back
from lib import *
from PIL import ImageDraw
OS='old-standard-tt';OI='old-standard-tt-i';OB='old-standard-tt-b';HD='caveat-brush'
W,H=1420,940;PAP='#e9dfc3';BR='#6b4a2c';K='#231c18';BL='#54808c';RED='#b0301f'
R=random.Random(3);rg=np.random.default_rng(21)
def P(d,c=K,w=1.2,f='none',ex=''): return f'<path d="{d}" fill="{f}" stroke="{c}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round" {ex}/>'
def smo(p,cl=False):
    n=len(p);g=(lambda i:p[i%n]) if cl else (lambda i:p[max(0,min(n-1,i))]);d=f'M{p[0][0]:.1f} {p[0][1]:.1f}'
    for i in range(n if cl else n-1):
        a,b,c,e=g(i-1),g(i),g(i+1),g(i+2);d+=f'C{b[0]+(c[0]-a[0])/6:.1f} {b[1]+(c[1]-a[1])/6:.1f} {c[0]-(e[0]-b[0])/6:.1f} {c[1]-(e[1]-b[1])/6:.1f} {c[0]:.1f} {c[1]:.1f}'
    return d
# scale: 4.5 px a kilometre
KM=4.5
river=[(214,802),(262,742),(300,690),(372,650),(420,596),(500,580),(566,540),(640,532),(700,496),(760,506),(822,476),(880,432),(906,384),(900,344)]
tr=[[(330,836),(330,780),(306,724),(300,690)],[(118,664),(190,672),(250,676),(300,690)],[(470,760),(452,690),(430,640),(420,596)]]
# height field: ridges in the south-west, valleys cut by the river
Y,X=np.mgrid[0:H,0:W].astype(np.float32)
z=np.zeros((H,W),np.float32)
for s,a in((95,1.),(46,.55),(22,.26)): n=G(rg.normal(size=(H,W)).astype(np.float32),s);z+=a*(1-np.abs(n/n.std())*.62)
fall=np.clip((520-(X*.86-(Y-560)*1.0))/420,0,1)**1.1
z=z*fall
im=Image.new('L',(W,H),255);dr=ImageDraw.Draw(im)
def dense(p,k=12):
    o=[]
    for i in range(len(p)-1):
        a,b,c,e=[p[max(0,min(len(p)-1,j))] for j in(i-1,i,i+1,i+2)]
        for t in np.linspace(0,1,k,endpoint=False): o.append(tuple(.5*((2*b[q])+(-a[q]+c[q])*t+(2*a[q]-5*b[q]+4*c[q]-e[q])*t*t+(-a[q]+3*b[q]-3*c[q]+e[q])*t**3) for q in(0,1)))
    return o+[p[-1]]
for l in [river]+tr: dr.line(dense(l),fill=0,width=4)
from scipy.ndimage import distance_transform_edt as edt
dist=edt(np.asarray(im)>0);z=z*np.clip(dist/70,0,1)**.7;z=G(z,5)
gy,gx=np.gradient(z);sl=np.hypot(gx,gy);sl/=np.percentile(sl[fall>.2],96)
b=f'<rect width="{W}" height="{H}" fill="{PAP}"/>'
# sea and sea bed, north
c0=[(20,300),(110,292),(190,306),(290,276),(380,290),(470,262),(560,272),(650,250),(740,262),(820,268),(862,286),(930,262),(1020,268),(1110,244),(1200,256),(1300,232),(1402,244)]
c1=[(x,y-11*KM-22-R.uniform(-9,9)-(12 if i%3 else 0)) for i,(x,y) in enumerate(c0)]
b+=P(smo(c0)+'L1402 18L18 18Z','none',0,'#dfd0a8')+P(smo(c1)+'L1402 18L18 18Z','none',0,'#b9cbc6')
for k in range(1,7): b+=P(smo([(x+k*2,y-k*7-k*k*.6) for x,y in c1]),BL,1.1-k*.1)
b+=P(smo(c1),BL,1.8)+P(smo(c0),BR,1.3,ex='stroke-dasharray="7 4"')
for _ in range(1500):
    x=R.uniform(20,1400);i=min(range(len(c0)),key=lambda j:abs(c0[j][0]-x));y=R.uniform(c1[i][1]+6,c0[i][1]-4);b+=f'<circle cx="{x:.0f}" cy="{y:.0f}" r=".75" fill="{BR}" opacity=".7"/>'
# black water creeping up the old channels
for p in([(900,344),(904,304),(895,262),(908,226),(901,190),(914,146)],[(895,262),(872,236),(862,204)],[(908,226),(938,208),(950,178)]): b+=P(smo(p),'#120f12',5)
# hachures
h=''
for y in range(330,H-20,6):
    for x in range(20,W-20,6):
        X0=x+R.uniform(-3,3);Y0=y+R.uniform(-3,3);s=sl[int(Y0),int(X0)]
        if s<.12 or R.random()>.35+s: continue
        L_=5+7*min(1,s);px,py=X0,Y0;q=[(px,py)]
        for _ in range(3):
            i,j=min(H-1,max(0,int(py))),min(W-1,max(0,int(px)));g=math.hypot(gx[i,j],gy[i,j])+1e-6;px-=gx[i,j]/g*L_/3;py-=gy[i,j]/g*L_/3;q.append((px,py))
        h+=f'<path d="{pth(q)}" stroke-width="{.5+1.5*min(1,s)**1.3:.2f}"/>'
b+=f'<g stroke="{BR}" fill="none" stroke-linecap="round" opacity=".8">{h}</g>'
# river: bed, dry
for l in tr: b+=P(smo(l),PAP,5)+P(smo(l),BL,1.1,ex='stroke-dasharray="6 4"')
b+=P(smo(river),BR,8.5)+P(smo(river),PAP,6.3)+P(smo(river),BL,1.2,ex='stroke-dasharray="9 6"')
# Vey: 6,400 sq km = 80 by 80 km, walled
cx,cy=900,500;RV=45*KM # 6,400 sq km is a circle 45 km in radius, as on the city map
wall=[(cx+RV*math.cos(a*math.pi/12),cy+RV*math.sin(a*math.pi/12)) for a in range(24)]
wd=smo(wall,True)+'Z';b+=f'<clipPath id="v"><path d="{wd}"/></clipPath>'+P(wd,'none',0,'#d8b9a0')
s_='';
for a in range(0,360,9):
    r=math.radians(a);s_+=P(f'M{cx} {cy}L{cx+240*math.cos(r):.0f} {cy+240*math.sin(r):.0f}',PAP,1.5 if a%45 else 4)
for r in range(16,240,15): s_+=f'<ellipse cx="{cx}" cy="{cy}" rx="{r}" ry="{r}" fill="none" stroke="{PAP}" stroke-width="{1.6 if r%4 else 3}"/>'
b+=f'<g clip-path="url(#v)">'+s_+P(smo(river),PAP,9)+P(smo(river),BL,1.2,ex='stroke-dasharray="9 6"')+'</g>'+P(wd,K,5)+P(wd,PAP,1.6,ex='stroke-dasharray="2 7"')
b+=P(smo([(900,344),(904,320),(902,290)]),'#120f12',5)
# canals and railway
b+=''.join(P(smo(l),BL,2.6,ex='stroke-dasharray="1 5"') for l in([(762,648),(724,690),(744,744),(700,800)],[(1100,536),(1170,560),(1250,540),(1340,566)],[(566,540),(556,470),(606,428),(708,436)]))
rail=[(930,701),(936,760),(900,826),(960,880),(1100,890),(1250,872),(1400,884)];b+=P(smo(rail),K,3.4)+P(smo(rail),PAP,1.6,ex='stroke-dasharray="7 7"')
# ridge of salt between city and water: 8 km by half a kilometre
b+=P('M1004 262q18 -9 36 0','#fffdf4',6)+P('M1002 267q18 -9 40 0',BR,1)
def hal(x,y,t,f,s,c=K,a='start',sp=0,rot=0): return T(x,y,t,f,s,c,a,sp,ex=f'stroke="{PAP}" stroke-width="{4.5 if s>13 else 3.5}" paint-order="stroke" stroke-linejoin="round"'+(f' transform="rotate({rot} {x} {y})"' if rot else ''))
def town(x,y,n,s='',dx=12,a='start',blue=1):
    o=f'<circle cx="{x}" cy="{y}" r="6" fill="{PAP}" stroke="{K}" stroke-width="2"/><circle cx="{x}" cy="{y}" r="2.2" fill="{K}"/>'+hal(x+dx,y+3,n,OB,18,a=a)
    return o+(hal(x+dx,y+20,s,OI,14.5,a=a) if s else '')
def well(x,y): return f'<circle cx="{x}" cy="{y}" r="5" fill="{BL}" stroke="{PAP}" stroke-width="1.5"/>'+P(f'M{x-8} {y-8}l16 16m0 -16l-16 16',RED,2.2)
b+=town(262,742,'Sarn Cross','well froze over, August',14)+town(118,664,'Ladder','warm floors, one school',14)[0:]+hal(200,822,'Headwater',OI,16,'#2f5561','end')+town(330,836,'Upper Sarn','',14)+town(470,760,'Thornhope','',14)
for x,y in((236,776),(284,716),(150,642),(352,858),(306,850),(496,738),(448,786),(214,826),(170,700),(404,664),(326,672),(92,690)): b+=well(x,y)
b+=hal(140,560,'THE SARN HILLS',OB,25,sp=6,rot=0)+hal(142,582,'taken from the Sarn League',OI,16)
b+=hal(cx,cy+72,'VEY',OB,46,a='middle',sp=16)+hal(cx,cy+98,'6,400 square kilometres, walled',OI,16.5,a='middle')
b+=f'<circle cx="{cx}" cy="{cy}" r="7" fill="{K}" stroke="{PAP}" stroke-width="2"/>'+hal(cx+13,cy+5,'the great clock',OI,15)+f'<circle cx="{cx+180}" cy="{cy-24}" r="4" fill="{K}"/>'+hal(cx+172,cy-19,'Lampwick St.',OI,13.5,a='end')
b+=hal(1100,66,'THE SEA',OB,38,'#2f5561','middle',14)+hal(1100,90,'as it stood last year',OI,16.5,'#2f5561','middle')
b+=hal(330,262,'shore in the year of the last rain',OI,15.5,BR,rot=-3)+hal(1096,218,'bed of the sea, hard and flat, eleven kilometres',OI,15.5,BR,rot=-4)
b+=hal(924,136,'black water',OI,16)+hal(1002,250,'Salt ridge',OI,15)
b+=f'<circle cx="900" cy="344" r="5" fill="{K}" stroke="{PAP}" stroke-width="1.6"/>'+hal(888,349,'Ten Rings',OB,16,a='end')
b+=hal(576,526,'THE RIVER',OB,19,'#2f5561',sp=2,rot=-13)+hal(596,564,'no water in it',OI,16,'#2f5561',rot=-12)
b+=f'<rect x="561" y="534" width="10" height="10" fill="{K}"/>'+hal(552,522,'Quay Twelve',OB,15,a='end')+hal(690,776,'canals, dry',OI,15.5,'#2f5561',a='end')+hal(1130,914,'to the coal, worked out',OI,15.5)
# title block
b+=f'<rect x="1010" y="566" width="0" height="0"/>'
tx=1396
b+=hal(tx,772,'THE RIVER AND THE SEA',OB,31,a='end',sp=1)+hal(tx,796,'Vey to the Headwater, from the last survey but one',OI,17.5,a='end')+hal(tx,816,'War Office, for officers only',OI,17.5,a='end')
b+=P(f'M{tx-40*KM} 844h{40*KM}M{tx-40*KM} 839v10M{tx-20*KM} 839v10M{tx} 839v10',K,1.5)+P(f'M{tx-20*KM} 844h{20*KM}',K,5)+hal(tx-40*KM,866,'0',OS,14,a='middle')+hal(tx-20*KM,866,'20',OS,14,a='middle')+hal(tx,866,'40 km',OS,14,a='end')
b+='<g transform="translate(66 88)">'+P('M0 44V-40M-28 6H28',K,1.4)+P('M0 -44L9 -8L0 -16L-9 -8Z',K,1,K)+T(0,-50,'N',OB,20,K,'middle')+'</g>'
b+=f'<g transform="translate(34 896)"><rect x="-10" y="-22" width="196" height="34" fill="#e9dfc3"/>'+f'<circle cx="8" cy="-5" r="5" fill="{BL}"/>'+P('M0 -13l16 16m0 -16l-16 16',RED,2.2)+hal(26,0,'a well, dosed by us',OI,15)+'</g>'
# red pencil
def rp(d,w=3): return P(d,RED,w,ex='opacity=".85"')
def rt(x,y,t,s=25,rot=-4): return f'<text x="{x}" y="{y}" font-family="{HD}" font-size="{s}" fill="{RED}" opacity=".9" transform="rotate({rot} {x} {y})">{t}</text>'
b+=rp('M214 752q-6 -34 44 -40q56 -2 50 30q-6 34 -54 32q-40 -4 -40 -28')+rp('M340 716Q420 700 470 708')+rt(478,716,'ice in August. WHY?',26,-3)
b+=rp('M60 640q10 -26 74 -18q54 8 44 40q-20 26 -76 20')+rt(40,474,'they warm the school with a FISH',26,-3)+rp('M96 484Q70 560 100 612M88 600l12 14l10 -16')
b+=rp('M366 206l10 -34m0 0l-11 7m11 -7l7 11')+rt(392,196,'went out with the tide, did not come back in',24,-2)
b+=rp('M588 628Q556 632 548 578M540 592l8 -16l12 12')+rt(596,640,'we won this',30,-5)
b+=f'<rect x="18" y="18" width="{W-36}" height="{H-36}" fill="none" stroke="{K}" stroke-width="1.6"/><rect x="11" y="11" width="{W-22}" height="{H-22}" fill="none" stroke="{K}" stroke-width="4"/>'
sheet('rm0',W,H,f'<svg width="{W}" height="{H}">{b}</svg>');render()
lay('rivermap','tar1',[('rm0',7.5,5,14.1,.0,dict(ink=.03,fold=(('v',.5),('v',.25),('v',.75),('h',.5))))])
