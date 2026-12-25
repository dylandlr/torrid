exec(open('words.py').read())
P_=lambda wave=.28,tooth=.3:T_('tooth',tooth,'soft-light')+T_('wave',wave,'soft-light')
S0=N[0];FOL={S0+1:'pale',S0+4:'pale'}
H=lambda t,*a:hand(q(t),*a)
R2=random.Random(44)
def svg(b): return f'<svg class="fx" viewBox="0 0 1500 1000">{b}</svg>'
def art(n,x,y,w,h=None,extra=''): return f'<img class="pt" src="board/{n}" alt="" style="left:{x}in;top:{y}in;width:{w}in;{f"height:{h}in;" if h else ""}{extra}">'
def tex_img(n,s,o,mode='soft-light',flip=''):
    x,y,w,h=[v*100 for v in s[:4]];return f'<image href="board/{n}" x="{x-4}" y="{y-4}" width="{w+8}" height="{h+8}" preserveAspectRatio="none" opacity="{o}" style="mix-blend-mode:{mode}"/>'
def rounded(s,fill,r=16,tex='',inner='',lift=(.02,.03,.055,.03),dark=False,rim=.45,cl=''):
    "a sheet with rounded corners, cut a little unevenly by a die"
    global outline
    keep=outline
    def ol(x,y,w,h,ed,chew=None):
        X,Y,W,H_=[v*100 for v in(x,y,w,h)];p=[]
        rr=[r if c in cl or not cl else .5 for c in 'abcd']
        for (cx,cy,a0),q_ in zip([(X+W,Y,-90),(X+W,Y+H_,0),(X,Y+H_,90),(X,Y,180)],(rr[1],rr[2],rr[3],rr[0])):
            ox=cx-q_ if cx>X else cx+q_;oy=cy-q_ if cy>Y else cy+q_
            for k in range(9):
                a=math.radians(a0+90*k/8);p.append((ox+q_*math.cos(a),oy+q_*math.sin(a)))
        n=[];m=len(p)
        for i in range(m):   # fill the long sides so the lift can bend them
            a,b=p[i],p[(i+1)%m];L=math.hypot(b[0]-a[0],b[1]-a[1]);k=max(1,int(L/5))
            for j in range(k): n.append((a[0]+(b[0]-a[0])*j/k,a[1]+(b[1]-a[1])*j/k))
        f=fbm(len(n),.4);n=[(a+.35*v,b+.35*v) for (a,b),v in zip(n,f)];return n,n
    outline=ol
    o=sheet(*s,fill=fill,tex=tex,inner=inner,lift=lift,dark=dark,rim=rim);outline=keep;return o
def drawpin(x,y,a=-30,L=15,rust=True):
    c='#5b4030' if rust else '#6a6762'
    return svg(f'<g transform="translate({x*100:.1f} {y*100:.1f}) rotate({a})" stroke-linecap="round"><path d="M0 0L{L} 0" stroke="#120d08" stroke-opacity=".5" stroke-width="2.6" filter="url(#b05)" transform="rotate({40-a}) scale(.8 1)"/><circle cx="1.6" cy="2.2" r="4.4" fill="#120d08" opacity=".5" filter="url(#b05)"/><path d="M0 0H{L}" stroke="{c}" stroke-width="1.7"/><path d="M1 -.5H{L-2}" stroke="#d8cbb8" stroke-width=".6"/><circle r="3.7" fill="{c}"/><circle cx="-1" cy="-1.1" r="1.3" fill="#f0e6d6"/></g>')
def clout(x,y,r=8.5,seed=1):
    "a cut nail, square head, driven through the paper"
    return svg(f'<g transform="translate({x*100:.1f} {y*100:.1f}) rotate({seed*13%40-20})"><g stroke="#20160c" fill="none"><path d="M{-r-2} {r*.2}l{-9} 5M{r+1} {-r*.4}l12 -6M{r*.3} {r+1}l3 11" stroke-opacity=".5" stroke-width="1"/></g><path d="M{-r} {-r}h{2*r}l1 {2*r}h{-2*r-1}z" fill="#120d08" opacity=".6" transform="translate(3 4.5)" filter="url(#b2)"/><path d="M{-r} {-r}h{2*r}l1 {2*r}h{-2*r-1}z" fill="#3a302a"/><path d="M{-r+1.6} {-r+1.6}h{2*r-3.4}l-3 4h{-2*r+9}z" fill="#93857a"/><path d="M{-r+1.6} {-r+1.6}l3 4v{r-1}l-3 5z" fill="#6d6057"/><path d="M{r-2} {r-2}l-4 -4" stroke="#17110d" stroke-width="1"/></g>')

# ------------------------------------------------ 1-2 opening, light. a cup in the sky | title and contents
right='<h1 class="title" style="left:9.95in;top:.5in;width:4.7in">The City<br>by the<br>Cup</h1>'
right+='<ol class="toc ink" style="left:10.02in;top:4.52in;width:4.36in">'+''.join(f'<li><span>{t}</span><span>{pg(t.replace("&rsquo;",chr(39)))}</span></li>' for t in TOC)+'</ol>'
spread('light',art('opening2.jpg',0,0,15,10),'',right)

# ------------------------------------------------ 3-4 Vey in a Day, dark. Bell Street, one leaf left on it
GS='#ebe4d1'
def gleaf(s,cl='',dark=False,gut=None):
    x,y,w,h=[v*100 for v in s[:4]]
    inn=tex_img('crease0.jpg',s,.28)
    if gut=='r': inn+=f'<rect x="{x+w-52}" y="{y-5}" width="60" height="{h+10}" fill="url(#gR)" opacity=".42"/>'
    if gut=='l': inn+=f'<rect x="{x-4}" y="{y-5}" width="50" height="{h+10}" fill="url(#gL)" opacity=".34"/>'
    return rounded(s,GS,20,T_('mottle',.06)+T_('fleck',.03)+P_(.2,.25),inn,dark=dark,rim=.6,cl=cl,lift=(.01,.03,.05,.02) if not gut else (.01,.01,.02,.02))
