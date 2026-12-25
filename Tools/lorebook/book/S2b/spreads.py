exec(open('words.py').read())
from PIL import Image as _I
SLR,FTR=[(lambda q:q[1]/q[0])(_I.open(f'board/{n}.jpg').size) for n in('sluice','foot')]
N0=N[0];FOL.clear()
def pale(*k):
    for i in k: FOL[N0+i]='pale'
P_=lambda wave=.28,tooth=.3:T_('tooth',tooth,'soft-light')+T_('wave',wave,'soft-light')
_edge=edge
def edge(n,kind):
    if kind=='perf':   # torn along punched holes
        o=[]
        for k in range(n+1):
            p=(k%4);o.append((3.1 if p in(1,2) else .2)+R.uniform(-.25,.45))
        return o,[.15+abs(v)*.35 for v in fbm(n,.8)]
    if kind=='damp':   # cockled by water
        a,b=R.uniform(0,6),R.uniform(0,6);f=fbm(n,.5)
        return [1.6*math.sin(k/19+a)+1.1*math.sin(k/8.3+b)+.5*f[k]+2 for k in range(n+1)],[0]*(n+1)
    return _edge(n,kind)
def im(n,x,y,w,ratio,mask='',extra=''):  # board picture by width in inches
    return paint('@/board/'+n+'.jpg',w*100,w*100*ratio,x,y,100,mask,extra)
def laid(s,col,gap=7.5,o=.12,chain=0):
    x,y,w,h=[v*100 for v in s[:4]]
    g=''.join(f'<path d="M{x-5} {y+i*1.9:.1f}H{x+w+5}" stroke="{col}" stroke-opacity="{o*.55}" stroke-width=".5"/>' for i in range(int(h/1.9)+2))
    return g+''.join(f'<path d="M{x+chain+i*gap*10:.1f} {y-5}V{y+h+5}" stroke="{col}" stroke-opacity="{o}" stroke-width=".9"/>' for i in range(int(w/gap/10)+2))
def bend(x,y,w,h,side,o): return foldshade(x,y,w,h,side.lower(),o)
def light(x,y,w,h,side,o): return bend(x,y,w,h,side.lower(),o).replace('url(#g','url(#w')
def surf(n,s,o=1):   # a surface from mktex.py laid on the sheet
    return f'<image href="board/{n}.jpg" x="{s[0]*100-2}" y="{s[1]*100-2}" width="{s[2]*100+4}" height="{s[3]*100+4}" preserveAspectRatio="none" opacity="{o}" style="mix-blend-mode:soft-light"/>'
def mark(n,cx,cy,w,h=None,o=1):
    h=h or w;return f'<image href="board/{n}.png" x="{cx-w/2}" y="{cy-h/2}" width="{w}" height="{h}" preserveAspectRatio="none" opacity="{o}" style="mix-blend-mode:multiply"/>'
def corner(side,o=.6):   # quiet the paint under a page number
    x=.62 if side=='l' else 14.32
    return f'<div style="position:absolute;left:{x-1.3}in;top:8.75in;width:2.6in;height:2in;background:radial-gradient(closest-side,rgba(12,9,6,{o}),rgba(12,9,6,{o*.55}) 45%,rgba(12,9,6,0));mix-blend-mode:multiply"></div>'
DEFS2='<svg width="0" height="0" style="position:absolute" aria-hidden="true"><defs>'+''.join(f'<linearGradient id="w{k}" x1="{a}" y1="{b}" x2="{c}" y2="{d}"><stop offset="0" stop-color="#fffdf4"/><stop offset="1" stop-color="#fffdf4" stop-opacity="0"/></linearGradient>' for k,a,b,c,d in (('T',0,0,0,1),('B',0,1,0,0),('L',0,0,1,0),('R',1,0,0,0)))+'<linearGradient id="ease" x1="0" y1="0" x2="1" y2="0">'+''.join(f'<stop offset="{i/10}" stop-color="#1a1008" stop-opacity="{.36*(i/10)**2.6:.3f}"/>' for i in range(11))+'</linearGradient><linearGradient id="gilt" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#f0d78c"/><stop offset=".16" stop-color="#a77a26"/><stop offset=".33" stop-color="#e6c670"/><stop offset=".5" stop-color="#8d6219"/><stop offset=".68" stop-color="#dcb95f"/><stop offset=".84" stop-color="#9a7022"/><stop offset="1" stop-color="#e9cd7e"/></linearGradient></defs></svg>'

