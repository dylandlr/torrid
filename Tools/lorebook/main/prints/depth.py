# depth chart: the big ones to one scale, the small ones at life size
from lib import *
class MP:
    def __init__(s,p): s.p=p
    def contains_point(s,q):
        x,y=q;r=False;p=s.p
        for i in range(len(p)):
            (a,b),(c_,d)=p[i-1],p[i]
            if (b>y)!=(d>y) and x<(c_-a)*(y-b)/(d-b)+a: r=not r
        return r
Z='zilla-slab-b';OI='old-standard-tt-i';OS='old-standard-tt';OB='old-standard-tt-b';LG='league-gothic'
R=random.Random(11);c='#e6dfc8';bg='#12282e';mid='#2d5058';rose='#e5788a';yel='#f0b73c'
W,H=1420,930
def P(d,w=1.4,f='none',k=c,ex=''): return f'<path d="{d}" fill="{f}" stroke="{k}" stroke-width="{w}" stroke-linejoin="round" stroke-linecap="round" {ex}/>'
def E(x,y,a,b=None,w=1.2,f='none',k=c,ex=''): return f'<ellipse cx="{x:.1f}" cy="{y:.1f}" rx="{a}" ry="{b or a}" fill="{f}" stroke="{k}" stroke-width="{w}" {ex}/>'
def sm(p): # smooth closed curve
    n=len(p);d=f'M{p[0][0]:.1f} {p[0][1]:.1f}'
    for i in range(n):
        a,b,e,g=p[i-1],p[i],p[(i+1)%n],p[(i+2)%n];d+=f'C{b[0]+(e[0]-a[0])/6:.1f} {b[1]+(e[1]-a[1])/6:.1f} {e[0]-(g[0]-b[0])/6:.1f} {e[1]-(g[1]-b[1])/6:.1f} {e[0]:.1f} {e[1]:.1f}'
    return d+'Z'
def stip(fn,n,bx,k=c,s=(.5,1.1)): # dots where fn(x,y)>random
    o=''
    for _ in range(n):
        x,y=R.uniform(bx[0],bx[2]),R.uniform(bx[1],bx[3]);v=fn(x,y)
        if v>R.random(): o+=f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{R.uniform(*s):.2f}" fill="{k}"/>'
    return o
def lab(x,y,n,s,a='start',k=c): return T(x,y,n,OB,20,k,a)+T(x,y+18,s,OI,15.5,k,a)
b=f'<rect width="{W}" height="{H}" fill="{bg}"/><rect x="16" y="16" width="{W-32}" height="{H-32}" fill="none" stroke="{c}" stroke-width="2"/>'
b+=T(40,72,'WHAT IS IN THE BLACK WATER',LG,48,c,'start',2)+T(W-40,58,'Harbour Office, Ten Rings',OB,18,c,'end')+T(W-40,79,'for plank hands and their partners',OI,17,c,'end')
b+=P(f'M40 94H{W-40}',1.2)
# ---- A: one scale, 21.6 px a metre
S=21.6;x0=62;g0=392
b+=T(40,122,'The big ones, all to one scale',OB,19,c)+P(f'M{W-40-10*S} 116h{10*S}M{W-40-10*S} 111v10M{W-40} 111v10',1.2)+T(W-40-5*S,138,'ten metres',OI,15.5,c,'middle')
# harbourmaster, 60 m, thick as a tram (2.6 m)
L0,L1=x0,x0+60*S;up=[];dn=[]
for i in range(61):
    t=i/60;x=L0+t*(L1-L0);r=1.35*S*(min(1,(t*14)**.5) if t<.07 else 1)*(1 if t<.72 else max(.10,1-((t-.72)/.28)**1.6*.9))*(1+.045*math.sin(i*1.9))
    y=342+9*math.sin(t*7.5)+4*math.sin(t*17);up.append((x,y-r));dn.append((x,y+r))
body=sm(up+dn[::-1]);b+=f'<clipPath id="hm"><path d="{body}"/></clipPath>'+P(body,1.8,mid)
g=''
for i in range(230):
    t=(i+.5)/230;x=L0+t*(L1-L0);k=min(59,int(t*60));u,v=up[k][1],dn[k][1];h=v-u
    g+=P(f'M{x:.1f} {u-2:.1f}q{5} {h*.5:.1f} 0 {h+4:.1f}',.7,ex=f'opacity="{.35+.3*(i%3==0)}"')
