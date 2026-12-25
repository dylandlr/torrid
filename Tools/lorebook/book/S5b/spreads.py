exec(open('words.py').read())
S0=N[0];FOL={S0+k:"pale" for k in (3,8,11,12,28)}
def md(t):
    t=re.sub(r'"([^"]*)"','\u201c\\1\u201d',t);t=re.sub(r'\*\*(.+?)\*\*',r'<b>\1</b>',t);return re.sub(r'\*(.+?)\*',r'\1',t)
H=lambda t,*a:hand(md(t),*a)
P_=lambda wave=.28,tooth=.3:T_('tooth',tooth,'soft-light')+T_('wave',wave,'soft-light')
def art(n,x,y,w,h=None,extra=''): return f'<img class="pt" src="board/{n}" alt="" style="left:{x}in;top:{y}in;width:{w}in;{f"height:{h}in;" if h else ""}{extra}">'
def obj(n,x,y,w,a=0,lift=.06,blur=3.2,o=.55):
    "a thing cut from a painting, lying on the board with its own short shadow"
    t=f'transform:rotate({a}deg);'
    return art(n,x+lift*.8,y+lift,w,extra=t+f'filter:brightness(0) blur({blur}px);opacity:{o};')+art(n,x,y,w,extra=t)
def svg(b,rot=''): return f'<svg class="fx" viewBox="0 0 1500 1000">{b}</svg>'
def pic(n,x,y,w,h): return f'<image href="board/{n}" x="{x*100:.1f}" y="{y*100:.1f}" width="{w*100:.1f}" height="{h*100:.1f}" preserveAspectRatio="none"/>'
R2=random.Random(52)

# ------------------------------------------------ 1-2 Retired Fish, light. the shad over both pages, two leaves of the receipt book under it
A=(.45,4.82,6.55,4.62,-.6);B=(7.98,4.84,6.55,4.64,.6)
def recipe(s,g,side):
    x,y,w,h,_=s;X,Y=x*100,y*100;r=random.Random(g)
    o=pic(f'{g}.jpg',x-.05,y-.05,w+.1,h+.1)
    ln=''.join(f'<path d="M{X-5} {Y+52+i*26.4:.1f}H{X+w*100+5}" stroke="#7a86a0" stroke-opacity=".34" stroke-width=".7"/>' for i in range(17))
    hx=X+w*100-13 if side=='r' else X+13
    holes=''.join(f'<ellipse cx="{hx+r.uniform(-1.5,1.5):.1f}" cy="{Y+k*h*100:.1f}" rx="2" ry="3.4" fill="#4b3f30"/>' for k in(.12,.31,.5,.69,.88))
    return sheet(*s,fill='#e6dcc0',rim=.6,ed=('cut','worn','worn','torn') if side=='l' else ('cut','torn','worn','worn'),lift=(.02,.05,.05,.02),tex='',inner=o+ln+T_('tooth',.25,'soft-light').replace('@',f'x="{X-10}" y="{Y-10}" width="{w*100+20}" height="{h*100+20}"')+holes)
def under(t,*ws):
    for w in ws: t=t.replace(w,f'<u>{w}</u>',1)
    return t
f=W['fish']
fa=''.join(f'<p>{hand(md(t),.3,.5)}</p>' for t in (under(f[0],'One','Three'),f[1],f[2]))
fb=''.join(f'<p>{hand(md(t),.3,.5)}</p>' for t in (under(f[3],'LOOK UNDER THE JAW.'),f[4],f[5],f[6],under(f[7],'eight')))
left=cap(.5,.46,3.6,'Retired Fish,<br>with Onions',FR['fish'])+tx(*A,f'<div class="h-bagshaw rec" style="left:.45in;top:.27in;width:5.72in">{fa}</div>')
right=tx(*B,f'<div class="h-bagshaw rec" style="left:.42in;top:.34in;width:5.7in">{fb}</div>')
spread('light',bd('salt3')+art('fish.jpg',4.1,.02,10.35,extra='mix-blend-mode:multiply;')+art('onions.jpg',.38,2.2,3.45,extra='mix-blend-mode:multiply;')+recipe(A,'grease1','l')+recipe(B,'grease2','r')+'<div class="stillgoing">Not retired. Both bags are still in.</div>'+obj('tag.png',13.55,3.8,.78,9,.03,2)+obj('mussel1.png',5.2,8.05,1.35,-6,.04,2.4)+obj('mussel2.png',4.15,8.4,1.05,8,.04,2.4)+obj('scissors.png',11.3,8.45,2.2,-13,.05,2.6),left,right)

