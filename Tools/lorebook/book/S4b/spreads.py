# The City by the Cup, second half. surfaces and cuts: mktex.py
exec(open('words.py').read())
S0=N[0];FOL.clear()
def pale(*k):
    for i in k: FOL[S0+i]='pale'
g_=lambda s:f'<svg class="fx" viewBox="0 0 1500 1000">{s}</svg>'
def art(n,x,y,w,h=None,extra=''): return f'<img class="pt" src="board/{n}" alt="" style="left:{x}in;top:{y}in;width:{w}in;{f"height:{h}in;" if h else ""}{extra}">'
def fadeart(n,x,y,w,m,h=None): return art(n,x,y,w,h,f'-webkit-mask-image:{m};mask-image:{m};')
def soft(n,o=1,mode='soft-light'): return f'<image href="board/{n}" @ preserveAspectRatio="none" opacity="{o}" style="mix-blend-mode:{mode}"/>'
def fit(tex,x,y,w,h): return tex     # @ is filled in by sheet()
ln=lambda a,b,c,d,col='#25282a',o=.5,w=.8:f'<path d="M{a:.1f} {b:.1f}L{c:.1f} {d:.1f}" stroke="{col}" stroke-opacity="{o}" stroke-width="{w}" fill="none"/>'
F_=lambda b:f'<div class="tx" style="left:0;top:0;width:15in;height:10in">{b}</div>'
R3=random.Random(77)
def pin(x,y,a,s=1.35):
    return g_(f'<g transform="translate({x*100:.1f} {y*100:.1f}) rotate({a}) scale({s})" stroke-linecap="round"><path d="M-25 0h52" stroke="#120d08" stroke-opacity=".5" stroke-width="2.6" filter="url(#b05)" transform="translate(4 4)"/><path d="M-26 0h12M8 0h20" stroke="#4c4a47" stroke-width="2"/><path d="M-26 -.6h12M8 -.6h20" stroke="#e8e4da" stroke-width=".8"/><path d="M-14 .5c1 1.6 2 1.6 3 2M8 .5c-1 1.6-2 1.6-3 2" stroke="#3b3a40" stroke-opacity=".6" stroke-width="1" fill="none"/><circle cx="30" cy="0" r="3.8" fill="#55524d"/><circle cx="29" cy="-1.2" r="1.4" fill="#fff"/></g>')

# ================================================================ 1-3, 5-6 Why He Comes Home Clean. three ruled office sheets, typed; one dirty letter
def typed(t):    # every e is filled with fluff and old ink, some worse than others; letters stand a hair high or low
    out=[]
    for tok in re.findall(r'<[^>]+>|&\w+;|[^<&]+',Q(t)):
        if tok[0] in '<&': out.append(tok);continue
        out.append(re.sub('e',lambda m:f'<i class="ce c{R3.choice("1112223")}">e</i>',tok))
    return ''.join(out)
def ruled(s,seed,top=.62,step=.3):
    x,y,w,h=[v*100 for v in s[:4]];o=''
    i=0
    while top*100+i*step*100<h: o+=ln(x-5,y+top*100+i*step*100,x+w+5,y+top*100+i*step*100,'#5f7fa6',.36,.7);i+=1
    return o+ln(x+58,y-5,x+58,y+h+5,'#a8473a',.5,.9)
def vsheet(s,n,seed,extra='',**k):
    return sheet(*s,fill='#dcd8c8',tex=T_('fleck',.04)+T_('mottle',.05)+soft(n)+T_('tooth',.22,'soft-light'),ed=('cut','cut','cut','cut'),rim=.5,inner=ruled(s,seed)+extra,**k)
V1=(.42,2.0,6.62,7.45,-.45)
para=lambda L:''.join(f'<p>{typed(t)}</p>' for t in L)
left=cap(.5,.46,6.3,'Why He Comes Home Clean',FR['clean'])+tx(*V1,f'<div class="ty" style="left:.78in;top:.36in;width:5.5in">{para(clean1)}</div>')
base=bd('salt1')+art('cleanman.jpg',7.2,-.2,8.5,extra='clip-path:inset(0 0 0 .3in);')+vsheet(V1,'f_v1.jpg',1,lift=(.03,.05,.07,.04))
pale(2);spread('light',base,left,'')