# ================================================================ 1-2 Account Rendered, dark. flags run under the letter
s=(8.2,.42,6.3,9.14,.5);sx,sy=s[0]*100,s[1]*100;f1,f2=sy+302,sy+609
panels=surf('f_loy',s)
base=DEFS2+bd('tar1')+im('flags',-2.05,1.42,12.75,.6665,mask='linear-gradient(to right,#000 73%,transparent 75.1%),linear-gradient(to bottom,transparent 0,#000 14%,#000 90%,transparent 100%)')+sheet(*s,fill='#e3ddcc',dark=True,rim=.55,ed=('deckle','cut','cut','cut'),lift=(.03,.02,.07,.03),tex=T_('mottle',.04)+P_(.22,.22),inner=laid(s,'#7d6a3c',10,.15,34)+panels)
rows=''.join(f'<p><span class="hd">{hand(a,.15,.3,.01)}</span> {hand(b,.18,.35,.012)}</p>' for a,b in loy)
letter=f'<div class="h-loy" style="left:.5in;top:.4in;width:5.3in"><p class="to">{hand("To the Truce Commission",.15,.3,.01)}</p><p class="re">{hand("For work on the Truce of Wells, by which Vey may send four hundred inspectors into the towns of the Sarn League",.15,.3,.01)}</p>{rows}<p class="tot">{hand("Total, 14 silver 4 coppers.",.15,.3,.01)}</p><p class="sg">{hand("W. Loy",.2,.3,.01)}</p></div>'
spread('dark',base,cap(.5,.46,6.5,'Account Rendered for a Truce','Wenna Loy, sworn interpreter, born in the hills, to the Truce Commission of the Ministry in Vey. Eighteen years before the sale.'),
  tx(*s,letter+'<div class="paid" style="left:.55in;top:7.95in">PAID</div>'))

# ================================================================ 3-4 Slip of Attendance, light. buff slip | the hall
s=(.78,2.0,5.5,7.62,-1.1);sx,sy=s[0]*100,s[1]*100
def box(x,y,w,h,sw=1.1): return f'<rect x="{sx+x*100:.1f}" y="{sy+y*100:.1f}" width="{w*100:.1f}" height="{h*100:.1f}" fill="none" stroke="#2b2a24" stroke-width="{sw}" stroke-opacity=".85"/>'
dotl=lambda x1,x2,ys:''.join(f'<path d="M{sx+x1*100} {sy+y*100:.1f}H{sx+x2*100}" stroke="#2b2a24" stroke-width=".8" stroke-dasharray="1 2.6" stroke-opacity=".55"/>' for y in ys)
form=f'<path d="M{sx+42} {sy+72}H{sx+512}M{sx+42} {sy+75}H{sx+512}" stroke="#2b2a24" stroke-width=".9"/>'+box(.42,1.38,2.75,.58)+box(3.27,1.38,1.85,.58)+box(.42,2.06,4.7,.72)+dotl(.52,5.02,(2.44,2.67))+box(.42,3.2,3.95,1.6)+dotl(.52,4.27,[3.58+.235*i for i in range(5)])+box(.42,6.05,4.7,.8,2)
DOT={'6':'01110 10000 10000 11110 10001 10001 01110','0':'01110 10001 10001 10001 10001 10001 01110',',':'00 00 00 00 00 01 10','.':'0 0 0 0 0 0 1'}
def punch(t,x,y,p=4.6):
    o='';cx=x
    for c in t:
        rws=DOT[c].split()
        for j,rw in enumerate(rws):
            for i,b in enumerate(rw):
                if b=='1':
                    a,d=sx+cx*100+i*p+R.uniform(-.25,.25),sy+y*100+j*p+R.uniform(-.25,.25)
                    o+=f'<circle cx="{a+.45:.1f}" cy="{d+.5:.1f}" r="1.75" fill="#fff" opacity=".75"/><circle cx="{a:.1f}" cy="{d:.1f}" r="1.65" fill="#2a2117"/><path d="M{a-1.2:.1f} {d+.75:.1f}a1.5 1.5 0 0 0 2.5 0" stroke="#d9d3c4" stroke-width=".8" fill="none" opacity=".8"/>'
        cx+=(len(rws[0])+1)*p/100
    return o