# ------------------------------------------------ 3-4 How This Suit Works, dark. the suit | the plate off the inside of its door
PL=(8.34,.46,6.16,9.0)
base=bd('tar2')+art('suit.jpg',-.15,-.05,8.75,extra='-webkit-mask-image:linear-gradient(270deg,transparent 0,#000 7%);mask-image:linear-gradient(270deg,transparent 0,#000 7%);')
x,y,w,h=PL
base+=svg(f'<rect x="{x*100+7}" y="{y*100+9}" width="{w*100-2}" height="{h*100-2}" rx="22" fill="#000" opacity=".9" filter="url(#b6)"/>')+art('plate2.png',x,y,w,h)
s=W['suit'];li=''
for t in s[1:11]:
    n,t=t.split('. ',1);li+=f'<li><b>{n}.</b><span>{md(t)}</span></li>'
pl=f'<div class="plate"><h3>{md(s[0])}</h3><ol>{li}</ol></div>'
pl+=f'<div class="h-nail scr">{hand(md(s[11]),1.6,2.2,.06)}</div>'
spread('dark',base,cap(3.72,.3,3.4,'How This Suit Works',FR['suit']),f'<div class="tx" style="left:{x}in;top:{y}in;width:{w}in;height:{h}in">{pl}</div>')

# ------------------------------------------------ 5-10 Four Words a Copper
ow=W['owl']
def split_(t):
    m=re.match(r'\*\*(.+?)\*\* (.+)',t);return (m[1],m[2]) if m else ('',md(t))
def wrap(t,n):
    "as few tapes as will hold it, and no word left over on its own"
    L=wrap_(t,n);k=len(L)
    while k>1 and len(wrap_(t,n-1))==k: n-=1
    return wrap_(t,n)
def wrap_(t,n):
    L=[''];
    for w in t.split():
        if len(L[-1])+len(w)+1>n and L[-1]: L.append('')
        L[-1]=(L[-1]+' '+w).strip()
    return L
def tape(X,Y,t,pt,rows,r,white=False,W_=None):
    "one strip of gummed punched tape: a column of holes over every letter, the letter typed under it"
    fs=pt/72*100;ad=fs*.54;pit=ad*.75 if rows>3 else ad*.62;hr=pit*.31;top=pit*.55;hh=top+rows*pit;th=hh+fs*1.02;L=(W_ or len(t)*ad)+ad*2.4
    a=r.uniform(-.32,.32);col='#ece7d8' if white else '#e4d8b4'
    j=[r.uniform(-1.6,1.6) for _ in range(4)]
    d=f'M{X+j[0]:.1f} {Y:.1f}L{X+L+j[1]:.1f} {Y:.1f}L{X+L+j[2]:.1f} {Y+th:.1f}L{X+j[3]:.1f} {Y+th:.1f}Z'
    ho=hi=''
    feed=1 if rows>3 else 99
    for k in range(int(L/ad)-0):
        i=k-1;ch=t[i] if 0<=i<len(t) else ' ';code=(ord(ch)*37+11)%31 or 21
        cx=X+ad*(k+.7)
        for b in range(rows):
            if ch!=' ' and code>>b&1: ho+=f'<circle cx="{cx:.1f}" cy="{Y+top+pit*(b+.4):.1f}" r="{hr:.2f}"/>';hi+=f'<circle cx="{cx+hr*.17:.1f}" cy="{Y+top+pit*(b+.4)+hr*.2:.1f}" r="{hr*.74:.2f}"/>'
    g=f'<g transform="rotate({a:.2f} {X+L/2:.0f} {Y+th/2:.0f})"><path d="{d}" fill="#2a1a08" opacity=".42" transform="translate({fs*.05:.1f} {fs*.075:.1f})" filter="url(#b05)"/><path d="{d}" fill="{col}"/><path d="M{X} {Y+.5:.1f}H{X+L:.1f}" stroke="#fff" stroke-opacity=".7" stroke-width=".8"/>'
    g+=f'<g fill="#fffbea" opacity=".75" transform="translate({hr*.22:.2f} {hr*.25:.2f})">{ho}</g><g fill="#3f2a10">{ho}</g><g fill="#9a7440">{hi}</g>'
    g+=f'<text x="{X+ad*1.45:.1f}" y="{Y+hh+fs*.80:.1f}" font-family="sharet" font-size="{fs:.2f}" fill="#4b1f66" xml:space="preserve" filter="url(#typed)">{t}</text></g>'
    return g,th
