import math,random
B='/home/user/lorebook/book/fonts/'
FN={'gothic':'league-gothic-latin-400-normal','alfa':'alfa-slab-one-latin-400-normal','lime':'limelight-latin-400-normal','unna':'unna-latin-700-normal','unnai':'unna-latin-400-italic','abril':'abril-fatface-latin-400-normal','oss':'old-standard-tt-latin-400-normal','ossb':'old-standard-tt-latin-700-normal','ossi':'old-standard-tt-latin-400-italic','sanc':'sancreek-latin-400-normal','rye':'rye-latin-400-normal','rozha':'rozha-one-latin-400-normal','bev':'bevan-latin-400-normal','cond':'stint-ultra-condensed-latin-400-normal','zil':'zilla-slab-latin-700-normal','sixc':'six-caps-latin-400-normal','hand':'caveat-brush-latin-400-normal','holt':'holtwood-one-sc-latin-400-normal','big':'big-shoulders-display-latin-700-normal'}
CSS=''.join(f"@font-face{{font-family:'{k}';src:url('file://{B}{v}.woff2')}}" for k,v in FN.items())+'body{margin:0}svg{display:block}'
def d(p,c=True): return 'M'+'L'.join(f'{x:.1f} {y:.1f}' for x,y in p)+('Z' if c else '')
def T(x,y,t,f,s,c,a='middle',sp=0,w=None,ex=''):
    fit=f' textLength="{w}" lengthAdjust="spacingAndGlyphs"' if w else ''
    return f'<text x="{x}" y="{y}" font-family="{f}" font-size="{s}" fill="{c}" text-anchor="{a}" letter-spacing="{sp}"{fit} {ex}>{t}</text>'
def out(n,W,H,bg,b): open(n+'.html','w').write(f'<meta charset=utf8><style>{CSS}body{{background:{bg}}}</style><svg viewBox="0 0 {W} {H}" width="{W}" height="{H}"><rect width="{W}" height="{H}" fill="{bg}"/>{b}</svg>')
R=random.Random(4)
# ================= 1. Water Office
K='#1b1613';PP='#efe6d0';V='#d8482b'
b=''
# the pipe: out of the pan lid, over and down
b+=f'<path d="M-40 236H300q64 0 64 58v44" fill="none" stroke="{K}" stroke-width="50"/><rect x="326" y="318" width="76" height="26" fill="{K}"/><rect x="60" y="200" width="20" height="72" fill="{K}"/><rect x="214" y="200" width="20" height="72" fill="{K}"/>'
# the drop, with a fire in it
b+=f'<path d="M364 372C388 470 520 574 520 716A156 156 0 0 1 208 716C208 574 340 470 364 372Z" fill="{PP}"/>'
b+=f'<path d="M352 520C366 590 462 640 456 744C452 812 408 842 364 842C312 842 270 806 270 748C270 700 300 676 306 634C326 650 332 664 334 684C352 640 360 590 352 520Z" fill="{V}"/><path d="M366 676C372 722 410 740 408 782C406 816 386 832 364 832C338 832 320 812 322 786C324 758 344 750 348 728C356 736 360 744 360 754C368 732 370 706 366 676Z" fill="{PP}"/>'
# the street, black, every window dark but one
x=-10;top=''
while x<730:
    w=R.choice([54,62,70,78]);h=R.randint(56,128);y=1000-150-h
    if 190<x+w and x<540: y=1000-150-min(h,46)
    b+=f'<path d="M{x} 1000V{y}l{w/2} {-w*.34:.0f}l{w/2} {w*.34:.0f}V1000Z" fill="{K}"/><rect x="{x+w*.66:.0f}" y="{y-w*.32:.0f}" width="10" height="30" fill="{K}"/>'
    for q in range(int((850-y-10)/26)+0):
        for k in range(2): b+=f'<rect x="{x+12+k*(w-34):.0f}" y="{y+12+q*26}" width="11" height="15" fill="{V}"/>'
    x+=w
