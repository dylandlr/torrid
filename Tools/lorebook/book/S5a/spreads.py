# Machines, Animals and Arms, first half. pictures: mkart.py; papers: mktex.py; words: tools/mkwords.py
exec(open('words.py').read());exec(open('shapes.py').read())
FOL.clear();S0=N[0]
for k in (3,12,15,16,18,19,20,23): FOL[S0+k]='pale'
H=lambda t,*a:hand(t,*(a or (.3,.5,.02)))
em=lambda t:t.replace('<em>','').replace('</em>','')
g_=lambda s:f'<svg class="fx" viewBox="0 0 1500 1000">{s}</svg>'
BD=lambda n:f'<img class="pt" src="board/{n}.jpg" alt="" style="left:0;top:0;width:15in;height:10in">'
def surf(n,x,y,w,h,o=1): return f'<image href="board/{n}.jpg" x="{x*100-2}" y="{y*100-2}" width="{w*100+4}" height="{h*100+4}" preserveAspectRatio="none" opacity="{o}" style="mix-blend-mode:soft-light"/>'
def pen(pts,col='#2b2a2c',w=1.5,o=.85,seed=1,f='rough'):
    "a line drawn once with a pencil or a nib"
    r=random.Random(seed);d=f'M{pts[0][0]*100:.1f} {pts[0][1]*100:.1f}'
    for a,b in zip(pts,pts[1:]):
        mx,my=(a[0]+b[0])/2+r.uniform(-.04,.04),(a[1]+b[1])/2+r.uniform(-.04,.04);d+=f'Q{mx*100:.1f} {my*100:.1f} {b[0]*100:.1f} {b[1]*100:.1f}'
    return f'<path d="{d}" fill="none" stroke="{col}" stroke-width="{w}" stroke-opacity="{o}" stroke-linecap="round" filter="url(#{f})"/>'

# ================================================================ 1-2 opening, light: a tray of things
t='<h1 class="title" style="left:.5in;top:.4in;width:6in">Machines,<br>Animals<br>and Arms</h1>'
c='<ol class="toc ink" style="left:10.95in;top:.6in;width:3.5in">'+''.join(f'<li><span>{x.replace(chr(39),"&rsquo;")}</span><span>{pg(x)}</span></li>' for x in TOC)+'</ol>'
spread('light',BD('sp01'),t,c)

# ================================================================ 3-4 the contract, dark
w=W['moths'];x,y,pw,ph=S=(8.32,.27,6.22,9.26);PT=.262
rl=''.join(ln(x*100-5,y*100+62+i*PT*100,x*100+pw*100+5,y*100+62+i*PT*100,'#3f78a8',.34,.8) for i in range(32))+ln(x*100+58,y*100-5,x*100+58,y*100+ph*100+5,'#b04a3c',.4,.9)
def pseal(cx,cy,r,rot,seed):
    q=random.Random(seed);n=26;p=[]
    for i in range(n*2):
        a=i*math.pi/n;rr=r*(1 if i%2 else .885)+q.uniform(-.5,.5);p.append((cx+rr*math.cos(a),cy+rr*math.sin(a)))
    d=path(p);bell='M0 -23c-3 0-4 2-4 5c-9 2-12 10-12 20c0 9-3 12-7 15h46c-4-3-7-6-7-15c0-10-3-18-12-20c0-3-1-5-4-5zM-5 19a5 5 0 0 0 10 0z'
    ring=lambda dx,dy,c,o:f'<g transform="translate({cx+dx} {cy+dy}) rotate({rot})" fill="none" stroke="{c}" stroke-opacity="{o}" stroke-width="1.5"><circle r="{r*.76:.1f}"/><circle r="{r*.70:.1f}" stroke-width=".7"/><path d="{bell}" stroke-width="1.7"/>'+''.join(f'<path d="M0 {-r*.82:.1f}V{-r*.79:.1f}" transform="rotate({k*12})" stroke-width="2"/>' for k in range(30))+'</g>'
    return f'<path d="{d}" transform="translate(1.6 2.2)" fill="#120d08" opacity=".45" filter="url(#b2)"/><path d="{d}" fill="#9a2f24"/><g opacity=".5"><path d="{d}" fill="#fff" opacity=".10"/></g>'+ring(-.9,-.9,'#f3b7a4',.75)+ring(.7,.8,'#3d0b07',.75)+f'<path d="{d}" fill="none" stroke="#f0b09c" stroke-opacity=".5" stroke-width=".7" transform="translate(-.4 -.5)"/>'
