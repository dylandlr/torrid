exec(open('words.py').read())
N0=N[0];FOL.clear()
def pale(*k):
    for i in k: FOL[N0+i]='pale'
P_=lambda wave=.28,tooth=.3:T_('tooth',tooth,'soft-light')+T_('wave',wave,'soft-light')
def art(n,x,y,w,h=None,extra=''): return f'<img class="pt" src="board/{n}" alt="" style="left:{x}in;top:{y}in;width:{w}in;{f"height:{h}in;" if h else ""}{extra}">'
def svg(b): return f'<svg class="fx" viewBox="0 0 1500 1000">{b}</svg>'
def surf(n,s,o=1): return f'<image href="board/{n}.jpg" x="{s[0]*100-2}" y="{s[1]*100-2}" width="{s[2]*100+4}" height="{s[3]*100+4}" preserveAspectRatio="none" opacity="{o}" style="mix-blend-mode:soft-light"/>'
def B(t): return W[t]['b']
def head(x,y,w,t,show=None,cls=''): return cap(x,y,w,show or t,W[t]['fr'],cls)
un=lambda s:re.sub(r'</?(em|b)>','',s)
mark=lambda s:re.sub(r'<em>\[[^\]]+\]</em> ?|<b>\[[^\]]+\]</b> ?','',s)
def ps(L,*a): return ''.join(f'<p>{hand(un(t),*a)}</p>' for t in L)
R3=random.Random(77)

# ================================================================ 1-2 opening, light. the machine on a slab of black, laid on the plaster with a dry brush; the hand on the fourth handle
TOC=list(W)
left='<h1 class="title" style="left:.5in;top:.5in;width:6.6in;white-space:nowrap">The Last Hand</h1>'
left+='<ol class="toc ink" style="left:.55in;top:3.72in;width:5.3in">'+''.join(f'<li><span>{t}</span><span>{pg(t)}</span></li>' for t in TOC)+'</ol>'
pale(2)
spread('light',bd('salt1')+art('machine.webp',0,0,15,10),left,'')

# ================================================================ 3-4 Fifteen Short Lengths, dark. sugar paper over the stairs
t='Fifteen Short Lengths';b=B(t)
F=(.5,1.98,6.35,5.62,-.7);G=(.72,4.0,6.3,5.5,.9)
sug=dict(fill='#93a7ba',dark=True,rim=.4,ed=('worn','torn','worn','hacked'))
blue=lambda n,s:T_('fleck',.34)+T_('fibre',.05)+T_('tooth',.62,'soft-light')
X,Y=F[0]*100,F[1]*100
def tear(x,y,l,a): # where the pencil went through
    return f'<g transform="translate({x} {y}) rotate({a})"><path d="M0 0C{l*.3} -2.6 {l*.7} -1.8 {l} .4C{l*.66} 2.2 {l*.3} 2.4 0 0Z" fill="#0c0a09"/><path d="M0 .6C{l*.3} 3 {l*.7} 2.8 {l} .8" stroke="#dbe5ee" stroke-width="1" fill="none" opacity=".85"/></g>'
fr=sheet(*F,tex=blue('',F),lift=(.03,.05,.08,.03),inner=surf('f_blue',F)+tear(X+50,Y+70,24,-10)+tear(X+110,Y+66,13,-52),**sug)
bk=sheet(*G,tex=blue('',G),lift=(.02,.04,.07,.03),inner=surf('f_blueb',G),**{**sug,'fill':'#8ba0b4'})
bd1=f'<div class="h-iri iri" style="left:.42in;top:.36in;width:5.5in"><p style="font-size:34pt">{hand(b[0],.5,.8,.03)}</p>{ps(b[1:6],.45,.7,.025)}<p style="text-align:right;margin-top:-13pt;font-size:32pt">{hand(b[6],.4,.8,.02)}</p></div>'
bd2=f'<div class="h-dorcas dor" style="left:.42in;top:4.0in;width:5.5in">{hand(un(b[7]),.8,1,.03)}</div>'
spread('dark',bd('tar1')+art('hatch.jpg',6.3,-.62,8.75,extra='-webkit-mask-image:linear-gradient(to right,transparent 0,#000 9%);mask-image:linear-gradient(to right,transparent 0,#000 9%);')+bk+fr,head(.5,.46,6.4,t)+tx(*F,bd1)+tx(*G,bd2),'')