b+=f'<rect y="846" width="720" height="160" fill="{K}"/>'
b+=T(360,158,'CLEAN WATER','gothic',150,K,w=664)+T(690,470,'STARTS','gothic',0,K)
b+=T(360,962-40,'STARTS FIRES','gothic',98,PP,w=664)+T(360,961,'A still in the kitchen is a crime. Five silver for information.','zil',22,PP,w=664)+T(360,988,'WATER OFFICE','zil',17,'#d8482b',sp=6)
out('p1',720,1000,'#e08a3c' if 0 else V,b.replace(f'fill="{V}"','fill="#e0a02f"').replace('fill="#d8482b"','fill="#e0a02f"'))
# ================= 2. Cooper's Lock, seen from the top floor
G='#17383a';SAF='#e3a52e';RO='#c9523f';CR='#efe3c4';DK='#14201f'
b=''
cx,cy=360,470;S=(120,178)   # stage half size
def quad(f0,f1,side):
    A=lambda f:(360+(S[0]-360)*f*0,0)
    return 0
def P(u,v,t): # t 0 at the stage, 1 at the top edge. u,v in -1..1 along the rectangle
    e=t**1.55;w=S[0]+(372-S[0])*e;h=S[1]+(520-S[1])*e;return (cx+u*w,cy+v*h)
b+=f'<rect width="720" height="1000" fill="{DK}"/>'
N=8
for side in range(4):
    for k in range(N):
        t0,t1=k/N,(k+1)/N
        f=lambda s,t:(P(-1,s,t),P(s,-1,t),P(1,s,t),P(s,1,t))[side]
        col=['#6d3a26','#5b2f21'][k%2] if side%2==0 else ['#4b271d','#3d2018'][k%2]
        b+=f'<path d="{d([f(-1,t0),f(1,t0),f(1,t1),f(-1,t1)])}" fill="{col}"/>'
        m=9 if side%2==0 else 6
        for q in range(m):
            s0=-1+2*(q+.24)/m;s1=-1+2*(q+.76)/m;a0,a1=t0+(t1-t0)*.2,t0+(t1-t0)*.78
            lit=R.random()<.74
            b+=f'<path d="{d([f(s0,a0),f(s1,a0),f(s1,a1),f(s0,a1)])}" fill="{SAF if lit else DK}"/>'
            if lit:
                g=f((s0+s1)/2,a0+.38*(a1-a0));r=(2.2+6.4*t0)
                b+=f'<ellipse cx="{g[0]:.1f}" cy="{g[1]:.1f}" rx="{r:.1f}" ry="{r:.1f}" fill="{DK}"/>'
b+=f'<rect x="{cx-S[0]}" y="{cy-S[1]}" width="{2*S[0]}" height="{2*S[1]}" fill="{CR}"/>'
for k in range(1,9): b+=f'<path d="M{cx-S[0]} {cy-S[1]+k*39.5}h{2*S[0]}" stroke="#cbb98e" stroke-width="2"/>'
# two hats tipped together: a kiss. wired eyebrows, rolling eyes, jaws on strings
def hat(x,y,r,c,c2,rot,fl):
    o=f'<g transform="translate({x} {y}) rotate({rot}) scale({fl} 1)"><circle cx="9" cy="16" r="{r}" fill="{DK}" opacity=".45"/><circle r="{r}" fill="{c}"/><circle r="{r-7}" fill="none" stroke="{DK}" stroke-width="3"/>'
    for k in range(30): a=k*math.pi/15;o+=f'<path d="M{(r-7)*math.cos(a):.1f} {(r-7)*math.sin(a):.1f}L{(r-18)*math.cos(a):.1f} {(r-18)*math.sin(a):.1f}" stroke="{DK}" stroke-width="2"/>'
    o+=f'<g stroke="{DK}" stroke-linecap="round"><path d="M-46 -52q22 -30 48 -10" stroke-width="9" fill="none"/><path d="M36 -60q20 -16 34 0" stroke-width="9" fill="none"/></g>'
    o+=f'<ellipse cx="-20" cy="-20" rx="25" ry="19" fill="{CR}" stroke="{DK}" stroke-width="5"/><circle cx="-7" cy="-17" r="10" fill="{DK}"/><ellipse cx="50" cy="-26" rx="17" ry="16" fill="{CR}" stroke="{DK}" stroke-width="5"/><circle cx="58" cy="-23" r="8.5" fill="{DK}"/>'
    o+=f'<path d="M26 -10q22 26 4 30q-14 2-16-6" fill="none" stroke="{DK}" stroke-width="6" stroke-linecap="round"/><circle cx="-34" cy="26" r="17" fill="{c2}"/>'
    o+=f'<path d="M34 46q20 -14 46 -2q-16 6-46 2z" fill="{DK}"/><path d="M34 47q24 26 48 -1q-20 6-48 1z" fill="{c2}" stroke="{DK}" stroke-width="4"/><path d="M20 {r-14}L30 52M-6 {r-10}L24 46" stroke="{DK}" stroke-width="2"/></g>'
    return o
