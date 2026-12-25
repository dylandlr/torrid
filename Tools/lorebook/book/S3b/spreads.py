# People and Their Papers, second half. pictures: tools/mkart.py, then tools/mkfix.py. words: tools/mkwords.py
exec(open('words.py').read())
FOL.clear()
P_=lambda wave=.28,tooth=.3:T_('tooth',tooth,'soft-light')+T_('wave',wave,'soft-light')
ln=lambda a,b,c,d,col='#25282a',o=.5,w=.8:f'<path d="M{a:.1f} {b:.1f}L{c:.1f} {d:.1f}" stroke="{col}" stroke-opacity="{o}" stroke-width="{w}" fill="none"/>'
g_=lambda s:f'<svg class="fx" viewBox="0 0 1500 1000">{s}</svg>'
def psheet(pts,kinds='cut',rot=0,fill='#ccc',tex='',lift=(.02,.03,.055,.03),inner='',dark=False,holes=(),rim=.35,box=None):
    "a sheet of any shape: pts clockwise in inches, one edge kind per side; holes (x,y,r) in inches"
    if isinstance(kinds,str): kinds=[kinds]*len(pts)
    xs=[a for a,b in pts];ys=[b for a,b in pts];x,y,w,h=box or (min(xs),min(ys),max(xs)-min(xs),max(ys)-min(ys))
    core=[];top=[]
    for i,(a,k) in enumerate(zip(pts,kinds)):
        b=pts[(i+1)%len(pts)];L=math.hypot(b[0]-a[0],b[1]-a[1])*100;n=max(1,int(L/2.2))
        if k=='line': e=([0]*(n+1),[0]*(n+1))
        else: e=edge(n,k)
        nx,ny=-(b[1]-a[1])*100/L,(b[0]-a[0])*100/L
        for j in range(n):
            px,py=(a[0]+(b[0]-a[0])*j/n)*100,(a[1]+(b[1]-a[1])*j/n)*100;q=e[0][j];r=q+e[1][j]
            core.append((px+nx*q,py+ny*q));top.append((px+nx*r,py+ny*r))
    def hp(dx=0,dy=0): return ''.join(f'M{hx*100-hr*100+dx:.1f} {hy*100+dy:.1f}a{hr*100:.1f} {hr*100:.1f} 0 1 0 {hr*200:.1f} 0a{hr*100:.1f} {hr*100:.1f} 0 1 0 {-hr*200:.1f} 0Z' for hx,hy,hr in holes)
    UID[0]+=1;u=f's{UID[0]}';d0=path(core)+hp();d=path(top)+hp();sh=[]
    for a,b in core:
        s=(a/100-x)/w;t=(b/100-y)/h;l=(1-s)*(1-t)*lift[0]+s*(1-t)*lift[1]+s*t*lift[2]+(1-s)*t*lift[3];sh.append((a+l*80,b+l*100))
    ml=sum(lift)*25;ds=path(sh)+hp(ml*.8,ml);o=.85 if dark else .46;c=f'{(x+w/2)*100:.1f} {(y+h/2)*100:.1f}'
    hr=''.join(f'<path d="M{hx*100-q*100:.1f} {hy*100:.1f}a{q*100:.1f} {q*100:.1f} 0 0 1 {q*200:.1f} 0" fill="none" stroke="#1a120a" stroke-opacity=".5" stroke-width="1" transform="rotate(-45 {hx*100:.1f} {hy*100:.1f})"/>' for hx,hy,q in holes)
    return f'''<svg class="fx" viewBox="0 0 1500 1000"><defs><clipPath id="{u}"><path d="{d}" clip-rule="evenodd"/></clipPath></defs><g transform="rotate({rot} {c})" fill-rule="evenodd">
<path d="{ds}" fill="#120d08" opacity="{o}" filter="url(#b2)"/><path d="{ds}" fill="#120d08" opacity="{o*.3}" filter="url(#b6)"/>
<path d="{d0}" fill="{fill}"/><path d="{d0}" fill="#fff" opacity=".38"/><g clip-path="url(#{u})" style="isolation:isolate"><path d="{d}" fill="{fill}"/>{tex.replace('@',f'x="{x*100-10}" y="{y*100-10}" width="{w*100+20}" height="{h*100+20}"')}{inner}</g>
<path d="{d}" fill="none" stroke="#fff" stroke-opacity="{rim}" stroke-width=".9" transform="translate(.5 .6)" clip-path="url(#{u})"/>
<path d="{d0}" fill="none" stroke="#1a120a" stroke-opacity=".3" stroke-width=".6"/>{hr}</g></svg>'''
def cord(d,col='#8c2018',w=2.2,sh=2.2,op=.5):
    "a thread or string lying on the board, with its shadow, its dark side and its lit side"
    return f'<path d="{d}" transform="translate({sh*.8:.1f} {sh})" stroke="#120d08" stroke-opacity="{op}" stroke-width="{w*1.15:.1f}" fill="none" stroke-linecap="round" filter="url(#b05)"/><path d="{d}" stroke="#2a0a06" stroke-width="{w}" fill="none" stroke-linecap="round" stroke-opacity=".9"/><path d="{d}" stroke="{col}" stroke-width="{w*.82:.2f}" fill="none" stroke-linecap="round"/><path d="{d}" transform="translate({-w*.18:.2f} {-w*.22:.2f})" stroke="#fff" stroke-opacity=".34" stroke-width="{w*.28:.2f}" stroke-dasharray="{w*.9:.1f} {w*.7:.1f}" fill="none"/>'
