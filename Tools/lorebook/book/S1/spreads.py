exec(open('words.py').read())
FOL.clear();S0=N[0]
def pale(*n): FOL.update({S0+k:'pale' for k in n})
def md(s):
    s=re.sub(r'\*?\[[^\]]+\]\*? ?','',s)
    s=re.sub(r'\*\*(.+?)\*\*',r'<b>\1</b>',s);s=re.sub(r'\*(.+?)\*',r'<i>\1</i>',s);return s.replace('*','')
def pl(s): return re.sub(r'</?[bi]>','',md(s))
def bk(n): return f'<img class="bk" src="board/{n}.jpg" alt="">'
def im(f,x,y,w,rot=0,extra=''): return f'<img class="im" src="board/{f}" alt="" style="left:{x}in;top:{y}in;width:{w}in;transform:rotate({rot}deg);{extra}">'
def svg(b): return f'<svg class="fx" viewBox="0 0 1500 1000">{b}</svg>'
def rb(s,body): # svg drawn in the space of a rotated sheet
    x,y,w,h,r=s;return svg(f'<g transform="rotate({r} {(x+w/2)*100:.1f} {(y+h/2)*100:.1f})">{body}</g>')
def P_(wave=.28,tooth=.3): return T_('tooth',tooth,'soft-light')+T_('wave',wave,'soft-light')
def ps(cls,L,f=hand,**k): return ''.join(f'<p class="{cls}">{f(t,**k)}</p>' for t in L)
pin=lambda x,y,r=1.5:f'<circle cx="{x}" cy="{y}" r="{r*2.6}" fill="#3a2410" opacity=".22" filter="url(#b05)"/><circle cx="{x}" cy="{y}" r="{r}" fill="#160d07"/>'
def pinhead(x,y,ang=-35,L=46):
    "a dressmaker's pin seen lying through the paper"
    a=math.radians(ang);x2,y2=x+L*math.cos(a),y+L*math.sin(a);mx,my=x+L*.42*math.cos(a),y+L*.42*math.sin(a);nx,ny=x+L*.66*math.cos(a),y+L*.66*math.sin(a)
    return (f'<g><path d="M{x+2} {y+3}L{mx+2:.1f} {my+3:.1f}M{nx+2:.1f} {ny+3:.1f}L{x2+2:.1f} {y2+3:.1f}" stroke="#120d08" stroke-opacity=".45" stroke-width="2" filter="url(#b05)"/>'
      f'<path d="M{x} {y}L{mx:.1f} {my:.1f}M{nx:.1f} {ny:.1f}L{x2:.1f} {y2:.1f}" stroke="#77736a" stroke-width="1.7" stroke-linecap="round"/><path d="M{x} {y-.4}L{mx:.1f} {my-.4:.1f}M{nx:.1f} {ny-.4:.1f}L{x2:.1f} {y2-.4:.1f}" stroke="#e9e5da" stroke-width=".6"/>'
      f'<circle cx="{x}" cy="{y}" r="3.3" fill="#8d877a"/><circle cx="{x-.9}" cy="{y-1}" r="1.2" fill="#f4f0e4"/></g>')
def clip(s,cuts): # svg paths of the board colour over a cut corner are never needed: sheets take a polygon instead
    pass
T0='The Lot'
ORDER=list(W)

# ================================================================ 1-2 opening, light
one='Lot <span style="font-family:sorts;font-size:1.05em;line-height:1">1</span>'
toc=''.join(f'<li style="line-height:1.4"><span>{one if t=="Lot 1" else t}</span><span>{pg(t)}</span></li>' for t in ORDER)
left='<h1 class="title" style="left:.42in;top:.36in;width:7in;font-size:128pt">The Lot</h1>'
right=f'<ol class="toc ink" style="left:10.0in;top:.34in;width:4.5in">{toc}</ol>'
pale(1,2)
spread('light',bk('sp01'),left,right)

# ================================================================ 3-4 One Breath, dark. two sides of one ticket
o=W['One Breath']
def ticket(x,y,w,h,rot,corner,tone):
    "thick grey pasteboard with one corner clipped by a doorman: the board edge shows"
    X,Y,Wd,Hh=x*100,y*100,w*100,h*100;c=44
    p=[(X+c,Y),(X+Wd,Y),(X+Wd,Y+Hh),(X,Y+Hh),(X,Y+c*.86)] if corner=='l' else [(X,Y),(X+Wd-c,Y),(X+Wd,Y+c*.86),(X+Wd,Y+Hh),(X,Y+Hh)]
    q=[]
    for i,(a,b) in enumerate(p):
        a2,b2=p[(i+1)%len(p)];n=max(2,int(math.hypot(a2-a,b2-b)/3));f=fbm(n,.4)
        dx,dy=b2-b,a-a2;l=math.hypot(dx,dy)
        for k in range(n): t=k/n;q.append((a+(a2-a)*t+dx/l*f[k]*.45*(0 if k==0 else 1),b+(b2-b)*t+dy/l*f[k]*.45*(0 if k==0 else 1)))
    d=path(q);UID[0]+=1;u=f's{UID[0]}';cc=f'{X+Wd/2} {Y+Hh/2}'
    return svg(f'''<defs><clipPath id="{u}"><path d="{d}"/></clipPath></defs><g transform="rotate({rot} {cc})">
<path d="{d}" transform="translate(7 9)" fill="#000" opacity=".75" filter="url(#b2)"/><path d="{d}" transform="translate(13 17)" fill="#000" opacity=".45" filter="url(#b6)"/>
<path d="{d}" transform="translate(2.6 3)" fill="#5d5a52"/><path d="{d}" transform="translate(1.4 1.6)" fill="#7a766b"/>
<g clip-path="url(#{u})" style="isolation:isolate"><path d="{d}" fill="{tone}"/>{(T_('fleck',.42)+T_('fibre',.03)+T_('mottle',.16)+T_('tooth',.55,'soft-light')).replace('@',f'x="{X-5}" y="{Y-5}" width="{Wd+10}" height="{Hh+10}"')}</g>
<path d="{d}" fill="none" stroke="#fff" stroke-opacity=".45" stroke-width="1" transform="translate(.5 .6)" clip-path="url(#{u})"/></g>''')
Ta=(10.5,.36,3.42,5.02,-1.3);Tb=(10.98,4.5,3.42,5.02,1.5)
base=bk('sp02')+ticket(*Tb,'l','#a9a69b')+ticket(*Ta,'r','#b0ada2')
f=lambda t,s,st='':f'<p style="font-size:{s}pt;{st}">{t}</p>'
front=f'''<div class="p-exch" style="left:.24in;top:.24in;width:2.94in;text-align:center;font-size:11.3pt;line-height:1.25">
<p class="sc" style="font-size:9.8pt;margin-bottom:7pt">{o[0]}</p>
<p style="font:27pt/1 'abril';margin-bottom:1pt">ADMIT ONE,</p><p style="font:15pt/1.1 'abril';margin-bottom:8pt">TO SMELL THE BUCKET</p>
<p style="border-top:1.1pt solid;border-bottom:1.1pt solid;padding:5pt 0 5.5pt;margin-bottom:7pt">{o[2]}</p>
<p style="font:15pt/1.14 'abril';margin-bottom:6pt">{o[3].replace('each. ','each.<br>')}</p>
<p>{o[4]}</p><p>{o[5]}</p><p>{o[6]}</p><p>{o[7]}</p><p>{o[8]}</p>
<p class="sc" style="margin-top:7pt;margin-bottom:0">{o[9]}</p></div>'''
left=cap(.5,.42,4.9,'One Breath',BY['One Breath'])
right=tx(*Ta,front)+tx(*Tb,f'<div style="left:.26in;top:1.2in;width:2.96in"><div class="h-gran" style="font-size:17.7pt;line-height:1.26">{hand(pl(o[10]),.35,.6)}</div></div>')
spread('dark',base,left,right)