b+=hat(268,452,116,SAF,RO,18,1)+hat(462,500,106,'#d77a63','#9c2f27',-14,-1)
# lettering on two boards let into the walls
b+=f'<rect x="26" y="30" width="668" height="172" fill="{CR}"/><rect x="36" y="40" width="648" height="152" fill="none" stroke="{DK}" stroke-width="4"/>'+T(360,98,'COOPER’S LOCK','rye',56,DK,w=606)+T(360,176,'THE WRONG HAT','alfa',74,'#b13a2b',w=616)
b+=f'<rect x="26" y="812" width="668" height="160" fill="{DK}"/><rect x="36" y="822" width="648" height="140" fill="none" stroke="{SAF}" stroke-width="3"/>'+T(360,868,'EVERY NIGHT AT LAMPS','alfa',36,SAF,w=600)+T(360,906,'Third and fourth floors, 3 coppers on the rent. Top floor free.','zil',21,CR,w=600)+T(360,940,'Crusts may be dropped on bad work.','zil',21,CR)
out('p2',720,1000,DK,b)
# ================= 3. The High Ward Swimming Club
AQ='#a9cfc9';NV='#1d3340';CO='#d9624a';WH='#f3ecd9'
b=f'<rect width="720" height="1000" fill="{AQ}"/>'
b+=''.join(f'<path d="M{x} 0V1000" stroke="#8dbab4" stroke-width="2"/>' for x in range(0,721,24))+''.join(f'<path d="M0 {y}H720" stroke="#8dbab4" stroke-width="2"/>' for y in range(4,1000,24))
for k in range(1,6):
    x=k*120;b+=f'<path d="M{x} 0V1000" stroke="{NV}" stroke-width="13"/>'
def swim(x,y,c,arm,s=1):
    o=f'<g transform="translate({x} {y}) scale({s})">'
    o+=f'<g transform="translate(13 15)" opacity=".26" fill="{NV}"><rect x="-22" y="-28" width="44" height="98"/><ellipse cy="-52" rx="15" ry="18"/></g>'
    o+=''.join(f'<rect x="{q}" y="{w}" width="8" height="15" fill="{NV}"/>' for q in(-30,22) for w in(-24,52))
    o+=f'<rect x="-22" y="-30" width="44" height="102" rx="4" fill="#b98a55" stroke="{NV}" stroke-width="3"/>'
    l=f'M-14 -26L-38 -56L-26 -98' if arm else f'M-14 -26L-42 -6L-39 38'
    r=f'M14 -26L42 -6L39 38' if arm else f'M14 -26L38 -56L26 -98'
    o+=f'<path d="{l}{r}" stroke="{WH}" stroke-width="12.5" fill="none" stroke-linecap="round" stroke-linejoin="round"/>'
    o+=f'<path d="M-9 56L-13 {128 if arm else 112}M9 56L13 {112 if arm else 128}" stroke="{WH}" stroke-width="14" stroke-linecap="round"/><path d="M-19 -32H19L15 20L18 62H1L0 50L-1 62H-18L-15 20Z" fill="{c}"/><path d="M-15.500 2H15.500M-15 16H15" stroke="{WH}" stroke-width="5"/><ellipse cy="-52" rx="14.500" ry="17.500" fill="{c}"/><path d="M-14 -47q14 9 28 0" stroke="{WH}" stroke-width="3.500" fill="none"/></g>'
    return o