def dents(cx,Y,s=1): return pic('dents.png',cx/100-.27*s,Y/100-.004,.54*s,.36*s)  # drawn under the tapes
def dents_(cx,Y,s=1):
    return ''.join(f'<g transform="translate({cx+k*17*s:.1f} {Y}) scale({s})"><path d="M-3.6 -3 L0 {13+k*1.5} L3.6 -3Z" fill="#3c270c" opacity=".5"/><path d="M-3.6 -3 L0 {13+k*1.5}" stroke="#2b1a06" stroke-width="1.1" opacity=".7"/><path d="M4.4 -3 L.7 {14+k*1.5}" stroke="#fff4d8" stroke-width="1.2" opacity=".85"/></g>' for k in(-1,1))
BUFF='#cda86c'
def stock(x,y,w,h,r):
    'a piece of the one buff sheet, a different piece for every form'
    W_=8.6;H_=W_*1760/1360;return pic('buff.jpg',x-r.uniform(.05,W_-w-.05),y-r.uniform(.05,H_-h-.1),W_,H_)
def form(x,y,w,rot,msgs,pt=14,rows=3,dark=False,seed=1,tapex=.94,hmin=0):
    "one buff form. msgs = indexes into the text; the date is printed at the left, the tapes are gummed on the right"
    r=random.Random(seed*7+3);X,Y=x*100,y*100;n=int(((w-tapex-.1)*100)/(pt/72*54))-3;yy=Y+17;inn='';date=''
    for i in msgs:
        dt,t=split_(ow[i]);date=dt or date;rep=ow[i].startswith('*') and not dt
        for q_ in wrap(t,n-(3 if rep else 0)):
            g,th=tape(X+tapex*100+(34 if rep else 0)+r.uniform(-5,5),yy,q_,pt,rows,r,rep);inn+=g;yy+=th+pt*.36
        yy+=pt*.1
    h=max((yy-Y+9)/100,hmin)
    a,b=date.rsplit(' ',1) if False else (date.split(' ',1)+[''])[:2]
    pr=f'<g font-family="caslonb" fill="#33200c"><text x="{X+17}" y="{Y+38}" font-size="17.5">{a} </text><text x="{X+17}" y="{Y+60}" font-size="17.5">{b}</text></g><path d="M{X+tapex*100-11} {Y+12}V{Y+h*100-10}" stroke="#5a3b17" stroke-opacity=".7" stroke-width=".9"/><path d="M{X+12} {Y+h*100-9}H{X+w*100-12}M{X+12} {Y+12}H{X+w*100-12}" stroke="#5a3b17" stroke-opacity=".7" stroke-width=".9"/>'
    return sheet(x,y,w,h,rot,fill=BUFF,dark=dark,rim=.5,ed=('cut','cut','cut','worn'),lift=(.02,.045,.05,.025),tex='',inner=stock(x,y,w,h,r)+pr+dents(X+w*62,Y,.62)+inn),h