# ================================================================ 5-6 Lot 1, light
o=W['Lot 1'];S=(9.3,.28,5.35,9.24,.35)
sx,sy=S[0]*100,S[1]*100
base=bd('salt2')+boardshadow(3.12,-1,8.1,12)+paint('@/board/section.jpg',1817,2272,3.12,-.06,1817/8.1)+sheet(*S,fill='#ebe3cd',ed=('cut','deckle','deckle','cut'),lift=(.03,.05,.085,.05),rim=.7,
 tex=T_('mottle',.03)+T_('tooth',.5,'soft-light')+T_('wave',.3,'soft-light'),
 inner=fold(sx-5,sy+328,sx+545,sy+328,.55)+fold(sx-5,sy+631,sx+545,sy+631,.55)+foldshade(sx,sy+328,540,26,'t',.13)+foldshade(sx,sy+631,540,26,'t',.13)+foldshade(sx,sy+302,540,26,'b',.05))
left=cap(.5,.46,2.35,"Lot <span style=\"font-family:sorts;font-size:1.06em\">1</span>",BY['Lot 1'])
items=''.join(f'<p style="margin-bottom:5.2pt">{md(t)}</p>' for t in o[4:11])
right=tx(*S,f'''<img class="im" src="board/cloud.png" alt="" style="left:1.63in;top:.3in;width:2.1in"><div class="p-exch" style="left:.66in;top:1.24in;width:4.05in;font-size:11.3pt;line-height:1.285">
<p style="text-align:center;font:10.5pt/1.2 'bodoni';letter-spacing:.05em;margin-bottom:2pt">{pl(o[0]).replace("of a","<i>of a</i>")}</p><p style="text-align:center;margin-bottom:9pt"><i>{o[1]}</i></p>
<p style="text-align:center;font:10pt/1.2 'bodonib';letter-spacing:.06em;margin-bottom:0">LOT 1, and only.</p><p style="text-align:center;font:24pt/1.12 'abril';margin-bottom:7pt">THE LAST RAIN</p>
<p style="margin-bottom:8pt;font-size:11.8pt">{md(o[3])}</p>{items}</div><div class="h-solic" style="left:.8in;top:8.34in;width:4.4in;font-size:21pt;word-spacing:.22em;transform:rotate(-1.4deg)">{hand(pl(o[11]).replace("WHO",'<br><span style="letter-spacing:.09em;color:#38383c">WHO')+"</span>",.3,.4)}</div>''')
spread('light',base,left,right)

# ================================================================ 7-8 the school stage, dark. all picture, and the blue cover
o=W['The Child Who Was Late'];S=(11.35,.42,3.05,4.55,1.1);sx,sy=S[0]*100,S[1]*100
cover=sheet(*S,fill='#6f88a3',dark=True,ed=('worn','worn','worn','cut'),lift=(.02,.05,.075,.03),rim=.5,tex=T_('fibre',.05)+T_('fleck',.2)+T_('mottle',.2)+T_('tooth',.6,'soft-light')+T_('wave',.4,'soft-light'),
 inner=foldshade(sx,sy,16,460,'l',.35)+f'<path d="M{sx+9} {sy}V{sy+460}" stroke="#fff" stroke-opacity=".22" stroke-width="1.4"/><path d="M{sx+307} {sy+428}L{sx+276} {sy+458}L{sx+310} {sy+460}Z" fill="#4e6580"/><path d="M{sx+307} {sy+428}L{sx+276} {sy+458}" stroke="#dfe8ef" stroke-opacity=".6" stroke-width="1"/>')
base=bk('sp04')+cover
left=''
right=tx(*S,f'''<div style="left:.24in;top:.3in;width:2.62in;height:3.98in;border:1.6pt solid #3a2212;padding:2.4pt"><div style="border:.6pt solid #3a2212;height:100%"></div></div>
<div class="p-school" style="left:.3in;top:.72in;width:2.5in;text-align:center;color:#33200f"><p style="font:27pt/1.04 'unnab'">The Child<br>Who Was<br>Late</p><div style="position:absolute;left:.9in;top:1.36in;width:.7in;border-top:1.4pt solid #3a2212"></div></div>
<img class="im" src="board/school.png" alt="" style="left:.52in;top:2.62in;width:1.95in;transform:rotate(-9deg);opacity:.92">''')
left=cap(2.62,.46,4.55,'',BY['The Child Who Was Late'])
spread('dark',base,left,right)

# ================================================================ 9-10 the play itself, light. two openings of a thin pamphlet
def opening(x,y,w,h,rot,seedx):
    X,Y,w1,h1=x*100,y*100,w*100,h*100;m=X+w1/2
    blue=sheet(x-.05,y-.045,w+.1,h+.1,rot,fill='#6f88a3',tex=T_('fibre',.14)+T_('mottle',.14)+T_('tooth',.6,'soft-light'),ed=('worn',)*4,lift=(.03,.05,.08,.04),rim=.3)
    st=''.join(f'<path d="M{m:.1f} {Y+a}V{Y+a+46}" stroke="#3b2a1a" stroke-width="2.1" stroke-opacity=".5"/><path d="M{m-.4:.1f} {Y+a}V{Y+a+46}" stroke="#e8dfc8" stroke-width="1.3"/>' for a in (h1*.22,h1*.62)) if seedx else ''
    pages=sheet(x,y,w,h,rot,fill='#ddd2b8',tex=T_('mottle',.09)+T_('fleck',.06)+P_(.3,.35),ed=('worn','worn','worn','worn'),lift=(.004,.008,.012,.006),rim=.5,
      inner=foldshade(m-46,Y-4,46,h1+8,'r',.34)+foldshade(m,Y-4,40,h1+8,'l',.30)+f'<path d="M{m} {Y-4}V{Y+h1+4}" stroke="#1a1008" stroke-opacity=".7" stroke-width="1"/>'+foldshade(X,Y,w1,60,'b',.0)+st)
    return blue+pages