for k,(y,c,a) in enumerate([(676,CO,0),(500,NV,1),(610,CO,1),(424,NV,0),(560,CO,0),(700,NV,1)]): b+=swim(60+k*120,y,c,a,1.02)
b+=f'<path d="M0 0H720V292H0Z" fill="{WH}"/><path d="M0 292H720" stroke="{NV}" stroke-width="13"/>'
b+=T(360,66,'THE HIGH WARD','lime',44,NV,w=560)+T(360,166,'SWIMMING','lime',112,CO,w=640)+T(360,258,'CLUB','lime',88,NV,sp=52,ex='dx="26"')
b+=f'<circle cx="92" cy="226" r="7" fill="{CO}"/><circle cx="628" cy="226" r="7" fill="{CO}"/>'
b+=f'<path d="M0 858H720V1000H0Z" fill="{NV}"/>'+T(360,906,'THURSDAYS AT THREE','lime',36,WH,w=560)+T(360,942,'Twelve silver a year. The waiting list is two years.','unnai',25,WH)+T(360,974,'Members are reminded to lift the head on every third stroke.','unnai',22,'#e9a793')
out('p3',720,1000,AQ,b)
# ================= 4. Orme's clock, a tradesman's engraved bill
I='#201a14'
b=f'<rect x="24" y="24" width="672" height="952" fill="none" stroke="{I}" stroke-width="7"/><rect x="37" y="37" width="646" height="926" fill="none" stroke="{I}" stroke-width="2"/>'
def H(x0,y0,x1,y1,gap,w=1,ang=0):
    s=''
    if ang==0:
        y=y0
        while y<y1: s+=f'M{x0} {y:.1f}H{x1}';y+=gap
    elif ang==90:
        x=x0
        while x<x1: s+=f'M{x:.1f} {y0}V{y1}';x+=gap
    else:
        x=x0-(y1-y0)
        while x<x1:
            a=max(x,x0);c=min(x+(y1-y0),x1)
            if c>a: s+=f'M{a:.1f} {y1-(a-x):.1f}L{c:.1f} {y1-(c-x):.1f}'
            x+=gap
    return f'<path d="{s}" stroke="{I}" stroke-width="{w}" fill="none"/>'
b+=T(360,96,'THE CLOCK THAT','abril',50,I,w=560)+T(360,176,'NEVER NEEDS','abril',80,I,w=606)+T(360,268,'WINDING','abril',106,I,w=606)
# cellar
x0,x1,y0,y1=92,628,300,792
b+=f'<rect x="{x0}" y="{y0}" width="{x1-x0}" height="{y1-y0}" fill="#efe4c3" stroke="{I}" stroke-width="3"/>'
for r in range(20):    # brick wall, darker to the sides
    yy=344+r*20
    if yy>716: break
    for k in range(-1,14):
        xx=x0+k*42+(21 if r%2 else 0);a,c=max(xx,x0),min(xx+42,x1)
        if c-a<6: continue
        m=((a+c)/2-360)/268;dens=6.5-4.2*abs(m)**1.3
        b+=H(a+2,yy+2,c-2,yy+18,dens,.95)