def column(items,y,gap,**k):
    o='';H_=0
    for (x,w,rot,m) in items:
        s_,h=form(x,y,w,rot,m,seed=m[0],**k);o+=s_;y+=h+gap
    return o,y
c1,ye=column([(.5,6.55,-.5,(1,2)),(.62,6.5,.5,(3,4)),(.42,6.5,-.3,(5,6)),(.56,6.55,.5,(7,8)),(.46,6.5,-.5,(9,10))],2.3,-.05)
c2,ye2=column([(8.1,6.4,.5,(11,12)),(7.98,6.4,-.5,(13,14)),(8.14,6.36,.3,(15,16))],5.36,-.05)
print('owl columns',ye,ye2)
left=cap(.5,.46,6.3,'Four Words a Copper',FR['owl'])+f'<p class="p-steam tap" style="left:.5in;top:1.5in;width:6.4in">{md(ow[0])}</p>'
spread('light',bd('salt1')+c1+c2+obj('owl.png',9.2,.2,3.68,0,.07,4,.42),left,'')

c1,ye=column([(.52,6.5,.5,(17,18)),(.42,6.5,-.5,(19,20)),(.56,6.45,.4,(21,22)),(.45,6.5,-.4,(23,)),(.54,6.45,.5,(24,25))],.42,-.05,dark=True)
c2,ye2=column([(.48,6.5,-.5,(26,27))],8.1,0,dark=True)
print('owl columns 2',ye,ye2)
spread('dark',bd('tar1')+art('holding.jpg',6.75,-.35,8.75,extra='-webkit-mask-image:linear-gradient(90deg,transparent 1%,#000 16%);mask-image:linear-gradient(90deg,transparent 1%,#000 16%);')+c1+c2,'','')

def bigform(x,y,w,h,rot,i,pt,seed,n,ox):
    r=random.Random(seed);X,Y=x*100,y*100;dt,t=split_(ow[i]);inn='';yy=Y+130
    for q_ in wrap(t,n):
        g,th=tape(X+ox+r.uniform(-8,8),yy,q_,pt,5,r);inn+=g;yy+=th+9
    pr=f'<g fill="#33200c"><text x="{X+ox+4}" y="{Y+94}" font-family="caslonb" font-size="38">{dt} </text></g><path d="M{X+ox} {Y+109}H{X+w*100-40}" stroke="#5a3b17" stroke-opacity=".75" stroke-width="1.6"/>'
    return sheet(x,y,w,h,rot,fill=BUFF,rim=.5,ed=('cut','cut','cut','worn'),lift=(.03,.06,.08,.03),tex='',inner=pic('buff.jpg',x-.05,y-.05,w+.1,(w+.1)*1760/1360)+pr+inn+dents(X+w*50,Y,1.9))
spread('light',bd('salt2')+bigform(-.6,.4,7.65,10.2,-.6,28,26,4,31,92)+bigform(7.95,.42,7.7,7.95,.7,29,26,9,31,50),'','')

# ------------------------------------------------ 11-12 before tea, all picture
spread('dark',bd('tar1')+art('beforetea.jpg',-.3,-.2,15.6),'',note(7.95,.5,2.6,'Cordage Street, high tide.<br>One parcel, not signed for.'))