A=(.4,.42,6.74,7.35,-.7);B=(7.88,2.05,6.72,7.42,.55)
base=bd('salt4')+opening(*A,1)+opening(*B,0)
ls=lambda *t:''.join(f'<p style="white-space:nowrap">{x}</p>' for x in t)
sc=lambda t:re.sub(r'^([A-Z][A-Z ]+[A-Z])(?=[.,])',r'<span style="letter-spacing:.05em;font-size:.9em">\1</span>',md(t))
who=lambda t:f'<p class="who">{md(t)}</p>'
H=lambda t,k=17:f'<p style="font:{k}pt/1.1 \'unnab\';text-align:center;margin:0 0 6pt;letter-spacing:.03em">{pl(t)}</p>'
q=lambda t:f'<p style="margin:.5em 0">{t}</p>'
col=lambda x,y,b,w=2.92:f'<div class="p-school" style="left:{x}in;top:{y}in;width:{w}in;font-size:13.9pt;line-height:1.34">{b}</div>'
a1=H(o[0])+''.join(q(sc(t)) for t in o[1:6])
a2=H(o[6])+q(o[7])+ls(*[md(t) for t in o[8:11]])+'<div style="height:12pt"></div>'+H(o[11])+q(md(o[12]))+who(o[13])+ls(*o[14:16])+who(o[16])+ls(*o[17:19])+who(o[19])+ls(*o[20:22])
b1=q(md(o[22]))+q(md(o[23]))+q(md(o[24]))+q(md(o[25]))+who(o[26])+f'<p style="white-space:nowrap;font-size:.9em">{o[27]}</p><p style="white-space:nowrap;letter-spacing:-.012em;font-size:.9em">{o[28]}</p>'
b2=who(o[29])+ls(*o[30:32])+q(md(o[32]))+'<div style="height:7pt"></div>'+H(o[33])+ls(*o[34:38])+'<div style="height:7pt"></div>'+f'<div style="font-size:.965em">{ls(*o[38:42])}</div>'
left=tx(*A,col(.26,.34,a1,2.86)+col(3.62,.34,a2)+im('poster.png',2.77,3.3,.98,0,'mix-blend-mode:multiply;'))
right=tx(*B,col(.26,.3,b1)+col(3.62,.3,b2)+f'<div class="h-teacher" style="left:3.66in;top:6.62in;width:2.95in;font-size:18pt;transform:rotate(-2deg)">{hand(pl(o[42]),.4,.6)}</div>')
spread('light',base,left,right)

# ================================================================ 11-12 Noises, dark. foolscap, a roll of fine tickets pinned to it
o=W['Noises, Seventh Year'];S=(8.12,.3,6.42,9.2,.5);sx,sy=S[0]*100,S[1]*100
rl=random.Random(4);r0=sy+67;LH=19.8*100/72
rules=''.join(f'<path d="M{sx+34+rl.uniform(-3,3):.1f} {r0+i*LH+rl.uniform(-.5,.5):.1f}L{sx+612+rl.uniform(-4,6):.1f} {r0+i*LH+rl.uniform(-.7,.7):.1f}" stroke="#5a5a60" stroke-opacity=".34" stroke-width=".7"/>' for i in range(31))
def spool(cx,cy,R1):
    "paper tickets wound on themselves, seen from above, two of them pulled off"
    g='<g>';n=2
    g+=f'<ellipse cx="{cx+7}" cy="{cy+9}" rx="{R1+1}" ry="{R1+1}" fill="#0b0704" opacity=".6" filter="url(#b2)"/>'
    # the tail, over the corner of the sheet
    t=f'<g transform="translate({cx-R1+4} {cy+6}) rotate(172)">'
    t+='<path d="M-6 -20H132V20H-6Z" transform="translate(-2 -4)" fill="#0b0704" opacity=".4" filter="url(#b2)"/>'
    for k in range(2):
        x=k*63;t+=f'<path d="M{x} -20H{x+62}V20H{x}Z" fill="#bd8550"/><path d="M{x+5} -15H{x+57}V15H{x+5}Z" fill="none" stroke="#6d2f16" stroke-width="1"/><path d="M{x+8} -12H{x+54}V12H{x+8}Z" fill="none" stroke="#6d2f16" stroke-width=".4"/>'
        t+=f'<path d="M{x+62.5} -20V20" stroke="#5a2a14" stroke-width="1.1" stroke-dasharray="1.6 2.1"/>'
    t+=T_('mottle',.35).replace('@','x="0" y="-20" width="125" height="40"')+T_('fleck',.35).replace('@','x="0" y="-20" width="125" height="40"')+'<rect x="0" y="-20" width="46" height="40" fill="url(#gL)" opacity=".28"/>'
    t+='<path d="M0 -19.5H125" stroke="#f3c594" stroke-opacity=".7" stroke-width=".8"/></g>'
    g+=t+f'<circle cx="{cx}" cy="{cy}" r="{R1}" fill="#ad7643"/>'
    d='M'+' '.join(f'{cx+(8+(R1-8)*a/ (math.tau*13))*math.cos(a):.1f} {cy+(8+(R1-8)*a/(math.tau*13))*math.sin(a)*1:.1f}' for a in [k*.16 for k in range(int(math.tau*13/.16))])
    g+=f'<path d="{d}" fill="none" stroke="#6b3a1a" stroke-width="1.1" stroke-opacity=".85"/><path d="{d}" fill="none" stroke="#f0bf88" stroke-width=".6" stroke-opacity=".6" transform="translate(-.8 -.9)"/><circle cx="{cx}" cy="{cy}" r="9" fill="#1c110a"/><path d="M{cx-9} {cy}A9 9 0 0 1 {cx} {cy-9}" stroke="#000" stroke-width="2" fill="none"/>'
    return g+f'<circle cx="{cx}" cy="{cy}" r="{R1}" fill="none" stroke="#3e200f" stroke-width="1.2"/></g>'
base=bk('sp06')+sheet(*S,fill='#dfdccc',dark=True,rim=.55,ed=('cut','cut','cut','cut'),lift=(.02,.05,.07,.03),tex=T_('mottle',.04)+P_(.34,.3),inner=rules+fold(sx-5,sy+468,sx+650,sy+468,.7))
base+=svg(spool(1412,70,34)+pinhead(1272,96,-24,34))
def noise_(t):
    t=md(t);m=re.match(r'^(Noon|Half a minute|One minute|One and a half|Two minutes|Three minutes|Three and a half|Four minutes)\.',t)
    return t
body=''.join(f'<p style="padding-left:.28in;text-indent:-.28in">{hand(noise_(t),.12,.25,.008)}</p>' for t in o[2:10])
left=cap(.5,.46,6.3,'Noises, Seventh Year',BY['Noises, Seventh Year'])
right=tx(*S,f'''<div class="h-speight" style="left:.4in;top:.42in;width:5.62in;line-height:19.8pt;font-size:15.6pt"><p style="font-size:16pt;letter-spacing:.03em">{hand(o[0],.1,.2,.005)}</p>
<p style="width:5.0in;margin-top:19.8pt;margin-bottom:0">{hand(md(o[1]),.12,.25,.008)}</p>{body}<div style="height:19.8pt"></div>{"".join(f"<p>{hand(md(t),.12,.25,.008)}</p>" for t in o[10:12])}</div>''')
spread('dark',base,left,right)