def guide(L,l,t,w,sz=11.2):
    o=f'<div class="guide" style="left:{l}in;top:{t}in;width:{w}in;font-size:{sz}pt">'
    for h,x in L: o+=f'<p class="h-packer">{H(x,.6,.8,.015)}</p>' if h=='p' else f'<p class="g"><b class="hr">{h}</b>{q(x)}</p>'
    return o+'</div>'
def thumb(i,x,y,a,w=.92): return art(f'thumb{i}.png',x,y,w,extra=f'transform:rotate({a}deg);mix-blend-mode:multiply;')
G1=(.62,4.3,3.75,5.0,-2.2)
b=art('bellst.jpg',0,0,15,10)+gleaf(G1,dark=True)+thumb(0,3.42,8.2,-28)
spread('dark',b,cap(2.55,.46,4.55,'Vey in a Day',FR['vey'])+tx(*G1,guide(leaves[0],.22,.26,3.16,11.2)),'')

# ------------------------------------------------ 5-6 four leaves, light. two still in the red cloth, two out of it
CV=(3.72,.42,7.56,8.86,0);X,Y=CV[0]*100,CV[1]*100
cloth=rounded(CV,'#9b2b26',30,T_('fibre2',.18)+T_('tooth',.75,'soft-light')+T_('wave',.5,'soft-light')+T_('mottle',.3),
  f'<g filter="url(#b05)"><rect x="742" y="0" width="16" height="1000" fill="#3a0d0b" opacity=".5"/><path d="M737 0V1000M763 0V1000" stroke="#d2665a" stroke-opacity=".5" stroke-width="1.4"/><rect x="{X+7}" y="{Y+7}" width="742" height="872" rx="24" fill="none" stroke="#5d1512" stroke-opacity=".7" stroke-width="1.6"/></g>',lift=(.03,.04,.07,.05),rim=.25)
L2,L3=(3.86,.58,3.62,8.5,0),(7.52,.58,3.62,8.5,0);L1,L4=(.3,.5,3.72,8.3,-1.3),(10.98,.78,3.72,8.3,1.1)
stub=sheet(11.0,.6,.0,.1) if 0 else ''
b=bd('salt2')+cloth+gleaf(L2,'ad',gut='r')+gleaf(L3,'bc',gut='l')+gleaf(L1)+gleaf(L4)
# the stub of the map, torn out at the fold
ms=sheet(7.37,.7,.36,8.24,.25,fill='#e3e0c8',ed=('cut','torn','cut','cut'),lift=(.004,.014,.014,.004),tex=P_(.3),inner='<g fill="none">'+''.join(f'<path d="{d}" stroke="{c}" stroke-width="{w}"/>' for d,c,w in [('M730 150C748 158 752 176 790 170','#4a86a8',6),('M730 262C744 262 756 300 790 296M730 274C744 276 754 312 790 309M730 288C740 290 752 322 790 322','#6b6458',.8),('M730 402H790M752 380V430','#6b6458',1),('M730 508C750 512 760 470 790 480','#a33a2c',1.8),('M730 602C748 588 760 604 790 590','#4a86a8',6),('M730 690C746 700 754 672 790 684M730 702C746 712 754 686 790 698','#6b6458',.8),('M730 800L790 776M748 760L764 820','#6b6458',1)])+'</g>')
b+=ms+thumb(1,2.72,7.52,24)+thumb(2,6.0,7.92,-14)+thumb(3,9.62,8.0,31)+thumb(4,13.45,7.72,-20)
lt=tx(*L1,guide(leaves[1],.24,.32,3.24,12))+tx(*L2,guide(leaves[2],.36,.26,2.9,11.8))
rt=tx(*L3,guide(leaves[3],.5,.26,2.78,11.8))+tx(*L4,guide(leaves[4],.32,.32,3.2,12))
spread('light',b,lt,rt)

# ------------------------------------------------ 7-8 Somebody on This Stair, dark. all stair, one lit room
spread('dark',art('listening.jpg',0,0,15,10),cap(.5,.46,3.9,'Somebody on<br>This Stair',FR['stair']),'')