# ------------------------------------------------ 13-16 Askew. the Starling | the articles
spread('light',bd('salt1')+art('starling.jpg',-.25,-.13,15.5),cap(.5,.46,6.3,'Articles for Mr. Askew<br>and Mr. Askew',FR['ask']),'')
q_=W['ask']
def pole(X,Y,w,t=15):
    "a barber's pole along the head of the bill, one stock block printed in one ink and a little worn"
    K='#54201c';o=''
    for k in range(-1,int(w/20)+1):
        a=X+k*20;o+=f'<path d="M{a} {Y+t}h9.5l{t*.8} {-t}h-9.5Z" fill="{K}"/>'
    hat=''.join(f'<path d="M{X} {Y+t-z}H{X+w}" stroke="{K}" stroke-width="{s}"/>' for z,s in((1.2,1.2),(3,.8),(4.8,.5),(6.4,.35)))
    ends=''.join(f'<g transform="translate({e} {Y+t/2}) scale({m} 1)" fill="{K}"><rect x="1" y="-10" width="4" height="20"/><rect x="6.2" y="-6" width="2" height="12"/><path d="M9.5 0a7.6 7.6 0 1 1 15.2 0a7.6 7.6 0 1 1 -15.2 0ZM11 -1.2a6 6 0 0 1 8 -4.6a7 7 0 0 0 -8 4.6Z" fill-rule="evenodd"/><path d="M24.7 -1.4l5 1.4l-5 1.4Z"/></g>' for e,m in((X+w,1),(X,-1)))
    return f'<g filter="url(#typed)"><svg x="{X}" y="{Y}" width="{w}" height="{t}" viewBox="{X} {Y} {w} {t}">{o}{hat}</svg><path d="M{X} {Y}H{X+w}M{X} {Y+t}H{X+w}" stroke="{K}" stroke-width="1.3"/>{ends}</g>'
def bill(s,ed,extra=''):
    x,y,w,h,_=s;X,Y=x*100,y*100
    laid=''.join(f'<path d="M{X+20+i*42} {Y-5}V{Y+h*100+5}" stroke="#8b6f63" stroke-opacity=".13" stroke-width=".9"/>' for i in range(16))
    return sheet(*s,fill='#e9dcd0',dark=True,rim=.6,ed=ed,lift=(.02,.04,.07,.03),tex=T_('fibre',.045)+T_('mottle',.07)+P_(.34,.3),inner=laid+pole(X+w*50-150,Y+30,300)+f'<path d="M{X+42} {Y+68}H{X+w*100-42}M{X+42} {Y+71.5}H{X+w*100-42}" stroke="#54201c" stroke-width=".8"/>'+extra+fold(X-5,Y+h*50,X+w*100+5,Y+h*50,.5))
S1=(.42,.34,6.72,9.18,-.5);S2=(7.92,.42,6.62,9.0,.6)
hairs=pic('hairs.png',S2[0]+3.1,S2[1]+7.25,3.4,3.4*330/760)
oil=f'<g style="mix-blend-mode:multiply">{pic("oil.png",S1[0]+4.45,S1[1]+6.9,2.1,2.1)}</g>'
def pym(L,cls=''): return ''.join(f'<p>{H(t,.3,.5,.02)}</p>' for t in L)
spread('dark',bd('tar3')+bill(S1,('cut','cut','cut','worn'),oil)+bill(S2,('cut','worn','cut','cut'),hairs)+obj('thimA.png',9.05,7.22,.5,64,.035,2,.5)+obj('thimA.png',10.5,7.6,.5,101,.035,2,.5),
 tx(*S1,f'<div class="h-pym ar" style="left:.42in;top:.9in;width:6.02in">{pym(q_[:6])}</div>'),
 tx(*S2,f'<div class="h-pym ar" style="left:.42in;top:.9in;width:5.85in">{pym(q_[6:7])}</div><div class="h-pym rp" style="left:.42in;top:3.0in;width:5.9in">{pym(q_[7:])}</div>'))