# ================================================================ 13-14 Coat, One, light. the coat over the gutter, its card on one sleeve
o=W['Coat, One'];S=(9.2,.34,5.36,9.14,.7);sx,sy=S[0]*100,S[1]*100;LH=20.6*100/72
def card(x,y,w,h,rot,r=16):
    X,Y,w1,h1=x*100,y*100,w*100,h*100
    d=f'M{X+r} {Y}H{X+w1-r}Q{X+w1} {Y} {X+w1} {Y+r}V{Y+h1-r}Q{X+w1} {Y+h1} {X+w1-r} {Y+h1}H{X+r}Q{X} {Y+h1} {X} {Y+h1-r}V{Y+r}Q{X} {Y} {X+r} {Y}Z'
    UID[0]+=1;u=f's{UID[0]}';c=f'{X+w1/2} {Y+h1/2}'
    ln=''.join(f'<path d="M{X+20} {Y+127+i*LH:.1f}H{X+w1-20}" stroke="#4a6a86" stroke-opacity=".28" stroke-width=".7"/>' for i in range(28))
    hd=f'<path d="M{X+12} {Y+99}H{X+w1-12}M{X+12} {Y+102}H{X+w1-12}" stroke="#a03a2c" stroke-opacity=".6" stroke-width=".9"/>'
    holes=''.join(pin(X+a,Y+b,1.25) for a,b in [(38,17),(49,21),(62,15),(71,24),(88,18),(97,20),(118,16),(131,23),(150,19),(166,15),(171,25),(392,18),(404,23),(421,16),(440,22),(452,17),(470,24),(489,19),(498,16)])
    return svg(f'''<defs><clipPath id="{u}"><path d="{d}"/></clipPath></defs><g transform="rotate({rot} {c})">
<path d="{d}" transform="translate(4 5)" fill="#120d08" opacity=".5" filter="url(#b2)"/><path d="{d}" transform="translate(8 11)" fill="#120d08" opacity=".22" filter="url(#b6)"/><path d="{d}" transform="translate(1 1.2)" fill="#8d7748"/>
<g clip-path="url(#{u})" style="isolation:isolate"><path d="{d}" fill="#d5bd8b"/>{(T_('fibre',.025)+T_('fleck',.16)+T_('mottle',.12)+T_('tooth',.45,'soft-light')).replace('@',f'x="{X-5}" y="{Y-5}" width="{w1+10}" height="{h1+10}"')}{ln}{hd}{holes}</g><path d="{d}" fill="none" stroke="#fff" stroke-opacity=".5" stroke-width=".9" transform="translate(.5 .6)" clip-path="url(#{u})"/></g>''')
px,py=1418,50
thr=f'M{px-12} {py+1}C{px-26} {py+30} {px+26} {py+44} {px+12} {py+92}S{px-6} {py+140} {px+14} {py+176}S{px+18} {py+226} {px+2} {py+262}'
thread=svg(f'<path d="{thr}" transform="translate(2.4 3)" fill="none" stroke="#120d08" stroke-opacity=".45" stroke-width="2.4" filter="url(#b05)"/><path d="{thr}" fill="none" stroke="#a81c18" stroke-width="2.5" stroke-linecap="round"/><path d="{thr}" fill="none" stroke="#e8604f" stroke-width=".8" stroke-dasharray="2.4 2.2"/>'+pinhead(px-30,py-6,24,52))
base=bk('sp07')+card(*S)+thread
hd=o[:2]
left=cap(.5,.46,5.6,'Coat, One',BY['Coat, One'])
tw=lambda t:hand(re.sub(r'^((?:First week|Same week|Second week|Same day|Second month|One year|Two years|Three years|Four years)\.)',r'<u>\1</u>',md(t)),.2,.45,.015)
right=tx(*S,f'''<div class="h-thrupp" style="left:.34in;top:.36in;width:4.4in;line-height:20.6pt;font-size:17.6pt">{"".join(f"<p>{hand(t,.2,.45,.015)}</p>" for t in hd)}</div>
<div class="h-thrupp" style="left:.34in;top:1.045in;width:4.5in;line-height:20.6pt;font-size:17.6pt">{"".join(f"<p>{tw(t)}</p>" for t in o[2:])}</div>''')
spread('light',base,left,right)

# ================================================================ 15-16 Horse, dark. the step, and the ledger page
o=W['Horse'];LP=21.5;LU=LP*100/72
HD=60
def ledger(x,y,w,h,rot,side,dark,seed,extra=''):
    "one leaf of the house ledger, marbled along its outer edge"
    X,Y,w1,h1=x*100,y*100,w*100,h*100;UID[0]+=1;u=f's{UID[0]}'
    mx=X+w1-1 if side=='r' else X-15
    c=f'{X+w1/2} {Y+h1/2}'
    ln=''.join(f'<path d="M{X-5} {Y+HD+28+i*LU:.1f}H{X+w1+5}" stroke="#5f86a6" stroke-opacity=".34" stroke-width=".7"/>' for i in range(int((h1-HD-30)/LU)+1))
    cols=''.join(f'<path d="M{X+a} {Y-5}V{Y+h1+5}" stroke="#a8412f" stroke-opacity=".5" stroke-width=".8"/>' for a in ((w1-58,w1-55,w1-24) if side=='r' else (24,55,58)))
    head=f'<path d="M{X-5} {Y+HD}H{X+w1+5}M{X-5} {Y+HD+3}H{X+w1+5}" stroke="#a8412f" stroke-opacity=".5" stroke-width=".8"/>'
    mar=f'<svg class="fx" viewBox="0 0 1500 1000"><defs><clipPath id="{u}"><rect x="{mx}" y="{Y+5}" width="16" height="{h1}"/></clipPath></defs><g transform="rotate({rot} {c})"><rect x="{mx+4}" y="{Y+9}" width="16" height="{h1+2}" fill="#000" opacity=".55" filter="url(#b2)"/><g clip-path="url(#{u})"><image href="board/marble.jpg" x="{mx-20}" y="{Y}" width="100" height="940" preserveAspectRatio="none"/>'+''.join(f'<path d="M{mx+a} {Y}V{Y+h1+8}" stroke="{k}" stroke-opacity="{q}" stroke-width="{z}"/>' for a,k,q,z in ((1,'#000',.5,2.4) if side=='r' else (15,'#000',.5,2.4),(4,'#000',.22,.6),(7.5,'#fff',.2,.5),(10.6,'#000',.25,.6),(13.4,'#000',.3,.8)))+'</g></g></svg>'
    return mar+sheet(x,y,w,h,rot,fill='#dbd7c6',dark=dark,rim=.5,ed=('worn','worn','worn','cut') if side=='r' else ('worn','cut','worn','worn'),lift=(.02,.03,.05,.03),tex=T_('mottle',.06)+P_(.3),inner=ln+head+cols+extra)