# ------------------------------------------------ 9-10 the board, light. everybody's paper on everybody else's
lamp=lambda s,o=.5,i=0:tex_img(f'crease{i}.jpg',s,o)
A=(.55,.5,5.75,2.95,-1.1);B=(2.6,3.18,4.25,1.95,1.3);C=(.45,4.78,4.75,1.62,-.7);D=(1.0,6.35,5.9,2.98,.6)
FM=(8.0,.42,6.05,4.3,.8);DU=(9.7,4.35,4.75,1.72,-1.2);K_=(7.95,5.72,4.5,2.3,-1.7);Z=(8.75,7.72,5.6,1.62,1.1)
X,Y=D[0]*100,D[1]*100
rl=''.join(f'<path d="M{X-5} {Y+50+i*28.1:.1f}H{X+610}" stroke="#4d6f8e" stroke-opacity=".32" stroke-width=".8"/>' for i in range(12))+f'<path d="M{X+42} {Y-5}V{Y+330}" stroke="#a8473a" stroke-opacity=".5"/>'
b=art('deal.jpg',0,0,15,10)
b+=sheet(6.2,.22,1.05,.9,8,fill='#cfc4a6',ed=('torn','worn','torn','cut'),tex=P_(.4))+drawpin(6.7,.5,20)      # corners of notices long gone
b+=sheet(12.75,5.5,1.75,2.4,3,fill='#b9b3a0',ed=('cut','cut','torn','torn'),tex=T_('mottle',.2)+P_(.5))
b+=sheet(5.05,5.0,1.9,1.5,-5,fill='#c7a77d',ed=('torn','worn','torn','torn'),tex=T_('fibre',.1)+P_(.5))
b+=sheet(*D,fill='#dcd5bd',ed=('worn','cut','cut','torn'),tex=T_('mottle',.1)+P_(.3),inner=rl+lamp(D,.45,1)+fold(X+296,Y-5,X+296,Y+320,.6),lift=(.01,.03,.09,.06))
b+=sheet(*C,fill='#cdd3cf',ed=('cut','cut','hacked','cut'),tex=P_(.3),inner=lamp(C,.3,1),lift=(.02,.02,.07,.05))
b+=sheet(*A,fill='#e9e2cd',ed=('cut','deckle','cut','cut'),tex=T_('fibre',.03)+P_(.25),inner=fold(A[0]*100+287,A[1]*100-5,A[0]*100+287,A[1]*100+300,.5),lift=(.01,.02,.08,.06))
b+=sheet(*B,fill='#c39e6e',ed=('torn','worn','cut','torn'),tex=T_('fibre',.1)+T_('fleck',.1)+T_('crumple',.6,'soft-light')+P_(.3),lift=(.02,.03,.09,.07))
b+=sheet(*K_,fill='#dcd5bd',ed=('torn','cut','worn','cut'),tex=T_('mottle',.1)+P_(.3),inner=''.join(f'<path d="M{K_[0]*100-5} {K_[1]*100+69+i*30:.1f}h470" stroke="#4d6f8e" stroke-opacity=".32" stroke-width=".8"/>' for i in range(8))+lamp(K_,.4,1),lift=(.02,.03,.08,.05))
b+=sheet(*DU,fill='#e6e0cf',ed=('cut','cut','cut','deckle'),tex=T_('fibre',.03)+P_(.25),lift=(.02,.02,.07,.05))
b+=sheet(*Z,fill='#b98f5e',ed=('torn','torn','worn','worn'),tex=T_('fibre',.1)+T_('fleck',.1)+T_('crumple',.6,'soft-light')+P_(.3),lift=(.02,.03,.1,.07))
X,Y=FM[0]*100,FM[1]*100
fr=f'<g fill="none" stroke="#1e2123" stroke-opacity=".85"><rect x="{X+20}" y="{Y+20}" width="565" height="388" stroke-width="2"/><path d="M{X+20} {Y+88}H{X+585}M{X+20} {Y+148}H{X+585}M{X+20} {Y+226}H{X+585}M{X+20} {Y+304}H{X+585}M{X+302} {Y+148}V{Y+226}" stroke-width=".9"/></g>'
for z_,c_ in (((7.86,.95,1.6,2.2,-4),'#d8cfb4'),((12.6,.24,1.75,1.7,4),'#c7a77d'),((8.3,3.9,1.5,1.1,3),'#c9cec9')): b+=sheet(*z_,fill=c_,ed=('cut','worn','torn','cut'),tex=T_('mottle',.15)+P_(.4))
b+=sheet(*FM,fill='#aebfb6',ed=('cut','cut','cut','cut'),tex=T_('fibre',.05)+P_(.45),inner=fr+lamp(FM,.5,0),lift=(.05,.03,.07,.06))
b+=drawpin(3.35,.66,-40)+drawpin(6.1,3.42,-150)+drawpin(2.76,3.3,20)+drawpin(.68,5.0,30)+drawpin(1.2,6.62,-10)+drawpin(6.72,6.6,150)+drawpin(14.1,4.98,140)+drawpin(8.2,6.05,60)+drawpin(14.1,7.92,120)+drawpin(9.0,8.0,0)
b+=clout(11.05,2.66,10,3)+clout(8.24,4.5,8,9)
lt=tx(*A,f'<div class="h-pruett" style="left:.32in;top:.36in;width:5.2in;font-size:25.5pt">{H(st["a"],.25,.4,.01)}<p style="text-align:right;margin:4pt .1in 0 0">{H(st["a2"],.2,.4,.01)}</p></div><div class="h-third" style="left:.5in;top:2.5in;width:3in;font-size:16pt;line-height:.95;transform:rotate(-1.5deg)"></div>')
lt=lt.replace('width:3in;font-size:16pt;line-height:.95;transform:rotate(-1.5deg)"></div>',f'width:3.0in;font-size:16pt;line-height:.95;transform:rotate(-1.5deg)">{H(st["b"],.7,1)}</div>') if 0 else lt.replace('<div class="h-third" style="left:.5in;top:2.5in;width:3in;font-size:16pt;line-height:.95;transform:rotate(-1.5deg)"></div>',f'<div class="h-third" style="left:.24in;top:2.08in;width:2.1in;font-size:17pt;line-height:1;transform:rotate(-2deg)">{H(st["b"],.7,1)}</div>')
lt+=tx(*B,f'<div class="h-cobb" style="left:.3in;top:.32in;width:3.75in;font-size:16pt;line-height:1.12;color:#07561f;-webkit-text-stroke:.3pt #07561f">{H(st["c"],.9,1.6,.05)}</div><div class="h-third" style="left:.3in;top:1.5in;font-size:17pt;white-space:nowrap">{H(st["d"],.7,1)}</div>')
lt+=tx(*C,f'<div class="h-pruett" style="left:.4in;top:.52in;width:4.1in;font-size:25.5pt">{H(st["e"],.25,.4,.01)}</div>')
lt+=tx(*D,f'<div class="h-lucy" style="left:.55in;top:.25in;width:5.15in;font-size:19.5pt;line-height:.281in">{H(st["f"],.25,.5,.02)}</div><div class="h-third" style="left:1.7in;top:2.5in;font-size:18pt;transform:rotate(-1.2deg);white-space:nowrap">{H(st["g"],.7,1)}</div>')
mp=lambda t,l,tp:f'<div class="h-minpencil" style="left:{l}in;top:{tp}in;font-size:37pt;margin-top:-.07in;color:#1c2d62;-webkit-text-stroke:.2pt #1c2d62;white-space:nowrap">{t}</div>'
pf=lambda t,l,tp:f'<div class="p-min" style="left:{l}in;top:{tp}in;font-size:12.5pt;white-space:nowrap">{t}</div>'
rt=tx(*FM,f'<div class="p-min" style="left:.36in;top:.34in"><span class="hd" style="font-size:27pt;letter-spacing:.04em">WATER OFFICE.</span></div>'+pf('Entered on information received, 2.10 a.m.',.36,1.06)+pf('Water found,',.36,1.64)+mp('none.',1.62,1.62)+pf('Doors removed,',3.18,1.64)+mp('one.',4.6,1.62)+pf('Taken in evidence,',.36,2.42)+mp('peas, 1 lb.',2.1,2.4)+f'<div class="h-lucy" style="left:.6in;top:3.3in;width:5.1in;font-size:19pt;white-space:nowrap">{H(st["h"],.25,.5,.02)}</div>')
rt+=tx(*DU,f'<div class="h-pruett" style="left:.6in;top:.5in;width:4in;font-size:28pt">{H(st["i"],.25,.4,.01)}</div><div class="h-third" style="left:2.1in;top:1.12in;font-size:18pt;white-space:nowrap">{H(st["j"],.7,1)}</div>')
rt+=tx(*K_,f'<div class="h-lucy" style="left:.36in;top:.42in;width:3.95in;font-size:19pt;line-height:.3in">{H(st["k"],.25,.5,.02)}</div>')
rt+=tx(*Z,f'<div class="h-cobb" style="left:.42in;top:.36in;width:4.9in;font-size:25pt;line-height:1.12;color:#07561f;-webkit-text-stroke:.4pt #07561f">{H(st["l"],1.2,1.6,.02)}</div>')
FOL[N[0]+1]='pale';FOL[N[0]+2]='pale'
spread('light',b,lt,rt)