# ------------------------------------------------ 17-18 Turnkey's Ticket, light. the printed paper opened flat, a wood-engraved figure on its first page
e=W['exam']
FX=(.42,1.98,14.16,8.5,0)
def ques(t): m=re.match(r'\*\*(\d)\. (.+?)\*\* (\(\d+\))',t);return f'<p class="qn"><b>{m[1]}.</b><span>{m[2]}</span><i>{m[3]}</i></p>'
def queen(t,c=''): return f'<p class="h-queenie qa {c}">{H(t,.45,.7,.03)}</p>'
def red(t,c=''): return f'<p class="h-adair rd {c}">{H(t,.3,.6,.02)}</p>'
def ruled(x0,x1,y0,n,st): return ''.join(f'<path d="M{x0} {y0+i*st:.1f}H{x1}" stroke="#5c7590" stroke-opacity=".38" stroke-width=".7"/>' for i in range(n))
X,Y=FX[0]*100,FX[1]*100
fg=(.98,3.22,3.12);fh=fg[2]*2400/1287
ld=lambda x1,y1,x2,y2,l,lx,ly:f'<path d="M{x1} {y1}L{x2} {y2}" stroke="#1b1a1a" stroke-width="1"/><path d="M{x1} {y1}L{x2} {y2}" stroke="#fff" stroke-opacity=".0" stroke-width="3"/><text x="{lx}" y="{ly}" font-family="zillab" font-size="27" fill="#1b1a1a">{l}</text>'
FW=lambda a,b:(fg[0]*100+a*fg[2]*100,fg[1]*100+b*fh*100)
lab=''
for l,(a,b),(x2,y2),(lx,ly) in(('A',(.668,.378),(430,470),(433,480)),('B',(.29,.262),(112,392),(88,402)),('C',(.515,.325),(418,358),(424,368)),('D',(.28,.80),(108,842),(84,852))):
    p,q0=FW(a,b);lab+=f'<path d="M{p:.0f} {q0:.0f}L{x2} {y2}" stroke="#e8e6da" stroke-width="3.4"/><path d="M{p:.0f} {q0:.0f}L{x2} {y2}" stroke="#1b1a1a" stroke-width="1.1"/><circle cx="{p:.0f}" cy="{q0:.0f}" r="2.6" fill="#1b1a1a" stroke="#e8e6da" stroke-width="1"/><text x="{lx}" y="{ly}" font-family="zillab" font-size="27" fill="#1b1a1a">{l}</text>'
folio=sheet(*FX,fill='#dcdacb',rim=.55,ed=('cut','cut','cut','cut'),lift=(.03,.04,.05,.04),tex=T_('mottle',.06)+T_('fleck',.05)+P_(.35,.3),
 inner=f'<g style="mix-blend-mode:multiply">{pic("engrave.png",*fg,fh)}</g>'+lab+ruled(462,700,300,24,26)+ruled(800,1425,232,30,25.6)+foldshade(700,Y-5,50,860,'r',.26)+foldshade(750,Y-5,34,860,'l',.12)+fold(750,Y-5,750,1005,.9)+fold(X-5,Y+420,X+1420,Y+420,.4))
left=cap(.5,.46,6.5,'Paper for the Turnkey\u2019s Ticket',FR['exam'])+f'<div class="tx" style="left:.84in;top:2.28in;width:6.25in">{ques(e[0])}</div><div class="tx" style="left:4.6in;top:3.0in;width:2.5in">'+''.join(queen(t) for t in e[1:5])+red(e[5])+'</div>'
right='<div class="tx" style="left:8.0in;top:2.26in;width:6.2in">'+ques(e[6])+''.join(queen(t) for t in e[7:12])+red(e[12])+ques(e[13])+queen(e[14])+red(e[15])+ques(e[16])+queen(e[17])+red(e[18])+'</div>'
spread('light',bd('salt4')+folio,left,right)

# ------------------------------------------------ 19-20 the steady hand, all picture
spread('dark',bd('tar2')+art('steady.jpg',-.3,-.2,15.6),'',note(11.9,.5,2.6,'Old Chimes, the night turn.<br>133 each.'))