base=bd('salt2')+im('hall',7.5,-.1,8.16,2000/1599,extra='clip-path:inset(0 0 0 0);')+sheet(*s,fill='#d2bc92',rim=.3,ed=('cut','cut','cut','perf'),lift=(.02,.05,.06,.015),tex=T_('fleck',.12)+P_(.3,.3),inner=form+punch('6,000.',1.62,6.38)+punch('0.',4.62,6.38)+fold(sx-10,sy+381,sx+560,sy+381,.55))
H=lambda t:hand(t,.12,.2,.01)
ch=['School hall, 1 silver 6','Rope, worn out, 6 coppers','Sweeping blue dust from hall floor, 4 coppers','Mending one coat, 1 copper','Winding, by the upper form, who begged to do it, nil','Cake for same, 1 copper','Water, none drunk. Standing charge applies, 1 silver']
f=f'''<div class="p-min" style="left:.42in;top:.3in;width:4.7in"><p class="hd" style="font-size:22pt;letter-spacing:.012em">UNDER THE TRUCE FLAG</p><p style="margin-top:11pt;font-size:10.8pt;line-height:1.28">The bearers are Dryhands Nos. <b>317</b> and <b>318</b>. They are clockwork, unarmed, and drink nothing. They are sent to inspect your wells.</p></div>
<div class="lab" style="left:.48in;top:1.42in">Place:</div><div class="hebble" style="left:.54in;top:1.62in;white-space:nowrap">{H("Sarn Cross, upper well and lower")}</div>
<div class="lab" style="left:3.33in;top:1.42in">Days attended:</div><div class="hebble" style="left:4.2in;top:1.6in;font-size:21pt">{H("Nine")}</div>
<div class="lab" style="left:.48in;top:2.1in">Remarks of host:</div><div class="hebble" style="left:.54in;top:2.28in;width:4.85in">{H("Very civil. One held Mrs. Arkle&rsquo;s baby. Our custom is that a stranger drinks first, but these have nothing to drink with, so it was let go.")}</div>
<div class="lab" style="left:.48in;top:3.24in">Charges, if any:</div><div class="hebble ch" style="left:.54in;top:3.42in;width:4.9in">{"".join("<p>"+H(c)+"</p>" for c in ch)}</div>
<div class="hebble" style="left:.54in;top:5.2in;width:4.8in"><b class="big">{H("3 silver 6 coppers.")}</b> {H("The river remains shut.")}</div><div class="hebble sig" style="left:3.45in;top:5.5in;white-space:nowrap">{H("J. Hebble")}</div>
<div class="lab" style="left:.48in;top:6.1in">OFFICE USE, ON RETURN</div><div class="p-min pu" style="left:.54in;top:6.46in">Grains carried, <span style="left:1.1in">6,000.</span></div><div class="p-min pu" style="left:3.16in;top:6.46in">Grains brought back, <span style="left:1.45in">0.</span></div>
<div class="h-minpencil" style="left:.9in;top:6.98in;font-size:29pt;white-space:nowrap;transform:rotate(-2.2deg)">{hand("Pay it. Pay for the cake.",.3,.5)}</div>'''
pale(4)
spread('light',base,cap(.5,.46,6.4,'Slip of Attendance','Josiah Hebble, town clerk of Sarn Cross, in the hills, to the Winding Office of the enemy. Eighteen years before the sale.')+tx(*s,f),'')