# ================================================================ 3-4 The Giving Back, all picture
base=bd('tar2')+fadeart('giving.jpg',4.6,-1.42,9.9,'linear-gradient(to right,transparent .05in,#000 1.0in,#000 9.15in,transparent 9.8in)')
spread('dark',base,note(.5,8.62,2.6,'Thursday, three o&rsquo;clock.<br>Gallery, 8 coppers.'),'')

# ================================================================ 5-6 sheets two and three
V2=(.46,.42,6.62,7.45,.4);V3=(7.94,1.98,6.62,7.45,-.7)
x3,y3=V3[0]*100,V3[1]*100
wet=vsheet(V3,'damp.jpg',3,extra=f'<image href="board/f_v3.jpg" x="{x3}" y="{y3}" width="662" height="745" preserveAspectRatio="none" style="mix-blend-mode:soft-light" opacity=".75"/><image href="board/damp_tide.png" x="{x3}" y="{y3}" width="662" height="745" preserveAspectRatio="none" opacity=".95" style="mix-blend-mode:multiply"/>',lift=(.07,.03,.10,.05))
base=bd('salt3')+vsheet(V2,'f_v2.jpg',2,lift=(.04,.05,.06,.05))+wet
cash=''.join(f'<p><span>{hand(a,.3,.6)}</span><span>{hand(b,.3,.6)}</span></p>' for a,b in sums)
last=para(clean3[:4])+f'<p style="margin-left:3.3in">{typed(clean3[4])}</p>'
spread('light',base,tx(*V2,f'<div class="ty" style="left:.78in;top:.42in;width:5.5in">{para(clean2)}</div>'),tx(*V3,f'<div class="ty" style="left:.78in;top:.42in;width:5.5in">{last}</div><div class="h-varley cash" style="left:.8in;top:5.62in;width:3.5in">{cash}</div>'))

# ================================================================ 7-8 The Midwinter Pan, all picture
spread('dark',bd('tar1')+art('pan.jpg',-.12,-.08,15.25),note(.5,.52,2.4,'The Midwinter Pan, Brassworks. Two men, one furnace. Whoever sweats goes up, and whoever goes up has lost. The small man is not sweating.'),'')
pale(7,8)

# ================================================================ 9-10 Cordage Street. the street runs under the paper; one large sheet, wide margins
A_=(8.02,.22,6.56,9.3,.3);X,Y=A_[0]*100,A_[1]*100
pw=12.5;px_=-.62;py_=1.86
ag=sheet(*A_,fill='#ece3ca',tex=T_('mottle',.035)+soft('f_agent.jpg')+T_('tooth',.34,'soft-light')+T_('fibre',.02),ed=('deckle','cut','deckle','cut'),lift=(.03,.05,.08,.04),rim=.65,
  inner=f'<image href="board/salt.png" x="{X+18}" y="{Y+594}" width="262" height="262" style="mix-blend-mode:normal"/><image href="board/gull.png" x="{X+262}" y="{Y+30}" width="150" height="113" style="mix-blend-mode:multiply"/>'.replace('<image href="board/salt.png"','<image href="board/salt.png" opacity="1"'))