def seam(x1,y1,x2,y2,n,ln_=11,seed=1,col='#97261c',w=2.1):
    "whip stitches over the join of two papers"
    r=random.Random(seed);o='';L=math.hypot(x2-x1,y2-y1);ux,uy=(x2-x1)/L,(y2-y1)/L
    for i in range(n):
        t=(i+.5)/n*L+r.uniform(-2.5,2.5);cx,cy=x1+ux*t,y1+uy*t;a=ln_*r.uniform(.8,1.15);b=ln_*r.uniform(.8,1.15);s=ln_*.36+r.uniform(-1.5,1.5)
        p=(cx-uy*-a-ux*s,cy+ux*-a-uy*s);q=(cx+uy*-b+ux*s,cy-ux*-b+uy*s)
        o+=''.join(f'<ellipse cx="{e[0]:.1f}" cy="{e[1]:.1f}" rx="1.9" ry="1.6" fill="#1a0f08" opacity=".75"/>' for e in(p,q))
        o+=cord(f'M{p[0]:.1f} {p[1]:.1f}Q{cx+r.uniform(-2,2):.1f} {cy+r.uniform(-2,2):.1f} {q[0]:.1f} {q[1]:.1f}',col,w,1.4,.45)
    return o
def full(img,note_='',pos='l'):
    b=f'<img class="pt" src="board/{img}.jpg" alt="" style="left:0;top:0;width:15in;height:10in">'
    FOL[N[0]+1]='pale';FOL[N[0]+2]='pale'
    spread('dark',b,note_ if pos=='l' else '',note_ if pos=='r' else '')
H=lambda t,*a:hand(t,*(a or (.3,.5,.02)))

# ================================================================ 1-2 Sums on a Lozenge Box, light. the picture hangs over the gutter, the opened carton lies under it
w=W['sums']
gt,gb=6.02,8.98                                   # body of the carton
X0=.78;X=[X0,3.86,7.5,10.58,14.2]                 # creases
pts=[(X0-.36,gt+.12),(X0,gt),(X0+.1,gt),(X0+.16,5.42),(X0+.4,5.3),(3.4,5.3),(3.68,5.42),(3.76,gt),(3.86,gt),(3.96,gt),(4.06,5.56),(7.24,5.56),(7.4,gt),(7.6,gt),(7.7,5.36),(10.34,5.36),(10.5,gt),(10.66,gt),(10.9,5.66),(13.9,5.66),(14.1,gt),(14.2,gt),
 (14.2,gb),(14.08,gb),(13.86,9.42),(10.94,9.42),(10.7,gb),(10.5,gb),(10.4,9.62),(7.72,9.62),(7.58,gb),(7.4,gb),(7.26,9.44),(4.1,9.44),(3.94,gb),(2.05,gb),(1.72,8.78),(1.55,8.5),(1.2,8.36),(1.02,8.1),(X0,7.98),(X0-.36,7.86)]
k=['cut']*len(pts)
for i in range(len(pts)-7,len(pts)-2): k[i]='torn'
cr=''.join(fold(a*100,gt*100-4,a*100,gb*100+4,1.5) for a in X[:4])+''.join(fold(a*100,b*100,c*100,b*100,1.4) for a,c,b in[(X0+.1,3.76,gt),(3.96,7.4,gt),(7.6,10.5,gt),(10.66,14.1,gt),(10.7,14.08,gb),(7.58,10.5,gb),(3.94,7.4,gb)])
sd=foldshade(X[1]*100,520,46,470,'l',.13)+foldshade(X[2]*100-46,520,46,470,'r',.15)+foldshade(X[2]*100,520,40,470,'l',.10)+foldshade(X[3]*100,520,46,470,'l',.13)+foldshade(40,gt*100-60,1400,60,'b',.10)+foldshade(40,gb*100,1400,60,'t',.12)
box_=psheet(pts,k,0,'#c9c2b1',T_('fleck',.30)+T_('mottle',.12)+P_(.34,.36),(.05,.04,.06,.05),cr+sd)
base=bd('salt2')+boardshadow(4.0,-1,12,8.33)+f'<img class="pt" src="board/blanket.jpg" alt="" style="left:4.0in;top:0;width:11.1in;height:7.4in">'+box_
M=lambda idx:''.join(f'<p>{H(w[i],.25,.4,.015)}</p>' for i in idx)
b1=f'<div class="h-mara" style="left:{X0+.2}in;top:{gt+.2}in;width:2.75in"><p>{H(w[0],.25,.4,.015)}</p><p class="s">{H(w[1],.25,.4,.015)}</p>{M([2])}</div><div class="h-mara" style="left:{X0+.86}in;top:{gt+2.16}in;width:2.2in;white-space:nowrap">{M([3])}</div>'
b2=f'<div class="h-mara" style="left:4.08in;top:{gt+.2}in;width:3.06in">{M([4,5,6,7])}</div>'
b3=f'<div class="h-mara" style="left:7.86in;top:{gt+.2}in;width:2.58in">{M([8,9,10])}</div>'
b4=f'<div class="h-mara" style="left:10.84in;top:{gt+.2}in;width:3.3in">{M([11,12,13])}</div>'
F_=lambda b:f'<div class="tx" style="left:0;top:0;width:15in;height:10in">{b}</div>'
spread('light',base,cap(.5,.46,3.1,'Sums on a<br>Lozenge Box',FR['sums'])+F_(b1+b2),F_(b3+b4))