b+=f'<circle cx="360" cy="520" r="176" fill="#efe4c3"/>'+''.join(f'<path d="M{360+178*math.cos(a):.1f} {520+178*math.sin(a):.1f}L{360+(200+22*(k%2))*math.cos(a):.1f} {520+(200+22*(k%2))*math.sin(a):.1f}" stroke="#efe4c3" stroke-width="3"/>' for k in range(90) for a in [k*math.pi/45])
b+=f'<rect x="{x0}" y="{y0}" width="{x1-x0}" height="46" fill="#cdb98a" stroke="{I}" stroke-width="3"/>'+''.join(f'<path d="M{x0} {y0+6+k*6}q{120+k*14} {(-1)**k*7} {268} 0t268 0" stroke="{I}" stroke-width="1.1" fill="none"/>' for k in range(7))
b+=f'<path d="M{x0} 742q60 -14 130 -9t150 -16t150 13t106 -5V{y1}H{x0}Z" fill="#cdb98a" stroke="{I}" stroke-width="3"/>'+H(x0,752,x1,y1-2,5.5,1.3,45)+H(x0,768,x1,y1-2,5.5,1.1,0)
def post(x,ya,yb,w=30): return f'<rect x="{x-w/2}" y="{ya}" width="{w}" height="{yb-ya}" fill="#efe4c3" stroke="{I}" stroke-width="3"/>'+H(x+1,ya,x+w/2,yb,2.7,1.1,90)
b+=post(360,346,440)+post(360,598,728)+f'<path d="M322 346h76v12h-76zM318 716h84v16h-84z" fill="#efe4c3" stroke="{I}" stroke-width="3"/>'
b+=f'<g><path d="M262 440h196v158h-196z" fill="#b8c4b4" stroke="{I}" stroke-width="4"/><path d="M250 440l110-44l110 44z" fill="#cdb98a" stroke="{I}" stroke-width="4"/>'+H(400,444,456,596,3,1.1,90)+f'<circle cx="360" cy="520" r="66" fill="#f6efd8" stroke="{I}" stroke-width="5"/><circle cx="360" cy="520" r="57" fill="none" stroke="{I}" stroke-width="1.3"/>'
RN=['XII','I','II','III','IIII','V','VI','VII','VIII','IX','X','XI']
for k in range(12): a=k*math.pi/6;b+=f'<text transform="translate({360+47*math.sin(a):.1f} {520-47*math.cos(a):.1f}) rotate({k*30})" y="5" font-family="ossb" font-size="15" text-anchor="middle" fill="{I}">{RN[k]}</text>'
b+=f'<path d="M360 520L332 494M360 520L392 497" stroke="{I}" stroke-width="5" stroke-linecap="round"/><circle cx="360" cy="520" r="5" fill="{I}"/></g>'
b+=T(360,836,'Stand it in the cellar. The house does the rest.','ossi',29,I,w=560)+f'<path d="M92 854H628" stroke="{I}" stroke-width="2"/>'+T(360,900,'B. ORME, CLOCKMAKER, GLASS HILL','ossb',28,I,w=560)+T(360,944,'3 SILVER','abril',40,I,sp=5)
out('p4',720,1000,'#dcc78f',b)
# ================= 5. Sayer's umbrellas
VI='#4b3a73';PL='#e6dfd2';b=''
for r in range(9):
    for k in range(-1,6):
        x=k*150+(75 if r%2 else 0);y=70+r*112;b+=f'<path d="M{x} {y}l-14 52" stroke="#a79bb8" stroke-width="5"/><path d="M{x+44} {y-28}l-14 52" stroke="#a79bb8" stroke-width="5"/>'