# ================================================================ 5-6 the noon boat, dark, picture only
pale(5,6)
spread('dark',bd('tar2')+im('boat',-.15,-.1,15.3,.6665),note(.5,.5,4.6,'The <i>Little Mercy</i>, noon. The rain goes where she goes.'),'')

# ================================================================ 7-8 Umbrellas, light. narrow daybook opened over the gutter
Cv=(3.3,.36,8.3,9.28,0);La=(3.42,.45,4.08,9.08,0);Rb=(7.5,.45,3.98,9.08,0)
def rul(s,c,o,wav=0):
    x,y,w,h=[v*100 for v in s[:4]];r=''
    for i in range(int((h-60)/23.61)):
        yy=y+44+i*23.61
        r+=(f'<path d="M{x-5} {yy}C{x+w*.25:.0f} {yy-wav} {x+w*.35:.0f} {yy+wav} {x+w*.55:.0f} {yy}S{x+w*.85:.0f} {yy+wav} {x+w+5} {yy}" ' if wav else f'<path d="M{x-5} {yy}H{x+w+5}" ')+f'fill="none" stroke="{c}" stroke-opacity="{o}" stroke-width=".7"/>'
    return r
lx,ly=La[0]*100,La[1]*100
ck='<svg width="0" height="0" style="position:absolute" aria-hidden="true"><defs><filter color-interpolation-filters="sRGB" id="cockle" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency=".004 .017" numOctaves="2" seed="41"/><feDiffuseLighting surfaceScale="17" lighting-color="#fff"><feDistantLight azimuth="235" elevation="50"/></feDiffuseLighting><feColorMatrix values=".65 0 0 0 0  0 .65 0 0 0  0 0 .65 0 0  0 0 0 1 0"/></filter><filter color-interpolation-filters="sRGB" id="onion" x="0" y="0" width="100%" height="100%"><feTurbulence type="turbulence" baseFrequency=".055 .04" numOctaves="3" seed="9"/><feDiffuseLighting surfaceScale="1.9" lighting-color="#fff"><feDistantLight azimuth="225" elevation="50"/></feDiffuseLighting><feColorMatrix values=".65 0 0 0 0  0 .65 0 0 0  0 0 .65 0 0  0 0 0 1 0"/></filter><filter color-interpolation-filters="sRGB" id="wob2" filterUnits="userSpaceOnUse" x="-50" y="-50" width="1600" height="1100"><feTurbulence type="fractalNoise" baseFrequency=".05" numOctaves="4" seed="4"/><feDisplacementMap in="SourceGraphic" scale="6" xChannelSelector="R" yChannelSelector="G"/><feGaussianBlur stdDeviation=".5"/></filter></defs></svg>'
stub=(7.5,.47,.25,9.02,0)
rk=random.Random(5);nz=fbm(180,.5)
cutx=lambda k:776+k*.052+nz[k]*.7+(5.5*math.exp(-((k-118)/2.2)**2) if k<118 else -3.2)   # one slip of the knife
sp=[(750,48)]+[(cutx(k),48+k*5) for k in range(181)]+[(750,948)]
dp=path(sp);shp=path([(a+(3.2+b*.0016 if a>751 else 0),b+3) for a,b in sp])
stubsvg=f'<svg class="fx" viewBox="0 0 1500 1000"><clipPath id="s9902"><path d="{dp}"/></clipPath><path d="{shp}" fill="#120d08" opacity=".45" filter="url(#b2)"/><g clip-path="url(#s9902)" style="isolation:isolate"><path d="{dp}" fill="#d6cdb2"/>'+(T_('mottle',.16)+T_('wave',.5,'soft-light')+T_('tooth',.3,'soft-light')).replace('@','x="745" y="40" width="60" height="920"')+rul((7.5,.45,.5,9.08),'#5f6f86',.24)+bend(750,40,22,920,'l',.5)+f'</g><path d="{dp}" fill="none" stroke="#fffbe9" stroke-opacity=".7" stroke-width=".8" transform="translate(-.6 0)" clip-path="url(#s9902)"/></svg>'
base=ck+bd('salt3')+im('brolly',12.0,-.2,3.35,3.17,extra='')+boardshadow(11.98,-1,.04,12)+corner('r',.8)+sheet(*Cv,fill='#26241f',tex=T_('tooth',.8,'soft-light')+T_('crumple',.3,'soft-light'),ed=('worn',)*4,lift=(.04,.05,.08,.05),rim=.35)\
 +sheet(*Rb,fill='#dcd6c2',tex=P_(.12,.25),ed=('cut',)*4,lift=(.004,.01,.018,.006),rim=.6,inner=rul(Rb,'#5f6f86',.3)+f'<path d="M783 40V960" stroke="#93422f" stroke-opacity=".42" stroke-width=".8"/>'+bend(750,40,60,920,'l',.42))\
 +sheet(*La,fill='#d2c8ab',tex=T_('mottle',.12)+T_('tooth',.25,'soft-light'),ed=('damp','cut','damp','damp'),lift=(.02,.004,.006,.03),rim=.4,inner=rul(La,'#5f6f86',.24,3)+surf('damp',La,.8)+f'<image href="board/damp_tide.png" x="{lx}" y="{ly}" width="408" height="908" preserveAspectRatio="none" style="mix-blend-mode:multiply"/>'+bend(690,40,60,920,'r',.42))\
 +stubsvg