HD=84;S=(8.0,.3,6.38,9.2,.3);sx,sy=S[0]*100,S[1]*100
base=bk('sp08')+ledger(*S,'r',True,1,foldshade(sx,sy-5,40,940,'l',.34))
NT=(8.62,5.2,5.05,.6,-1.0)
base+=sheet(*NT,fill='#e2ddcb',tex=P_(.35),ed=('cut','cut','torn','cut'),lift=(.02,.04,.06,.03),rim=.6)+svg(pinhead(872,532,-22,34))
hb=lambda t:hand(md(t).replace('<b>','<u>').replace('</b>','</u>'),.22,.35,.012)
m44=re.search(r'\*(Line 44[^*]+)\*',o[4]);before=o[4][:m44.start()].strip();after=o[4][m44.end():].strip()
PG_=lambda L:''.join(f'<p style="margin-bottom:{LP/2}pt">{x}</p>' for x in L)
left=cap(1.82,.5,1.55,'Horse',BY['Horse'])
right=tx(*S,f'''<div class="h-sallis" style="left:.22in;top:.2in;width:5.5in;transform:rotate(-.6deg)">{hand(pl(o[1]).replace(" J. Sallis, porter",""),.6,1.1,.03)} <span style="margin-left:3.6in">{hand("J. Sallis, porter",.6,1.1,.03)}</span></div>
<div class="h-pinnock" style="left:.36in;top:.89in;width:5.3in;font-size:17.8pt;line-height:{LP}pt">{"".join(f'<p style="margin-bottom:{k}pt">{x}</p>' for x,k in ((hb(o[0]),0),(hb(o[2]),0),(hb(o[3]),LP),(hb(before),0)))}</div>''')+tx(*NT,f'<div class="h-iona" style="left:.3in;top:.14in;width:4.5in;font-size:13.4pt;white-space:nowrap">{hand(m44[1],.12,.25,.006)}</div>')+tx(*S,f'''<div class="h-pinnock" style="left:.36in;top:{.89+16*LP/72:.3f}in;width:5.3in;font-size:17.8pt;line-height:{LP}pt">{"".join(f'<p style="margin-bottom:{k}pt">{x}</p>' for x,k in ((hb(after),0),(hb(o[5]),LP),(hb(o[6]),0)))}</div>''')
spread('dark',base,left,right)

# ================================================================ 17-18 Horse, light. the open ledger, the purple come through
HD=60;A=(.62,.3,6.88,9.2,0);B=(7.5,.3,6.88,9.2,0)
sp_=lambda x,s:foldshade(x,26,70,930,s,.44)
base=bd('salt1')+ledger(*A,'l',False,2,sp_(680,'r'))+ledger(*B,'r',False,3,sp_(750,'l'))+svg('<path d="M750 30V950" stroke="#120c07" stroke-opacity=".8" stroke-width="1.2"/>')
left=im('ghost.png',1.3,4.7,5.5,1,'mix-blend-mode:multiply;')+tx(*A,f'<div class="h-pinnock" style="left:.78in;top:.68in;width:5.5in;font-size:17.8pt;line-height:{LP}pt">{"".join(f"<p style=margin-bottom:{k}pt>{hb(t)}</p>" for t,k in zip(o[7:10],(LP,LP*3,0)))}</div>')
right=tx(*B,f'<div class="h-pinnock" style="left:.56in;top:.68in;width:5.5in;font-size:17.8pt;line-height:{LP}pt">{"".join(f"<p style=margin-bottom:{k}pt>{hb(t)}</p>" for t,k in zip(o[10:],(LP,LP,LP,0,0,0)))}</div>')
spread('light',base,left,right)

# ================================================================ 19-20 Letters one and two, dark. the wings of the Black Iris
o=W['Some Letters to the Luckiest Child in Vey']
def lined(s,**k):
    x,y=s[0]*100,s[1]*100
    return sheet(*s,fill='#dcdfdb',dark=True,rim=.6,ed=('torn','cut','cut','cut'),lift=(.02,.04,.05,.03),tex=P_(.34,.2),inner=''.join(f'<path d="M{x-5} {y+40+i*28.47:.1f}H{x+640}" stroke="#5c86b4" stroke-opacity=".42" stroke-width=".8"/>' for i in range(14))+f'<path d="M{x+38} {y}V{y+500}" stroke="#b4574a" stroke-opacity=".5" stroke-width=".8"/>',**k)
L1=(.5,1.92,4.95,3.2,-.8);F1=(.5,4.2,4.95,.98,-.8)
L2=(1.95,5.02,5.05,3.42,.7);F2=(.62,7.86,4.0,1.6,-1.1)
def blackcard(s,b):
    x,y,w,h=[v*100 for v in s[:4]]
    return sheet(*s,fill='#e6e2d6',dark=True,rim=.35,ed=('cut',)*4,lift=(.02,.03,.05,.03),tex=T_('tooth',.4,'soft-light')+T_('wave',.2,'soft-light'),inner=f'<path d="M{x-6} {y-6}H{x+w+6}V{y+h+6}H{x-6}ZM{x+b} {y+b}V{y+h-b}H{x+w-b}V{y+b}Z" fill="#141210" fill-rule="evenodd"/>')
fl=lambda s,c:sheet(*s,fill=c,dark=True,rim=.7,ed=('cut','cut','worn','cut'),lift=(.03,.045,.01,.005),tex=P_(.4,.25),inner=foldshade(s[0]*100-5,(s[1]+s[3])*100-26,s[2]*100+10,28,'b',.2))
lt=''.join(f'<path d="M{F1[0]*100} {F1[1]*100+30+i*28.47:.1f}H{(F1[0]+F1[2])*100}" stroke="#5c86b4" stroke-opacity=".16" stroke-width=".8"/>' for i in range(3))
base=bk('sp10')+lined(L1)+fl(F1,'#d3d7d3')+blackcard(L2,11)+blackcard(F2,8)
lab=lambda x,y,w,t:f'<p class="lbl" style="left:{x}in;top:{y}in;width:{w}in">{pl(t)}</p>'
hr=lambda t,a=.4,b=.7:hand(pl(t),a,b,.02)
left=cap(.5,.42,6.2,'Some Letters to the<br>Luckiest Child in Vey',BY['Some Letters to the Luckiest Child in Vey'])
left=cap(.5,.42,6.6,'Some Letters to the Luckiest Child in Vey',BY['Some Letters to the Luckiest Child in Vey'])
left+=tx(*L1,f'<div class="h-mabbott" style="left:.5in;top:.235in;width:4.35in;line-height:20.5pt;font-size:21.5pt"><p>{hr(o[1],.2,.3)}</p><p style="text-align:right;margin-right:.3in">{hr(o[2],.2,.3)}</p></div>')
left+=tx(*F1,f'<div class="h-horse" style="left:.35in;top:.16in;width:4.4in">{hr(o[3])}</div><div class="h-pinnock" style="left:3.5in;top:.55in;width:1.3in">{hr(o[4],.2,.4)}</div>')
left+=tx(*L2,f'<div class="h-garland" style="left:.38in;top:.29in;width:4.36in;font-size:15.4pt"><p>{hr(o[6],.2,.3)}</p><p>{hr(o[7],.2,.3)}</p><p>{hr(o[8],.2,.3)}</p><p style="text-align:right;margin-right:.3in">{hr(o[9],.2,.3)}</p></div>')
strike=lambda w,seed:f'<svg style="position:absolute;left:-.05in;top:.02in;width:{w}in;height:.24in;overflow:visible" viewBox="0 0 {w*100} 24"><path d="M0 13C{w*20} 8 {w*40} 17 {w*60} 11S{w*88} 9 {w*100} 13M{w*96} 17C{w*70} 13 {w*40} 20 {w*8} 16" fill="none" stroke="#3b3a3c" stroke-width="1.5" stroke-opacity=".85" filter="url(#rough)"/></svg>'
left+=tx(*F2,f'<div class="h-horse" style="left:.27in;top:.2in;width:3.55in"><p style="position:relative;margin-bottom:4pt"><s style="text-decoration:none">{hr(o[10].replace("~~",""))}</s>{strike(3.0,1)}</p><p>{hr(o[11])}</p></div>')
left+=lab(5.62,2.1,1.35,o[0])+lab(.55,5.62,1.2,o[5])
spread('dark',base,left,'')