# ================================================================ 5-8 A Sum, for Checking. light then dark: three sheets of typing
t='A Sum, for Checking';b=B(t)
def typed(s,i,dark): return sheet(*s,fill='#ebe8df',dark=dark,rim=.6,ed=('cut',)*4,lift=(.02,.03,.055,.03),tex=T_('tooth',.3,'soft-light')+T_('fleck',.03),inner=surf(f'f_type{i}',s))
ty=lambda L:''.join(f'<p>{un(x)}</p>' for x in L)
S1=(7.8,.36,6.62,9.16,.3);S2=(.45,.36,6.62,9.16,-.3);S3=(7.93,.36,6.62,9.16,.25)
d0=b[0].replace('______________','<span class="bl">______________</span>')
def cutat(p,w): k=p.index(w);return p[:k].strip(),p[k:]
pale(5)
a1,a2=cutat(b[5],'It has to be started');b1,b2=cutat(b[10],'I have weighed it')
A1,A2=[d0]+b[1:5]+[a1],[a2]+b[6:10]+[b1]
end=''.join(f'<p class="ln">{x}</p>' for x in b[15:21])
spread('light',bd('salt2')+art('horn2.webp',0,0,15,10)+typed(S1,1,False),head(.5,.46,3.55,t,None,'lite'),tx(*S1,f'<div class="typ" style="top:.5in">{ty(A1)}</div>'))
spread('dark',bd('tar2')+typed(S2,2,True)+typed(S3,3,True),tx(*S2,f'<div class="typ" style="top:.5in">{ty(A2)}</div>'),
 tx(*S3,f'<div class="typ" style="top:.5in">{ty([b2]+b[11:15])}{end}</div><div class="h-rinn rin" style="position:absolute;left:3.6in;top:7.62in;white-space:nowrap">{un(b[21])}</div><div class="h-typist tyst" style="left:.55in;top:8.5in">{mark(b[22])}</div>'))

# ================================================================ 9-10 what she sees
pale(9,10)
spread('dark',bd('tar3')+art('houses.jpg',0,0,15,10),'','')

# ================================================================ 11-14 Seventy Letters. the pattern along the foot; the gold stops at the S and the black half is over the page
t='Seventy Letters';b=B(t)
law=un(b[0]);cutp=law.index('GOES')+4;L1,L2=law[:cutp],law[cutp+1:].strip()
Q1=(-.2,5.4,15.4,4.08,0);Q2=(-.2,5.4,13.1,4.08,0);BY=5.4*100+374
stripk=dict(fill='#d0b285',rim=.35)
def law_(x,s,tl,fs=37):
    a=f'x="{x}" y="{BY}" font-family="cormb" font-size="{fs}" textLength="{tl}" lengthAdjust="spacing"'
    return f'<text {a} fill="#1d120a">{s}</text><text {a} fill="none" stroke="#080402" stroke-width="1.9" stroke-linecap="round" stroke-dasharray="0 3.3" aria-hidden="true">{{}}</text>'
def lawt(x,s,tl): # the letters, then a row of pin holes round each
    a=f'x="{x}" y="{BY}" font-family="cormb" font-size="37" textLength="{tl}" lengthAdjust="spacing"'
    return f'<text {a} fill="#1d120a" stroke="#fff3d6" stroke-opacity=".55" stroke-width="3.4" stroke-linecap="round" stroke-dasharray="0 4.2" paint-order="stroke">{s}</text>'