SL=(8.62,8.34,5.45,.86,-.7)
slip=sheet(*SL,fill='#e6e4dc',tex=soft('f_memo.jpg',.7)+T_('tooth',.3,'soft-light'),ed=('cut','hacked','cut','cut'),lift=(.004,.014,.02,.008),rim=.6)
rows=''.join(f'<p><i>{a}</i> {Q(b)}</p>' for a,b in cord2)
txt=f'<div class="p-agent ag" style="left:.92in;top:1.56in;width:4.72in"><p>{cord0}</p><p>{cord1}</p><h4>No. 14, as a specimen</h4>{rows}<p class="rent">{cord3}</p></div>'
base=bd('salt2')+boardshadow(-1,py_+.14,9.2,9)+art('cordage.jpg',px_,py_,pw,extra=f'clip-path:inset(.14in {px_+pw-8.2:.2f}in 0 0);')+ag+slip
pale(9);spread('light',base,cap(.5,.46,6.4,'Cordage Street, the Whole',FR['cord']),tx(*A_,txt)+tx(*SL,f'<div class="p-agent sl" style="left:.22in;top:.13in;width:5.0in">{cord4}</div>'))

# ================================================================ 11-12 the night car, all picture
spread('dark',bd('tar3')+art('nightcar.jpg',-.15,-.35,16.4),'','');pale(11,12)

# ================================================================ 13-14 Found on the Night Car. one leaf of the depot's great book, opened over both pages
L_=(.36,1.77,14.28,7.44,0);X,Y=L_[0]*100,L_[1]*100;st=24.6;top=62
rl=''.join(ln(X-5,Y+top+i*st,X+1440,Y+top+i*st,'#5d7a86',.42,.75) for i in range(30))
for a in (152,732+152-20): pass
rl+=ln(X-5,Y+top-3,X+1440,Y+top-3,'#8d2f25',.7,1.1)+ln(X+176,Y+top-3,X+176,Y+800,'#8d2f25',.55,.9)+ln(X+179,Y+top-3,X+179,Y+800,'#8d2f25',.55,.9)+ln(X+942,Y+top-3,X+942,Y+800,'#8d2f25',.55,.9)+ln(X+945,Y+top-3,X+945,Y+800,'#8d2f25',.55,.9)
rl+=foldshade(750-70,Y-5,70,800,'r',.30)+foldshade(750,Y-5,46,800,'l',.20)+fold(750,Y-10,750,Y+800,1.3)
led=sheet(*L_,fill='#d3d6c4',tex=T_('fleck',.10)+T_('mottle',.03)+soft('f_led.jpg')+T_('tooth',.3,'soft-light'),ed=('worn',)*4,lift=(.004,.008,.012,.008),rim=.5,inner=rl)
C_=lambda t:hand(Q(t),.3,.7,.02)
def item(a,b,cl=''):
    pr=a in('ARTICLE.','HANDED IN AT:')
    h=f'<b class="pr">{a}</b>' if pr else f'<b>{C_(a)}</b>'
    return f'<p class="{cl}">{h}<span>{C_(b)}</span></p>'
cut=9
l_=item(*car[0])+item(*car[1])+''.join(item(*c) for c in car[2:cut])
r_=''.join(item(*c) for c in car[cut:])+''.join(f'<p class="cl"><b></b><span><em>{a}</em> {C_(b)}</span></p>' for a,b in claim)+''.join(f'<p class="cl"><b></b><span>{C_(b)}</span></p>' for b in car9)
def hairpin(cx,cy,a,s):
    d='M0 0C-1.5 -2 -4 -118 -4 -128C-4 -141 9 -141 9 -128C9 -112 4.5 -100 9.5 -90S4.5 -72 9.5 -62S5 -44 8.5 -34C9.5 -24 7 -8 6 4'
    return g_(f'<g transform="translate({cx} {cy}) rotate({a}) scale({s})" fill="none" stroke-linecap="round" stroke-linejoin="round"><path d="{d}" transform="translate(3 3.4)" stroke="#100b06" stroke-opacity=".5" stroke-width="2.8" filter="url(#b05)"/><path d="{d}" stroke="#1d1611" stroke-width="2.7"/><path d="{d}" stroke="#5e4a3a" stroke-width="1.5"/><path d="{d}" transform="translate(-.45 -.35)" stroke="#e9d9c0" stroke-opacity=".75" stroke-width=".55"/></g>')