# ------------------------------------------------ 11-12 To Families, dark. the court | its notice in black iron
E_=(8.55,.42,5.9,8.7,.35)
sh=f'<div class="bs" style="left:{E_[0]+.05}in;top:{E_[1]+.07}in;width:{E_[2]}in;height:{E_[3]}in;transform:rotate({E_[4]}deg);opacity:.9;filter:blur(6px)"></div>'
en=art('court.jpg',0,0,15,10)+sh+art('enamel.jpg',*E_[:4],extra=f'transform:rotate({E_[4]}deg);')
et='<div class="p-court" style="left:.62in;top:.78in;width:4.7in"><h3>THE HANGING COURT</h3>'+''.join(f'<p>{q(t)}</p>' for t in fam)+f'</div><div class="h-ninedays" style="left:.66in;top:7.0in;width:4.7in;font-size:17.5pt;word-spacing:.12em;color:#c9c8c4;transform:rotate(1.4deg);white-space:nowrap">{H(fam2[0],1.2,1.8,.02)}</div><div class="h-chain" style="left:.62in;top:7.45in;width:4.8in;word-spacing:.08em;font-size:17.5pt;line-height:1.14">{H(fam2[1],.6,.8,.01)}</div>'
FOL[N[0]+1]='inky';FOL[N[0]+2]='inky'
spread('dark',en,cap(.5,7.0,3.3,'To Families',FR['fam']),tx(*E_,et))

# ------------------------------------------------ 13-14 With Your New Cup, light. a card in a cup
cw=6.5;ch_=cw*1220/1240;cx,cy=8.2,3.46
CD=(8.8,.3,4.3,6.75,.7);X,Y=CD[0]*100,CD[1]*100
def gilt(s,inner='',lift=(.02,.03,.05,.03)):
    a,b_,w,h=[v*100 for v in s[:4]]
    return rounded(s,'#8d6a30',17,T_('tooth',.35,'soft-light'),f'<rect x="{a+3.2}" y="{b_+3.2}" width="{w-6.4}" height="{h-6.4}" rx="14.5" fill="#f3eee2"/><rect x="{a+3.2}" y="{b_+3.2}" width="{w-6.4}" height="{h-6.4}" rx="14.5" fill="none" stroke="#7a5418" stroke-opacity=".5" stroke-width=".7"/><path d="M{a+16} {b_+1.6}H{a+w*.55}M{a+1.6} {b_+16}V{b_+h*.5}" stroke="#dcc083" stroke-width="1" stroke-opacity=".7"/>'+T_('fleck',.05).replace('@',f'x="{a}" y="{b_}" width="{w}" height="{h}"')+tex_img('crease1.jpg',s,.30)+inner,lift=lift,rim=.2)
rl=f'<g fill="none" stroke="#2b2117"><rect x="{X+16}" y="{Y+16}" width="398" height="820" rx="7" stroke-width=".7"/><rect x="{X+19.5}" y="{Y+19.5}" width="391" height="820" rx="5" stroke-width="1.7"/></g>'
im=lambda n,x,y,w:art(n,x,y,w)
sc=cw/1240
b=bd('salt3')+art('cupsh.png',cx-120*sc+.10,cy-120*sc+.12,(1240+240)*sc)+im('cup.png',cx,cy,cw)
b+=art('straw2.png',cx+.22,cy-.32,5.0)+gilt(CD,rl)+art('straw2.png',cx+.55,cy+1.02,4.35)+im('cupfront.png',cx,cy,cw)
BK=(1.75,2.35,4.3,6.55,-7);u,v=BK[0]*100,BK[1]*100
sm=f'<image href="board/smear.png" x="{u+246}" y="{v+470}" width="110" height="58" transform="rotate(-38 {u+300} {v+499})" style="mix-blend-mode:multiply"/>'
b+=gilt(BK,f'<rect x="{u+13}" y="{v+13}" width="404" height="629" rx="7" fill="none" stroke="#b88a3a" stroke-width="1.1"/>'+sm,lift=(.02,.05,.07,.03))+art('wisps.png',4.6,6.9,3.9,extra='transform:rotate(-8deg);')+art('wisps.png',1.0,2.0,2.7,extra='transform:rotate(150deg);')
tb='<div class="p-forger" style="left:.4in;top:.36in;width:3.52in">'+''.join(f'<p>{q(t)}</p>' for t in cup)+'</div>'
spread('light',b,cap(.5,.46,5,'With Your New Cup',FR['cup']),tx(*CD,tb))