def shade(x,y):
    k=int(min(59,max(0,(x-L0)/(L1-L0)*60)));u,v=up[k][1],dn[k][1];q=(y-u)/(v-u+1e-3);return .9*max(0,1-q*2.1) if 0<q<1 else 0
g+=stip(shade,5200,(L0,300,L1,392))
for _ in range(330): # mussels
    x=R.uniform(L0+60,L1-120);k=int((x-L0)/(L1-L0)*60);u,v=up[k][1],dn[k][1];y=u+(v-u)*abs(R.gauss(0,.33));a=R.uniform(0,180);g+=f'<ellipse cx="{x:.1f}" cy="{y:.1f}" rx="{R.uniform(2.6,4.6):.1f}" ry="1.8" transform="rotate({a:.0f} {x:.1f} {y:.1f})" fill="{bg}" stroke="{c}" stroke-width=".7"/>'
b+=f'<g clip-path="url(#hm)">{g}</g>'+P(body,1.8)
b+=E(L0+13,342+2,9,21,1.8,'#050d10')+E(L0+13,344,6,16,.8)
b+=P(f'M40 {g0}H{W-40}',1.2)+''.join(P(f'M{x} {g0}l-7 8',.7) for x in range(52,W-40,9))
b+=lab(x0+300,g0+34,'The Harbourmaster','sixty metres. Mouth, two metres. It has held the post for 112 years.')
# black water band & steps, right top
def man(x,y,h): # small standing figure
    q=h/38;return f'<g transform="translate({x} {y}) scale({q})"><circle cx="0" cy="-35" r="3.4" fill="{c}"/><path d="M-5 -30h10l2 14h-3l1 16h-4l-1 -13l-1 13h-4l1 -16h-3z" fill="{c}"/></g>'
b+=man(L0+70*1.0+30,297,1.72*S) if 0 else ''
# tram for size
tx,ty=900,262;b+=f'<rect x="{tx}" y="{ty-2.9*S}" width="{9*S}" height="{2.4*S}" rx="6" fill="{bg}" stroke="{c}" stroke-width="1.6"/>'+P(f'M{tx-5} {ty-2.9*S}h{9*S+10}',4)+''.join(f'<rect x="{tx+9+i*23}" y="{ty-2.45*S}" width="17" height="20" fill="{yel if 0 else c}" opacity=".85"/>' for i in range(8))+''.join(E(tx+q,ty-6,7,None,1.6,bg) for q in(34,54,140,160))+P(f'M{tx-20} {ty+1}h{9*S+40}',1.2)+lab(tx+9*S+22,ty-22,'a tram','for size')
b+=man(1190,263,1.72*S)+P('M1176 263h28',1.2)+lab(1212,241,'a man','also for size')
# front room 7 m
fx,fy=80,262;b+=P(f'M{fx-24} {fy}H{fx+7*S+30}',1.2)+P(f'M{fx} {fy}q8 -52 60 -60q44 -7 80 8q14 12 11 52z',1.6,mid)
b+=stip(lambda x,y:.5 if 0 else .28,240,(fx+16,fy-40,fx+140,fy-4))
for i in range(2):
    for j in range(2): b+=f'<rect x="{fx+46+j*30}" y="{fy-51+i*21}" width="24" height="17" fill="{yel}"/>'+P(f'M{fx+58+j*30} {fy-51+i*21}v17M{fx+46+j*30} {fy-42.5+i*21}h24',1,k='#7a5512')