# ================================================================ 21-22 Letters three, four and five, light
L3=(.45,.92,6.5,8.56,.5);L4=(8.0,.92,4.75,2.72,-1.0);F4=(12.35,.86,2.2,2.84,1.3);L5=(8.3,4.24,6.24,5.2,.6)
x3,y3,w3,h3=[v*100 for v in L3[:4]]
fx=[x3+w3*k/4 for k in(1,2,3)];fy=[y3+h3*k/5 for k in(1,2,3,4)]
grid=''.join(fold(a,y3-5,a,y3+h3+5,.75) for a in fx)+''.join(fold(x3-5,b,x3+w3+5,b,.75) for b in fy)
rh=random.Random(9);worn=''
for a in fx:
    for b in fy:
        k=rh.uniform(2.4,4.4) if rh.random()<.62 else rh.uniform(1,1.8)
        if a==fx[1]: k*=1.15
        nz=[rh.gauss(0,1) for _ in range(24)];nz=[(nz[t-2]+2*nz[t-1]+3*nz[t]+2*nz[(t+1)%24]+nz[(t+2)%24])/9 for t in range(24)];sx_,sy_=rh.choice([(1.5,.62),(.66,1.45),(1,1)])
        pts=[(a+k*sx_*(1+.75*nz[t]+rh.uniform(-.07,.07))*math.cos(t*math.tau/24),b+k*sy_*(1+.75*nz[t]+rh.uniform(-.07,.07))*math.sin(t*math.tau/24)) for t in range(24)]
        d=path(pts);worn+=f'<path d="{d}" fill="#efeae0" stroke="#e9ddc0" stroke-width="1.6"/><path d="{d}" fill="#b9b2a6"/><path d="{d}" transform="translate(1.6 1.9) scale(1)" fill="#d6d1c6" opacity=".9"/>'
gr='<defs><radialGradient id="grs"><stop offset="0" stop-color="#5f4417" stop-opacity="1"/><stop offset=".62" stop-color="#5f4417" stop-opacity=".82"/><stop offset=".86" stop-color="#5f4417" stop-opacity=".34"/><stop offset="1" stop-color="#5f4417" stop-opacity="0"/></radialGradient></defs>'+''.join(f'<ellipse cx="{cx}" cy="{cy}" rx="{rx*.9}" ry="{ry*.9}" transform="rotate({k*31} {cx} {cy})" fill="url(#grs)" opacity="{op*.42}" filter="url(#wob)" style="mix-blend-mode:multiply"/>'+tide(cx,cy,rx*.72,ry*.72,col='#5a3f14',o=.10,seed=40+k,fillo=op*.55) for k,(cx,cy,rx,ry,op) in enumerate([(120,868,120,84,.34),(632,176,96,74,.28),(430,560,170,110,.15),(655,822,74,110,.30),(76,360,50,96,.26),(372,900,96,34,.24),(262,248,30,24,.20),(300,268,11,9,.26),(560,905,16,13,.3),(585,700,13,17,.24),(150,560,10,8,.26)]))
cl=''.join(f'<path d="M{x3+a} {y3+34}V{y3+h3-22}" stroke="#7a3d28" stroke-opacity=".34" stroke-width=".9"/>' for a in(24,96,168,240,312,384,456,528,600,628))+''.join(f'<path d="M{x3+24} {y3+34+b*40.2:.1f}H{x3+628}" stroke="#7a3d28" stroke-opacity=".24" stroke-width=".7"/>' for b in range(21))
P4=T_('fibre',.02)+T_('fleck',.3)+T_('mottle',.22)+P_(.4,.4)
base=bd('salt3')+sheet(*L3,fill='#c8b88f',ed=('worn','worn','torn','worn'),lift=(.03,.04,.07,.05),tex=T_('fibre',.03)+T_('fleck',.3)+T_('mottle',.2)+P_(.34,.4),inner=cl+gr+grid+worn)
base+=sheet(*L5,fill='#d9cdd2',ed=('deckle','deckle','deckle','deckle'),lift=(.03,.04,.06,.04),tex=P_(.3,.25),rim=.7,inner=f'<rect x="{L5[0]*100-5}" y="{L5[1]*100+20}" width="640" height="15" fill="#191417"/><path d="M{L5[0]*100-5} {L5[1]*100+39}H{L5[0]*100+640}" stroke="#191417" stroke-width="1"/>'+fold(L5[0]*100+310,L5[1]*100-5,L5[0]*100+310,L5[1]*100+540,.5))
u4='s900'
base+=sheet(*L4,fill='#cdbb95',ed=('torn','cut','torn','torn'),lift=(.03,.02,.04,.05),tex=P4)
base+=sheet(*F4,fill='#bba983',ed=('torn','torn','torn','cut'),lift=(.01,.05,.07,.01),tex='',rim=.4,inner=f'<image href="board/wallp.jpg" x="{F4[0]*100-20}" y="{F4[1]*100-10}" width="410" height="312" preserveAspectRatio="none"/><rect x="{F4[0]*100}" y="{F4[1]*100}" width="240" height="300" fill="#cdbd98" opacity=".34"/>'+foldshade(F4[0]*100,F4[1]*100-5,26,300,'l',.4))
left=lab(.5,.5,6,o[12])+tx(*L3,f'<div class="h-dyce" style="left:.36in;top:.42in;width:5.86in;font-size:24.3pt">{"".join(f"<p style=margin-bottom:6pt>{hr(t,.5,.8)}</p>" for t in o[13:18])}<p style="margin-left:4.0in;font-size:25pt">{hr(o[18],.4,.8)}</p></div>')
right=lab(8.05,.5,5,o[20])+tx(*L4,f'<div class="h-wall" style="left:.26in;top:.26in;width:4.0in;font-size:16.4pt;line-height:1.22">{hr(o[21],.9,1.4)}</div>')
right+=tx(*F4,f'<div class="h-horse" style="left:.34in;top:.42in;width:1.7in;font-size:19pt;color:#1c1b1d;-webkit-text-stroke:.3pt #232224">{hr(o[22])}</div><div class="h-pinnock" style="left:.3in;top:1.72in;width:1.75in">{hr(o[23],.2,.4)}</div>')
ap=lambda h:h.replace('’','<span style="margin:0 -.17em 0 -.05em">’</span>')
right+=lab(8.45,3.9,5,o[24])+tx(*L5,f'<div class="h-locket" style="left:.36in;top:.58in;width:5.62in;font-size:24pt"><p>{hr(o[25],.2,.3)}</p>{"".join(f"<p>{ap(hr(t,.2,.3))}</p>" for t in o[26:29])}</div>')
spread('light',base,left,right)