pi_=hairpin(749,850,3,1.2)
cvr=sheet(.24,1.70,14.52,7.68,0,fill='#23362b',tex=T_('fleck',.25)+T_('tooth',.6,'soft-light')+T_('fibre',.10),ed=('worn',)*4,lift=(.05,.07,.09,.07),rim=.25)+''.join(sheet(.36-d,1.78,14.28+2*d,7.48+d*.35,0,fill=c,tex=T_('tooth',.3,'soft-light'),ed=('cut',)*4,lift=(.004,.006,.008,.006),rim=.4) for d,c in((.066,'#b9bba9'),(.044,'#c9cbba'),(.022,'#bfc2b0')))
base=bd('salt4')+cvr+led+pi_
spread('light',base,cap(.5,.46,6.4,'Found on the Night Car',FR['car'])+tx(*L_,f'<div class="p-steam" style="left:.2in;top:.13in;width:6.0in"><i class="r6">{rule6}</i></div><div class="h-cropper car" style="left:.2in;top:.62in;width:6.62in">{l_}</div>'),tx(*L_,f'<div class="h-cropper car rr" style="left:7.56in;top:.62in;width:6.55in">{r_}</div>'))

# ================================================================ 15-16 the hats, all picture
spread('dark',bd('tar1')+art('hats.jpg',-.45,-2.25,15.9),note(.5,.55,2.3,'Top of Bell Street.<br>All blown one way.'),'');pale(15,16)

# ================================================================ 17-18 Rain Is Shy. three slips out of a constable's notebook
def slipx(s,seed,tear='torn',dark=False,holes=((.5,.2),),lift=(.02,.03,.06,.03)):
    x,y,w,h=[v*100 for v in s[:4]];r=random.Random(seed);o=''
    st_=33;i=0
    while 64+i*st_<h+4: o+=ln(x-5,y+64+i*st_,x+w+5,y+64+i*st_,'#6b7f86',.36,.7);i+=1
    # torn off along the punched line of the pad
    n=int(w/9.6);sc=''.join(f'<path d="M{x+4+k*9.6:.1f} {y-6}v9.5a2.6 2.6 0 0 0 5.2 0v-9.5z" fill="{"#d9d5cc" if not dark else "#0f0d0b" if x+k*9.6>704 else "#7d6d49"}"/>' for k in range(n+1))
    ph=''.join(f'<ellipse cx="{x+a*w+d}" cy="{y+b*100}" rx="1.7" ry="1.3" fill="#20160c" opacity=".8"/><ellipse cx="{x+a*w+d}" cy="{y+b*100+1.2}" rx="3" ry="1.6" fill="none" stroke="#fff" stroke-opacity=".5" stroke-width=".7"/>' for a,b in holes for d in(-17,14))
    return sheet(*s,fill='#d2cfc0',dark=dark,tex=T_('fleck',.09)+T_('mottle',.03)+T_('tooth',.34,'soft-light')+T_('wave',.16,'soft-light')+T_('crumple',.12,'soft-light'),ed=('cut','cut',tear,'cut'),lift=lift,rim=.5,inner=o+sc+ph+fold(x-5,y+h*.52,x+w+5,y+h*.52,.55))