STUB='4th. | on th|the c||6th. | Merc| butt||7th. | rain| foot||9th. | it is| coug| it, a| in th| drink| is on| bark| Cha| ANY||15th.| coug| him.| boo'.split('|')
stub=f'<div class="stub" data-t="{chr(10).join(x.strip() for x in STUB)}"></div>'
U=lambda t:hand(t,.45,.8,.025)
pale(8)
spread('light',base,note(.5,8.72,2.35,'One leaf cut out, for the Gauge Office. Written in again.')+cap(.5,.46,2.6,'Umbrellas<br>and<br>Sunshades<br>by the Day','The keeper of a hire stall at the ferry landing, Pilots&rsquo; Row, to himself. Seventeen years before the sale.')
 +tx(*La,f'<div class="h-umbrella" style="left:.24in;top:.215in;width:3.6in">{U(um1)}{U(um2)}</div>'),
 tx(*Rb,stub+f'<div class="h-umbrella cr" style="left:.42in;top:.45in;width:3.35in">{hand(um3,.3,.6,.015)}</div>'))

# ================================================================ 9-10 One Fish, One Urn, dark. flimsy one on the road
def typed(ls):
    o=''
    for l in ls:
        l=l.replace("'",'&rsquo;')
        l=re.sub(r'~~(.+?)~~',r'<s>\1</s>',l)
        if l[0]=='*': o+=f'<p class="c">{l.strip("*")}</p>'
        else: a,b=l.split(':',1);o+=f'<p class="q"><b>{a}:</b>{b}</p>'
    return o
CUT=12
def flim(s,under=''):
    x,y=s[0]*100,s[1]*100
    return sheet(*s,fill='#d3d4cd',dark=not under.startswith('L'),rim=.6,ed=('cut','cut','worn','cut'),lift=(.05,.03,.09,.02),tex=T_('fleck',.05)+P_(.2,.12),inner=surf('f_flim2' if under else 'f_flim1',s,.95)+f'<circle cx="{x+30}" cy="{y+30}" r="7" fill="#0c0a08"/><path d="M{x+24.5} {y+35.5}a7.4 7.4 0 0 0 12 -1" stroke="#fff" stroke-opacity=".7" stroke-width="1" fill="none"/>')