b+=f'<g transform="translate(360 560)"><path d="M0 -250V214q0 52 48 52q42 0 42 -44" fill="none" stroke="{VI}" stroke-width="17" stroke-linecap="round"/><path d="M-300 26C-292 -140 -160 -232 0 -232S292 -140 300 26Q262 -18 226 26Q188 -22 150 26Q112 -24 75 26Q38 -24 0 26Q-38 -24 -75 26Q-112 -24 -150 26Q-188 -22 -226 26Q-262 -18 -300 26Z" fill="{VI}"/><path d="M0 -232C-70 -180 -150 -90 -150 22M0 -232C70 -180 150 -90 150 22M0 -232C-22 -160 -74 -60 -75 22M0 -232C22 -160 74 -60 75 22M0 -232C-130 -200 -222 -100 -226 22M0 -232C130 -200 222 -100 226 22" fill="none" stroke="{PL}" stroke-width="4"/></g>'
b+=f'<rect x="0" y="0" width="720" height="282" fill="{PL}"/>'+T(360,128,'IT IS GOING','bev',98,VI,w=644)+T(360,248,'TO RAIN','bev',118,VI,w=644)
b+=f'<rect x="0" y="848" width="720" height="152" fill="{VI}"/>'+T(360,906,'SAYER’S UMBRELLAS','bev',52,PL,w=644)+T(48,964,'8 COPPERS','bev',44,PL,'start')
b+=f'<path d="M40 952L322 940" stroke="#c8412b" stroke-width="9"/>'
b+=T(352,968,'5','hand',66,'#e9b23a','start')+f'<path d="M340 950L396 936" stroke="#e9b23a" stroke-width="7"/>'+T(420,968,'2','hand',66,'#e9b23a','start')+f'<path d="M408 952L462 936" stroke="#e9b23a" stroke-width="7"/>'+T(480,966,'for the sun, 1','hand',44,'#e9b23a','start')
out('p5',720,1000,PL,b)
# ================= 6. School lozenges, the lid of a tin
BL='#2a6695';b=f'<circle cx="360" cy="360" r="350" fill="{BL}"/><circle cx="360" cy="360" r="334" fill="none" stroke="#f0e8d3" stroke-width="7"/><circle cx="360" cy="360" r="222" fill="#f0e8d3"/><circle cx="360" cy="360" r="210" fill="none" stroke="{BL}" stroke-width="3"/>'
b+=f'<defs><path id="a" d="M106 360A254 254 0 0 1 614 360"/><path id="c" d="M70 360A290 290 0 0 0 650 360"/></defs><text font-family="alfa" font-size="59" fill="#f0e8d3" letter-spacing="3"><textPath href="#a" startOffset="50%" text-anchor="middle">SCHOOL LOZENGE</textPath></text><text font-family="alfa" font-size="37" fill="#e9b23a" letter-spacing="4"><textPath href="#c" startOffset="50%" text-anchor="middle">FOR WORMS. ONE EACH MORNING</textPath></text>'
b+=f'<g stroke="#1b2a35" stroke-linecap="round" stroke-linejoin="round"><path d="M218 520q20 -86 104 -92h76q84 6 104 92A208 208 0 0 1 218 520z" fill="{BL}" stroke-width="6"/><path d="M304 424l56 66l56 -66" fill="#f0e8d3" stroke-width="6"/><path d="M238 330q-4 -146 122 -146t122 146q0 118 -122 126q-122 -8 -122 -126z" fill="#f3cfa9" stroke-width="7"/><path d="M232 326q-12 -170 128 -170t128 170q-22 -66 -52 -88q-70 34 -150 4q-40 26 -54 84z" fill="#7a3b22" stroke-width="7"/><path d="M286 304q14 -20 32 0M402 304q14 -20 32 0" fill="none" stroke-width="8"/><path d="M288 360q72 28 144 0q-6 62 -72 62t-72 -62z" fill="#5a1a18" stroke-width="7"/><path d="M322 384q38 -14 76 0q10 82 -38 84q-48 -2 -38 -84z" fill="#3a86bd" stroke-width="6"/><path d="M360 392v44" stroke-width="4" fill="none"/></g><circle cx="272" cy="346" r="16" fill="#e2866a" opacity=".75"/><circle cx="448" cy="346" r="16" fill="#e2866a" opacity=".75"/>'
out('p6',720,720,'#ffffff',b)