b+=P(f'M{fx+40} {fy-5}q34 5 68 0',2.2)+lab(fx+7*S+16,fy-24,'The Front Room','seven metres, four windows. Wait.')
# bailiff 2m
bx,by=500,262;b+=P(f'M{bx-30} {by}h{2*S+60}',1.2)+P(f'M{bx} {by-5}q2 -15 {S} -16q{S-2} 1 {S} 16z',1.6,mid)+''.join(P(f'M{bx+4+i*6} {by-6}l-3 7',1.1) for i in range(7))+''.join(P(f'M{bx+6+i*7.4} {by-6}q-1 -9 2 -13',.9) for i in range(5))+lab(bx+2*S+18,by-24,'The Bailiff','two metres, fourteen legs. Throw the ball.')
# queue fish line 30 m as chain
qy=170;b+=''.join(f'<ellipse cx="{x0+640+i*2.6:.1f}" cy="{qy+3*math.sin(i/14):.1f}" rx="1.5" ry=".9" fill="{c}"/>' for i in range(250))+P(f'M{x0+640} {qy-9}v18M{x0+640+650} {qy-9}v18',1)
b+=lab(x0+626,qy-3,'A line of Queue Fish','thirty metres, about 250','end')
# ---- B: life size (100 px = 1 inch)
b+=P(f'M40 470H{W-40}',1.2)+T(40,498,'The small ones, at the size they are',OB,19,c)+T(W-40,498,'Lay your hand on the page.',OI,17,c,'end')
I=100
# queue fish, 7 in
def fish(x,y,l,h,k=1):
    p=[(x,y+2),(x+l*.10,y-h*.34),(x+l*.30,y-h*.5),(x+l*.6,y-h*.36),(x+l*.84,y-h*.1),(x+l*.9,y),(x+l*.84,y+h*.1),(x+l*.6,y+h*.36),(x+l*.3,y+h*.5),(x+l*.1,y+h*.36)]
    o=P(f'M{x+l*.87} {y-3}L{x+l} {y-h*.42}q-14 {h*.42} 0 {h*.84}L{x+l*.87} {y+3}z',1.3,mid)+P(f'M{x+l*.3} {y-h*.48}Q{x+l*.42} {y-h*.98} {x+l*.62} {y-h*.36}z',1.2,mid)+P(sm(p),1.7,mid)
    o+=''.join(P(f'M{x+l*(.2+i*.035):.1f} {y-h*.40*(1-i*.042):.1f}q9 {h*.4:.1f} 0 {h*.8*(1-i*.042):.1f}',.8,ex='opacity=".7"') for i in range(17))
    MF=MP(p);f=lambda X,Y:.8*max(0,(y-Y)/(h*.5))**1.5 if MF.contains_point((X,Y)) else 0
    return o+stip(f,1500,(x,y-h*.5,x+l*.86,y+h*.5))+E(x+l*.075,y-h*.12,5,None,1.4,bg)+P(f'M{x-2} {y+4}q18 9 34 5',1.5)+''.join(P(f'M{x+3+i*6} {y+6+min(i,3)}l3 5l3 -5',.9) for i in range(5))