ink='#1c1712';cx,cy=x*100+240,y*100+868
roach=f'''<g transform="translate({cx} {cy}) rotate(-9)" fill="none" stroke="{ink}" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" filter="url(#rough)">
<path d="M-24 1c0-9 12-12 25-11.500c13 .5 24 4 26 11c-2 7-13 11-26 11c-13 0-25-2-25-10.500z"/><path d="M27 -5.500c5-1.500 9 1 9 5.500c0 5-4 7-9 6z"/><path d="M27 -7.500c-4 3-5 11-.5 16"/><path d="M26 .5H-23M16-9c-5 6-5 13-1 19.500M-4-10.200c-4 3-9 7-19 10.500M-4 11.200c-4-3-9-7-19-10.200" stroke-width="1.1"/>
<path d="M36 -3c9-9 17-14 31-15M36 3c10 5 20 5 32 1" stroke-width="1.1"/><path d="M18-9.500l7-9l8-1M4-10.200l-4-11l6-5M-10-9.500l-9-9l-3-7M18 10.500l8 8l8 0M4 11.200l-3 11l6 6M-10 10.400l-9 8l-2 8"/>
<path d="M25-18l3 3M0-21l4 1M-19-18l4-1M26 18l3-3M1 22l4-1M-19 18l4 1M-24 -1l-7-4M-24 2l-7 4" stroke-width="1"/><circle cx="33" cy="-2" r=".9" fill="{ink}"/></g>'''
cross=f'<g stroke="{ink}" stroke-linecap="round" fill="none" filter="url(#rough)"><path d="M{cx-142} {cy-20}c12 12 24 26 38 41" stroke-width="3.4"/><path d="M{cx-101} {cy-22}c-12 14-26 28-43 44" stroke-width="2.9"/></g>'
gum=f'<image href="board/gum.png" x="{(x+pw)*100-92}" y="{(y+ph)*100-70}" width="112" height="92"/>'
pap=sheet(*S,.5,'#cfd6d6',T_('fleck',.10)+surf('t_fool',x,y,pw,ph)+T_('tooth',.24,'soft-light'),('cut','cut','worn','cut'),(.02,.045,.03,.03),
  rl+ln(x*100+78,y*100+893,x*100+326,y*100+893,'#16130f',.75,.8)+cross+roach+pseal(x*100+384,y*100+864,38,-8,3)+pseal(x*100+474,y*100+867,38,11,4),dark=True,rim=.6)
body='<div class="p-bell ctr" style="left:.72in;top:.41in;width:5.12in">'
for i,p in enumerate(w):
    p=p.replace('’','<span style="font-family:caslon">’</span>');body+=f'<p class="{"c" if i else "top"}">{p}</p>'
body+='</div>'
L=cap(.5,.46,1.75,'For the<br>Keeping<br>Down of<br>Moths',FR['moths'])
spread('dark',BD('sp03')+pap+g_(gum),L,tx(x,y,pw,ph,.5,body))

# ================================================================ 5-6 the plate of the moth, light
K='#17223a'
lb=lambda x,y,t,r=0,c='h-wilf',s=17: f'<div class="{c} lb" style="left:{x}in;top:{y}in;font-size:{s}pt;color:{K if c=="h-wilf" else "#2b2a2c"};transform:rotate({r}deg);transform-origin:0 0">{t}</div>'
ky=''.join(f'<p style="padding-left:.36in;text-indent:-.36in;margin-bottom:5pt">{H(t,.7,1.2,.03)}</p>' for t in['A, FEET. STICKY. PEARS','B, HAIR. GOES ROUND THE PEG TWICE','C, THIN PLACE','D, WHERE THE SPOON SLIPPED'])
ky=f'<div class="h-wilf" style="position:absolute;left:.52in;top:2.35in;width:3.55in;font-size:16.5pt;line-height:1.22;color:{K}">{ky}</div>'
let=lambda x,y,t,c=K,s=23,r=0:f'<div class="h-wilf" style="position:absolute;left:{x}in;top:{y}in;font-size:{s}pt;line-height:1;color:{c};transform:rotate({r}deg)">{t}</div>'
CR='#efe2c2'
spread('light',BD('sp05'),cap(.5,.46,3.5,'One Hundred Lines',FR['lines'])+ky,let(11.75,8.72,'A',r=-4)+let(9.78,3.72,'B',CR,20,5)+let(9.72,5.22,'C',CR,20,-3)+let(9.98,4.5,'D',CR,20,4)+let(12.45,6.72,'A',r=6)+let(8.0,.28,'A',r=-5))