# ================================================================ 23-24 the day it came down, all picture
pale(23,24)
spread('dark',bk('sp12'),'','')

# ================================================================ 25-26 To Look Wet, light. the card in its tin frame
o=W['To Look Wet at All Hours'];S=(.62,1.94,5.56,7.32,-.5);sx,sy,sw,sh=[v*100 for v in S[:4]]
def tin(s):
    x,y,w,h=[v*100 for v in s[:4]];b=17
    X,Y,X2,Y2=x-b,y-b,x+w+b,y+h+b;i=6;x0,y0,x1,y1=x+i,y+i,x+w-i,y+h-i
    face=lambda p,c:f'<path d="M{p[0][0]} {p[0][1]}L{p[1][0]} {p[1][1]}L{p[2][0]} {p[2][1]}L{p[3][0]} {p[3][1]}Z" fill="{c}"/>'
    g=face(((X,Y),(X2,Y),(x1,y0),(x0,y0)),'#8d8f8a')+face(((X,Y),(x0,y0),(x0,y1),(X,Y2)),'#7d7f7a')+face(((X2,Y),(X2,Y2),(x1,y1),(x1,y0)),'#5f605b')+face(((X,Y2),(x0,y1),(x1,y1),(X2,Y2)),'#555651')
    hole=f'M{X} {Y}H{X2}V{Y2}H{X}ZM{x0} {y0}V{y1}H{x1}V{y0}Z'
    UID[0]+=1;u=f's{UID[0]}'
    tex=(T_('mottle',.6)+T_('fleck',.4)+T_('tooth',.28,'soft-light')+T_('wave',.3,'soft-light')).replace('@',f'x="{X-5}" y="{Y-5}" width="{X2-X+10}" height="{Y2-Y+10}"')
    nails=''.join(f'<circle cx="{a+1.2}" cy="{c+1.6}" r="3.6" fill="#1d1c19" opacity=".6"/><circle cx="{a}" cy="{c}" r="3.3" fill="#8f8a7c"/><circle cx="{a-1}" cy="{c-1.1}" r="1.2" fill="#dcd8cb"/>' for a in(X+11,X2-11) for c in(Y+11,Y2-11))
    rust=''.join(f'<ellipse cx="{a}" cy="{c}" rx="{r1}" ry="{r2}" fill="#6d3512" opacity=".85" filter="url(#grain)"/><ellipse cx="{a}" cy="{c}" rx="{r1*.7}" ry="{r2*.7}" fill="#7a3f18" opacity=".28" filter="url(#b6)"/>' for a,c,r1,r2 in((X+8,Y2-60,9,40),(X2-120,Y2-8,60,8),(X2-9,Y+140,7,50),(X+90,Y+8,40,7)))
    hook=f'<path d="M{(X+X2)/2-26} {Y+7}V{Y-9}Q{(X+X2)/2} {Y-24} {(X+X2)/2+26} {Y-9}V{Y+7}Z" fill="#74756f"/><circle cx="{(X+X2)/2}" cy="{Y-7}" r="4.6" fill="#e9e5dc"/><path d="M{(X+X2)/2-4.6} {Y-7}a4.6 4.6 0 0 1 9.2 0" fill="none" stroke="#1d1c19" stroke-width="1.6"/>'
    return rb(s,f'<defs><clipPath id="{u}"><path d="{hole}" clip-rule="evenodd"/></clipPath></defs><path d="{hole}" fill-rule="evenodd" transform="translate(6 8)" fill="#120d08" opacity=".5" filter="url(#b2)"/>{hook}<g>{g}</g><g clip-path="url(#{u})" style="isolation:auto">{tex}{rust}</g><path d="M{X} {Y2}V{Y}H{X2}" fill="none" stroke="#e8e8e0" stroke-opacity=".75" stroke-width="1.2"/><path d="M{x0} {y1}V{y0}H{x1}" fill="none" stroke="#1a1814" stroke-opacity=".7" stroke-width="1.8"/><path d="M{x1} {y0}V{y1}H{x0}" fill="none" stroke="#dcdcd2" stroke-opacity=".6" stroke-width="1"/><path d="M{X} {Y}L{x0} {y0}M{X2} {Y}L{x1} {y0}M{X} {Y2}L{x0} {y1}M{X2} {Y2}L{x1} {y1}" stroke="#23221e" stroke-opacity=".6" stroke-width=".8"/>{nails}')
rb2=random.Random(12)
bris=''.join(f'<g transform="translate({a} {c}) rotate({rb2.uniform(-70,70):.0f})"><path d="M0 0q{rb2.uniform(-6,6):.1f} 13 2 {rb2.uniform(22,34):.0f}" stroke="#1d130a" stroke-width="1.1" fill="none" stroke-linecap="round"/><path d="M1.4 .6q3 13 3 24" stroke="#fff" stroke-opacity=".4" stroke-width=".5" fill="none"/></g>' for a,c in[(sx+540,sy+118),(sx+528,sy+350),(sx+546,sy+366),(sx+22,sy+660),(sx+470,sy+742),(sx+18,sy+214)])
var=''.join(tide(cx,cy,rx,ry,col='#8a5a14',o=.24,seed=k,fillo=.12) for k,(cx,cy,rx,ry) in enumerate([(sx+500,sy+150,120,150),(sx+60,sy+660,150,170),(sx+430,sy+740,130,60),(sx+170,sy+40,190,46)]))
drip=''.join(f'<path d="M{a} {b}c-3 40 -4 {l*.5} -3 {l}a5 6 0 0 0 10 0c1 -{l*.5} -1 -{l*.7} -2 -{l}Z" fill="#a8701c" opacity=".28"/><path d="M{a+1} {b+20}V{b+l}" stroke="#fff" stroke-opacity=".4" stroke-width="1"/>' for a,b,l in[(sx+548,sy+20,190),(sx+14,sy+330,120)])
base=bk('sp13')+sheet(*S,fill='#cfae6c',ed=('cut',)*4,lift=(0,0,0,0),tex=T_('mottle',.3)+T_('fibre',.02)+T_('fleck',.12)+P_(.3,.35),inner=var+drip+bris)+tin(S)
left=cap(.5,.42,5.9,'To Look Wet at All Hours',BY['To Look Wet at All Hours'])
inks=['#33240f','#33240f','#16130f','#1d2a20','#33240f','#16130f','#1d2a20','#45444b','#33240f']
ts=[]
for t,c in zip(o,inks):
    ck='[chalk]' in t
    ts.append(f'<p style="color:{c};margin-bottom:4.4pt{";font-size:15.4pt" if ck else ""}">{hand(pl(t),.35,.6,.02)}</p>')