guide=lambda x1,x2:f'<path d="M{x1} {BY+.8}H{x2}M{x1} {BY-24.5}H{x2}" stroke="#3a1c08" stroke-opacity=".4" stroke-width=".7"/>'
stx=T_('mottle',.10)+T_('fleck',.22)+T_('tooth',.55,'soft-light')
gx=-5;ge=1430
s1=sheet(*Q1,tex=stx,ed=('worn','cut','torn','cut'),lift=(.05,.05,.08,.08),inner=surf('f_strip1',Q1)+guide(-20,1520)+f'<image href="board/gold.webp" x="{gx}" y="{BY-46}" width="{ge-gx}" height="66" preserveAspectRatio="none"/>'+lawt(50,L1,1372)+f'<text x="1427" y="{BY}" font-family="cormb" font-size="58" fill="#120a05">,</text>',**stripk)
AP='<span style="margin-right:-.3em">’</span>'
rus=lambda L,sty:f'<div class="h-marchold rust" style="{sty}">'+''.join(f'<p>{hand(x,.2,.3,.01).replace(chr(8217),AP)}</p>' for x in L)+'</div>'
i=b[3].index(' Then he came round');j=b[3].index(' I looked at his boots')
left=head(.5,.46,3.4,t)+rus([b[2],b[3][:i]],'left:.5in;top:5.53in;width:6.6in')
right=rus([b[3][i+1:],b[4]],'left:7.95in;top:5.53in;width:6.65in')
spread('light',bd('salt3')+art('gilder.webp',0,0,15,6)+s1,left,right)
s2=sheet(*Q2,fill='#c4a578',tex=stx,dark=True,ed=('worn','torn','torn','cut'),lift=(.05,.05,.08,.08),inner=surf('f_strip2',Q2)+guide(-20,1290)+lawt(50,L2,470),rim=.35)
jo=lambda L,sty:f'<div class="h-jo jo" style="{sty}">{ps(L,.35,.6,.02)}</div>'
pale(13,14)
spread('dark',bd('tar1')+art('holder.webp',0,0,15,6)+s2,
 jo(b[6:9],'left:.5in;top:5.66in;width:6.6in'),jo(b[9:12],'left:7.95in;top:5.66in;width:4.85in'))

# ================================================================ 15-18 Standing Stock. light: Ruck on the plaster | the form; dark: the form open in its waterproof
t='Standing Stock';b=B(t);pale(15)
def ruled(s,x0,gap,top,n,m=None):
    X,Y,w,h=[v*100 for v in s[:4]];o=''
    for k in range(n): o+=f'<path d="M{X-5} {Y+top+k*gap:.2f}H{X+w+5}" stroke="#3d7a56" stroke-opacity=".42" stroke-width=".75"/>'
    for z in x0: o+=f'<path d="M{X+z} {Y-5}V{Y+h+5}" stroke="#a8473a" stroke-opacity=".5" stroke-width=".9"/>'
    return o
def rk(L):
    o=''
    for x in L:
        n=re.match(r'<b>[\d, ]+\.</b>',x);x=re.sub(r'<b>(.+?)</b>',r'<u>\1</u>',x)
        o+=f'<p class="{"n" if n else ""}{" z" if "look at something else" in x else ""}">{hand(x,.2,.35,.012)}</p>'
    return o
Z=(7.74,.42,6.8,9.16,.3);gp=19.5/72*100;RT=1.0*100+19.5/72*100*.80
frm=lambda s,**k:sheet(*s,fill='#d9dcc6',tex=T_('mottle',.08)+T_('fleck',.05)+T_('tooth',.35,'soft-light'),**k)
hd='<div class="p-alm" style="position:absolute;left:.3in;right:.3in;top:.34in;text-align:center;border-bottom:1.4pt solid #16130f;padding-bottom:6pt;font-size:15.5pt;letter-spacing:.05em"><span style="font-family:fellsc">SCHEDULE OF CONDITION ON QUITTING</span></div>'
spread('light',bd('salt4')+art('ruck2.webp',0,0,15,10)+frm(Z,rim=.5,ed=('cut','worn','cut','cut'),lift=(.02,.04,.07,.03),inner=ruled(Z,[46],gp,RT,30)+surf('f_stock1',Z)),
 head(.5,.46,6.2,t),tx(*Z,hd+f'<div class="h-ruck ruck" style="left:.62in;top:1.0in;width:5.85in">{rk(b[0:5])}</div>'))
Z2=(.62,.46,13.76,8.9,0);cov=(.42,.28,14.16,9.26,0)
X,Y=750,Z2[1]*100
cv=sheet(*cov,fill='#26231d',dark=True,rim=.25,ed=('worn',)*4,tex=T_('tooth',.8,'soft-light')+T_('crumple',.35,'soft-light'),lift=(.05,.05,.07,.06))
op=frm(Z2,rim=.5,dark=True,lift=(.01,.01,.02,.01),ed=('cut','worn','cut','worn'),inner=ruled(Z2,[44,1330],gp,29+gp*.80-gp,33)+surf('f_stock2',Z2)+foldshade(X-46,Y-5,46,910,'r',.34)+foldshade(X,Y-5,30,910,'l',.26)+f'<path d="M{X} {Y-5}V{Y+905}" stroke="#1a1008" stroke-opacity=".55" stroke-width="1.2"/>')
spread('dark',bd('tar2')+cv+op,f'<div class="h-ruck ruck" style="left:1.24in;top:.75in;width:5.8in">{rk(b[5:13])}</div>',f'<div class="h-ruck ruck" style="left:7.98in;top:.75in;width:5.8in">{rk(b[13:16])}<p style="font-size:21pt;padding-left:4.1in;margin-top:12pt">{hand(b[16],.2,.3,.01)}</p></div>')