# ------------------------------------------------ 21-22 question 5, light. the last leaf, and the key
L5=(.42,.32,6.75,9.12,-.4);L6=(8.05,6.62,6.35,2.55,-.8)
def leaf5(s,ed,n,st=25.6): 
    x,y,w,h,_=s;X,Y=x*100,y*100
    return sheet(*s,fill='#dcdacb',rim=.55,ed=ed,lift=(.02,.04,.06,.03),tex=T_('mottle',.06)+T_('fleck',.05)+P_(.35,.3),inner=ruled(X+40,X+w*100-52,Y+100,n,st)+fold(X-5,Y+h*50,X+w*100+5,Y+h*50,.4))
left=tx(*L5,'<div class="q5 lg" style="left:.4in;top:.27in;width:6.08in">'+ques(e[19])+''.join(queen(t) for t in e[20:25])+f'<p class="h-adair rd" style="display:flex;justify-content:space-between;margin-top:5pt"><span>{H(e[25],.3,.6,.02)}</span><span style="font-size:30pt">{H(e[26],.3,.6,.02)}</span></p></div>')
right=tx(*L6,'<div class="q5" style="left:.4in;top:.36in;width:5.6in">'+red(e[27],'big')+red(e[28],'big late')+'</div>')
spread('light',bd('salt2')+leaf5(L5,('cut','cut','cut','cut'),31,26.8)+leaf5(L6,('torn','cut','cut','cut'),7)+obj('keyplate.png',8.95,.7,4.5,-8,.1,6,.5),left,right)

# ------------------------------------------------ 23-26 The Will of Bet Sculley. two bags end to end, off the foot of one spread and in at the head of the next
b_=W['bet']
def bake(L): return ''.join(f'<p>{H(t,.4,.6,.02)}</p>' for t in L)
def bag(x,y,w,h,off,rot,dark,ed): return sheet(x,y,w,h,rot,fill='#cdb58a',dark=dark,rim=.5,ed=ed,lift=(.03,.05,.05,.04),tex=T_('tooth',.3,'soft-light'),inner=pic('bag.jpg',x-.05,y-.05-off,w+.1,(w+.1)*3500/1150))
B1=(8.0,.3,6.6,9.2,.3)
spread('dark',bd('tar3')+art('betstair.jpg',-.35,.27,9.3,extra='-webkit-mask-image:linear-gradient(180deg,transparent 0,#000 7%),linear-gradient(270deg,transparent 3%,#000 14%);mask-image:linear-gradient(180deg,transparent 0,#000 7%),linear-gradient(270deg,transparent 3%,#000 14%);-webkit-mask-composite:source-in;mask-composite:intersect;')+bag(*B1[:4],0,B1[4],True,('hacked','cut','worn','worn')),cap(.5,.42,6.4,'The Will of Bet Sculley',FR['bet']),tx(*B1,f'<div class="h-baker wl" style="left:.4in;top:.3in;width:5.9in">{bake(b_[:5])}</div>'))
B2=(-.6,.5,14.95,8.72,-.25);x,y,w,h,_=B2;X,Y=x*100,y*100
SM=112      # the first bag comes in under it from the left: the pasted lap
lap=f'<rect x="{X-5}" y="{Y-5}" width="{SM-X}" height="{h*100+10}" fill="#8a7444" opacity=".15"/><path d="M{SM+1.5} {Y-5}V{Y+h*100+5}" stroke="#2a1c08" stroke-opacity=".5" stroke-width="3.4" filter="url(#b05)"/><path d="M{SM} {Y-5}V{Y+h*100+5}" stroke="#fff6df" stroke-opacity=".75" stroke-width="1.2"/>'.replace(f'{SM+1.5}','38').replace(f'M{SM} ','M36.5 ').replace(f'width="{SM-X}"',f'width="{36.5-X+5}"')
thumb=f'<g style="isolation:isolate" transform="rotate(12 1215 755)">{pic("thumb.png",11.35,6.55,1.6,1.97)}</g>'
strip=sheet(*B2,fill='#cdb58a',rim=.5,ed=('cut','hacked','cut','cut'),lift=(.03,.06,.06,.04),tex=T_('tooth',.3,'soft-light'),inner=pic('bag2.jpg',x-.05,y-.05,w+.1,(w+.1)*1420/2420)+lap+thumb)
spread('light',bd('salt3')+strip+obj('jar.png',8.2,6.75,1.62,0,.06,3.6,.5),
 tx(0,0,7.5,10,0,f'<div class="h-baker wl far" style="left:.72in;top:1.0in;width:6.2in;transform:rotate(-.25deg)">{bake(b_[5:8])}</div>'),
 tx(7.5,0,7.5,10,0,f'<div class="h-baker wl far" style="left:.52in;top:.97in;width:5.75in;transform:rotate(-.25deg)">{bake(b_[8:])}</div>'))