# ================================================================ 7-8 four leaves, dark
w=W['lines'];LH=.385
leaves=[(.42,.52,3.28,8.85,-.5,range(0,5),16.6,(.25,.4,.012)),(3.86,.3,3.28,8.85,.35,range(5,9),16.9,(.5,.9,.02)),(7.88,.62,3.28,8.85,-.3,range(9,12),17.1,(.8,1.5,.03)),(11.34,.36,3.28,8.85,.6,range(12,16),17.5,(1.1,2.1,.04))]
gap={2:1,5:0,8:1,9:0,12:1,13:1}
base=bd('tar2');side=['','']
for i,(x,y,pw,ph,rot,ii,sz,jt) in enumerate(leaves):
    top=y*100+78;rr=''.join(ln(x*100-5,top+k*LH*100,x*100+pw*100+5,top+k*LH*100,'#4d6f8e',.42,.8) for k in range(23))+ln(x*100+53,y*100-5,x*100+53,y*100+ph*100+5,'#a8473a',.5,.9)
    base+=sheet(x,y,pw,ph,rot,'#dcd6c2',T_('fleck',.07)+T_('mottle',.05)+surf(f't_leaf{i}',x,y,pw,ph)+T_('tooth',.24,'soft-light'),('worn','cut','worn','torn') if i%2 else ('worn','torn','worn','cut'),(.02,.04,.06,.03),rr,dark=True,rim=.5)
    b=''
    for j in ii:
        if '[red]' in w[j]:
            b+=f'<p style="padding:0;position:absolute;left:.06in;bottom:.0in;width:3.0in"><span class="h-wilfmiss" style="color:#9c1518;font-size:25pt;line-height:{LH:.4f}in;display:block">{H(em(w[j]).replace("[red]","").strip(),.2,.4,.015)}</span></p>';continue
        n,t=re.match(r'<b>(.*?)</b>\s*(.*)',w[j]).groups()
        b+=f'<p style="margin-top:{gap.get(j,0)*LH:.3f}in"><b{" style=letter-spacing:-.07em" if n=="100." else ""}>{n}</b>{H(t,*jt)}</p>'
    side[i>1]+=tx(x,y,pw,ph,rot,f'<div class="h-wilf lf" style="left:.12in;top:{.78-LH*.80:.3f}in;height:{ph-.98:.2f}in;width:{pw-.22:.2f}in;font-size:{sz}pt;line-height:{LH}in">{b}</div>')
spread('dark',base,*side)

# ================================================================ 9-10 brass friends, light: four up beside a boot
A_=lambda x,y,a,b,r=0:lb(x,y,H(a)+'<br>'+H(b),r,'h-ansty',21)
L=cap(.5,.46,6.4,'Our Brass Friends',FR['brass'])
def lead(a,b,c,col='#2b2a2c',w=1.5):
    "one easy pencil stroke from a label to the thing"
    return g_(f'<path d="M{a[0]*100} {a[1]*100}Q{b[0]*100} {b[1]*100} {c[0]*100} {c[1]*100}" fill="none" stroke="{col}" stroke-width="{w}" stroke-opacity=".85" stroke-linecap="round" filter="url(#rough)"/>')
L+=A_(1.3,2.45,'Sluice Mole, size of a terrier,','tray, look what he&rsquo;s brought',-1)+lead((1.62,3.12),(1.36,4.1),(1.82,4.98))
L+=A_(2.95,6.5,'Cicada, long as your hand,','throat, ox gut, one of mine',-1.5)+lead((3.35,7.2),(3.2,7.9),(3.52,8.42))
L+=A_(4.72,7.3,'Gleaner, size of a boot brush,','cup, six spoons, taste it',1)+lead((6.35,7.98),(6.6,8.02),(6.56,8.12))
R_=A_(8.0,2.75,'Rain Heron, tall as you,','neck, comes down for one drop',1.5)+lead((10.45,3.12),(10.95,3.15),(11.02,2.95))
spread('light',BD('sp09'),L,R_)