# ================================================================ 19-22 On Our Being Floated. light: the pillowslip slit and laid open; dark: they practise waving
t='On Our Being Floated';b=B(t)
O=(.42,1.86,14.16,7.62,-.25);X,Y,w,h=[v*100 for v in O[:4]]
st=lambda x1,y1,x2,y2,c='#8b8069',o=.7:f'<path d="M{x1} {y1}L{x2} {y2}" stroke="{c}" stroke-width="1.3" stroke-dasharray="4.2 2.6" stroke-opacity="{o}"/>'
hem=f'<rect x="{X-5}" y="{Y-5}" width="46" height="{h+10}" fill="#fffdf2" opacity=".28"/>'+fold(X+41,Y-5,X+41,Y+h+5,.8)+st(X+37,Y-5,X+37,Y+h+5)+fold(X+w/2-3,Y-5,X+w/2-3,Y+h+5,.9)+f'<rect x="{X+w/2-14}" y="{Y-5}" width="28" height="{h+10}" fill="#2a2010" opacity=".06"/>'+st(X+w/2+9,Y-5,X+w/2+9,Y+h+5,o=.4)
lin=sheet(*O,fill='#e2dccb',rim=.6,ed=('torn','cut','torn','cut'),lift=(.03,.04,.06,.04),tex='',inner=surf('linen',O,1)+surf('linen',O,.55)+hem)
def fk(L):
    o=''
    for x in L:
        if x.startswith('<em>'): o+=f'<p class="h-hessa hs" style="padding-left:{.5 if len(x)>25 else 1.0}in">{hand(un(x),.15,.3,.01)}</p>'
        else: o+=f'<p>{hand(re.sub(r"<b>(.+?)</b>",r"<u>\1</u>",x),.3,.4,.015)}</p>'
    return o
spread('light',bd('salt1')+lin,head(.5,.42,6.5,t)+f'<div class="h-fosk fosk" style="left:1.05in;top:2.02in;width:6.1in">{fk(b[0:5])}</div>',f'<div class="h-fosk fosk" style="left:7.95in;top:2.02in;width:6.1in">{fk(b[5:])}</div>')
pale(21,22)
spread('dark',bd('tar3')+art('floated.jpg',0,0,15,10),'','')

# ================================================================ 23-24 Pear, One, light and nearly empty
t='Pear, One';b=B(t)
K=(1.15,2.05,5.0,7.2,.9);X,Y,w,h=[v*100 for v in K[:4]]
led=''.join(f'<path d="M{X+14+k*21} {Y-5}V{Y+h+5}" stroke="#4d6f9e" stroke-opacity=".26" stroke-width=".7"/>' for k in range(22))+f'<path d="M{X-5} {Y+h-26}H{X+w+5}M{X-5} {Y+h-22.5}H{X+w+5}" stroke="#a8473a" stroke-opacity=".42" stroke-width=".8"/>'
flap=f'<path d="M{X-5} {Y-5}H{X+62}L{X+2} {Y+58}H{X-5}ZM{X+w+5} {Y-5}H{X+w-62}L{X+w-2} {Y+58}H{X+w+5}Z" fill="#2a1f10" opacity=".13"/>'+foldshade(X-5,Y+58,w+10,17,'t',.42)+f'<path d="M{X-5} {Y-5}H{X+w+5}V{Y+58}H{X-5}Z" fill="#fffdf0" opacity=".16"/><path d="M{X-5} {Y+58.4}H{X+w+5}" stroke="#20160c" stroke-opacity=".5" stroke-width="1.1"/><path d="M{X-5} {Y+57}H{X+w+5}" stroke="#fff" stroke-opacity=".7" stroke-width="1.1"/>'+fold(X+62,Y-5,X+2,Y+58,1.2)+fold(X+w-62,Y-5,X+w-2,Y+58,1.2)
pk=sheet(*K,fill='#ddd9c8',rim=.6,ed=('cut',)*4,lift=(.05,.05,.07,.05),tex=T_('mottle',.06)+T_('tooth',.35,'soft-light'),inner=led+surf('f_pack',K)+flap)
kt=''.join(f'<p class="{"t" if i==0 else ""}">{un(x) if i else un(x)}</p>' for i,x in enumerate(b))
spread('light',bd('salt4')+pk+art('seed.jpg',10.85,4.42,.8,extra='mix-blend-mode:multiply;'),head(.5,.46,6.2,t)+tx(*K,f'<div class="h-keeper keep" style="left:.45in;top:.86in;width:4.2in">{kt}</div>'),'')