# ================================================================ 3-4 Noises in the Pipe, dark. the house stands the height of the page; the guard's sheet
w=W['pipe'];s=(7.94,.3,6.62,9.1,.5);sx,sy=s[0]*100,s[1]*100;pt=100/72
rl=''.join(ln(sx-5,sy+66+i*18*pt,sx+670,sy+66+i*18*pt,'#5b7f93',.30,.7) for i in range(35))
rl+=ln(sx+76,sy-5,sx+76,sy+930,'#a2402f',.55,.9)+ln(sx+79,sy-5,sx+79,sy+930,'#a2402f',.55,.9)+ln(sx+596,sy-5,sx+596,sy+930,'#a2402f',.4,.8)
sp=f'''<svg class="fx" viewBox="0 0 1500 1000"><defs><filter id="sil" x="-30%" y="-30%" width="160%" height="160%"><feColorMatrix values="0 0 0 0 .05  0 0 0 0 .035  0 0 0 0 .02  0 0 0 .8 0"/><feGaussianBlur stdDeviation="4"/></filter></defs></svg>'''
sp=f'<img class="pt" src="board/spoonsh.png" alt="" style="left:12.68in;top:-.17in;width:2.4in;transform:rotate(32deg)"><img class="pt" src="board/spoon.png" alt="" style="left:13.0in;top:.06in;width:1.56in;transform:rotate(32deg)">'
tape=lambda x,y,w_,h_,r:sheet(x,y,w_,h_,r,fill='#c8b896',tex=T_('fleck',.12)+P_(.5,.8),ed=('cut','torn','cut','torn'),lift=(.004,.006,.01,.006),rim=.5,inner=''.join(ln(x*100-5,y*100+i*2.1,(x+w_)*100+5,y*100+i*2.1,'#6b5633',.22,.5) for i in range(20)))
base=bd('tar2')+f'<img class="pt" src="board/pipes.jpg" alt="" style="left:.78in;top:-.12in;width:8.04in;height:10.24in;-webkit-mask-image:linear-gradient(to right,transparent .1in,#000 1.2in,#000 6.5in,transparent 7.6in);mask-image:linear-gradient(to right,transparent .1in,#000 1.2in,#000 6.5in,transparent 7.6in)">'+sheet(*s,fill='#d3c7a4',dark=True,rim=.5,ed=('cut','cut','worn','cut'),tex=T_('mottle',.07)+T_('fibre',.03)+P_(.32),inner=rl+fold(sx-10,sy+462,sx+680,sy+462,.7))+sp+tape(12.62,1.86,1.1,.3,24)
def ent(l,wid=''):
    t,b=re.match(r'<b>(.+?)</b> (.*)',l).groups();a,*r=b.split(' ')
    return f'<p class="e"{wid}><i class="tm">{H(t,.5,.9,.03)}</i><b class="wet">{H(a,.5,.9,.03)}</b> {H(" ".join(r),.5,.9,.03)}</p>'
tl=''.join(ent(w[i],' style="margin-right:1.35in"' if i<3 else '') for i in range(7))
rin=re.sub('</?em>','',w[7])
right=tx(*s,f'<div class="h-toller" style="left:.12in;top:.5in;width:5.86in">{tl}</div><div class="h-rinn" style="left:.92in;top:5.82in;width:5.2in;transform:rotate(-1deg)">{hand(rin,.4,.7,.02)}</div><div class="h-toller" style="left:.12in;top:8.55in;width:6.2in">{ent(w[8])}</div>')
FOL[N[0]+1]='pale'
spread('dark',base,cap(.5,.5,1.88,'Noises in<br>the Pipe',FR['pipe']),right)

# ================================================================ 5-6 the president, full
full('president',note(.62,.6,2.6,'One of a great many.','pale'))

# ================================================================ 7-8 Nan Cutler, light. the copied leaf left, the Keeper on the plaster right
w=W['nan'];s=(.44,1.9,6.66,7.46,-.35);sx,sy=s[0]*100,s[1]*100;lh=17.4*pt
rl=''.join(ln(sx-5,sy+42+i*lh,sx+680,sy+42+i*lh,'#6f8fb8',.24,.6) for i in range(31))+ln(sx+30,sy-5,sx+30,sy+780,'#6f8fb8',.55,.8)+ln(sx+33,sy-5,sx+33,sy+780,'#6f8fb8',.55,.8)
leaf=sheet(*s,fill='#dfe3e2',tex=P_(.12,.24),ed=('cut',)*4,lift=(.015,.02,.03,.015),rim=.6,inner=rl+fold(sx+333,sy-10,sx+333,sy+790,.8)+fold(sx-10,sy+381,sx+690,sy+381,.8))
KW=8.35;base=bd('salt4')+f'<img class="pt" src="board/keeper.jpg" alt="" style="left:7.02in;top:-.42in;width:{KW}in;height:{KW*2150/1700:.3f}in;clip-path:inset(0 0 0 .48in);mix-blend-mode:multiply">'+leaf
def kp(l): return '<p>'+re.sub('</?em>','',l).replace('<b>','<u>').replace('</b>','</u>')+'</p>'
pen=w[11].replace('<em>[pencil]</em> ','')
left=cap(.5,.46,6.5,'At the Wedding of Nan Cutler',FR['nan'])+tx(*s,f'<div class="h-keeper" style="left:.46in;top:.14in;width:6.06in">{"".join(kp(l) for l in w[:11])}</div><div class="h-hall" style="left:.75in;top:5.72in;width:5.6in;transform:rotate(-3deg)">{hand(pen,.8,1.4,.05)}</div>')
FOL[N[0]+2]='pale'
spread('light',base,left,'')

# ================================================================ 9-10 the wedding, full
full('wedding')

# ================================================================ 11-12 The Crossing, dark. tickets one and two, sewn; the heron wall
w=W['cross']
TK=T_('fleck',.26)+T_('mottle',.10)+T_('tooth',.30,'soft-light')+T_('wave',.40,'soft-light')
PINK='#cda894'
def thumb(x,y,r,o=.2): return f'<g filter="url(#b6)" style="mix-blend-mode:multiply">'+''.join(f'<ellipse cx="{x+dx*r}" cy="{y+dy*r}" rx="{r*a}" ry="{r*b}" fill="#8a5a30" opacity="{o*.15}"/>' for dx,dy,a,b in((0,0,1.5,1.1),(.2,.3,1.0,.8),(-.2,-.3,.9,.7)))+'</g>'
def ticket(x,y,w_,h_,corner,rot=0,inner='',dark=False,lift=(.02,.03,.05,.03),hole=None,edges=None):
    "corner: which of tl,tr,br,bl are clipped"
    c=.34;p=[];ks=[];e=edges or ('worn',)*4
    p+=[(x,y+c),(x+c,y)] if 'tl' in corner else [(x,y)];ks+=['cut'] if 'tl' in corner else [];ks+=[e[0]]
    p+=[(x+w_-c,y),(x+w_,y+c)] if 'tr' in corner else [(x+w_,y)];ks+=['cut'] if 'tr' in corner else [];ks+=[e[1]]
    p+=[(x+w_,y+h_-c),(x+w_-c,y+h_)] if 'br' in corner else [(x+w_,y+h_)];ks+=['cut'] if 'br' in corner else [];ks+=[e[2]]
    p+=[(x+c,y+h_),(x,y+h_-c)] if 'bl' in corner else [(x,y+h_)];ks+=['cut'] if 'bl' in corner else [];ks+=[e[3]]
    return psheet(p,ks,rot,PINK,TK,lift,inner,dark,[hole] if hole else [],rim=.35,box=(x,y,w_,h_))