# ================================================================ 11-14 five cards
w=W['brass'];CW,CH=6.3,4.35
CO=[('#c8371c','#f0b429','#1b4f6b'),('#1d6377','#e9a13a','#b5301c'),('#d99a17','#b8371f','#2d5a3c'),('#3c6b3a','#e8b93a','#9c2a1c'),('#8c2b54','#eab84a','#1e4c66')]
def card(i,x,y,rot,main,sd,sd2='',dark=False,top=1.6,mw=4.12,fs=17.5,fs2=17.5,sx=5.34,sl=3.12):
    a,b,c=CO[i];X,Y=x*100,y*100;q=random.Random(i+3)
    ti,tx_=re.match(r'<b>\d\. (.*?)</b>\s*(.*)',w[i*2]).groups();num=i+1
    fr=lambda m,rad,**k:f'<rect x="{X+m}" y="{Y+m}" width="{CW*100-2*m}" height="{CH*100-2*m}" rx="{rad}" '+' '.join(f'{u.replace("_","-")}="{v}"' for u,v in k.items())+'/>'
    fan=''.join(f'<g transform="translate({X+(23 if s<2 else CW*100-23)} {Y+(23 if s in(0,3) else CH*100-23)}) rotate({[0,-90,180,90][s]})">'+''.join(f'<path d="M0 0L{32*math.cos(t):.1f} {32*math.sin(t):.1f}A32 32 0 0 1 {32*math.cos(t+.15):.1f} {32*math.sin(t+.15):.1f}Z" fill="{b if k%2 else c}"/>' for k,t in enumerate([j*math.pi/20 for j in range(10)]))+f'<path d="M0 0L10 0A10 10 0 0 1 0 10Z" fill="{a}"/></g>' for s in range(4))
    # the plates for the second and third inks went down a hair to the right
    deco=fr(0,0,fill='#e6dcc0')+fr(9,16,fill=a)+fr(17,11,fill=b,transform='translate(.9 -.7)')+fr(20,10,fill=a)+fr(25,8,fill='#e9e0c8',transform='translate(.7 .5)')+f'<g>{fan}</g>'+fr(29,6,fill='none',stroke=c,stroke_width=1.1)
    # starburst strip behind the title
    bw=416;bx=X+CW*50-bw/2;by=Y+36
    deco+=f'<rect x="{bx}" y="{by}" width="{bw}" height="58" fill="{b}"/><g>'+''.join(f'<path d="M{X+CW*50} {by+70}L{bx+k*bw/22:.1f} {by}h{bw/44:.1f}Z" fill="{c}" opacity=".30"/>' for k in range(22))+f'</g><rect x="{bx+3}" y="{by+3}" width="{bw-6}" height="52" fill="none" stroke="{a}" stroke-width="1.6"/>'
    dots=f'<rect x="{X}" y="{Y}" width="{CW*100}" height="{CH*100}" fill="url(#ht)" opacity=".13"/>'
    # furry corners: the top ply has come up and shows the board
    fur=''
    for cx_,cy_ in((0,0),(1,0),(1,1),(0,1)):
        px,py=X+cx_*CW*100,Y+cy_*CH*100
        for k in range(120):
            d=abs(q.gauss(0,10));e=abs(q.gauss(0,10));L_=q.uniform(3,9);t=q.uniform(0,6.28);ux,uy=px+(1-2*cx_)*d,py+(1-2*cy_)*e
            fur+=f'<path d="M{ux:.1f} {uy:.1f}q{L_*.5*math.cos(t+.5):.1f} {L_*.5*math.sin(t+.5):.1f} {L_*math.cos(t):.1f} {L_*math.sin(t):.1f}" stroke="{q.choice(["#efe6d0","#d8cbac","#f7f0de"])}" stroke-width="{q.uniform(.7,1.8):.1f}" stroke-opacity=".9" fill="none"/>'
    wear=''.join(f'<path d="M{X+q.uniform(20,CW*100-90):.0f} {Y+e:.1f}h{q.uniform(14,70):.0f}" stroke="#efe6d0" stroke-width="{q.uniform(1,2.6):.1f}" stroke-opacity=".7" filter="url(#rough)"/>' for e in(1,1,1,CH*100-1,CH*100-1,CH*100-1))
    o=sheet(x,y,CW,CH,rot,'#e6dcc0','',('worn',)*4,(.03,.035,.05,.03),deco+dots+fur+wear+T_('mottle',.05)+surf(f't_card{i}',x,y,CW,CH)+T_('tooth',.26,'soft-light'),dark=dark,rim=.5)
    v=f'<div class="chr p-blue" style="left:.9in;top:.475in;width:4.5in"><b style="font-family:limel;font-size:24pt;color:{a};text-shadow:1.1pt .9pt 0 #f4ead0;letter-spacing:.02em">{num}. {ti}</b></div>'
    v+=f'<div class="chr p-blue" style="left:{.95 if i!=2 else 1.05}in;top:1.05in;width:{4.4 if i!=2 else 4.1}in;font-size:12.6pt;line-height:1.25;color:{c}">{tx_}</div>'
    v+=f'<div class="h-ansty pc" style="left:1.0in;top:{top}in;width:{mw}in;font-size:{fs}pt">{H(main)}</div>'
    if sd: v+=f'<div class="h-ansty pc" style="font-size:{fs2}pt;left:{sx}in;top:{3.72 if sl<3.2 else 3.8}in;width:{sl}in;transform-origin:0 0;transform:rotate(-90deg)">{H(sd)}</div>'
    if sd2: v+=f'<div class="h-ansty pc" style="font-size:{fs2}pt;left:.88in;top:.62in;width:3.1in;transform-origin:0 0;transform:rotate(90deg)">{H(sd2)}</div>'
    return o,tx(x,y,CW,CH,rot,v)
def cutat(t,*marks):
    t=em(t);o=[]
    for m in marks: k=t.index(m);o.append(t[:k].strip());t=t[k:]
    return o+[t]
HT='<svg width="0" height="0" style="position:absolute"><defs><pattern id="ht" width="3.4" height="3.4" patternUnits="userSpaceOnUse" patternTransform="rotate(32)"><circle cx="1.7" cy="1.7" r="1" fill="#5a1c10"/></pattern></defs></svg>'
m,s1,s2=cutat(w[1],'It’s a weeping joint','If they’d asked')
a=card(0,.55,.4,-.7,m,s1,s2,True)
m,s1=cutat(w[3],'and it was a good spring')
b=card(1,.72,5.02,.6,m,s1,'',True,fs=25,top=1.58,fs2=18.5,sx=5.5,sl=3.6)
spread('dark',HT+BD('sp11')+a[0]+b[0],a[1]+b[1],note(7.95,.52,1.9,'Shuttle Row, the eleventh night. They had never been introduced.'))
m,s1=cutat(w[5],'and you leave them')
a=card(2,.55,.55,.5,m,s1,fs=25,top=1.6,fs2=19.5,sx=5.29)
m,s1=cutat(w[7],'They said he would')
b=card(3,.72,5.08,-.8,m,s1,fs=22,top=1.4,sx=5.3,sl=3.42)
m,s1=cutat(w[9],'There’s no sailmaker')
c=card(4,8.1,5.0,.7,m,s1,em(w[10]),fs=22,top=1.4,sx=5.3,sl=3.42)
spread('light',HT+BD('sp13')+a[0]+b[0]+c[0],a[1]+b[1],c[1])