# ------------------------------------------------ 27-28 To Stay on the Key, dark. the card on its wire | Fare Street
k=W['key'];K=(.55,2.35,6.1,7.2,-.8)
x,y,w,h,_=K;X,Y=x*100,y*100
cols=[.2,1.08,1.95,3.42,5.9]
rowsy=[1.0]
card=sheet(*K,fill='#d2ab6c',dark=True,rim=.55,ed=('worn',)*4,lift=(.03,.05,.07,.04),tex=T_('tooth',.3,'soft-light'),inner=pic('cardoil.jpg',x-.05,y-.05,w+.1,h+.1))
body=''
for i,l in enumerate(k[3:]):
    c=[v.strip() for v in l.strip('|').split('|')];m=i>=4
    f_=(lambda t:f'<span class="h-318">{t}</span>' if t else '') if m else (lambda t:f'<span class="h-adairp">{H(t,.3,.5,.02)}</span>' if t else '')
    body+='<tr>'+''.join(f'<td>{f_(t)}</td>' for t in c)+'</tr>'
hd=[v.strip() for v in k[1].strip('|').split('|')]
m=re.match(r'\*\*(.+?)\*\* (.+)',k[0])
tb=f'<div class="p-min kc" style="left:.3in;top:.42in;width:5.5in"><div class="hd">{m[1]} <span>{m[2]}</span></div><table><tr>'+''.join(f'<th>{v}</th>' for v in hd)+f'</tr>{body}</table></div>'
nx,ny=X+w*50,Y+22
wire=svg(f'<g fill="none" stroke-linecap="round"><path d="M{nx-3} {ny}C{nx-46} {ny-50} {nx-34} {ny-92} {nx+4} {ny-94}C{nx+42} {ny-92} {nx+44} {ny-44} {nx+3} {ny}" stroke="#000" stroke-opacity=".6" stroke-width="5" transform="translate(4 6)" filter="url(#b2)"/><path d="M{nx-3} {ny}C{nx-46} {ny-50} {nx-34} {ny-92} {nx+4} {ny-94}C{nx+42} {ny-92} {nx+44} {ny-44} {nx+3} {ny}" stroke="#4d463c" stroke-width="3.4"/><path d="M{nx-4} {ny-1}C{nx-47} {ny-51} {nx-35} {ny-93} {nx+3} {ny-95}C{nx+41} {ny-93} {nx+43} {ny-45} {nx+2} {ny-1}" stroke="#d6cfc0" stroke-opacity=".8" stroke-width="1"/></g>')
hole=svg(f'<circle cx="{nx}" cy="{ny}" r="7.5" fill="#0c0a08"/><path d="M{nx-7} {ny+2}a7.5 7.5 0 0 0 14 0" stroke="#fff1cf" stroke-opacity=".7" stroke-width="1.2" fill="none"/>')
spread('dark',bd('tar1')+art('railings.jpg',6.3,-.45,9.1,extra='-webkit-mask-image:linear-gradient(90deg,transparent 2%,#000 15%);mask-image:linear-gradient(90deg,transparent 2%,#000 15%);')+card+hole+wire,cap(.5,.46,6.4,'To Stay on the Key',FR['key'])+tx(*K,tb),'')