def front(x,y,w_,h_):
    "the printed front of a laundry ticket, seen through from the back: boxes and rules only"
    X_,Y_,W_,H_=x*100,y*100,w_*100,h_*100;c='#5a2a22'
    q=f'<rect x="{X_+34}" y="{Y_+44}" width="{W_-68}" height="{H_-84}" fill="none" stroke="{c}" stroke-width="3.2"/><rect x="{X_+40}" y="{Y_+50}" width="{W_-80}" height="{H_-96}" fill="none" stroke="{c}" stroke-width="1"/><path d="M{X_+W_*.68:.0f} {Y_+50}V{Y_+H_-46}" stroke="{c}" stroke-width="1.4"/><rect x="{X_+58}" y="{Y_+66}" width="{W_*.5:.0f}" height="34" fill="{c}" opacity=".5"/>'
    n=int((H_-190)//44)
    q+=''.join(f'<path d="M{X_+40} {Y_+140+i*44}H{X_+W_-40}" stroke="{c}" stroke-width="1.1"/>' for i in range(n+1))
    return f'<g opacity=".12" filter="url(#b05)">{q}</g>'
A=(7.96,.5,6.56,4.42);B=(8.0,4.93,6.52,4.36)
HW=8.3
base=bd('salt2')+f'<div style="position:absolute;left:0;top:0;width:7.5in;height:10in;overflow:hidden">{bd("tar3")}<img class="pt" src="board/heron4.jpg" alt="" style="left:-.05in;top:.5in;width:{HW}in;height:{HW*2150/1709:.3f}in;-webkit-mask-image:linear-gradient(to bottom,transparent .02in,#000 .8in);mask-image:linear-gradient(to bottom,transparent .02in,#000 .8in)"></div>'
base+=ticket(*A,('tl','tr'),hole=(11.24,.72,.09),lift=(.03,.04,.03,.03),inner=front(*A)+tide(1440,440,150,80,o=.3,seed=5,fillo=.10)+thumb(806,300,40,.8)+foldshade(780,472,680,20,'b',.16))
base+=ticket(*B,('br',),lift=(.02,.02,.06,.03),inner=front(*B)+thumb(1448,700,46,.8)+thumb(812,860,34,.6)+foldshade(780,493,680,20,'t',.14)+tide(815,925,110,70,o=.26,seed=9,fillo=.08))
base+=g_(seam(804,492.5,1448,492.5,21,10,3)+cord('M1448 492C1458 486 1462 500 1472 497S1484 478 1492 486','#97261c',2,2))
def hs(l):  return '<p>'+hand(l.replace('<b>','<u>').replace('</b>','</u>'),.3,.5,.02)+'</p>'
left=cap(.5,.42,6.6,'The Crossing, Written Out for Mind',FR['cross'],'pale')
right=F_(f'<div class="h-hessa" style="left:8.28in;top:.86in;width:6.06in">{"".join(hs(w[i]) for i in range(6))}</div><div class="h-hessa" style="left:8.28in;top:5.1in;width:6.06in">{"".join(hs(w[i]) for i in range(6,12))}</div>')
FOL[N[0]+1]='pale'
spread('light',base,left,right)

# ================================================================ 13-14 the year Baines called it, full
full('baines');pages[-1]=pages[-1].replace('class="no pale"','class="no inky"')

# ================================================================ 15-16 The Crossing, light. tickets three and four, the seam in the fold of the book
C=(.5,1.95,7.0,6.5);D=(7.5,1.95,7.0,6.5)
base=bd('salt3')+g_(cord('M300 230C330 160 380 92 470 88S600 140 690 118 840 52 930 66 1000 122 1080 108 1150 74 1206 84','#97261c',2.2,2.4,.4))
base+=ticket(*C,('bl',),inner=front(*C)+thumb(66,470,44,.9)+tide(170,850,190,100,o=.3,seed=12,fillo=.09)+foldshade(725,185,25,680,'r',.2),edges=('worn','cut','worn','worn'))
base+=ticket(*D,('tr',),inner=front(*D)+thumb(1436,520,50,.9)+tide(1410,825,130,90,o=.3,seed=14,fillo=.09)+foldshade(750,185,25,680,'l',.16),hole=(14.16,2.36,.09),edges=('worn','worn','worn','cut'))
base+=g_(seam(750,212,750,828,18,30,8,w=2.4))
n_=lambda i,t:re.sub('</?em>','',w[i]).replace(t,'')
ans=f'''<div class="h-cutler" style="left:8.06in;top:5.32in;width:6.1in">{hand(n_(19,' Wm. Cutler'),.4,.8)} <span style="white-space:nowrap">{hand('Wm. Cutler',.4,.8)}</span></div>
<div class="h-orrin" style="left:10.2in;top:6.08in;width:4.0in">{H(n_(20,''))}</div>
<div class="h-odo" style="left:8.06in;top:6.56in;width:6.1in">{H(n_(21,''))}</div>
<div class="h-tace" style="left:8.06in;top:7.24in;width:5.1in;transform:rotate(-.7deg)">{hand(n_(22,''),.4,.7)}</div>'''
ch=re.sub('</?em>','',w[18])
left=F_(f'<div class="h-hessa big" style="left:.9in;top:2.34in;width:6.0in">{"".join(hs(w[i]) for i in range(12,15))}</div>')
right=F_(f'<div class="h-hessa big" style="left:8.06in;top:2.34in;width:5.9in">{hs(w[15])}{hs(w[16])}</div><div class="h-hessa big" style="left:12.2in;top:4.16in;width:2in">{H(w[17])}</div><div class="h-mind ch" style="left:9.0in;top:4.66in;width:4.6in">{H(ch,.5,.9,.03)}</div>'+ans)
spread('light',base,left,right)

# ================================================================ 17-18 Shall We Stop Another Year, dark. Odo reads; his cover sheet and its strip of canvas
w=W['stop'];s=(.52,2.62,6.42,5.9,-.7);sx,sy=s[0]*100,s[1]*100
def canvas(x,y,w_,h_,rot,o='',lift=(.03,.02,.04,.05)):
    X_,Y_=x*100,y*100
    wv=''.join(ln(X_-5,Y_+i*1.7,X_+w_*100+5,Y_+i*1.7,'#1c0604',.20,.5) for i in range(int(h_*100/1.7)+2))+''.join(ln(X_+i*1.7,Y_-5,X_+i*1.7,Y_+h_*100+5,'#1c0604',.13,.5) for i in range(int(w_*100/1.7)+2))
    fr=''.join(f'<path d="M{X_+3:.1f} {Y_+R.uniform(2,h_*100-2):.1f}q{-R.uniform(3,9):.1f} {R.uniform(-3,3):.1f} {-R.uniform(8,22):.1f} {R.uniform(-6,6):.1f}" stroke="#8f2a1c" stroke-width=".8" fill="none"/><path d="M{X_+w_*100-3:.1f} {Y_+R.uniform(2,h_*100-2):.1f}q{R.uniform(3,9):.1f} {R.uniform(-3,3):.1f} {R.uniform(8,20):.1f} {R.uniform(-6,6):.1f}" stroke="#8f2a1c" stroke-width=".8" fill="none"/>' for _ in range(12))
    c=f'{(x+w_/2)*100:.1f} {(y+h_/2)*100:.1f}'
    return g_(f'<g transform="rotate({rot} {c})">{fr}</g>')+sheet(x,y,w_,h_,rot,fill='#8f2a1c',dark=True,rim=.25,ed=('worn','torn','worn','torn'),lift=lift,inner=wv+(T_('mottle',.35)+T_('fibre',.10)+T_('wave',1,'soft-light')+T_('crumple',.45,'soft-light')).replace('@',f'x="{X_-9}" y="{Y_-9}" width="{w_*100+18}" height="{h_*100+18}"')+o)
cov=sheet(*s,fill='#cfc9b6',dark=True,rim=.5,ed=('worn','cut','worn','cut'),lift=(.05,.03,.05,.07),tex=T_('mottle',.15)+T_('fleck',.05)+P_(.5,.45),inner=''.join(fold(sx+a,sy-10,sx+a,sy+610,1.0) for a in(160,482))+foldshade(sx+160,sy-10,60,610,'l',.10)+foldshade(sx+422,sy-10,60,610,'r',.12)+tide(sx+590,sy+560,150,100,o=.28,seed=22,fillo=.09))
base=bd('tar1')+f'<img class="pt" src="board/odo.jpg" alt="" style="left:7.02in;top:-.24in;width:8.4in;height:10.568in;-webkit-mask-image:linear-gradient(to right,transparent 0,#000 .7in);mask-image:linear-gradient(to right,transparent 0,#000 .7in)">'+canvas(-.16,5.42,7.7,.72,-87)+cov
od=lambda l:'<p>'+H(l.replace('<b>','<u>').replace('</b>','</u>').replace('<em>Little Mercy</em>','<u>Little Mercy</u>'))+'</p>'
left=cap(.5,.46,6.6,'Shall We Stop Another Year',FR['stop'])+tx(*s,f'<div class="h-odo cv lg" style="left:.4in;top:.4in;width:5.8in">{"".join(od(w[i]) for i in range(6))}</div><div class="h-odo sg" style="left:4.2in;top:5.0in;width:1.9in">{H(re.sub("</?em>","",w[6]))}</div>')
FOL[N[0]+2]='pale'
spread('dark',base,left,'')

# ================================================================ 19-20 the slips, light. nineteen labels, the one set apart, the count
STK=['#c8a873','#d2c3a0','#bf9a68','#cdb487','#c9b79a','#b99f78']
LT=lambda i:T_('fleck',.16)+T_('mottle',.10+.05*(i%3))+P_(.5,.4)
def label(i,x,y,w_,h_,rot,side,extra=''):
    c=.2+.03*(i%3);mx=x+.2 if side=='l' else x+w_-.2
    p=[(x,y+c),(x+c,y),(x+w_,y),(x+w_,y+h_),(x+c,y+h_),(x,y+h_-c)] if side=='l' else [(x,y),(x+w_-c,y),(x+w_,y+c),(x+w_,y+h_-c),(x+w_-c,y+h_),(x,y+h_)]
    ks=['cut','worn','cut','worn','cut','cut'] if side=='l' else ['worn','cut','cut','cut','worn','cut']
    cy=y+h_/2;ring=f'<circle cx="{mx*100}" cy="{cy*100}" r="10" fill="#8e4a35" opacity=".75"/><circle cx="{mx*100}" cy="{cy*100}" r="10" fill="none" stroke="#2c1208" stroke-opacity=".5" stroke-width=".7"/>'
    return psheet(p,ks,rot,'#d6c8a6' if i==20 else STK[i%6],LT(i),(.015+.01*(i%2),.03,.04-.01*(i%3),.02),ring+extra,holes=[(mx,cy,.045)],box=(x,y,w_,h_))
# i, class, x,y,w,h,rot,hole side
SL=[(7,'v1',.42,.42,3.36,1.12,-1.0),(8,'v2',3.98,.36,3.1,1.12,1.1),(9,'win',.5,1.78,2.45,.62,.8),(10,'arthur',.66,2.52,2.3,.6,-1.3),
(11,'v3',3.3,1.72,3.75,.62,-.6),(12,'v4',3.42,2.56,3.6,.9,.9),(13,'v5',.4,3.36,3.5,1.62,.5),(14,'v6',4.4,3.72,2.5,1.0,-2.2),
(15,'v7',.46,5.24,3.4,2.02,-.7),(16,'v8',4.14,4.98,2.95,.86,1.2),(17,'v9',4.1,6.06,3.0,1.42,-.8),(18,'v10',.42,7.5,3.55,1.4,.8),
(19,'orrin',4.2,7.72,2.86,.94,.7),
(20,'v11',7.92,.42,3.5,1.36,.9),(21,'v12',11.66,.36,2.9,1.36,-.9),(22,'v13',7.98,2.02,2.75,.64,-1.0),(23,'hessa',11.0,1.98,3.56,.92,.7),(24,'v14',8.3,2.9,2.6,.62,1.3)]
sides='lrlllrlrlrlrrlrlrl'
base=bd('salt1');tL=tR=''
def go(x,y):
    "GO GO GO in running stitch"
    r=random.Random(5);G='M20 5C14 -2 2 0 1 14S8 30 16 28 21 20 21 16L12 16';O='M12 0C2 0 0 9 0 15S4 29 12 29 23 22 23 14 20 0 12 0Z';o=''
    for i in range(3):
        for j,d in enumerate((G,O)):
            t=f'translate({x+i*64+j*27+r.uniform(-2,2):.1f} {y+r.uniform(-3,3):.1f}) rotate({r.uniform(-6,6):.1f}) scale({r.uniform(.86,.98):.2f})'
            o+=f'<g transform="{t}" fill="none" stroke-linecap="round"><path d="{d}" transform="translate(1 1.3)" stroke="#120d08" stroke-opacity=".5" stroke-width="2.6" stroke-dasharray="5.4 3.6"/><path d="{d}" stroke="#5d120d" stroke-width="2.7" stroke-dasharray="5.4 3.6"/><path d="{d}" stroke="#a8281d" stroke-width="2.1" stroke-dasharray="5.2 3.8"/><path d="{d}" transform="translate(-.5 -.5)" stroke="#fff" stroke-opacity=".3" stroke-width=".6" stroke-dasharray="4 5"/></g>'
    return o
for (i,c,x,y,w_,h_,r),sd_ in zip(SL,sides):
    base+=label(i,x,y,w_,h_,r,sd_,go(x*100+14,y*100+36) if i==14 else '')
    t=re.sub(r'<em>(.+?)</em>',r'<span class="nm">\1</span>',w[i]);pad=.42 if sd_=='l' else .16
    body=f'<div class="lb h-{c}" style="left:{pad}in;top:0;width:{w_-(.54 if sd_=="l" else .60)}in;height:{h_}in"><p>{hand(t,.4,.8,.03)}</p></div>'
    if i==14: body='<div class="gh" style="left:.3in;top:.36in;font-size:18pt;color:transparent">GO GO GO</div>'
    q=tx(x,y,w_,h_,r,body)
    if x<7.5: tL+=q
    else: tR+=q
AP=(8.06,8.42,4.6,1.12,-1.4)
base+=label(1,*AP,'l')
tR+=tx(*AP,f'<div class="lb h-paperless" style="left:.46in;top:0;width:4.0in;height:1.12in"><p>{hand(w[25].replace("<em>[the slip set apart]</em> ",""),.3,.5,.02)}</p></div>')
Ct=(8.0,3.86,6.5,4.2,.4);cx_,cy_=Ct[0]*100,Ct[1]*100
base+=sheet(*Ct,fill='#cfc9b6',rim=.5,ed=('worn','cut','worn','cut'),lift=(.04,.03,.05,.05),tex=T_('mottle',.15)+T_('fleck',.05)+P_(.5,.45),inner=''.join(fold(cx_+a,cy_-10,cx_+a,cy_+440,1.0) for a in(165,495))+foldshade(cx_+165,cy_-10,60,440,'l',.10)+foldshade(cx_+435,cy_-10,60,440,'r',.12)+tide(cx_+70,cy_+20,120,90,o=.28,seed=31,fillo=.09))
tR+=tx(*Ct,f'<div class="h-odo cv md" style="left:.4in;top:.24in;width:5.8in">{"".join(od(w[i]) for i in range(26,32))}</div>')
spread('light',base,tL,tR)

# ================================================================ 21-22 This Is Still Walter, dark. the first wrapper alone; Mind, large
w=W['walter'];SW,SH=6.5,4.5
ray=lambda a,p,q:min(p/max(abs(math.cos(a*math.pi/16)),1e-6),q/max(abs(math.sin(a*math.pi/16)),1e-6))
def wrapper(x,y,rot,seed,dark=False,lift=(.03,.04,.06,.04)):
    "the back of a soap wrapper: waxed paper, the folds of the cake still in it, the print showing through from the other side"
    X_,Y_=x*100,y*100;W_,H_=SW*100,SH*100
    pr=f'<g opacity=".13" filter="url(#b05)" transform="translate({2*X_+W_} 0) scale(-1 1)"><rect x="{X_+96}" y="{Y_+70}" width="{W_-192}" height="{H_-140}" fill="none" stroke="#2f5d49" stroke-width="7"/><rect x="{X_+108}" y="{Y_+82}" width="{W_-216}" height="{H_-164}" fill="none" stroke="#2f5d49" stroke-width="1.6"/><ellipse cx="{X_+W_/2}" cy="{Y_+H_/2}" rx="150" ry="92" fill="#2f5d49" opacity=".55"/>'+''.join(f'<path d="M{X_+W_/2} {Y_+H_/2}L{X_+W_/2+ray(a,W_/2-112,H_/2-86)*math.cos(a*math.pi/16):.0f} {Y_+H_/2+ray(a,W_/2-112,H_/2-86)*math.sin(a*math.pi/16):.0f}" stroke="#2f5d49" stroke-width="3.4"/>' for a in range(32))+'</g>'
    f=''.join(fold(X_+a,Y_-9,X_+a,Y_+H_+9,.55) for a in(82,W_-82))+''.join(fold(X_-9,Y_+a,X_+W_+9,Y_+a,.55) for a in(58,H_-58))
    di=''.join(fold(a,b,c,d,.35) for a,b,c,d in[(X_,Y_,X_+82,Y_+58),(X_+W_,Y_,X_+W_-82,Y_+58),(X_,Y_+H_,X_+82,Y_+H_-58),(X_+W_,Y_+H_,X_+W_-82,Y_+H_-58)])
    return sheet(x,y,SW,SH,rot,fill='#d9d5bb',dark=dark,rim=.6,ed=('cut','cut','worn','cut'),lift=lift,tex=T_('mottle',.05)+T_('tooth',.16,'soft-light')+T_('crumple',.32,'soft-light')+T_('wave',.4,'soft-light'),inner=pr+f+di)
mp=lambda l,c='':f'<p{c}>'+hand(l,.3,.5,.02)+'</p>'
def mind(x,y,rot,b): return tx(x,y,SW,SH,rot,f'<div class="h-mind" style="left:.34in;top:.28in;width:5.84in">{b}</div>')
MW=8.5
base=bd('tar2')+f'<img class="pt" src="board/mind.jpg" alt="" style="left:-.72in;top:-.04in;width:{MW}in;height:{MW*2150/1709:.3f}in;-webkit-mask-image:linear-gradient(to right,#000 7.4in,transparent 8.4in);mask-image:linear-gradient(to right,#000 7.4in,transparent 8.4in)">'+wrapper(8.0,2.7,.8,1,True)
left=cap(.5,.5,6.2,'This Is Still Walter',FR['walter'])
right=mind(8.0,2.7,.8,''.join(mp(w[i]) for i in range(5)))
FOL[N[0]+1]='pale'
spread('dark',base,left,right)

# ================================================================ 23-24 Walter, light. the bundle, and three more wrappers
base=bd('salt4')
r=random.Random(11);bun=''
for i in range(9):                                            # the bundle: letters under letters
    bx,by=1.72+r.uniform(-.07,.07),6.26+r.uniform(-.06,.06)-(.028*i)
    bun+=sheet(bx,by-.0,4.5,2.86,-3.2+r.uniform(-1.4,1.4),fill=r.choice(['#d3cfb4','#cdc9ae','#d8d4bd','#c8c1a4','#d2ccb6']),ed=('worn','cut','worn','cut'),lift=(.02,.025,.03,.025) if i else (.05,.08,.13,.1),rim=.5,tex=T_('mottle',.10)+P_(.4) if i in(0,8) else '',inner='' if i<8 else foldshade(bx*100,by*100,450,24,'t',.05))
lace=lambda d,c='round':f'<path d="{d}" transform="translate(4 5)" stroke="#120d08" stroke-opacity=".5" stroke-width="6" fill="none" stroke-linecap="{c}" filter="url(#b2)"/><path d="{d}" stroke="#17110c" stroke-width="5" fill="none" stroke-linecap="{c}"/><path d="{d}" stroke="#3a2a1d" stroke-width="3.5" fill="none" stroke-linecap="{c}"/><path d="{d}" transform="translate(-.8 -1)" stroke="#8b7257" stroke-opacity=".5" stroke-width="1.5" stroke-dasharray="2.4 2.2" fill="none"/>'
bun+=g_('<g filter="url(#rough)">'+lace('M386 607C392 690 398 790 411 911','butt')+lace('M167 760C260 752 470 738 627 723','butt')+lace('M398 742C350 700 296 690 300 716S356 754 398 742')+lace('M398 742C440 690 500 676 502 702S446 752 398 742')+lace('M398 742C380 790 330 800 318 846S286 900 262 896')+lace('M398 742C430 780 470 790 478 838S520 902 552 884')+'<g stroke="#1b1510" stroke-width="5.4"><path d="M276 898L256 895.2M538 890.6L557 881.6"/></g><g stroke="#8d7142" stroke-width="3.8" stroke-linecap="butt"><path d="M275 898L258 895.6"/><path d="M539 890L556 882"/></g><path d="M391 737L404 748" stroke="#17110c" stroke-width="9" stroke-linecap="round"/><path d="M391.5 736.5L403.5 746.5" stroke="#3a2a1d" stroke-width="6.4" stroke-linecap="round"/><path d="M392 734.5L403 743.5" stroke="#8b7257" stroke-opacity=".5" stroke-width="1.5" stroke-dasharray="2.4 2.2"/></g>')
P2=(.46,.5,-.5);P3=(8.02,.34,.6);P4=(7.94,4.96,-.4)
base+=bun+wrapper(*P2,2)+wrapper(*P3,3)+wrapper(*P4,4)
end=''.join(mp(w[i]) for i in(10,11,12,13))
left=mind(*P2,''.join(mp(w[i]) for i in(5,6,7)));right=mind(*P3,''.join(mp(w[i]) for i in(8,9)))+mind(*P4,end+f'<div class="sgn">{mp(w[14])}{mp(w[15])}</div>')
spread('light',base,left,right)

# ================================================================ 25-26 Corrections, dark. gilt lot cards on tar, the empty envelope pinned behind
w=W['iona']
def gilt(x,y,w_,h_,rot,inner='',lift=(.03,.04,.06,.04)):
    "ivory card, bevelled and gilt; the gold catches the lamp unevenly"
    X_,Y_=x*100,y*100;UID[0]+=1;u=f's{UID[0]}'
    gold=f'<svg class="fx" viewBox="0 0 1500 1000"><defs><linearGradient id="{u}" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#f3dc97"/><stop offset=".18" stop-color="#b98d3c"/><stop offset=".34" stop-color="#e9cc7e"/><stop offset=".52" stop-color="#8b6326"/><stop offset=".7" stop-color="#cfa550"/><stop offset=".86" stop-color="#7a5520"/><stop offset="1" stop-color="#caa04b"/></linearGradient></defs><g transform="rotate({rot} {X_+w_*50:.1f} {Y_+h_*50:.1f})"><rect x="{X_+1.5}" y="{Y_+1.5}" width="{w_*100-3}" height="{h_*100-3}" rx="7" fill="none" stroke="url(#{u})" stroke-width="3"/><rect x="{X_+3.3}" y="{Y_+3.3}" width="{w_*100-6.6}" height="{h_*100-6.6}" rx="6" fill="none" stroke="#4a3010" stroke-opacity=".4" stroke-width=".6"/></g></svg>'
    r_=.09;a=[(x+r_,y),(x+w_-r_,y),(x+w_-.026,y+.026),(x+w_,y+r_),(x+w_,y+h_-r_),(x+w_-.026,y+h_-.026),(x+w_-r_,y+h_),(x+r_,y+h_),(x+.026,y+h_-.026),(x,y+h_-r_),(x,y+r_),(x+.026,y+.026)]
    return psheet(a,'line',rot,'#e9e1cc',T_('tooth',.3,'soft-light')+T_('wave',.16,'soft-light')+T_('mottle',.04),lift,inner,True,rim=.2,box=(x,y,w_,h_))+gold
def blot(pairs,seed):
    "ink that was pressed before it dried: pale offsets of the wet strokes"
    r=random.Random(seed);o=''
    for x,y,n in pairs:
        for _ in range(n): o+=f'<ellipse cx="{x+r.gauss(0,16):.1f}" cy="{y+r.gauss(0,4):.1f}" rx="{r.uniform(1,5):.1f}" ry="{r.uniform(.8,2.2):.1f}" fill="#4b1f66" opacity="{r.uniform(.05,.2):.2f}" transform="rotate({r.uniform(-25,10):.0f} {x} {y})"/>'
    return f'<g filter="url(#wob)">{o}</g>'
BL=random.Random(3)
def io(l):
    l=re.sub(r' burnt it\.$',' <span style="white-space:nowrap">burnt it.</span>',l)
    t=hand(re.sub(r'^<b>(.+?)</b>',r'<span class="hd">\1</span>',l).replace('<em>','<u>').replace('</em>','</u>'),.12,.3,.008)
    return '<p>'+re.sub(r'class="w"',lambda m:'class="w bl"' if BL.random()<.10 else m[0],t)+'</p>'
CA=(.44,2.0,6.62,4.3,-.5);CB=(7.98,.62,6.58,3.8,.5);CC=(8.02,4.82,6.56,4.5,-.4)
env=(1.0,5.2,5.6,3.7,2.2);ex,ey=env[0]*100,env[1]*100
flap=f'<path d="M{ex+2} {ey+370}L{ex+280} {ey+205}L{ex+558} {ey+370}" fill="none" stroke="#1a1008" stroke-opacity=".35" stroke-width="1.1"/><path d="M{ex+2} {ey+371.4}L{ex+280} {ey+206.6}L{ex+558} {ey+371.4}" fill="none" stroke="#fff" stroke-opacity=".5" stroke-width="1"/><path d="M{ex} {ey}L{ex+262} {ey+214}Q{ex+280} {ey+226} {ex+298} {ey+214}L{ex+560} {ey}" fill="none"/>'
base=bd('tar1')+sheet(*env,fill='#cfc7b4',dark=True,rim=.5,ed=('cut',)*4,lift=(.03,.03,.08,.05),tex=T_('mottle',.05)+P_(.4),inner=flap)+gilt(*CA,inner='')+gilt(*CB,inner='')+gilt(*CC,inner=''+'<g filter="url(#b2)">'+tide(1466,944,92,62,'#8a6a1e',.10,41,.26)+'</g>')
def pinhead(x,y): return g_(f'<path d="M{x+3} {y+4}l17 10" stroke="#120d08" stroke-opacity=".5" stroke-width="2.4" filter="url(#b05)"/><path d="M{x} {y}l15 7" stroke="#d8d4cc" stroke-width="1.7"/><path d="M{x} {y+.7}l15 7" stroke="#3a3632" stroke-width=".6"/><circle cx="{x+1.6}" cy="{y+2.2}" r="4.4" fill="#120d08" opacity=".5" filter="url(#b05)"/><circle cx="{x}" cy="{y}" r="4" fill="#cbb98c"/><circle cx="{x-1.2}" cy="{y-1.3}" r="1.3" fill="#fff" opacity=".85"/>')
base+=pinhead(372,214)
IO=lambda s,idx,p=.36:tx(*s,f'<div class="h-iona" style="left:.36in;top:{p}in;width:{s[2]-.62}in">{"".join(io(w[i]) for i in idx)}</div>')
left=cap(.5,.46,6.5,'Corrections to Forty-Three Certificates',FR['iona'])+IO(CA,(0,1,2,3,4),.4)
right=IO(CB,(5,6,7),.36)+IO(CC,(8,9),.36)
spread('dark',base,left,right)

# ================================================================ 27-28 the supper, dark. the back of the second card in the lamplight
SX=15.06
base=f'<img class="pt" src="board/supper.jpg" alt="" style="left:-.03in;top:-.02in;width:{SX}in;height:{SX*1781/2213:.3f}in">'
CDd=(8.06,.2,6.5,2.8,.5)
base+=gilt(*CDd,inner='',lift=(.05,.06,.09,.07))
FOL[N[0]+1]='pale';FOL[N[0]+2]='pale'
spread('dark',base,'',IO(CDd,(10,11),.2))