# ================================================================ 15-16 felt slippers, dark
spread('dark',BD('sp15'),note(.5,.52,2.6,'The fish store, inside the wall. Boots are left at the door.'),'')

# ================================================================ 17-18 Crick, light
w=W['crick'];x,y,pw,ph=S=(.5,1.92,6.3,7.42);X,Y=x*100,y*100;fy=Y+ph*50
kw=3.35;kh=kw*1747/1627;kx,ky=x+1.62,y+1.28
spst=f'<image href="board/bluestain.png" x="{X}" y="{fy-160}" width="630" height="320"/>'
fig=f'<image href="board/crickline.png" x="{kx*100}" y="{ky*100}" width="{kw*100}" height="{kh*100}"/>'
pl='#54182e';ld=lambda a,b,c,d:ln(a*100,b*100,c*100,d*100,pl,.95,1)+f'<circle cx="{c*100}" cy="{d*100}" r="2" fill="{pl}"/>'
lead=ld(x+.85,y+1.6,x+3.43,y+2.0)+ld(x+4.95,y+2.3,x+3.5,y+3.1)+ld(x+1.42,y+3.1,x+2.92,y+3.35)+ld(x+4.3,y+4.34,x+4.62,y+3.88)
bill=sheet(*S,-.6,'#efc6c8',T_('fleck',.07),('cut',)*4,(.03,.03,.05,.05),f'<rect x="{X+18}" y="{Y+18}" width="{pw*100-36}" height="{ph*100-36}" fill="none" stroke="{pl}" stroke-width="2.200"/><rect x="{X+23}" y="{Y+23}" width="{pw*100-46}" height="{ph*100-46}" fill="none" stroke="{pl}" stroke-width=".7"/>'+spst+fig+lead+surf('t_bill',x,y,pw,ph)+T_('tooth',.26,'soft-light')+fold(X-5,fy,X+pw*100+5,fy,1.1))
P=lambda i,a,b,c,k='',st='':f'<p class="{k}" style="left:{a}in;top:{b}in;width:{c}in;{st}">'+(re.sub(r'<b>(.)\. (.*?)</b>',r'<b>\1.</b>\2',w[i]) if k else w[i])+'</p>'
b='<div class="p-merri bill" style="left:0;top:0;width:100%;height:100%">'+P(0,.45,.42,5.4,'','font-size:14pt;line-height:1.24;text-align:center')
b+=P(1,.45,1.42,1.35,'lt')+P(2,5.0,1.92,1.0,'lt')+P(3,.45,2.5,1.05,'lt')+P(4,3.72,4.18,2.2,'lt')
b+=P(5,.45,5.36,5.4,'','text-align:center;font-size:13.5pt')+P(6,.45,5.76,5.4)+P(7,.45,6.52,5.4)+'</div>'
spread('light',BD('sp17')+bill,cap(.5,.46,5.4,'A Notice to Owners of Crick',FR['crick'])+tx(*S,-.6,b),'')

# ================================================================ 19-20 the Capstan, dark
wl='#ece7da'
gl=lambda x,y,wd,t:f'<p class="lg" style="left:{x}in;top:{y}in;width:{wd}in">{t}</p>'
li=lambda *p:g_(f'<path d="M'+'L'.join(f'{a*100:.1f} {b*100:.1f}' for a,b in p)+f'" stroke="{wl}" stroke-width="1.1" stroke-opacity=".9" fill="none"/><circle cx="{p[-1][0]*100}" cy="{p[-1][1]*100}" r="2.4" fill="{wl}"/>')
L=cap(.5,.46,3.3,'Range Card',FR['range'])+gl(5.75,1.0,1.6,'D, lid, card lives here')+li((5.68,1.22),(5.0,1.90))+gl(.5,3.55,1.95,'B, water jacket, nine cups. Crew get six')+li((1.75,4.02),(3.12,4.95))
R_=gl(9.3,6.0,2.5,'C, drum, brine thimbles, 15 silver a second')+li((9.22,6.1),(7.68,5.42))+gl(11.0,7.0,1.75,'A, walking bar, two men, worn bright in two places')+li((10.92,7.12),(9.9,7.12))
spread('dark',BD('sp19'),L,R_)