# ------------------------------------------------ 15-16 Shelf 1140, dark. the shut book | the lit shelf
O_=(2.3,4.35,3.1,4.5,3.2);X,Y=O_[0]*100,O_[1]*100
pages_=rounded((2.36,4.4,3.1,4.5,3.2),'#cfc6ae',10,'',''.join(f'<path d="M{X+313-k*1.6} {Y}V{Y+460}" stroke="#6b5e48" stroke-width=".6" stroke-opacity=".6"/>' for k in range(4)),dark=True,lift=(.03,.06,.12,.08))
bk=rounded(O_,'#2b2a2c',11,T_('tooth',1,'soft-light')+T_('crumple',.75,'soft-light')+T_('wave',.6,'soft-light'),
 f'<path d="M{X+30} {Y-5}V{Y+460}" stroke="#000" stroke-opacity=".7" stroke-width="2.5" filter="url(#b05)"/><path d="M{X+33.5} {Y-5}V{Y+460}" stroke="#8b8a8a" stroke-opacity=".45" stroke-width="1.3" filter="url(#b05)"/>'
 +''.join(f'<path d="M{X+a} {Y+c}q{d} {e} {f} {g}" stroke="#c9c4ba" stroke-opacity="{o}" stroke-width="{w_}" fill="none"/>' for a,c,d,e,f,g,o,w_ in [(60,400,60,-12,130,-6,.18,.8),(210,70,20,30,44,84,.16,.7),(90,120,30,-8,60,4,.12,.7),(150,350,40,20,110,10,.13,.6)])
 +f'<path d="M{X+286} {Y}q18 2 26 22v-26zM{X+284} {Y+452}q20 -3 28 -26v30z" fill="#7d6a50" opacity=".75" filter="url(#b05)"/><image href="board/crow.png" x="{X+92}" y="{Y+130}" width="150" height="122" opacity=".5"/>',dark=True,rim=.35,lift=(.0,.0,.0,.0))
spread('dark',art('shelves.jpg',0,0,15,10)+pages_+bk,cap(.5,.46,5.6,'Shelf 1140',FR['shelf']),'')

# ------------------------------------------------ 17-18 the rent book open, light
BK=(.42,.36,14.16,9.0,0);L_=(.62,.5,6.88,8.72,0);R_=(7.5,.5,6.88,8.72,0)
b=bd('salt1')+rounded(BK,'#262528',14,T_('tooth',.8,'soft-light')+T_('wave',.4,'soft-light'),'',lift=(.03,.05,.09,.05),rim=.3)
def bpage(s,side):
    x,y,w,h=[v*100 for v in s[:4]];o=''
    for i in range(30):
        yy=y+36+i*31.6
        if side=='l' and yy<y+300: continue
        o+=f'<path d="M{x-5} {yy:.1f}H{x+w+5}" stroke="#5f7f8c" stroke-opacity=".4" stroke-width=".8"/>'
    mx=x+(94 if side=='l' else 104);top_=y+285 if side=='l' else y-5
    o+=f'<path d="M{mx} {top_}V{y+h+5}M{mx+3.5} {top_}V{y+h+5}" stroke="#a5483b" stroke-opacity=".55" stroke-width=".8"/>'
    g='gR' if side=='l' else 'gL';gx=x+w-120 if side=='l' else x
    o+=f'<rect x="{gx}" y="{y-5}" width="120" height="{h+10}" fill="url(#{g})" opacity=".34"/><rect x="{x+w-34 if side=="l" else x}" y="{y-5}" width="34" height="{h+10}" fill="url(#{g})" opacity=".4"/>'
    return rounded(s,'#ddd3b6',9,T_('mottle',.05)+T_('fleck',.06)+P_(.12),tex_img('crease0.jpg',s,.14)+o,cl='ad' if side=='l' else 'bc',lift=(.0,.0,.01,.01),rim=.5)
b+=bpage(L_,'l')+bpage(R_,'r')
PL=(.86,.72,6.1,1.95,0)
b+=art('coal.png',7.0,.5,1.0,8.72,extra='mix-blend-mode:multiply;')+svg(''.join(f'<path d="M750 {y}v46" stroke="#e9e0c8" stroke-width="2.6"/><path d="M751.6 {y}v47" stroke="#2a2118" stroke-opacity=".5" stroke-width="1"/>' for y in range(96,900,152)))
def wk(L): return ''.join(f'<p>{f"<b>{n}</b>" if n else ""}{H(t,.5,.8,.03)}</p>' for n,t in L)
pr=f'<div class="p-crows" style="left:.34in;top:.3in;width:5.9in"><div class="mine"><span class="hd">{sh0[0].split(". ")[0]}.</span><b>{sh0[0].split(". ")[1]}</b><p>{sh0[1].strip()}</p></div>'+''.join(f'<p class="fl"><b>{a}</b><span class="h-tench">{H(t,.5,.8,.03)}</span></p>' for a,t in sh1)+'</div>'
lt=tx(*L_,pr+f'<div class="h-tench wk" style="left:1.08in;top:2.83in;width:5.42in">{wk(shA)}</div>')
rt=tx(*R_,f'<div class="h-tench wk" style="left:1.18in;top:.41in;width:5.42in">{wk(shB)}</div>')
spread('light',b,lt,rt)