# ================================================================ 25-26 in leaf
pale(25,26)
spread('dark',bd('tar3')+art('inleaf.jpg',0,0,15,10),'','')

# ================================================================ 27-30 Hem of a Hospital Blanket. light: one strip, three passes, a knot a night; dark: the feet
t='Hem of a Hospital Blanket';b=B(t)
KN=json.load(open('tools/knots.json'));ly=(1.86,4.44,7.02);PADH=40/150
base=bd('salt2')
for i,y in enumerate(ly):
    y0=y-PADH;hh=2.2+2*PADH
    base+=art(f'hem{i+1}s.png',.03,y0+.045,15,hh)+art(f'hem{i+1}.webp',0,y0,15,hh)
    for j,k in enumerate(KN[str(i+1)]):
        sz=.98+.08*((i+j)%2);fl=-1 if (i+j)%2 else 1;ro=(-8,14,-22,6)[(i*3+j)%4]
        base+=f'<img class="pt" src="board/knot.png" alt="" style="left:{k-sz/2+.03}in;top:{y+1.1-sz*.44+.05}in;width:{sz}in;transform:scaleX({fl}) rotate({ro}deg);filter:brightness(0) blur(3.5px);opacity:.5">'+art('knot2.png',k-sz/2,y+1.1-sz*.44,sz,extra=f'transform:scaleX({fl}) rotate({ro}deg);')
wn=lambda L,x,y,w,c='h-win win',z='':f'<div class="{c}" style="left:{x}in;top:{y}in;width:{w}in;{z}">'+''.join(f'<p>{hand(re.sub(r"<b>(.+?)</b>",r"<u>\1</u>",un(z) if "<b>" not in z else z),.25,.4,.015)}</p>' for z in L)+'</div>'
a,c_,d=ly
left=head(.5,.46,6.4,t)+wn([b[0]],.42,a+.36,2.8)+wn([b[1]],4.3,a+.36,2.62)+wn([b[4]],.42,c_+.4,2.78)+wn([b[5]],4.32,c_+.36,2.6)+wn([b[8]],.42,d+.42,6.0,z='font-size:22.5pt')
right=wn([b[2]],8.2,a+.45,1.7)+wn([b[3]],11.12,a+.45,2.95)+wn([b[6]],8.25,c_+.38,5)+wn([b[7]],8.6,c_+.76,5.0,'h-tace tac')
right+=wn(b[9:12],8.25,d+.36,6.3,z='font-size:21.5pt')
spread('light',base,left,right)
pale(29,30)
spread('dark',bd('tar3')+art('feet.jpg',0,0,15,10),'','')

# ================================================================ 31-32 The Usual Thing on Leaving, light. the ringed tree over the fold | the almanac leaf
t='The Usual Thing on Leaving';b=B(t)
A_=(9.5,.32,5.0,9.12,.6);X,Y,w,h=[v*100 for v in A_[:4]]
lf=sheet(*A_,fill='#d6cdb2',rim=.45,ed=('cut','cut','cut','hacked'),lift=(.02,.04,.07,.03),tex=T_('mottle',.16)+T_('fleck',.12)+T_('tooth',.35,'soft-light'),inner=surf('f_alm',A_)+f'<rect x="{X+22}" y="{Y+22}" width="{w-44}" height="{h-44}" fill="none" stroke="#16130f" stroke-width="1.5"/><rect x="{X+26.5}" y="{Y+26.5}" width="{w-53}" height="{h-53}" fill="none" stroke="#16130f" stroke-width=".6"/><image href="board/woodcut.png" x="{X+348}" y="{Y+38}" width="112" height="142"/>')
o=''
for i,x in enumerate(b[:19]):
    if i==0: o+='<p style="width:2.95in;margin-bottom:9pt"><span class="hd">RINGING.</span> '+x.split('</b> ')[1]+'</p>'
    elif x.startswith('<em>'): o+=f'<p class="rk">{hand(un(x),.2,.35,.012)}</p>'
    else: o+=f'<p{" style=width:2.95in" if i==1 else ""}>{x}</p>'