s=(.5,1.62,6.35,7.86,-.6)
base=bd('tar3')+im('urn',6.3,-.55,8.9,2000/1599,mask='linear-gradient(to right,transparent 0,#000 17%)')+flim(s)+corner('r')
pale(9,10)
spread('dark',base,cap(.5,.46,6.5,'One Fish, One Urn','The field court of the Second Water Regiment, Vey, to the regimental file. The end of the same August, twelve years before the sale.')+tx(*s,f'<div class="p-flimsy" style="left:.62in;top:.28in;width:5.45in">{typed(fish[:CUT])}</div>'),'')

# ================================================================ 11-12 flimsy two, light. the ice | page two with the ring of the urn
s=(8.05,.36,6.45,8.98,.7);x,y=s[0]*100,s[1]*100
base=bd('salt4')+im('ice',-.36,-.08,8.16,2000/1599,extra='clip-path:inset(0 .3in 0 0);')+corner('l',.45)+flim(s,'L').replace('</g>\n<path',mark('ring_urn',x+440,y+712,320)+'</g>\n<path',1)
pale(11)
spread('light',base,'',tx(*s,f'<div class="p-flimsy" style="left:.62in;top:.3in;width:5.62in">{typed(fish[CUT:])}</div>'))

# ================================================================ 13-14 the headwater, dark, picture only
pale(13,14)
spread('dark',bd('tar1')+im('sluice',-.36,-.32,16.4,SLR),note(.5,.42,4.6,'The front row, with hems lifted, as advised.'),'')

# ================================================================ 15-16 Thanksgiving, light. the card opened, its fold in the fold of the book
s=(1.05,1.72,12.9,7.78,0);x,y,w,h=[v*100 for v in s[:4]]
def cup(cx,cy,k=1):
    body='M-30 -26C-30 6 -17 22 -5 26L-4 40C-6 47 -20 49 -22 54H22C20 49 6 47 4 40L5 26C17 22 30 6 30 -26Z'
    hat=''.join(f'<path d="M-34 {-26+i*2.35:.1f}H34" stroke-width="{.55+.75*(i%2==0)*.6+.35*math.sin(i/5):.2f}"/>' for i in range(36))
    shade=''.join(f'<path d="M{6+i*2.1:.1f} -26C{6+i*2.1:.1f} 4 {3+i*1.1:.1f} 20 {2+i*.5:.1f} 27" stroke-width=".7"/>' for i in range(12))
    drops=''.join(f'<path d="M{sg*a} -27C{sg*(a+3)} -20 {sg*(a+4)} {b-8} {sg*(a+3.4)} {b}" stroke-width="1"/><path d="M{sg*(a+3.4)} {b}c-2.4 4.4 2.4 4.4 0 0" stroke-width="1"/>' for sg in(-1,1) for a,b in((30,-4),(33.5,12)))
    laurel=''.join(f'<g transform="scale({sg},1)">'+f'<path d="M4 62C30 60 50 38 53 4" stroke-width="1.1"/>'+''.join(f'<path d="M0 0C3 -6 10 -7 14 -4C10 1 4 3 0 0Z" fill="url(#gilt)" stroke="none" transform="translate({10+43*t**.75*1.0:.1f} {61-57*t**1.45:.1f}) rotate({-20-70*t+(38 if j%2 else -38):.0f}) scale(.8)"/>' for j,t in enumerate([i/11 for i in range(12)]))+'</g>' for sg in(1,-1))
    return f'<g transform="translate({cx} {cy}) scale({k})" stroke="#94691c" fill="none" stroke-linecap="round"><clipPath id="s9901"><path d="{body}"/></clipPath><g clip-path="url(#s9901)">{hat}{shade}</g><path d="{body}" stroke-width="1.5"/><path d="M-31 -26C-20 -34 20 -34 31 -26C20 -21 -20 -21 -31 -26Z" fill="#efe5cb" stroke-width="1.3"/><path d="M-22 -27C-10 -31 10 -31 22 -27M-14 -25.4C-5 -27 5 -27 14 -25.4" stroke-width=".8"/>{drops}{laurel}</g>'