# ------------------------------------------------ 19-20 Pinned Inside a Coat, dark. the quay at six, the terms in the sky
def slip(s,rot_fill='#d9c79c',o=''):
    X,Y,w,h=[v*100 for v in s[:4]]
    return sheet(*s,fill=rot_fill,ed=('cut','cut','cut','hacked'),tex=T_('fibre',.05)+T_('mottle',.08)+P_(.3),inner=f'<path d="M{X+14} {Y+12}H{X+w-14}M{X+14} {Y+h-12}H{X+w-14}" stroke="#16130f" stroke-width="1.6"/><path d="M{X+14} {Y+15.5}H{X+w-14}M{X+14} {Y+h-15.5}H{X+w-14}" stroke="#16130f" stroke-width=".6"/>'+tex_img('crease1.jpg',s,.45)+o,dark=False)
S1_=(8.0,.46,6.4,1.84,.9)
b=art('freight.jpg',0,0,15,10)+slip(S1_)+drawpin(14.1,.72,150,rust=False)
spread('dark',b,cap(.5,.46,5.6,'Pinned Inside a Coat',FR['coat']),tx(*S1_,f'<div class="p-crows" style="left:.3in;top:.25in;width:5.85in"><span class="hd">{sl1[0]}</span><p style="font:14.4pt/1.2 garami;margin-top:2pt">{q(sl1[1])}</p></div>'))

# ------------------------------------------------ 21-22 the lining, light. two mothers on one pin
LB,SP='#d5cba9','#7f93a8'
DY={ord('a'):0,ord('c'):1,ord('e'):2,ord('g')+3:3,ord('i')+3:4,ord('j')+3:5}
def label(s,seed):
    "dye-lot label: two corners cut, an eyelet, blue where wet fingers held it"
    x,y,w,h=[v*100 for v in s[:4]];r=random.Random(seed)
    e=f'<image href="board/dye{DY[seed]}.png" x="{x}" y="{y}" width="{w}" height="{h}" preserveAspectRatio="none"/>'
    return sheet(*s,fill=LB,ed=('cut','worn','cut','worn'),tex=T_('fibre',.06)+T_('mottle',.1)+P_(.35),inner=f'<g style="mix-blend-mode:multiply">{e}</g>'+tex_img('crease1.jpg',s,.5)+f'<path d="M{x+13} {y+10}V{y+h-10}" stroke="#7a1f1c" stroke-opacity=".6" stroke-width="1.3"/>',lift=(.02,.03,.06,.04))
def sugar(s): return sheet(*s,fill='#93a6b8',ed=('hacked','cut','hacked','cut'),tex=T_('fibre2',.03)+T_('mottle',.10)+T_('fleck',.12)+P_(.35,.35),inner=tex_img('crease0.jpg',s,.6),lift=(.02,.03,.05,.04))
n=dict(a=(.42,.34,6.35,1.44,-.8),b=(1.5,1.68,5.35,1.12,.9),c=(.42,2.82,6.4,1.36,.4),d=(1.15,4.1,5.7,1.12,-.9),e=(.42,5.26,6.4,1.36,.7),f=(2.85,6.5,1.35,.72,-3),
 s2=(.55,7.62,6.25,1.18,-.5),g=(7.95,.34,6.6,3.22,.4),h=(8.15,3.46,6.4,1.86,-.6),i=(7.95,5.24,5.9,1.08,.8),s3=(8.4,6.24,6.1,1.08,-.5),j=(7.95,7.36,6.5,1.32,.5))
b=art('lining.jpg',0,0,15,10)
for k in 'abcdef': b+=(label if k in 'ace' else sugar)(*([n[k],ord(k)] if k in 'ace' else [n[k]]))
b+=slip(n['s2'])
for k in ('j','s3','i','h','g'): b+=slip(n['s3']) if k=='s3' else sugar(n[k]) if k=='h' else label(n[k],ord(k)+3)
# the one long pin, taken twice through the cloth
b+=svg('<g stroke-linecap="round"><path d="M668 36L700 930" stroke="#120d08" stroke-opacity="0"/></g>')
def long_pin(x,y1,y2):
    seg=[];ys=y1;o=''
    return svg(f'<g transform="translate({x*100} {y1*100}) rotate(1.1)" stroke-linecap="round"><path d="M4 5V{(y2-y1)*100}" stroke="#120d08" stroke-opacity=".5" stroke-width="3" filter="url(#b05)"/><path d="M0 0V{(y2-y1)*100}" stroke="#77736c" stroke-width="2.6"/><path d="M-.7 0V{(y2-y1)*100}" stroke="#f3efe6" stroke-width=".9"/><circle cx="3" cy="5" r="7" fill="#120d08" opacity=".45" filter="url(#b05)"/><circle r="6.4" fill="#17161a"/><circle cx="-1.8" cy="-2" r="2" fill="#d9d9e2"/></g>')
def spin(x1,x2,y,gap):
    o=''
    for a,c in ((x1,gap[0]),(gap[1],x2)):
        o+=f'<path d="M{(a-x1)*100+3} 5H{(c-x1)*100+3}" stroke="#120d08" stroke-opacity=".5" stroke-width="3" filter="url(#b05)"/><path d="M{(a-x1)*100} 0H{(c-x1)*100}" stroke="#6f6b64" stroke-width="2.7"/><path d="M{(a-x1)*100} -.7H{(c-x1)*100}" stroke="#f6f2e9" stroke-width=".9"/>'
    g0,g1=(gap[0]-x1)*100,(gap[1]-x1)*100
    o+=f'<g fill="none" stroke="#2a2018" stroke-opacity=".45" filter="url(#b05)"><path d="M{g0} -9q5 9 0 19M{g1} -9q-5 9 0 19" stroke-width="2.4"/><path d="M{g0+9} -20q-6 20 4 42M{g1-9} -20q6 20 -4 42" stroke-width="1"/></g>'
    return svg(f'<g transform="translate({x1*100} {y*100}) rotate(-1.6)">{o}<circle cx="3" cy="5" r="7" fill="#120d08" opacity=".45" filter="url(#b05)"/><circle r="6.6" fill="#17161a"/><circle cx="-1.8" cy="-2" r="2" fill="#d9d9e2"/></g>')
