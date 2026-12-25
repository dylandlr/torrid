exec(open('words.py').read())
P_=lambda wave=.28,tooth=.3:T_('tooth',tooth,'soft-light')+T_('wave',wave,'soft-light')
S0=N[0];FOL={S0+k:'pale' for k in (2,10,14)}
H=lambda t,*a:hand(q(t),*a)
def art(n,x,y,w,h=None,extra=''): return f'<img class="pt" src="board/{n}" alt="" style="left:{x}in;top:{y}in;width:{w}in;{f"height:{h}in;" if h else ""}{extra}">'
def svg(b): return f'<svg class="fx" viewBox="0 0 1500 1000">{b}</svg>'
R2=random.Random(31)

# ------------------------------------------------ 1-2 opening, light. plaster and contents | the queue
left='<h1 class="title" style="left:.55in;top:.42in;width:6.8in">People and<br>Their Papers</h1>'
left+='<ol class="toc ink" style="left:.6in;top:3.72in;width:5.6in">'+''.join(f'<li><span>{t}</span><span>{pg(t.replace("&rsquo;",chr(39)))}</span></li>' for t in TOC)+'</ol>'
spread('light',bd('salt1')+art('pip.jpg',7.5,-.1,8.16,10.2),left,'')

# ------------------------------------------------ 3-4 How to Be Pip, dark. two leaves out of a copybook
PT=17.8;hp=PT/72*50   # half a line, svg units
A=(.42,1.86,6.72,7.62,-.5);B=(7.94,.36,6.7,9.1,.45)
def leaf(s,seed,stains):
    x,y,w,h,_=s;X,Y=x*100,y*100;r=random.Random(seed);o=''
    k=0;yy=Y+30
    while yy<Y+h*100-6:
        o+=f'<path d="M{X-5} {yy:.1f}H{X+w*100+5}" stroke="#4d6f8e" stroke-opacity="{.34 if k%2 else .13}" stroke-width=".7"/>';yy+=hp;k+=1
    o+=f'<path d="M{X+62} {Y-5}V{Y+h*100+5}" stroke="#a8473a" stroke-opacity=".5" stroke-width=".9"/>'
    for cx,cy,rx,ry,c,op in stains:
        el=f'cx="{X+cx}" cy="{Y+cy}" transform="rotate({r.uniform(-25,25):.0f} {X+cx} {Y+cy})"'
        o+=f'<g filter="url(#dye)" style="mix-blend-mode:multiply"><ellipse {el} rx="{rx*1.5}" ry="{ry*1.35}" fill="{c}" opacity="{op*.22:.2f}"/><ellipse {el} rx="{rx}" ry="{ry}" fill="{c}" opacity="{op*.62:.2f}"/><ellipse {el} rx="{rx}" ry="{ry}" fill="none" stroke="{c}" stroke-width="2.2" opacity="{op*.8:.2f}"/></g>'
    return sheet(*s,fill='#dbd3bd',dark=True,rim=.55,ed=('worn','worn','worn','torn'),tex=T_('fleck',.05)+T_('mottle',.07)+P_(.34),lift=(.02,.05,.06,.03),inner=o+fold(X-5,Y+h*50,X+w*100+5,Y+h*50,.55))
BL,MD,GR='#23508a','#8c2a22','#8a6a34'
sA=[(6,250,17,24,BL,.5),(662,540,20,27,BL,.42),(668,120,15,24,MD,.38),(660,310,18,24,GR,.4),(300,756,24,14,GR,.42),(8,560,16,24,MD,.34),(470,755,22,14,BL,.38),(420,4,22,13,GR,.4)]
sB=[(664,200,17,25,BL,.5),(5,300,16,22,GR,.42),(667,430,16,23,GR,.4),(7,660,17,26,BL,.45),(662,700,20,26,MD,.36),(250,904,24,14,MD,.32),(540,6,22,14,BL,.36),(120,4,20,12,GR,.38)]
def neve(L):
    o=''
    for n,t in L:
        if n=='h': o+=f'<p class="hh">{H(t,.25,.5)}</p>';continue
        if n=='lio': o+=f'<p class="lio">{H(t,1.6,3.5,.07)}</p>';continue
        if n=='iri': o+=f'<p class="iri">{H(t,.7,.9,.04)}</p>';continue
        t=H(t.replace('[d]','<span class="da">').replace('[/d]','</span>'),.25,.6)
        o+=f'<p><b>{n}</b>{t}</p>'
    return o