gilt=f'<rect x="{x+1}" y="{y+1}" width="{w-2}" height="{h-2}" fill="none" stroke="url(#gilt)" stroke-width="6"/><rect x="{x+4}" y="{y+4}" width="{w-8}" height="{h-8}" fill="none" stroke="#5c4212" stroke-opacity=".35" stroke-width=".8"/>'
frame=''.join(f'<rect x="{a+4.5}" y="{y+30.5}" width="{w/2-55}" height="{h-61}" fill="none" stroke="#a37a2c" stroke-width=".7"/>' for a in(x+26,770))+''.join(f'<rect x="{a}" y="{y+26}" width="{w/2-46}" height="{h-52}" fill="none" stroke="#a37a2c" stroke-width="{sw}"/>' for a,sw in((x+26,2.4),(770,2.4)))
base=bd('salt1')+sheet(*s,fill='#efe7d3',tex=P_(.1,.24),ed=('cut',)*4,lift=(.06,.07,.1,.08),rim=.4,inner=gilt+frame+light(x,y,250,h,'l',0)+f'<rect x="600" y="{y}" width="150" height="{h}" fill="url(#ease)"/>'+bend(750,y,30,h,'l',.10)+light(750,y,150,h,'L',.3)+f'<path d="M750 {y-5}V{y+h+5}" stroke="#3a2a14" stroke-opacity=".5" stroke-width="1"/>'+cup(x+w/4,y+106,1.22)+f'<image href="board/dust.png" x="710" y="{y}" width="80" height="{h}"/>')
def item(n,t,r_,p): return f'<div class="it"><p class="p-reg"><b>{n}</b> <span class="hd">{t}</span>{r_}</p><p class="h-toft">{hand(p,.25,.4,.015)}</p></div>'
spread('light',base,cap(.5,.4,6.6,'Thanksgiving at the Headwater','Ansel Toft, chaplain, returning his card to the Adjutant, Second Water Regiment, who wants timings because the service is to be held yearly. Eleven years before the sale.')
 +tx(*s,f'<div class="svc" style="left:.6in;top:2.08in;width:5.3in">{"".join(item(*t) for t in th[:4])}</div>'),
 tx(*s,f'<div class="svc" style="left:6.97in;top:.98in;width:5.35in">{"".join(item(*t) for t in th[4:])}<div class="h-toft end"><p>{hand(thend,.25,.4,.015)}</p><p class="sg">{hand("A. Toft",.25,.4,.015)}</p></div></div>'))

# ================================================================ 17-18 Concerning a Tablecloth, dark. front | the door | back of the same sheet
A=(.42,2.3,4.3,7.2,-.9);B=(10.3,.5,4.3,7.2,.8)
def grocer(s,flip):
    return sheet(*s,fill='#c4bda6',dark=True,rim=.4,ed=(('cut','torn','cut','worn') if not flip else ('cut','worn','cut','torn')),lift=(.05,.08,.06,.09),tex=T_('fleck',.26)+T_('fibre',.045)+T_('tooth',.35,'soft-light')+T_('crumple',.18,'soft-light'),inner=surf('f_grocerb' if flip else 'f_grocer',s))
base=bd('tar2')+im('cloth',3.6,-.1,8.2,2000/1599,mask='linear-gradient(to right,transparent 0,#000 12%,#000 88%,transparent 100%)')+grocer(A,0)+grocer(B,1)
gh=re.sub(r'<[^>]+>',' ',br).replace('&rsquo;','’').replace('"','')
pale(17,18)
spread('dark',base,cap(.5,.46,3.95,'Concerning<br>a Tablecloth','Hanne Brock, widow, Sarn Cross, to whichever office has the flags; answered by the Office of Claims, Vey. Ten years before the sale.')
 +tx(*A,f'<div class="h-brock" style="left:.3in;top:.32in;width:3.72in">{hand(br,.5,.8,.02)}</div>'),
 tx(*B,f'<div class="ghost" style="left:.3in;top:.32in;width:3.72in" data-t="{gh}"></div><div class="p-claims" style="left:.42in;top:.5in;width:3.52in">{cl}</div>'))