o+=f'<p class="rn" style="margin-left:.16in">{hand(mark(b[19]),.2,.3,.01)}</p><p class="rk" style="margin:0 0 0 .1in">{hand(mark(b[20]),.2,.3,.01)}</p><p class="rn" style="margin-left:.16in">{mark(b[21])}</p>'
spread('light',bd('salt3')+art('tree.jpg',1.62,.28,7.75,extra='mix-blend-mode:multiply;')+lf,head(.5,.46,2.5,t,'The Usual<br>Thing on<br>Leaving','sm'),tx(*A_,f'<div class="p-alm alm" style="left:.38in;top:.4in;width:4.3in">{o}</div><div class="wx" style="left:2.05in;top:8.3in">{mark(b[22])}</div>'))

# ================================================================ 33-34 Sighted by the Auctioneer, dark. the declaration | the eye
t='Sighted by the Auctioneer';b=B(t)
D_=(.5,1.98,6.35,7.5,-.45);X,Y,w,h=[v*100 for v in D_[:4]]
SLIT='<svg viewBox="0 0 30 10" style="position:absolute;left:.17in;top:.19in;width:.17in;height:.057in;overflow:visible"><g transform="rotate(-14 10 5)"><path d="M1 5C8 1.6 19 2 28 5.4C19 8.2 8 8.4 1 5Z" fill="#0b0806"/><path d="M2 6.4C9 10 20 9.6 28 6" stroke="#fffdf0" stroke-width="1.4" fill="none"/></g></svg>'
dots=lambda s:re.sub(r'<em>(.+?)</em>',lambda m:f'<span class="hw">{hand(m[1],.1,.2,.008)}</span>',s)
bold=lambda s:re.sub(r'<b>(.+?)</b>',r'<span style="font-family:bodonib;margin-right:.05in">\1</span>',s)
db=f'<p style="font-family:bodonii;text-align:center">{un(b[0])}</p><p style="text-align:center;font-size:14.4pt;border-top:.8pt solid #16130f;border-bottom:.8pt solid #16130f;padding:5pt 0 6pt;margin:7pt 0 9pt">{b[1]}</p>'
db+=''.join(f'<p>{dots(bold(x))}</p>' for x in b[2:6]).replace('</s> <s>','</s>&ensp;<s>')
db+='<p>'+dots(b[6].replace(' alive, ','&nbsp; <em><u>alive,</u></em>&nbsp; '))+'</p><p>'+dots(bold(b[7].replace('</em> one still to board. <em>','</em> <em><u>one still to board.</u></em> <em>')))+'</p>'+re.sub('pulled','<span style="position:relative;display:inline-block">pulled'+SLIT+'</span>',''.join(f'<p>{dots(x)}</p>' for x in b[8:10]))+f'<p class="hw" style="font-size:23pt;text-align:right;padding-right:.3in;margin-top:-2pt">{un(b[10])}</p>'
de=sheet(*D_,fill='#e8e2cf',dark=True,rim=.7,ed=('cut','cut','hacked','cut'),lift=(.03,.04,.06,.04),tex=T_('mottle',.06)+T_('tooth',.4,'soft-light')+T_('wave',.12,'soft-light'),inner='')
pale(33,34)
spread('dark',bd('tar1')+art('eye.jpg',6.35,-.55,8.8,extra='-webkit-mask-image:linear-gradient(to right,transparent 0,#000 10%);mask-image:linear-gradient(to right,transparent 0,#000 10%);')+de,head(.5,.46,6.3,t)+tx(*D_,f'<div class="p-exch decl" style="left:.42in;top:.34in;width:5.55in">{db}</div>'),'')

# ================================================================ 35-36 behind the plate
pale(35)
spread('light',bd('salt1')+art('behind2.webp',0,0,15,10),'',note(10.1,.52,2.6,'The other end of the lens.'))