def leafbody(L,top): return f'<div class="copy" style="left:.72in;top:{top}in;width:5.72in">{neve(L)}'
sig=''
for i,(n,c) in enumerate(names+[('THE BABY','h-k12')]):
    cx,cy=(0,1.95,3.75)[i//5],(i%5)*.475
    a=R2.uniform(-3,3);dx,dy=R2.uniform(-.05,.09),R2.uniform(-.025,.025)
    body=n if c!='h-k12' else '<span class="bb" data-t="THE BABY">THE BABY</span> <span class="h-dara th" style="position:absolute;left:.1in;top:.42in">(she is thinking)</span>'
    sig+=f'<span class="{c} nm" style="left:{cx+dx:.2f}in;top:{cy+dy:.2f}in;transform:rotate({a if c!="h-k12" else -.8:.1f}deg)">{body}</span>'
left=cap(.5,.46,6.4,'How to Be Pip',FR['pip'])+tx(*A,leafbody(pip1,.24)+'</div>')
right=tx(*B,leafbody(pip2,.24)+f'<div class="sigs">{sig}</div></div>')
spread('dark',bd('tar1')+leaf(A,1,sA)+leaf(B,2,sB),left,right)

# ------------------------------------------------ 5-6 the drawer, all picture
spread('light',bd('salt2')+art('gloves.jpg',-.05,-.62,16.4),note(.5,8.98,1.5,'Relief Bank.<br>Pensions, closed.'),'')

# ------------------------------------------------ 7-8 The Sixteenth Pair, dark. blue flimsy, a glove pinned to it
F=(8.12,.42,6.38,9.0,.5);X,Y=F[0]*100,F[1]*100
r=random.Random(5);holes=''.join(f'<circle cx="{X+12+i*11.4:.1f}" cy="{Y+1.5}" r="2.5" fill="#0d0b09"/>' for i in range(56))
fl=sheet(*F,fill='#a9bcc6',dark=True,rim=.55,ed=('cut','cut','worn','cut'),tex=T_('fibre',.05)+T_('tooth',.2,'soft-light')+T_('wave',.62,'soft-light')+T_('crumple',.34,'soft-light'),lift=(.02,.05,.09,.04),
  inner=holes+f'<g fill="none" stroke="#1d2f42" stroke-opacity=".8"><rect x="{X+36}" y="{Y+36}" width="566" height="54" stroke-width="1.5"/><path d="M{X+124} {Y+77}H{X+590}" stroke-width=".8"/></g>'+fold(X-5,Y+300,X+645,Y+300,.5)+fold(X-5,Y+604,X+645,Y+604,.5))
gw,ga=7.35,17;gh=gw*649/2472;gcx,gcy=5.42,6.92;gx,gy=gcx-gw/2,gcy-gh/2
glove=f'<img class="pt" src="board/glove.png" alt="" style="left:{gx+.07}in;top:{gy+.1}in;width:{gw}in;transform:rotate({ga}deg);filter:brightness(0) blur(5px);opacity:.6">'+art('glove.png',gx,gy,gw,extra=f'transform:rotate({ga}deg);')
lx,ly=gw*.418,-gh*.12;ca,sa=math.cos(math.radians(ga)),math.sin(math.radians(ga));px,py=(gcx+lx*ca-ly*sa)*100,(gcy+lx*sa+ly*ca)*100
pin=svg(f'<g transform="translate({px:.1f} {py:.1f}) rotate(-24) scale(1.5)" stroke-linecap="round"><path d="M-25 0h52" stroke="#120d08" stroke-opacity=".5" stroke-width="2.6" filter="url(#b05)" transform="translate(4 4)"/><path d="M-26 0h12M8 0h20" stroke="#4c4a47" stroke-width="2"/><path d="M-26 -.6h12M8 -.6h20" stroke="#e8e4da" stroke-width=".8"/><path d="M-14 .5c1 1.6 2 1.6 3 2M8 .5c-1 1.6-2 1.6-3 2" stroke="#3b3a40" stroke-opacity=".6" stroke-width="1" fill="none"/><circle cx="30" cy="0" r="3.8" fill="#55524d"/><circle cx="29" cy="-1.2" r="1.4" fill="#fff"/></g>')
b='';ind=[0,.75,0,.5,0,1.1]
i=0
for k,t in pair:
    if k=='p': b+=f'<div class="p-relief" style="position:absolute;left:.44in;top:.52in;font-size:13pt"><span style="font-family:playsc">{t}</span></div>'
    elif k=='e' and i==0: b+=f'<div class="h-sela" style="position:absolute;left:1.36in;top:.47in;white-space:nowrap">{H(t,.12,.2,.01)}</div><div class="req" style="position:absolute;left:.44in;top:1.1in;width:5.5in">';i=1
    elif k=='e': b+=f'<p class="h-sela">{H(t,.12,.2,.01)}</p>'
    else: b+=f'<p class="h-stores">{H(t,.8,1.2,.04)}</p>'
spread('dark',bd('tar2')+fl+glove+pin,cap(.5,.46,6.4,'The Sixteenth Pair',FR['pair']),tx(*F,b+'</div>'))

# ------------------------------------------------ 9-10 A Wager, light. the gauger over the water, a leaf of the betting book on it
W_=(.5,3.4,5.95,6.05,-.9);X,Y=W_[0]*100,W_[1]*100
rl=''.join(f'<path d="M{X-5} {Y+96+i*27.8:.1f}H{X+610}" stroke="#7d6a86" stroke-opacity=".33" stroke-width=".8"/>' for i in range(18))
rl+=f'<path d="M{X+48} {Y-5}V{Y+615}M{X+52} {Y-5}V{Y+615}" stroke="#a03a30" stroke-opacity=".45" stroke-width=".8"/>'
gs=''.join(f'<ellipse cx="{X+a}" cy="{Y+b_}" rx="{c}" ry="{d}" fill="#5e3d10" opacity="{o}" filter="url(#grease)" style="mix-blend-mode:multiply"/>' for a,b_,c,d,o in [(530,480,92,64,.15),(120,560,105,40,.11),(580,130,42,74,.13),(16,60,44,56,.1)])
leafW=sheet(*W_,fill='#cfc4a3',rim=.45,ed=('cut','worn','worn','torn'),tex=T_('mottle',.16)+T_('fleck',.06)+P_(.4),lift=(.02,.04,.08,.03),inner=rl+gs+foldshade(X,Y,26,605,'l',.2)+fold(X+300,Y-5,X+300,Y+610,.35))
bet=f'''<div class="p-exch house">{q("The basin being also the grave of those off the ferry, bets on it are to be entered respectfully.")}</div>
<div class="bet"><p class="h-tull">{H("A. Tull bets Miss Sela 2 silver that the basin loses as much on the coldest day of the winter as on the hottest of the summer. He is fined for what goes.",.5,.8)}</p>
<p class="h-sela">{H("She takes it. Air is thirstier in August.",.12,.2,.01)}</p>
<p class="h-tull rd">{H("August, 688 cups.",.5,.8)}<br>{H("January, 688 cups.",.5,.8)}</p>
<p class="h-sela">{H("Paid.",.12,.2,.01)}</p>
<p class="h-sela">{H("I accept the figure. I have tried to divide it. It will go by two, four times over, and after that only by forty-three. S.",.12,.2,.01)}</p>
<p class="h-tull what">{H("43 what",.8,1.4)}</p></div>'''
spread('light',bd('salt3')+boardshadow(5.95,-1,10,12)+art('tull.jpg',5.95,-.62,9.3,11.63)+leafW,cap(.5,.46,4.9,'A Wager',FR['wager'])+tx(*W_,bet),'')

# ------------------------------------------------ 11-12 Certificate, dark. Berrin | engraved certificate out of its bread paper
C=(7.92,.17,6.78,9.42,.25);X,Y,CW,CH=C[0]*100,C[1]*100,C[2]*100,C[3]*100
def rope(x,y,w,h,t=11,rad=26):
    "an engraved rope round a rectangle: two outlines and the lay of the strands, each strand shaded with hatching"
    pts=[];st=1.0
    def add(a,b,nx,ny): pts.append((a,b,nx,ny))
    def line(x1,y1,x2,y2,nx,ny):
        L=math.hypot(x2-x1,y2-y1);n=int(L/st)
        for i in range(n): add(x1+(x2-x1)*i/n,y1+(y2-y1)*i/n,nx,ny)
    def arc(cx,cy,a0):
        n=int(rad*math.pi/2/st)
        for i in range(n):
            a=a0+math.pi/2*i/n;add(cx+rad*math.cos(a),cy+rad*math.sin(a),math.cos(a),math.sin(a))
    line(x+rad,y,x+w-rad,y,0,-1);arc(x+w-rad,y+rad,-math.pi/2);line(x+w,y+rad,x+w,y+h-rad,1,0);arc(x+w-rad,y+h-rad,0)
    line(x+w-rad,y+h,x+rad,y+h,0,1);arc(x+rad,y+h-rad,math.pi/2);line(x,y+h-rad,x,y+rad,-1,0);arc(x+rad,y+rad,math.pi)
    n=len(pts);m=round(n/12);per=n/m;d=[];hat=[];ed=['',''];f=t/2
    at=lambda s,o:(lambda p:(p[0]+p[2]*o,p[1]+p[3]*o))(pts[int(round(s))%n])
    for k in range(m):
        s=k*per
        def strand(sh):
            q_=[]
            for j in range(9):
                u=j/8;o=-f+t*u;e=s+sh+per*1.5*(u+.10*math.sin(2*math.pi*u))
                q_.append(at(e,o))
            return 'M'+'L'.join(f'{a:.1f} {b_:.1f}' for a,b_ in q_)
        d.append(strand(0))
        for z in (.16,.29,.42):
            q_=[]
            for j in range(5):
                u=.06+(.30-z*.25)*j/4*1.6;o=-f+t*u;e=s+per*z+per*1.5*(u+.10*math.sin(2*math.pi*u));q_.append(at(e,o))
            hat.append('M'+'L'.join(f'{a:.1f} {b_:.1f}' for a,b_ in q_))
    ol=''
    for sg in (-1,1):
        q_=[]
        for i in range(0,n,2):
            b_=.9*abs(math.sin(math.pi*i/per));a=at(i,sg*(f+b_));q_.append(f'{a[0]:.1f} {a[1]:.1f}')
        ol+='M'+'L'.join(q_)+'Z'
    return f'<g fill="none" stroke="#1c1610" stroke-linecap="round"><path d="{ol}" stroke-width=".85"/><path d="{"".join(d)}" stroke-width=".95"/><path d="{"".join(hat)}" stroke-width=".5"/></g>'
bord=rope(X+20,Y+20,CW-40,CH-40)+f'<rect x="{X+32}" y="{Y+32}" width="{CW-64}" height="{CH-64}" rx="18" fill="none" stroke="#1c1610" stroke-width=".6"/>'
wrap=sheet(7.72,.06,7.06,9.52,-1.0,fill='#b8a27c',dark=True,rim=.4,ed=('hacked','worn','torn','cut'),tex=T_('fibre',.08)+T_('fleck',.12)+T_('crumple',.7,'soft-light'),inner='')
ce=sheet(*C,fill='#e4dcc4',dark=True,rim=.6,ed=('cut',)*4,tex=T_('mottle',.05)+T_('tooth',.3,'soft-light')+T_('wave',.2,'soft-light'),lift=(.02,.03,.05,.03),inner=bord+fold(X-5,Y+CH/3,X+CW+5,Y+CH/3,.6)+fold(X-5,Y+2*CH/3,X+CW+5,Y+2*CH/3,.6))
cb=f'<div class="cert"><h2>Certificate of Drowning <span>No. 31</span></h2><p class="h-berrin top">{H(cert0,.4,.6)}</p>'
for a,v,n in cert: cb+=f'<p><span class="lb">{a}</span> <span class="h-ionaform">{H(v,.1,.2,.01)}</span> <span class="h-berrin">{H(n,.4,.6)}</span></p>'
cb+=f'<p class="h-berrin"><span style="float:right;margin:15.1pt .15in 0 0">{H("Mrs B Linn",.4,.6)}</span>{H(cert9,.4,.6)}</p></div>'
cb+=f'<div class="rul"><b>{ruling[0]}</b> {q(ruling[1])}<span>{ruling[2]}</span></div>'
spread('dark',bd('tar3')+art('berrin.jpg',-.82,-.46,8.5,10.63,extra='clip-path:inset(0 .18in 0 0);')+wrap+ce,cap(3.72,.55,3.3,'',FR['cert']),tx(*C,cb))

# ------------------------------------------------ 13-14 In Friday, Out Thursday, light. both sides of a pink ticket | Sef
K=(3.62,.42,3.42,1.94,1.3);G=(.42,2.5,6.72,7.06,-.5)
pk=T_('mottle',.3)+T_('tooth',.6,'soft-light')+T_('crumple',.45,'soft-light')
X,Y=K[0]*100,K[1]*100
sm=''.join(f'<text x="{X+178+R2.uniform(-7,7):.1f}" y="{Y+157+R2.uniform(-5,5):.1f}" font-family="bigsh" font-size="{R2.uniform(37,41):.1f}" letter-spacing="1.5" fill="#4c2875" opacity="{R2.uniform(.2,.42):.2f}" transform="rotate({R2.uniform(-6,3):.1f} {X+230} {Y+140})">{t}</text>' for t in ('17 08 30','24 03 91','06 58 32','31 80 47','13 26 09','28 95 63','20 41 38','07 39 85','14 60 52','27 73 98'))
front=sheet(*K,fill='#d79c97',tex=pk,ed=('worn',)*4,lift=(.02,.03,.05,.03),rim=.5,inner=f'<rect x="{X+13}" y="{Y+13}" width="316" height="168" fill="none" stroke="#3a1a1e" stroke-width="1.6" stroke-opacity=".75"/><g filter="url(#dye)" opacity=".55" style="mix-blend-mode:multiply">{sm}</g><g filter="url(#stamp)" style="mix-blend-mode:multiply">{sm}</g>'+fold(X+176,Y-5,X+176,Y+200,.8)+f'<circle cx="{X+312}" cy="{Y+30}" r="7" fill="#e9e6df"/><path d="M{X+305} {Y+30}a7 7 0 0 1 14 0" fill="none" stroke="#2a1512" stroke-opacity=".6" stroke-width="1.6"/>')
X,Y=G[0]*100,G[1]*100
fm=(G[0]+.24,G[1]+.22,5.5,4.72,-.2)
back=sheet(*G,fill='#d49a95',tex=pk,ed=('worn',)*4,lift=(.03,.04,.07,.03),rim=.5,inner=fold(X+335,Y-5,X+335,Y+710,.7)+fold(X-5,Y+350,X+680,Y+350,.4))
form=sheet(*fm,fill='#e0d9c6',tex=T_('mottle',.08)+P_(.45)+T_('crumple',.15,'soft-light'),ed=('cut','cut','cut','cut'),lift=(.004,.008,.008,.004),rim=.5,inner=''.join(f'<path d="M{fm[0]*100+16} {fm[1]*100+59+i*23.6:.1f}H{fm[0]*100+525}" stroke="#3a1a1e" stroke-opacity=".28" stroke-width=".7"/>' for i in range(18)))
ft=f'<div class="p-pawn" style="left:.28in;top:.24in;width:2.95in"><span class="hd">LINN, Mrs.</span><br>{q(chr(79)+"ne pair man" + chr(39) + "s boots.")}<br>Lent, 6 coppers. To redeem, 6 and a half.</div>'
bk=f'<div class="stm"><span class="p-pawn"><span class="hd">STATEMENT, AS SPOKEN.</span></span>'+''.join(f'<p class="h-graul">{H(t,.35,.6,.02)}</p>' for t in st)+'</div>'
bk+=f'<div class="h-graul gn v">{H(gr[0],.3,.5,.02)}</div><div class="h-graul gn" style="left:.3in;top:5.12in;width:3.75in">{H(gr[1],.3,.5,.02)}</div><div class="h-graul gn" style="left:4.25in;top:5.12in;width:2.34in">{H(gr[2],.3,.5,.02)}</div><div class="h-graul gn" style="left:4.25in;top:6.2in;width:2.34in">{H(gr[3],.3,.5,.02)}</div>'
spread('light',bd('salt4')+art('sef.jpg',7.5,-.12,8.2,10.26)+back+form+front,cap(.5,.46,2.95,'In Friday,<br>Out Thursday',FR['friday'],'sm')+tx(*K,ft)+tx(*G,bk),'')

# ------------------------------------------------ 15-16 Sunday egg, all picture
spread('dark',bd('tar1')+art('egg.jpg',-.1,-.95,15.2),'',note(12.2,.52,2.3,'Sunday at the Cutlers’. An egg for three.'))

# ------------------------------------------------ 17-18 To Tie the Mint, light. the bunch laid down, the strip off it, front and back
S1=(.42,5.72,14.1,1.72,.25);S2=(.5,7.66,14.1,1.86,-.2)
KN=(208,668,712,1118,1322)
def strip(s,seed):
    x,y,w,h,_=s;X,Y=x*100,y*100;r=random.Random(seed);o=''
    for c in KN:   # where the knot went: a pinch of facets, each catching the light or losing it
        c+=r.uniform(-9,9);n=r.choice((4,5));a=[r.uniform(-5,5)+(-24+48*k/n) for k in range(n+1)];b_=[v*.62+r.uniform(-5,5)+r.uniform(-7,7) for v in a]
        if r.random()<.5: a,b_=b_,a
        for k in range(n):
            up=k%2;d_=f'M{X+c+a[k]:.1f} {Y-6}L{X+c+a[k+1]:.1f} {Y-6}L{X+c+b_[k+1]:.1f} {Y+h*100+6}L{X+c+b_[k]:.1f} {Y+h*100+6}Z'
            o+=f'<path d="{d_}" fill="{"#fffaf0" if up else "#2c2412"}" opacity="{r.uniform(.1,.24) if up else r.uniform(.03,.08):.2f}" filter="url(#b05)"/>'
        for k in range(n+1): o+=fold(X+c+a[k],Y-5,X+c+b_[k],Y+h*100+5,r.uniform(.25,.6))
        o+=f'<rect x="{X+c-34}" y="{Y-5}" width="68" height="{h*100+10}" fill="#5a5a2c" opacity=".09" filter="url(#dab)" style="mix-blend-mode:multiply"/>'
    return sheet(*s,fill='#d8d2be',tex=T_('mottle',.1)+T_('fleck',.05)+P_(.55,.3),ed=('hacked','cut','hacked','cut'),lift=(.03,.06,.05,.05),rim=.5,inner=o)
X,Y=S1[0]*100,S1[1]*100
ros=f'<g fill="none" stroke="#1e2123" stroke-opacity=".8"><path d="M{X+38} {Y+76}H{X+1370}" stroke-width="1.6"/><path d="M{X+38} {Y+140}H{X+1370}" stroke-width=".7"/><path d="M{X+212} {Y+76}V{Y+200}M{X+668} {Y+76}V{Y+200}M{X+745} {Y+76}V{Y+200}M{X+905} {Y+76}V{Y+200}M{X+1065} {Y+76}V{Y+200}M{X+1225} {Y+76}V{Y+200}" stroke-width=".7"/></g>'
s1=strip(S1,3);s1=s1.replace('</g>\n<path d="M',ros+'</g>\n<path d="M',1) if '</g>\n<path d="M' in s1 else s1
fr=f'<div class="p-min" style="left:.4in;top:.26in;width:6in"><span class="hd">GAUGE OFFICE, DUTIES.</span></div><div class="p-min" style="left:.5in;top:.93in;width:1.4in;font-size:13pt"><s>A. Pell</s></div><div class="p-min ap" style="left:2.3in;top:.87in;width:4.4in">{H("To Salt Apron from Monday, for her health",.2,.4,.01)}</div>'
bl=f'<div class="h-ada" style="left:.4in;top:.17in;width:6.2in;line-height:1.38"><p>{H("They ask: rain came down because of the pear dust in people"+chr(39)+"s chests. The blue in the water has killed it. After the war, how do we get it back?",.15,.3,.01)}</p><p>{H("Keep some people off the blue, shut up together, so they go on giving it to each other. How many?",.15,.3,.01)}</p><p>{H("Off the blue and coughing at harvest. Still coughing by spring:",.15,.3,.01)}</p></div>'
br=f'<div class="h-ada" style="left:7.48in;top:.15in;width:2.1in">'+'<br>'.join(H(t,.15,.3,.01) for t in ("Lodging house, 12. None","Ropewalk, 26. None","Choir, shut loft, 38. Three","Prison hulk, 41. All"))+f'</div><div class="h-ada" style="left:9.75in;top:.15in;width:4.1in">'+'<br>'.join(H(t,.15,.3,.01) for t in ("Forty holds. Say 44, then somebody can have a cold.","Two years at most. Good beds. Ask them first.","Owe Nessa 3 coppers, stockings."))+'</div>'
br+=f'<div class="h-nessa" style="left:7.48in;top:1.2in;width:6.25in">{H("Mint not for sale. KEEP THE STRIP. Mrs. Crane"+chr(39)+"s girl is home from the salt pans, engaged to a cooper with one ear, and says I am not to look for my 3 coppers.",.3,.5,.02)}</div>'
spread('light',bd('salt2')+art('bunch.jpg',2.0,-2.42,13.4,extra='mix-blend-mode:multiply;')+s1+strip(S2,8),cap(.5,.46,3.6,'To Tie the Mint',FR['mint'])+tx(*S1,fr)+tx(*S2,bl),tx(*S2,br))

# ------------------------------------------------ 19-20 Ossa's Prices, dark. the soap box lid | pension day
O=(.5,2.42,6.45,6.98,-.7);X,Y,w,h=[v*100 for v in O[:4]]
r=random.Random(12);chips=''
for _ in range(17):   # paint gone from the edges, wood under it
    sd=r.randrange(4);L_=r.uniform(9,58);D_=r.uniform(4,15);n=26;nz=fbm(n,.6);t0=r.uniform(10,(w if sd<2 else h)-70)
    pp=[(t0+L_*k/n,max(0,D_*abs(math.sin(math.pi*k/n))**.6+nz[k]*2.4)) for k in range(n+1)]
    f_={0:lambda u,v:(X+u,Y+v),1:lambda u,v:(X+u,Y+h-v),2:lambda u,v:(X+v,Y+u),3:lambda u,v:(X+w-v,Y+u)}[sd]
    base=[f_(t0+L_,-4),f_(t0,-4)];dd=path([f_(u,v) for u,v in pp]+base)
    chips+=f'<path d="{dd}" fill="#fffdf4" opacity=".75" transform="translate(1.1 1.3)"/><path d="{dd}" fill="#5d4229"/><path d="{dd}" fill="#1d1209" opacity=".45" filter="url(#fibre2)"/><path d="{path([f_(u,v) for u,v in pp])[:-1]}" fill="none" stroke="#1d1209" stroke-opacity=".55" stroke-width=".9"/>'
planks=''.join(f'<path d="M{X-5} {Y+k}H{X+w+5}" stroke="#2a1d10" stroke-opacity=".5" stroke-width="1.3" filter="url(#wob)"/><path d="M{X-5} {Y+k+1.6}H{X+w+5}" stroke="#fff" stroke-opacity=".6" stroke-width="1"  filter="url(#wob)"/>' for k in (232,470))
lid=sheet(*O,fill='#dcd8ca',dark=True,rim=.7,ed=('worn',)*4,tex=T_('fibre',.07)+T_('mottle',.2)+T_('tooth',.5,'soft-light')+T_('wave',.3,'soft-light'),lift=(.07,.09,.13,.1),inner=planks+f'<rect x="{X-10}" y="{Y-10}" width="{w+20}" height="{h+20}" filter="url(#blister)" opacity=".8" style="mix-blend-mode:hard-light"/>'+chips+f'<circle cx="{X+w/2}" cy="{Y+38}" r="5" fill="#1a1009"/>')
nx,ny=X+w/2,Y+38
nail=svg(f'<path d="M{nx+2} {ny+3}l16 20" stroke="#100b06" stroke-opacity=".5" stroke-width="6" stroke-linecap="round" filter="url(#b2)"/><circle cx="{nx}" cy="{ny}" r="7.5" fill="#3b3531"/><circle cx="{nx}" cy="{ny}" r="7.5" fill="none" stroke="#0d0906" stroke-width="1"/><path d="M{nx-4.6} {ny-2.6}a5.4 5.4 0 0 1 5 -2.8" stroke="#d8d0c2" stroke-width="1.5" fill="none" stroke-linecap="round"/>')
def moth(x,y,w,a): return f'<img class="pt" src="board/moth.png" alt="" style="left:{x+.05}in;top:{y+.07}in;width:{w}in;transform:rotate({a}deg);filter:brightness(0) blur(3px);opacity:.55">'+art('moth.png',x,y,w,extra=f'transform:rotate({a}deg);')
L=["SHEET, somebody died in it, 3. I can tell","CONTRACT SHEETS, 1 each, 3 silver 7 nightly. Not your business","WRINGINGS OF SAME, 2 the cup. No blue. Pears. Children same price","Will it cure my cough. No, you will get one"]
big=lambda t:f'<span style="font-size:35pt">{H(t,.8,.8,.03)}</span>'
lt='<div class="h-ossa tar" style="left:.5in;top:.62in;width:5.62in"><p style="display:flex;justify-content:space-between;padding-right:.35in">'+big("SHIRT, 1")+' '+big("SHEET, 2")+'</p>'+''.join(f'<p>{H(t,.7,.8,.03)}</p>' for t in L)+'<p style="margin:0">'+big("NO CREDIT, NESSA")+'</p></div>'
spread('dark',bd('tar3')+art('pension.jpg',7.3,-.1,8.36,10.45,extra='clip-path:inset(0 0 0 .2in);')+lid+nail+moth(1.0,1.86,1.18,-14)+moth(5.5,1.98,.98,21),cap(.5,.46,6.3,q("Ossa's Prices"),FR['ossa'])+tx(*O,lt),'')