# ================================================================ 21-22 the card itself, light
w=W['range'];x,y,pw,ph=S=(.55,.5,13.9,8.75);X,Y=x*100,y*100;ox,oy=4.08,8.72
q=random.Random(12);PC='#3e3e42';DK='#141317';a0,a1=-28,28
def pt(rng,a): t=math.radians(a-90);k=rng/100*1.13;return ox+k*math.cos(t),oy+k*math.sin(t)
def arc(rng,c,wd,o,j=0):
    p=[pt(rng+q.gauss(0,.45),a) for a in range(a0-q.randint(0,3)+j,a1+q.randint(0,4),2)];d='M'+'L'.join(f'{a*100:.1f} {b*100:.1f}' for a,b in p);return f'<path d="{d}" fill="none" stroke="{c}" stroke-width="{wd}" stroke-opacity="{o}" stroke-linejoin="round" filter="url(#rough)"/>'
fan=''.join(arc(r,PC,2.3,.9) for r in(230,420,500,540,610))+''.join(arc(r,DK,2.5,.95) for r in(300,260,240))
for a in(a0,a1): b0,b1=pt(18,a),pt(626,a);fan+=pen([b0,b1],PC,2.1,.85,a+40)
def tick(r,a,c=PC,w_=2.4,s=.13): c0=pt(r,a);t=math.radians(a-90);dx,dy=math.cos(t),math.sin(t);return pen([(c0[0]-dx*s,c0[1]-dy*s),(c0[0]+dx*s,c0[1]+dy*s)],c,w_,.95,int(r+a+50))
fan+=tick(610,-17)+tick(540,19)+tick(420,3)+tick(420,8)+tick(500,-4)+tick(500,-8)+tick(230,2)
fan+=tick(300,4,DK,3.6,.16)+tick(260,3,DK,3.6,.16)+tick(240,2.5,DK,3.6,.16)+tick(240,9,DK,3.2,.14)
fan+=f'<circle cx="{ox*100}" cy="{oy*100}" r="6" fill="none" stroke="{PC}" stroke-width="1.8" filter="url(#rough)"/>'+pen([(ox-.12,oy+.1),(ox+.02,oy-.02)],PC,1.6)
oil=f'<image href="board/oil.png" x="{X}" y="{Y}" width="{pw*100}" height="{ph*100}" preserveAspectRatio="none"/>'
cd=sheet(*S,.25,'#c7b68b',T_('fleck',.2)+oil+surf('t_oil',x,y,pw,ph)+T_('tooth',.3,'soft-light'),('worn',)*4,(.03,.04,.03,.05),fan,chew=1.5)
rows=[(0,0,''),(1,0,''),(2,0,''),(3,0,''),(4,0,''),(5,0,''),(6,0,''),(7,0,''),(8,.12,'t'),(9,0,'t'),(10,0,'t'),(11,0,'t'),(12,0,'t'),(13,0,'t')]
brk={1:['Chapel, 610. Coldest place in the town.','They keep people in it.'],4:['Woman, straw hat, at same, 420.','Mornings and evenings. Has an axe','for the ice.'],7:['Lower well, 230. Our side. When','upper freezes solid they have to','come over the top to it.']}
yy=.38;b=''
for i,g,cl in rows:
    yy+=g
    for k,t in enumerate(brk.get(i,[w[i]])):
        t=re.sub('</?b>','',t);b+=f'<p class="{cl}" style="left:{7.6 if not k else 7.95}in;top:{yy:.2f}in;{"font-size:15pt;letter-spacing:.07em;word-spacing:.4em;" if i in(0,8) else ""}">{H(t,.9,.7,.025)}</p>';yy+=.385
    yy+=.065
assert ' '.join(brk[1])==w[1] and ' '.join(brk[4])==w[4] and ' '.join(brk[7])==w[7]
spread('light',bd('salt3')+cd,'',tx(*S,.25,f'<div class="h-oram rg" style="left:0;top:0;width:100%;height:100%;font-size:14pt;line-height:1.5;letter-spacing:.005em;word-spacing:.16em">{b}</div>'))

# ================================================================ 23-24 Dunnage, dark
w=W['war'];x,y,pw,ph=(7.98,.2,6.72,9.3);X,Y=x*100,y*100;cwid,chei=2.36,1.34
hx,hy=x+pw-.3-cwid,y+ph-.3-chei
pts=[(x,y),(x+pw,y),(x+pw,y+ph),(x,y+ph)]
pk='#cf9c86';bk='#1a1214'
def fist(cx,cy,s=1,c=bk):
    return f'<g transform="translate({cx:.1f} {cy:.1f}) scale({s})"><path d="M0 -8.500h9v17h-9z" fill="{c}"/><path d="M10.500 -7.500c5-1 10-1.500 14-1.200c3-.8 7-1.300 9.500-.8c2 .3 2 2.400 .6 3.200l-2.800 1.200h15.500c2.800 0 2.800 4.200 0 4.200h-13.500c2.200 .6 2 3.200 .2 3.600c1.500 .8 1.200 2.900-.6 3.200c1 1 .4 2.700-1.300 2.700c-7 .3-14 .2-21.600-1.200z" fill="{pk}" stroke="{c}" stroke-width="1.500" stroke-linejoin="round"/><path d="M27 -.8h6M27 2.800h6.500M26.500 5.900h5.500M17-5.500c-1 3 1 5 4 5" stroke="{c}" stroke-width="1" fill="none"/></g>'