# ================================================================ 19-20 Reply to Six Queries, light. one folded sheet, four sides. side one, the stair comes in under it
SW,SH=5.35,6.65
def side(x,y,rot,n,extra='',dark=False,ed=('cut','cut','deckle','cut'),lift=(.03,.02,.06,.03)):
    s=(x,y,SW,SH,rot)
    return s,sheet(*s,fill='#dadcd6',dark=dark,rim=.6,ed=ed,lift=lift,tex=T_('mottle',.03)+P_(.2,.24),inner=laid(s,'#5b6a72',9,.14,20)+surf(f'f_side{n}',s)+extra)
S=lambda t,l=.4,w=4.6,top=.34,c='h-stannard',k=(.3,.5,.015):f'<div class="{c}" style="left:{l}in;top:{top}in;width:{w}in">{hand(t,*k)}</div>'
s,sh=side(.45,2.3,-.5,1,bend(45,230,26,665,'l',.2))
base=bd('salt2')+boardshadow(5.2,-1,9.9,12)+im('stair',5.2,-.92,9.95,2000/1599)+side(.49,2.33,-.1,3)[1]+sh
pale(20)
spread('light',base,cap(.5,.42,4.2,'Reply to Six Queries','E. Stannard, surgeon to the galleries, to the Examiner of Claims, Steam Office (Lamps, Lifts and Trams), Vey. Six years before the sale.')+tx(*s,S(q12,.42,4.55,.44)),'')

# ================================================================ 21-22 the night the tram climbed the wall, dark, picture only
pale(21,22)
spread('dark',bd('tar3')+im('tram',-.12,-.05,15.24,1218/1802),'','')

# ================================================================ 23-24 sides two and three, light. the sheet opened, its fold in the fold of the book, over the foot of the same wall
Lf,Rt=(7.5-SW,.42,SW,SH,0),(7.5,.42,SW,SH,0)
op=(7.5-SW,.42,SW*2,SH,0)
sg_=''.join(f'<p>{hand(l,.2,.4,.01)}</p><p>{hand(r_,.2,.4,.01)}</p>' for l,r_ in song)
base=bd('salt3')+boardshadow(-.2,5.32,15.6,6)+im('foot',-.12,5.3,15.24,FTR)+sheet(*op,fill='#dadcd6',rim=.6,ed=('cut','cut','deckle','cut'),lift=(.05,.07,.09,.07),tex=T_('mottle',.03)+P_(.2,.24),
  inner=laid(op,'#5b6a72',9,.14,20)+surf('f_side2',Lf)+surf('f_side3',Rt)+'<rect x="640" y="30" width="110" height="700" fill="url(#ease)" opacity=".8"/>'+bend(750,30,26,700,'l',.12)+light(750,30,130,700,'L',.4)+'<path d="M750 30V720" stroke="#2a2a28" stroke-opacity=".45" stroke-width=".9"/>')
pale(23,24)
spread('light',base,tx(*Lf,S(q3+q4a,.42,4.4,.3)+f'<div class="h-stannard" style="left:.4in;top:4.86in;width:4.45in"><div class="song">{sg_}</div></div>'),tx(*Rt,S(q4b+q5,.52,4.45,.34)))

# ================================================================ 25-26 the shelf, and the last side, dark
s=(8.75,1.6,SW,SH,1.1)
s,sh=side(*s[:2],1.1,4,mark('ring_jar',1152,692,234),dark=True)
base=bd('tar1')+im('jars',-.12,-.62,7.72,1805/1284,mask='linear-gradient(to right,#000 88%,transparent 98.6%)')+sh
pale(25,26)
spread('dark',base,'',tx(*s,S(q6,.56,4.4,.5,'h-stannard2',(.9,1.3,.035))))