for k,v in n.items():      # every other note has been on the pin and off it again
    if k in ('a','g','h','i','s3'): continue
    hx,hy=v[0]+v[2]*(.62 if k!='f' else .72),v[1]+.10
    b+=svg(''.join(f'<ellipse cx="{(hx+d)*100:.1f}" cy="{(hy+d*.03)*100:.1f}" rx="4.2" ry="3" fill="#7a4a22" opacity=".28"/><ellipse cx="{(hx+d)*100:.1f}" cy="{(hy+d*.03)*100:.1f}" rx="1.5" ry="1.2" fill="#1c120a" opacity=".9"/>' for d in ((0,.42) if k!='f' else (0,))))
b+=spin(6.2,8.62,.62,(7.02,7.72))
st_=lambda k,l=.32,t=.17,w=None,z=20:tx(*n[k],f'<div class="h-stent" style="left:{l}in;top:{t}in;width:{w or n[k][2]-.62}in;font-size:{z}pt;color:#1f1d1f;line-height:.96">{H(ct[k],.6,.9,.04)}</div>')
gs_=lambda k,l=.3,t=.17,w=None,z=19:tx(*n[k],f'<div class="h-garside" style="left:{l}in;top:{t}in;width:{w or n[k][2]-.55}in;font-size:{z}pt;color:#0e1834">{H(ct[k],.2,.4,.015)}</div>')
fl=lambda t:f'<i class="fil">{t}</i>'
lt=st_('a',w=5.35)+gs_('b',w=4.75)+st_('c',w=5.4)+gs_('d',w=5.2)+st_('e',w=5.4)+gs_('f',.36,.12,z=25)
lt+=tx(*n['s2'],f'<div class="p-crows ds" style="left:.36in;top:.27in;width:5.6in"><b>SHORT,</b> {fl("one shackle pin, brass.")} <b>FINE,</b> {fl("9 silver, to the foreman.")} The boy stops. If not made good by six on Friday, {fl("he rides the hook.")}</div>')
rt=st_('g',t=.36,z=20.5,l=.42)+gs_('h',t=.2,z=18)+st_('i')+st_('j')
rt+=tx(*n['s3'],f'<div class="p-crows ds" style="left:.36in;top:.25in;width:5.5in">{fl("Made good Friday, 5.40.")} <b>PLEDGES TO BE CHANGED</b> from Monday, {fl("the present two being on good terms.")}</div>')
FOL[N[0]+1]='pale';FOL[N[0]+2]='pale'
spread('light',b,lt,rt)

# ------------------------------------------------ 23-24 Twelve Doors, dark. somebody carrying a door
spread('dark',art('tallow.jpg',0,0,15,10),cap(3.5,.46,3.6,'Twelve Doors',FR['doors']),'')

# ------------------------------------------------ 25-26 the League card open, light. rhyme | twelve boxes
BL='#2a4a6b'
def girl(x,y,s,k,flip=1):
    "a block-cut skipping girl, about 100 units tall, feet at 0"
    legs=['M-7 -40L-13 -20L-24 -12L-21 -8L-7 -14L0 -36ZM3 -40L8 -20L4 -3L13 -2L13 -6L15 -22L11 -40Z','M-6 -40L-9 -22L-18 -8L-12 -5L-3 -20L1 -36ZM3 -40L13 -24L9 -8L16 -5L21 -26L11 -42Z','M-7 -40L-8 -18L-9 -3L0 -3L-1 -8L0 -36ZM2 -40L15 -30L6 -15L11 -11L23 -31L10 -44Z'][k%3]
    rope=['M-23 -57C-52 -10 -40 6 0 5C44 6 52 -12 25 -57','M-23 -57C-66 -112 -30 -134 0 -133C34 -134 66 -110 25 -57','M-23 -57C-74 -66 -78 -20 -40 2C10 16 66 -20 25 -57'][k%3]
    return f'<g transform="translate({x:.1f} {y:.1f}) scale({s*flip:.3f} {s:.3f})"><path d="{rope}" fill="none" stroke="{BL}" stroke-width="2.6"/><path d="{legs}" fill="{BL}"/><path d="M-6 -74C-9 -62 -13 -50 -21 -39Q0 -33 22 -40C13 -50 9 -62 7 -74Z" fill="{BL}"/><path d="M-6 -73L-24 -60L-22 -55L-6 -63ZM7 -73L25 -60L23 -55L7 -63Z" fill="{BL}"/><path d="M-9 -84C-10 -97 10 -99 10 -85C14 -82 15 -77 12 -74C8 -75 8 -78 7 -77C5 -73 -4 -73 -6 -77C-8 -77 -9 -75 -13 -74C-14 -78 -13 -82 -9 -84Z" fill="{BL}"/><path d="M-5 -83q5 -4 10 0q0 6 -5 7q-5 -1 -5 -7z" fill="#c7dbe6"/><path d="M-11 -52Q1 -48 13 -52" stroke="#c7dbe6" stroke-width="1.6" fill="none"/></g>'
def border(x,y,w,h,nx,ny,s):
    o='';k=0;m=s*58
    for i in range(nx):
        cx=x+w*(i+.5)/nx;o+=girl(cx,y+m*1.62,s,i,1 if i%2 else -1)+girl(cx,y+h-m*.18,s*.96,(0,2)[i%2],1 if i%2 else -1)
    t0=y+m*2.05;hh=h-m*5.0
    for j in range(ny):
        cy=t0+hh*(j+1)/ny-m*.16;o+=girl(x+m*.92,cy,s,j+2,1)+girl(x+w-m*.92,cy,s,j,-1)
    return f'<g filter="url(#stampsm)">{o}</g><g fill="none" stroke="{BL}" stroke-width="1.4"><rect x="{x+m*1.86:.1f}" y="{y+m*1.86:.1f}" width="{w-m*3.72:.1f}" height="{h-m*3.72:.1f}"/></g>'