hole=f'M{hx*100:.1f} {hy*100+3:.1f}l118 -4.500l{cwid*100-118} 2.500l2 {chei*100-6}l-{cwid*100-70} 5l-71 -1.500Z'
dash=f'<rect x="{hx*100-9}" y="{hy*100-9}" width="{cwid*100+20}" height="{chei*100+20}" fill="none" stroke="{bk}" stroke-width="1.300" stroke-dasharray="7 5"/>'
fl=''.join(f'<rect x="{X+pw*25*k-26}" y="{Y}" width="52" height="{ph*100}" fill="url(#gM)" opacity=".20"/>' for k in(1,2,3))
gm='<svg width="0" height="0" style="position:absolute"><defs><linearGradient id="gM"><stop offset="0" stop-color="#5a3420" stop-opacity="0"/><stop offset=".46" stop-color="#4a2a18"/><stop offset=".54" stop-color="#4a2a18"/><stop offset="1" stop-color="#5a3420" stop-opacity="0"/></linearGradient></defs></svg>'
neck=f'<g style="mix-blend-mode:multiply"><ellipse cx="{X+pw*50}" cy="{Y+ph*52}" rx="330" ry="120" fill="#6b4224" opacity=".20" filter="url(#grease)"/></g>'
hole_sh=f'<path d="{hole}" fill="#100d0b"/><g clip-path="url(#hcp)"><image href="board/tar2.jpg" x="0" y="0" width="1500" height="1000"/><path d="M{hx*100-20} {hy*100-20}h{cwid*100+40}v26h-{cwid*100+16}v{chei*100+10}h-24z" fill="#000" opacity=".6" filter="url(#b2)"/></g><path d="{hole}" fill="none" stroke="#f2d3cd" stroke-opacity=".55" stroke-width="1"/><clipPath id="hcp"><path d="{hole}"/></clipPath>'
kn=sheet(x,y,pw,ph,-.35,pk,T_('fleck',.45)+T_('mottle',.10),('worn','torn','worn','worn'),(.03,.05,.05,.03),dash+fl+surf('t_knit',x,y,pw,ph)+T_('tooth',.3,'soft-light')+''.join(fold(X+pw*25*k,Y-5,X+pw*25*k,Y+ph*100+5,.9) for k in(1,2,3))+hole_sh,dark=True)
hd={1:('ultra','THE VESPER,','steam hammer.',21,0),2:('gravitas','THE SUNBELL,','scatter gun.',19,0),3:('vast','THE LONGSHORE,','line gun.',17,0),4:('holt','THE CAPSTAN,','rotary gun.',19,0),5:('bowlby','OAKUM,','rigger’s leathers.',23,0)}
pw_=5.12
def price(t): return f'<span style="white-space:nowrap"><svg viewBox="-2 -11 54 22" style="width:.42in;height:.17in;vertical-align:-.03in;margin:0 3pt 0 2pt">{fist(0,0)}</svg><b style="font:400 13pt/1 ultra">{t}</b></span>'
b=f'<div class="p-dun dn" style="left:1.36in;top:.2in;width:{pw_}in;font-size:9.8pt">'
b+=f'<p style="font:400 17.5pt/1.12 ultra;text-align:center;border-bottom:3pt double {bk};padding-bottom:5pt;margin-bottom:6pt">EVERY ARTICLE FIRED BY<br><span style="font:400 21pt/1.15 gravitas">MR. DUNNAGE</span><br>PERSONALLY, ONCE!</p>'
for i in range(1,6):
    f,a,c,s,_=hd[i];t=w[i];assert t.startswith(f'<b>{a} {c}</b>'),t[:60];t=t[len(f'<b>{a} {c}</b>'):].strip()
    m=re.match(r'(.*)<b>(.*?)</b>$',t,re.S);bod,pr=m.groups()
    if i==4: pr0,pr1=pr.rsplit(', ',1);tail=f'<span style="font:400 13.500pt/1.1 sancr;letter-spacing:.02em">{pr0},</span> '+price(pr1)
    else: tail=price(pr)
    b+=f'<p class="a"><span style="font:400 {s}pt/1.02 {f};letter-spacing:.01em">{a}</span> <span style="font:400 {s*.62:.1f}pt/1 {f}">{c}</span><br>{bod.strip()} {tail}</p>'