b+=fish(70,590,690,120)+P('M764 590h30',1.2,ex='stroke-dasharray="3 5"')+lab(80,680,'Queue Fish','a hand. It holds the tail of the next one.')
# widow lantern 3 in
x,y=498,790
b+=E(x,y,96,74,1.8,mid)+P(f'M{x+92} {y-14}l62 -28q-12 42 0 84l-62 -28z',1.4,mid)+''.join(P(f'M{x+100+i*12} {y-17-i*5}q-5 {17+i*5} 0 {34+i*10}',.8) for i in range(4))+stip(lambda X,Y:max(0,.8-math.hypot(X-x+10,(Y-y-70)*1.1)/110) if ((X-x)/94)**2+((Y-y)/72)**2<1 else 0,1500,(x-96,y-74,x+96,y+74))
b+=P(f'M{x-94} {y+8}q34 30 62 6',2)+''.join(P(f'M{x-84+i*9} {y+15+min(i,3)*3-max(0,i-3)*2}l3 -9',1.1) for i in range(6))+P(f'M{x-18} {y+70}q-6 -30 16 -44q22 -10 34 12q8 24 -12 34z',1.5,'#3d666c')+E(x+8,y+46,15,9,2.6,'none',rose)
b+=P(f'M{x-34} {y-68}q-34 -46 -84 -30',2)+f'<circle cx="{x-122}" cy="{y-96}" r="30" fill="{rose}" opacity=".18"/><circle cx="{x-122}" cy="{y-96}" r="19" fill="{rose}" opacity=".3"/>'+E(x-122,y-96,11,None,1.4,rose)
b+=lab(x+20,y+100,'Widow Lantern','a finger. It repeats one knock, once.','middle')
# darner, worm 2.4in with thread
b+=P('M80 770c30 -30 52 28 86 4s44 -44 74 -20s34 10 46 2',6.5,k=c)+P('M80 770c30 -30 52 28 86 4s44 -44 74 -20s34 10 46 2',4,k=mid)+P('M80 770c30 -30 52 28 86 4s44 -44 74 -20s34 10 46 2',4,k=c,ex='stroke-dasharray="1 4" opacity=".7"')+P('M80 770c-16 14 -12 40 6 38s14 -30 -4 -30',1.3,k='#d2503c')+lab(76,845,'Darner','a thumb. Out by the','start')+T(76,881,'second evening.',OI,15.5,c)
# mason shrimp 1in
x,y=752,752
b+=P(f'M{x-50} {y}q8 -26 40 -26q36 0 56 26q8 14 2 26q-16 -10 -34 -10q-40 4 -64 -16z',1.6,mid)+''.join(P(f'M{x-18+i*13} {y-25+i*3}q-6 16 0 {30-i}',1) for i in range(5))+''.join(P(f'M{x-30+i*11} {y+14}l-5 14l5 4',1.1) for i in range(6))+E(x-37,y-9,2.6,None,1,c)+P(f'M{x-50} {y-2}q-24 -10 -40 4M{x-50} {y}q-20 0 -30 14M{x-44} {y+10}l-16 10l6 6',1.1)+P(f'M{x+46} {y+26}l14 10l-22 0z',1.2,mid)
b+=lab(x-6,y+70,'Mason Shrimp','the end of a finger','middle')+T(x-6,y+106,'Do not wash the wall.',OI,15.5,c,'middle')
# understudy lentil .2in
x,y=894,744;b+=E(x,y,10,8,1.3,c,bg)+P(f'M{x-6} {y-5}v10M{x-2} {y-7}v14M{x+2} {y-7}v14M{x+6} {y-5}v10',.8,k=bg)+''.join(P(f'M{x-6+i*4} {y+7}l-2 4',.9) for i in range(4))+E(x,y,34,34,1,ex='stroke-dasharray="2 4"')+lab(x,y+78,'Understudy','a lentil','middle')
# bell ray: runs off the right
x,y=1190,670
p=[(x-250,y),(x-212,y-26),(x-120,y-50),(x-10,y-96),(x+100,y-142),(x+200,y-164),(x+330,y-150),(x+360,y),(x+330,y+150),(x+200,y+164),(x+100,y+142),(x-10,y+96),(x-120,y+50),(x-212,y+26)]
MQ=MP(p)
b+='<clipPath id="fr"><rect x="17" y="17" width="1386" height="896"/></clipPath><g clip-path="url(#fr)">'+P(sm(p),2,mid)
inside=lambda X,Y:1-(((X-x-60)/330)**2+((Y-y-8)/150)**2)
b+=stip(lambda X,Y:(.62*(1-min(1,abs(Y-y)/(20+max(0,X-x+250)*.36)))**.0*(abs(Y-y)/(20+max(0,X-x+250)*.40))**2.2 if MQ.contains_point((X,Y)) else 0),7000,(x-250,y-164,x+214,y+164))
for i in range(17):
    a=i/16;X=x-150+a*380;h=(10+(X-x+250)*.335)*.93
    for q in(-1,1): b+=P(f'M{X:.0f} {y+q*9}q{14+a*8:.0f} {q*h*.5:.0f} {34+a*20:.0f} {q*h:.0f}',.9,ex='opacity=".6"')
b+=P(f'M{x-170} {y}q190 -20 420 -8M{x-170} {y}q190 20 420 8',1.5)
for q in(-1,1): b+=E(x-196,y+q*13,6,4,1.4,bg)+P(f'M{x-206} {y+q*20}q12 {q*7} 22 {q*1}',1.1)+''.join(P(f'M{x-140+i*9} {y+q*(13+i)}q5 {q*6} 1 {q*12}',1.2) for i in range(5))
for i in range(3): b+=E(x+110,y,26+i*15,17+i*10,1,ex='stroke-dasharray="3 5"')
b+='</g>'+lab(W-40,y+186,'Bell Ray','a roof slate. The rest of it would not fit.','end')
b+=f'<rect x="16" y="16" width="{W-32}" height="{H-32}" fill="none" stroke="{c}" stroke-width="2"/>'
b+=T(1370,894,'Tellers are as long as a forearm and are not shown. If you are close enough to compare, count.',OI,15.5,rose,'end')
sheet('depth0',W,H,f'<svg width="{W}" height="{H}">{b}</svg>');render()
lay('depth','salt3',[('depth0',7.5,5,14.2,.0,dict(fold=(('v',.5),('v',.25),('v',.75),('h',.5))))])