SK='#a3c6dc'
def cardp(s,cl,gut,inner):
    x,y,w,h=[v*100 for v in s[:4]]
    r=random.Random(7);lick=''.join(f'<ellipse cx="{x+a}" cy="{y+c}" rx="{d}" ry="{e}" fill="#3a6484" opacity=".16"/>' for a,c,d,e in ([(300,300,50,26),(520,470,44,22),(170,620,40,20)] if gut=='l' else []))
    return rounded(s,SK,12,T_('fibre',.05)+T_('mottle',.05)+T_('fleck',.04)+P_(.14),tex_img('crease0.jpg',s,.42)+inner+fold(x-5,y+386,x+w+5,y+386,.7)+(f'<rect x="{x+w-40}" y="{y-5}" width="46" height="{h+10}" fill="url(#gR)" opacity=".3"/>' if gut=='r' else f'<rect x="{x}" y="{y-5}" width="40" height="{h+10}" fill="url(#gL)" opacity=".16"/>')+f'<path d="M{x-5} {y+h-3}q{w/2} -5 {w+10} 1" stroke="#fff" stroke-opacity=".5" stroke-width="2" fill="none"/>',cl=cl,lift=(.02,.01,.02,.06) if gut=='r' else (.01,.03,.07,.02))
CL=(.4,.36,7.1,9.0,0);CR=(7.5,.36,7.1,9.0,0)
gx0,gy0,bw,bh,gp=8.02,.72,1.97,1.62,.09
bx=''
for i in range(12):
    if i==11: xx,yy=gx0+2*(bw+gp),gy0+3*(bh+gp)
    else: xx,yy=gx0+(i%3)*(bw+gp),gy0+(i//3)*(bh+gp)
    bx+=f'<rect x="{xx*100:.1f}" y="{yy*100:.1f}" width="{bw*100}" height="{bh*100}" fill="#c4dcea" fill-opacity=".55" stroke="{BL}" stroke-width="1.5"/>'
b=bd('salt4')+cardp(CL,'ad','r',border(54,50,682,872,9,7,.62))+cardp(CR,'bc','l',bx+f'<path d="M802 {(gy0+4*(bh+gp)+1.42)*100:.0f}H1414" stroke="{BL}" stroke-width="1"/>')
lc=f'<div class="p-league lg" style="left:1.02in;top:1.12in;width:4.98in"><h3>THE SKIPPING LEAGUE</h3><p class="by2">Prizes by kindness of the Orchard Office</p><div class="rh">'+''.join(f'<p>{q(t)}</p>' for t in rhyme)+f'</div><p class="ru">{q(rule)}</p><p class="win">TWELVE DOORS WINS A PAIR OF SHOES.</p></div>'
rc=''
for i,t in enumerate(box):
    xx,yy=(gx0+(i%3)*(bw+gp)-7.5,gy0+(i//3)*(bh+gp)-.36)
    ex=f'<span class="h-missp" style="display:block;margin-top:3pt;font-size:18pt;line-height:1">(One door. Miss P.)</span>' if i==2 else ''
    rc+=f'<div style="left:{xx+.09:.2f}in;top:{yy+.05:.2f}in" class="p-league num">{i+1}.</div><div class="h-tace9" style="left:{xx+.13:.2f}in;top:{yy+(.36 if i!=10 else .10):.2f}in;width:{bw-.18:.2f}in;line-height:1.04;font-size:18pt;color:#26262a;{"text-indent:.3in;" if i==10 else ""}">{H(t,.6,1.1,.04)}{ex}</div>'
rc+=f'<div class="h-tace9" style="left:.56in;top:7.24in;width:6.1in;font-size:18pt;line-height:1.12;color:#26262a;transform:rotate(-.7deg)">{H("there isn"+chr(39)+"t any more down here and I am not let cross the tram lines",.6,1.1,.04)}</div>'
rc+=f'<div class="p-league" style="left:.54in;top:8.3in;font-size:15pt;white-space:nowrap"><b style="font-family:almenb;font-weight:400">Size of shoe:</b></div><div class="h-tace9" style="left:1.86in;top:8.27in;font-size:17.5pt;white-space:nowrap;color:#26262a">{H("can they be too big please so they last",.6,1.1,.04)}</div>'
spread('light',b,tx(*CL,lc),tx(*CR,rc))

# ------------------------------------------------ 27-28 the shoes, dark. the back of the card
BC=(9.0,5.12,5.3,4.2,-2.2)
stp=lambda t,l,tp,z,a:f'<div class="rst" style="left:{l}in;top:{tp}in;font-size:{z}pt;transform:rotate({a}deg)">{t}</div>'
bc=rounded(BC,'#86a9bf',10,T_('fibre',.05)+T_('mottle',.22)+T_('fleck',.06)+P_(.3),tex_img('crease1.jpg',BC,1)+tex_img('crease0.jpg',BC,.6)+fold(BC[0]*100+302,BC[1]*100-5,BC[0]*100+302,BC[1]*100+430,.8),dark=True,rim=.25,lift=(.03,.06,.13,.07))
spread('dark',art('shoes.jpg',0,0,15,10)+bc,'',tx(*BC,stp('TWELVE DOORS SEEN AND PASSED',.4,.5,26,.5)+stp('SHOES SENT TO DOOR 12.<br>CHILD NO LONGER AT ADDRESS.<br>RETURN TO STOCK',.4,2.05,26,-.4)))