left+=tx(*S,f'<div class="h-monument" style="left:.27in;top:.24in;width:5.12in;line-height:1.05">{"".join(ts)}</div>')
spread('light',base,left,'')

# ================================================================ 27-28 To Be Read Out, dark. the painting whole
o=W['To Be Read Out at the Window End'];pale(27,28)
spread('dark',bk('sp14'),cap(.5,.46,6.5,'To Be Read Out at the Window End',BY['To Be Read Out at the Window End']),'')

# ================================================================ 29-30 three nights, light
A=(.5,.78,6.5,8.1,-.7);B=(7.98,.28,6.55,4.62,.6);C=(7.9,4.78,6.55,4.72,-.5)
def ward(s,creases,ed):
    x,y,w,h=[v*100 for v in s[:4]]
    m=f'<path d="M{x+28} {y+24}H{x+w-28}" stroke="#7d2a2a" stroke-opacity=".75" stroke-width="2.4"/><path d="M{x+28} {y+28}H{x+w-28}" stroke="#7d2a2a" stroke-opacity=".7" stroke-width=".7"/>'
    return sheet(*s,fill='#dde2e0',ed=ed,lift=(.03,.04,.07,.05),rim=.6,tex=P_(.55,.25)+T_('crumple',.22,'soft-light'),inner=m+''.join(fold(*[a+(x if i%2==0 else y) for i,a in enumerate(c)],.7) for c in creases))
base=bd('salt2')+ward(A,[(-5,368,660,362),(322,-5,330,830)],('cut','cut','cut','worn'))+ward(B,[(-5,221,660,225)],('cut',)*4)+ward(C,[(-5,227,660,223),(330,-5,326,480)],('cut','worn','cut','cut'))
def night(L,note_,top=.36,w=5.98,k=16.3,lh=1.16):
    b=f'<p style="font-size:{k+1.5}pt;margin-bottom:3pt"><u>{hand(pl(L[0]),.2,.4)}</u></p>'+''.join(f'<p style="margin-bottom:4pt">{hand(pl(t),.25,.45,.012)}</p>' for t in L[1:])
    return f'<div style="left:.3in;top:{top}in;width:{w}in"><div class="h-amory" style="font-size:{k}pt;line-height:{lh}">{b}</div><div class="h-nightnurse" style="color:#222226;font-size:15.8pt;margin-top:6pt;margin-left:.12in">{hand(pl(note_),.3,.5)}</div></div>'
left=tx(*A,night(o[:6],o[6],.42,5.9,17.5,1.21));right=tx(*B,night(o[7:10],o[10]))+tx(*C,night(o[11:16],o[16],.32,5.98,15.9,1.15))
spread('light',base,left,right)

# ================================================================ 31-32 You Are Wanted, dark. line 44
o=W['You Are Wanted'];FOL.update({S0+31:'inked',S0+32:'inked'})
spread('dark',bk('sp16'),cap(.5,.46,6.5,'You Are Wanted',BY['You Are Wanted']),'')

# ================================================================ 33-34 the summons, light. face and back
A=(.52,.28,6.42,9.2,-.5);B=(8.06,.28,6.42,9.2,.6)
wh=lambda s,inner:sheet(*s,fill='#ebe9e2',ed=('cut',)*4,lift=(.03,.045,.08,.05),rim=.9,tex=T_('tooth',.5,'soft-light')+T_('wave',.34,'soft-light'),inner=inner)
ax,ay,bx,by=A[0]*100,A[1]*100,B[0]*100,B[1]*100
base=bd('salt4')+wh(A,fold(ax-5,ay+323,ax+650,ay+323,.6)+fold(ax-5,ay+637,ax+650,ay+637,.6))+wh(B,fold(bx-5,by+323,bx+650,by+323,.6)+fold(bx-5,by+637,bx+650,by+637,.6))
pp=lambda t,m=6.4,st='':f'<p style="margin-bottom:{m}pt;{st}">{md(t)}</p>'
fr=f'''<div class="p-exch" style="left:.58in;top:.42in;width:5.26in;font-size:12.2pt;line-height:1.29">
<p style="text-align:center;letter-spacing:.14em;font:11pt/1.2 'bodonib';margin-bottom:3pt">{pl(o[0])}</p><p style="text-align:center;font:25pt/1.1 'abril';margin-bottom:9pt;letter-spacing:.01em">{pl(o[1])}</p>
{pp(o[2])}<p style="margin:3pt 0 11pt;display:flex;align-items:flex-end"><span style="white-space:nowrap">{o[3].split("__")[0].strip()}&nbsp;</span><span style="flex:1;border-bottom:.9pt solid #16130f;height:25pt"></span></p>{pp(o[4])}
{pp(o[5])}{pp(o[6],4)}<p style="text-align:center;margin:3pt 0 8pt;font:14.5pt/1.22 'bodonii'">{pl(o[7]).replace("upon it ","upon it<br>")}</p>{"".join(pp(t) for t in o[8:13])}</div>
<div class="h-iona" style="left:2.75in;top:7.98in;width:3.1in;font-size:20pt;white-space:nowrap;transform:rotate(-1.5deg)">{hand(pl(o[13]),.15,.3,.005)}</div><div class="h-iona" style="left:2.9in;top:8.46in;width:3in;font-size:16pt;white-space:nowrap;transform:rotate(-1.5deg)">{hand(pl(o[14]),.15,.3,.005)}</div>'''
left=tx(*A,im('seal.png',.62,7.62,1.5,-4)+fr)
back=''.join(f'<p style="margin-bottom:7pt">{hand(pl(t),.25,.4,.012)}</p>' for t in o[16:20])
right=tx(*B,im('seal.png',4.3,7.5,1.5,4,'transform:scaleX(-1) rotate(-4deg);opacity:.75;filter:none;')+f'<div class="h-brill" style="left:.5in;top:.7in;width:5.62in;font-size:15.2pt;line-height:1.5">{back}<p style="margin:12pt 0 0 .1in;font-size:16pt">{hand(pl(o[20]),.25,.4,.01)}</p></div>')
spread('light',base,left,right)

# ================================================================ 35-36 the way in, dark
pale(35,36)
spread('dark',bk('sp18'),'','')