def amb(L,c=0,seed=1):   # c: a cough about every c words; the line jumps and the pencil skids
    r=random.Random(seed);o=[]
    for t in L:
        t=Q(t);w=re.findall(r'<[^>]+>|\s+|[^\s<]+',t);k=r.randint(max(1,c//3),c) if c else 10**6;left_=0;p=''
        for tok in w:
            if tok[0]=='<' or tok.isspace(): p+=tok;continue
            k-=1
            if k<=0 and left_==0: left_=3;k=r.randint(int(c*.7),int(c*1.3));sg=r.choice((-1,1))
            if left_: dy=sg*(4.6,-3.2,1.5)[3-left_];ro=(-5,4,-2)[3-left_]*sg;left_-=1
            else: dy,ro=r.gauss(0,.35),r.gauss(0,.8)
            p+=f'<i class="w" style="transform:translateY({dy:.1f}pt) rotate({ro:.1f}deg)">{tok}</i>'
        o.append(f'<p>{p}</p>')
    return f'<div class="h-amble am">{"".join(o)}</div>'
s1=(.5,2.02,6.5,7.42,.5);s2=(7.96,.3,6.3,2.24,1.0);s3=(8.06,2.46,6.54,7.1,-.45)
base=bd('salt1')+slipx(s1,1,'cut')+slipx(s3,3,'cut',lift=(.03,.04,.07,.04))+slipx(s2,2,'torn',lift=(.03,.05,.06,.04))
spread('light',base,cap(.5,.46,6.4,'Rain Is Shy',FR['shy'])+tx(*s1,f'<div style="left:.34in;top:.33in;width:6.0in">{amb(sl1)}</div>'),tx(*s3,f'<div style="left:.32in;top:.33in;width:6.05in">{amb(sl3,17,5)}</div>')+tx(*s2,f'<div style="left:.34in;top:.33in;width:5.7in">{amb(sl2,11,3)}</div>'))

# ================================================================ 19-20 the memorandum with the rest of the slips pinned to it | the ringing loft
M_=(.42,.34,6.62,8.7,-.3);X,Y=M_[0]*100,M_[1]*100
me=sheet(*M_,fill='#cfc09c',dark=True,tex=T_('fibre',.04)+T_('mottle',.03)+soft('f_note.jpg')+T_('tooth',.35,'soft-light'),ed=('cut',)*4,lift=(.03,.05,.09,.04),rim=.45)
s4=(.7,4.35,2.9,1.36,-1.2);s5=(.6,6.0,3.05,1.62,.9);s6=(3.78,4.1,3.42,5.1,1.2)
base=bd('tar3')+art('belltower.jpg',7.32,-.12,8.1,extra='clip-path:inset(0 0 0 .18in);')+me
base+=slipx(s4,4,'torn',True,())+slipx(s5,5,'torn',True,())+slipx(s6,6,'cut',True,(),lift=(.02,.05,.10,.06))+pin(2.4,4.52,-14,1.55)+pin(2.5,6.17,11,1.55)+pin(5.75,4.31,-8,1.55)
left=tx(*M_,f'<div class="p-gauge gm" style="left:.58in;top:.52in;width:5.5in">{Q(memo)}</div>')
left+=tx(*s4,f'<div style="left:.26in;top:.36in;width:2.5in">{amb(sl4)}</div>')+tx(*s5,f'<div style="left:.24in;top:.36in;width:2.7in">{amb(sl5,4,3)}</div>')+tx(*s6,f'<div style="left:.28in;top:.4in;width:3.0in">{amb(sl6,9,4)}</div>')
spread('dark',base,left,'')

# ================================================================ 21-22 the sermon. eight small pages sewn with white silk; the title is on the cover
PWh='#e9e4d6';pt_=T_('fibre',.018)+T_('mottle',.03)+T_('tooth',.36,'soft-light')+T_('wave',.22,'soft-light')
def silk(d,w=2.3): return f'<path d="{d}" transform="translate(1.8 2.3)" stroke="#120d08" stroke-opacity=".42" stroke-width="{w}" fill="none" stroke-linecap="round" filter="url(#b05)"/><path d="{d}" stroke="#a9a294" stroke-width="{w}" fill="none" stroke-linecap="round"/><path d="{d}" stroke="#fbf9f2" stroke-width="{w*.74:.2f}" fill="none" stroke-linecap="round"/><path d="{d}" stroke="#b9b1a0" stroke-opacity=".7" stroke-width="{w*.3:.2f}" stroke-dasharray="1.3 2.1" fill="none"/>'
pw_,ph_=3.42,4.52
def opening(x,y,rot,sew=False,dark=False):
    X,Y,W2,H2=x*100,y*100,pw_*200,ph_*100;c=X+W2/2
    under=sheet(x-.03,y+.03,pw_*2+.06,ph_,rot,fill='#d9d3c2',tex=pt_,ed=('cut',)*4,dark=dark,lift=(.03,.04,.06,.05))
    i=foldshade(c-60,Y-5,60,H2+10,'r',.26)+foldshade(c,Y-5,40,H2+10,'l',.17)+fold(c,Y-8,c,Y+H2+8,1.2)
    if sew: i+=silk(f'M{c} {Y+H2*.24}L{c+.6} {Y+H2*.5}')+silk(f'M{c+.6} {Y+H2*.5}L{c} {Y+H2*.76}')
    top_=sheet(x,y,pw_*2,ph_,rot,fill=PWh,tex=pt_,ed=('cut',)*4,dark=dark,lift=(.008,.012,.014,.01),rim=.6,inner=i)
    return under+top_
def pages2(x,y,rot,a,b):
    f=lambda L,l:f'<div class="p-canon sr" style="left:{l}in;top:.5in;width:2.62in">'+''.join(f'<p>{Q(t)}</p>' for t in L)+'</div>'
    return tx(x,y,pw_*2,ph_,rot,f(a,.46)+f(b,pw_+.36))
cw,ch=4.95,6.84;cx,cy=1.72,2.18
cov=sheet(cx+.05,cy+.05,cw,ch,-1.2,fill='#d9d3c2',tex=pt_,ed=('cut',)*4,lift=(.03,.05,.09,.05))
CX,CY=cx*100,cy*100
sew=silk(f'M{CX+7} {CY+ch*24}L{CX+7} {CY+ch*50}')+silk(f'M{CX+7} {CY+ch*50}L{CX+7} {CY+ch*76}')
cov+=sheet(cx,cy,cw,ch,-1.2,fill=PWh,tex=pt_,ed=('cut',)*4,lift=(.008,.014,.02,.012),rim=.6,inner=foldshade(CX,CY-5,22,ch*100+10,'l',.16)+sew+f'<rect x="{CX+34}" y="{CY+26}" width="{cw*100-60}" height="{ch*100-52}" fill="none" stroke="#211a14" stroke-width="1.5"/><rect x="{CX+38}" y="{CY+30}" width="{cw*100-68}" height="{ch*100-60}" fill="none" stroke="#211a14" stroke-width=".5"/><image href="board/cup.png" x="{CX+121}" y="{CY+243}" width="280" height="336" style="mix-blend-mode:multiply"/><g transform="rotate(2.4 {CX+265} {CY+330})"><image href="board/lid.png" x="{CX+119}" y="{CY+212}" width="292" height="139.5" style="mix-blend-mode:multiply"/></g>')
th=g_(silk('M180 640C150 662 140 694 116 700S62 690 52 722 74 784 104 790 142 806 138 836 104 872 66 868'))
o1=(7.86,.24,.35);o2=(7.94,4.98,-.4)
base=bd('salt2')+th+cov+opening(*o2,sew=True)+opening(*o1)
spread('light',base,cap(.5,.46,5.6,'',FR['cup'])+tx(cx,cy,cw,ch,-1.2,f'<div class="cvt" style="left:.5in;top:.66in;width:{cw-.75}in">On the Cup<br>That Came<br>Back Light</div>'),pages2(*o1,ser[0],ser[1])+pages2(*o2,ser[2],ser[3]))

# ================================================================ 23-24 the boy, and the last opening on the chapel dark
o3=(7.84,.3,.5)
base=bd('tar2')+fadeart('communion.jpg',-.45,.62,15.6,'linear-gradient(to bottom,transparent .05in,#000 1.1in)')+opening(*o3,dark=True)
FOL[S0+23]='inky';spread('dark',base,'',pages2(*o3,ser[4],ser[5]));pale(24)

# ================================================================ 25-26 The Decent Friendly. the cart | one sheet of lodging-house notepaper
D_=(7.94,.28,6.62,9.28,-.35);X,Y=D_[0]*100,D_[1]*100
gr=f'<image href="board/grease.png" x="{X+447}" y="{Y+758}" width="235" height="180"/>'
np_=sheet(*D_,fill='#cdd0d6',tex=T_('fibre',.045)+soft('f_note.jpg')+T_('tooth',.34,'soft-light'),ed=('cut','cut','worn','cut'),lift=(.03,.05,.08,.04),rim=.6,inner=gr)
base=bd('salt3')+f'<div style="position:absolute;left:0;top:0;width:7.5in;height:10in;overflow:hidden">{bd("tar1")}{fadeart("handcart.jpg",-.1,.72,7.78,"linear-gradient(to bottom,transparent .05in,#000 .8in)")}</div>'+np_
base=base.replace('class="bd" src="board/tar1.jpg"','class="bd" style="filter:none" src="board/tar1.jpg"')
P_=lambda t:hand(Q(t).replace('<s2>','<u class="dbl">').replace('</s2>','</u>'),.25,.5,.015)
ac=f'<p class="ch"><span></span><span>{P_("Coppers")}</span></p>'
for a,b in acc:
    t=a=='In hand';ac+=f'<p class="{"tot" if t else ""}"><span>{P_(a)}</span><span>{f"<u class=dbl>{b}</u>" if t else b}</span></p>'
dt=f'<div class="h-pomfret pm" style="left:.4in;top:.26in;width:5.95in"><p class="hh">{P_("THE DECENT FRIENDLY BURIAL CLUB, VELVET QUAY")}</p><p class="mm">{P_("Members, 61, at 4 coppers a year.")}</p><div class="acc">{ac}</div>'+''.join(f'<p class="{c}">{P_(t)}</p>' for t,c in zip(dec,['','','','','z1','z2']))+'</div>'
pale(25);spread('light',base,cap(.5,.46,6.3,'The Decent Friendly',FR['dec'],'pale'),tx(*D_,dt))

# ================================================================ 27-28 Register. the shut door | its other side, life size
base=bd('tar3')+fadeart('door.jpg',-.42,.42,8.0,'linear-gradient(to bottom,transparent .1in,#000 1.1in)')+'<div style="position:absolute;left:7.5in;top:0;width:7.5in;height:10in;background:#1c4a26"></div>'+art('deal.jpg',7.5,-.1,7.7,10.2)
FOL[S0+28]='inky';rg=random.Random(9);y0=1.56;step=.462;rows_=16
rul=''.join(f'<path d="M{802+rg.uniform(-5,5):.1f} {(y0+i*step)*100+rg.uniform(-1.5,1.5):.1f}Q{1100} {(y0+i*step)*100+rg.uniform(-2.5,2.5):.1f} {1400+rg.uniform(-14,8):.1f} {(y0+i*step)*100+rg.uniform(-2.5,2.5):.1f}" stroke="#eceadf" stroke-opacity=".40" stroke-width="1.5" fill="none"/>' for i in range(rows_))
base+=f'<svg class="fx" viewBox="0 0 1500 1000"><g filter="url(#chalk)">{rul}</g></svg>'
K_=lambda t:hand(Q(t),.9,1.4,.05)
reg_i='<span class="ci">I</span>.,'
rt=''.join(f'<p><b>{K_(a)}</b><span>{K_(b)}</span></p>' for a,b in reg).replace('>I.,<',f'>{reg_i}<')
right=F_(f'<div class="h-ostrey ck" style="left:8.0in;top:{y0-1.02}in;width:6.0in"><h5>{K_("CORDAGE ST. SCHOOL")}</h5></div><div class="h-ostrey ck" style="left:8.0in;top:{y0+.04}in;width:6.16in">{rt}</div><div class="h-ostrey ck mum" style="left:8.0in;top:7.98in;width:6.1in">{K_("MUM key is in your boot")}</div>')
spread('dark',base,cap(.5,.4,6.4,'Register',FR['reg']),right)
FOL[S0+28]='inky'