b+=f'<p style="font:400 15pt/1.1 sancr;border-top:1.500pt solid {bk};padding-top:5pt;margin-bottom:3pt;letter-spacing:.03em">{re.sub("</?b>","",w[6])}</p>'
b+=f'<p style="line-height:1.24">{w[7]}</p><p style="text-align:right;margin-bottom:4pt">{w[8]}</p>'
b+=f'<div style="width:2.44in"><p style="line-height:1.24">{w[9]}</p><p style="text-align:right">{w[10]}</p></div></div>'
b+=f'<div class="p-dun dn" style="left:0;top:0;width:0">'+'</div>'
nm=f'<div class="p-dun dn" style="left:{hx-x-.09:.2f}in;top:{hy-y-.6:.2f}in;width:{cwid+.2:.2f}in;text-align:center;font:400 13pt/1.14 bowlby">{re.sub("</?b>","",w[11])}</div>'
iv=f'<div class="h-ives ives" style="left:.14in;top:{ph-.2:.2f}in;width:{ph-.42:.2f}in;transform-origin:0 0;transform:rotate(-90deg);font-size:15pt;line-height:1.1">{H(em(w[12]))}</div>'
L=cap(.5,.46,6.3,'The War Is Over. Why Waste It?',FR['war'])
lbw=lambda x,y,wd,t:f'<p class="lg" style="font-size:14pt;left:{x}in;top:{y}in;width:{wd}in">{t}</p>'
L+=lbw(.5,8.0,1.4,'Vesper, long as a broom, <i>head, a bell</i>')+lbw(2.12,8.0,1.1,'Sunbell, <i>petal, bent</i>')+lbw(3.3,8.0,1.6,'Longshore, <i>reel, and a barb like a fish hook the size of your foot</i>')+lbw(5.2,8.0,2.0,'Oakum, <i>blade, folds along the forearm, for cutting yourself free. Never used</i>')
spread('dark',gm+BD('sp23')+kn,L,tx(x,y,pw,ph,-.35,b+nm+iv))

# ================================================================ 25-26 the Black Lacquer, light
ol=lambda x,y,t,s=42:f'<div class="h-orla" style="position:absolute;color:#3a1f08;left:{x}in;top:{y}in;font-size:{s}pt;line-height:1">{t}</div>'
L=cap(.5,.46,6.4,'On a Black Pistol, Nine Times Mended',FR['pistol'])+ol(1.1,5.25,'B')+ol(3.6,2.45,'C')+ol(4.75,5.4,'D')
spread('light',BD('sp25'),L,ol(13.05,4.75,'A'))

# ================================================================ 27-28 her letter, dark
w=W['pistol'];A=(.58,.28,6.4,9.12,-.5);B=(8.02,.28,6.4,9.12,.45);BR='#3f2409'
def ivory(s,n,inner=''):
    x,y,pw,ph,rot=s;X,Y=x*100,y*100
    wax=''.join(f'<ellipse cx="{X+a}" cy="{Y+b_}" rx="{c}" ry="{d}" fill="#7a5a28" opacity="{o}" filter="url(#grease)" style="mix-blend-mode:multiply"/>' for a,b_,c,d,o in[(pw*50,ph*50,46,150,.17),(pw*50+20,ph*50-90,30,60,.14)])
    return sheet(x,y,pw,ph,rot,'#ebe3cf',T_('fibre',.018)+surf(n,x,y,pw,ph)+T_('tooth',.2,'soft-light'),('cut','cut','deckle','cut'),(.02,.05,.06,.03),inner+''.join(fold(X-5,Y+ph*100*k/3,X+pw*100+5,Y+ph*100*k/3,.5) for k in(1,2))+fold(X+pw*50,Y-5,X+pw*50,Y+ph*100+5,.45),dark=True,rim=.6)
gw=5.55;gh=gw*590/2000;gx,gy=A[0]+.42,A[1]+3.42
gd=f'<image href="board/gold.png" x="{gx*100}" y="{gy*100}" width="{gw*100}" height="{gh*100}"/>'
o=lambda i:f'<p>{H(w[i],.25,.35,.012)}</p>'
la=lambda dx,dy,t:f'<div class="h-orla" style="left:{gx-A[0]+dx}in;top:{gy-A[1]+dy}in;font-size:24pt;line-height:1;color:{BR}">{t}</div>'
v1=f'<div class="h-orla orl" style="left:.5in;top:.38in;width:5.45in;font-size:18.200pt;line-height:1.13;color:{BR}">'+''.join(o(i) for i in range(0,4))+'</div>'+la(4.98,.35,'A')+la(.25,.75,'B')+la(1.42,-.12,'C')+la(1.95,.75,'D')
v1+=f'<div class="h-orla orl" style="left:.5in;top:5.32in;width:5.45in;font-size:18.200pt;line-height:1.13;color:{BR}">'+''.join(o(i) for i in range(4,8))+'</div>'
v2=f'<div class="h-orla orl" style="left:.5in;top:.38in;width:5.45in;font-size:18.200pt;line-height:1.13;color:{BR}">'+''.join(o(i) for i in range(8,13))+f'<p style="font-size:25pt;text-align:right;margin-top:4pt">{w[13]}</p></div>'
stub='<img class="pt" src="board/candle.png" alt="" style="left:10.1in;top:7.0in;width:3.0in">'
spread('dark',bd('tar3')+ivory(A,'t_iv1',gd)+ivory(B,'t_iv2')+stub,tx(*A,v1),tx(*B,v2))