# ================================================================ 37-38 cloakroom
pale(37,38)
spread('dark',bd('tar3')+art('cloakroom.jpg',0,0,15,10),'','')

# ================================================================ 39-40 Treads, the last page. black
t='Treads';b=B(t)
C=(1.8,2.9,3.7,6.2,-1.4);X,Y,w,h=[v*100 for v in C[:4]]
hx,hy=X+w/2,Y+32
dk=sheet(*C,fill='#c2a679',dark=True,rim=.4,ed=('cut','worn','cut','worn'),lift=(.03,.03,.06,.05),tex=T_('mottle',.10)+T_('fleck',.24)+T_('fibre',.025)+P_(.26,.5),inner=f'<circle cx="{hx}" cy="{hy}" r="8.5" fill="#0b0908"/><circle cx="{hx}" cy="{hy}" r="12.5" fill="none" stroke="#8c6a38" stroke-width="2.4" opacity=".6"/><image href="board/thumb.png" x="{X+272}" y="{Y+522}" width="66" height="89" opacity=".8" transform="rotate(14 {X+305} {Y+566})"/>')
def bez(p,n=60):
    o=[]
    for i in range(0,len(p)-1,3):
        for k in range(n):
            q=k/n;c=[(1-q)**3,3*q*(1-q)**2,3*q*q*(1-q),q**3];o.append(tuple(sum(c[m]*p[i+m][z] for m in range(4)) for z in (0,1)))
    return o+[p[-1]]
def cord(p,shade=True):   # two strands laid together: short slanting strokes, light above and dark below
    P0=bez(p);D=[0]
    for u,v in zip(P0,P0[1:]): D.append(D[-1]+math.hypot(v[0]-u[0],v[1]-u[1]))
    line='M'+'L'.join(f'{x:.1f} {y:.1f}' for x,y in P0);o=f'<path d="{line}" stroke="#000" stroke-opacity=".7" stroke-width="6" transform="translate(4 5)" filter="url(#b2)"/>' if shade else ''
    o+=f'<path d="{line}" stroke="#2c2115" stroke-width="5.4"/>';s=0;i=0
    while s<D[-1]:
        while i<len(D)-2 and D[i+1]<s: i+=1
        (x,y),(x2,y2)=P0[i],P0[i+1];L=math.hypot(x2-x,y2-y) or 1;tx_,ty_=(x2-x)/L,(y2-y)/L;q=s-D[i];x+=tx_*q;y+=ty_*q;nx,ny=-ty_,tx_;j=R3.uniform(.8,1.1)
        o+=f'<path d="M{x-tx_*2.6+nx*2.3*j:.1f} {y-ty_*2.6+ny*2.3*j:.1f}L{x+tx_*2.6-nx*2.3*j:.1f} {y+ty_*2.6-ny*2.3*j:.1f}" stroke="{R3.choice(("#b59f74","#a58f64","#c3ae83"))}" stroke-width="2.5"/>';s+=3.9
    return svg(f'<g fill="none" stroke-linecap="round">{o}</g>')
back=[(hx+3,hy+2),(hx+24,hy-46),(hx+66,hy-66),(hx+62,hy-112),(hx+58,hy-150),(hx+6,hy-172),(hx-30,hy-150)]
fro=[(hx-30,hy-150),(hx-84,hy-122),(hx-72,hy-76),(hx-36,hy-46),(hx-18,hy-30),(hx-6,hy-16),(hx-1,hy+3)]
ft='<p style="font-size:24pt;white-space:nowrap">'+hand(un(b[0]),.3,.6,.02)+'</p>'+ps(b[1:],.4,.7,.02)
pale(39,40)
spread('dark',bd('tar4')+art('treads2.jpg',7.3,.38,7.7,extra='-webkit-mask-image:linear-gradient(to right,transparent 0,#000 5%),linear-gradient(to bottom,transparent 0,#000 20%);-webkit-mask-composite:source-in;mask-image:linear-gradient(to right,transparent 0,#000 5%),linear-gradient(to bottom,transparent 0,#000 20%);mask-composite:intersect;')+cord(back)+dk+cord(fro),head(.5,.46,6,t)+tx(*C,f'<div class="h-fitter fit" style="left:.36in;top:.72in;width:3.1in">{ft}</div>'),'')
