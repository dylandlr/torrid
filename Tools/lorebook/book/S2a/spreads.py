exec(open('words.py').read())
P_=lambda wave=.28,tooth=.3:T_('tooth',tooth,'soft-light')+T_('wave',wave,'soft-light')
FR=dict(nurse='The night nurse on a fever ward of the Charity Hospital, Vey, to whoever has days. Twenty years before the sale, the second week after the hill towns shut the river.')
# ---------------------------------------------------------------- 1-2 opening, light. plaster | painting bled
s=(.6,4.58,6.15,4.86,-1)
sx,sy=s[0]*100,s[1]*100
grid=''.join(f'<path d="M{sx+i*16.5:.0f} {sy-10}V{sy+500}" stroke="#8a5a4a" stroke-opacity="{.13 if i%5 else .26}" stroke-width=".7"/>' for i in range(1,38))+''.join(f'<path d="M{sx-5} {sy+15+i*16.5:.0f}H{sx+620}" stroke="#8a5a4a" stroke-opacity="{.13 if i%5 else .26}" stroke-width=".7"/>' for i in range(0,30))
base1=bd('salt1')+paint('queue.jpg',2000,1333,7.5-232/131,-.09,131,extra=f'clip-path:inset(0 0 0 {232/131:.3f}in);')+sheet(*s,fill='#dcd8cc',ed=('worn','cut','torn','worn'),lift=(.03,.02,.02,.05),chew=1.35,
  tex=P_(),inner=f'<g filter="url(#b05)">{grid}</g>'+tide(sx+592,sy+462,118,100,o=.3,seed=3,fillo=.12)+fold(sx-5,sy+246,sx+625,sy+246,.7))
left1='<h1 class="title" style="left:.55in;top:.42in;width:6.8in">The War,<br>the Fish<br>and the Water</h1>'+cap(.6,3.42,6.3,'Women&rsquo;s Side, Nights',FR['nurse'])+tx(*s,f'<div class="nurse" style="left:.24in;top:.24in;width:5.75in">{hand(nurse,.5,.9)}</div>')+grain(*s,'#dcd8cc',.5)
toc=[f'<li><span>{a}</span><span>{pg(a.replace("&rsquo;",chr(8217)))}</span></li>' for a in ['Women&rsquo;s Side, Nights', 'For Worms', 'Account Rendered for a Truce', 'Slip of Attendance', 'Umbrellas and Sunshades by the Day', 'Petition of a Licensed Organ', 'Special Meeting, Sarn Cross', 'One Fish, One Urn', 'Fish Book: Sarn Cross 214', 'The Twenty-Fourth Coupon', 'Thanksgiving at the Headwater', 'Concerning a Tablecloth', 'Reply to Six Queries', 'To Alter a Name']]
right1=''.join(f'<ol class="toc" style="left:{x}in;top:.42in;width:{w}in">{"".join(toc[a:a+7])}</ol>' for x,w,a in ((8.0,3.0,0),(11.55,2.9,7)))
spread('light',base1,left1,right1)

# ---------------------------------------------------------------- 3-4 For Worms, dark. trial sheet over the proof
T=(.42,.4,6.72,8.35,-.7);s=(6.72,.36,7.86,9.0,.35)
news=lambda:T_('fleck',.16)+T_('fibre',.03)+P_(.3)
X,Y=s[0]*100,s[1]*100
lead='<g fill="none" stroke="#1b1817" stroke-width="1.3" stroke-linecap="round" opacity=".85"><path d="M873 390C905 393 935 390 958 386 1010 379 1084 390 1099 344 1112 300 1088 190 1117 129"/></g>'
base2=bd('tar1')+sheet(*s,fill='#c3c0b6',dark=True,ed=('cut','deckle','deckle','cut'),lift=(.02,.03,.055,.03),rim=.5,tex=news(),
  inner=fold(X+434,Y-10,X+434,Y+920,.5)+fold(X-10,Y+455,X+800,Y+455,.3)+lead)+sheet(*T,fill='#cbc7bb',dark=True,ed=('cut','cut','deckle','cut'),lift=(.02,.03,.055,.03),rim=.5,tex=news())
def wt(txt,x,y,fam,size,sxx,syy,gap=0,k0=0):
    "wood type, one filter per letter so no two wear alike"
    adv={'alfa':dict(F=.703,O=.79,R=.731),'six':dict(W=.37,O=.2505,R=.2505,M=.3125,S=.2415)}[fam];o=''
    for i,c in enumerate(txt):
        o+=f'<span style="left:{x:.3f}in;top:{y}in;font:{size}pt/1 \'{fam}\';transform:scale({sxx},{syy});filter:url(#wt{(i+k0)%6})">{c}</span>'
        x+=ADV[fam][c]*size/72*sxx+gap
    return o
from fontTools.ttLib import TTFont
def advs(fam,txt):
    f=TTFont('../fonts/'+F[fam]+'.woff2');c=f.getBestCmap();return {x:f['hmtx'][c[ord(x)]][0]/f['head'].unitsPerEm for x in txt}
ADV={'alfa':advs('alfa','FOR'),'six':advs('six','WORMS')}
trial=wt('FOR',.36,.2,'alfa',92,1,1,.02,1)+wt('WORMS',.34,1.0,'six',300,1.045,1.14,.02)
left2=tx(*T,f'<div class="wt" style="left:0;top:0;width:{T[2]}in;height:{T[3]}in">{trial}<div class="rule" style="left:3.62in;top:.52in;width:2.74in;height:.3in"></div><div class="rule" style="left:3.62in;top:.93in;width:2.74in;height:.09in"></div><div class="rule" style="left:3.62in;top:1.1in;width:2.74in;height:.045in"></div></div><div style="left:0;top:0;width:{T[2]}in;height:{T[3]}in;overflow:hidden"><img class="eel" src="board/eel.png" alt="" style="left:-1.02in;top:2.92in;width:12.2in"></div>')+cap(.5,8.9,6.05,'','Bettany Crewe, proofreader at Crewe &amp; Daughter, printers, to the office of Minister Josse Arden, who answered it himself. Nineteen years before the sale.')
card='''<div class="slug" style="left:1.08in;top:.4in;width:3.2in">CREWE &amp; DAUGHTER, BRASSWORKS<br>Household Water Card No. 4. Second proof.</div>
<div class="wcard" style="left:1.06in;top:.95in;width:3.1in;height:6.12in"><div class="wi">
<h3>YOUR WATER IS<br>BEING DRESSED</h3><p class="by">by order of the Minister, while the Sarn League holds our river shut</p>
<ol><li><b>1.</b><span>From Monday every bucket of piped water will carry one grain of bluestone.</span></li><li><b>2.</b><span>This is for worms.</span></li></ol><div class="cut"></div><ol>
<li><b>3.</b><span>The dose is the same for a docker and a child in arms.</span></li><li><b>4.</b><span>The water may taste of coins. This will pass.</span></li><li><b>5.</b><span>Good children take the blue lozenge at school and put out their tongues to show it.</span></li></ol><p class="nodr">6. No dressing, no cup.</p></div></div>'''
ql=''.join(f'<p class="q">{hand(a,.3,.5)}</p><p class="a" style="margin-left:{m}in">{hand(b,.3,.5)}</p>' for (a,b),m in zip(qs,(.3,.25,.3,.2,.2,.3)))
right2=tx(*s,card+f'<div class="crewe" style="left:4.5in;top:.4in;width:3.14in"><p class="qh"><u>{hand("Reader&rsquo;s queries, with replies",.3,.5)}</u></p>{ql}</div><div class="crewe" style="left:1.1in;top:7.5in;width:3.1in"><p class="pass">{hand("Passed for press. First run, two million.",.3,.5)}</p></div>')
top2=''
left2+=note(1.05,9.62,4.4,'Stock cut, eel. Trimmed to stand for a worm. Never used.')
spread('dark',base2,left2,right2+top2)

# ---------------------------------------------------------------- 5-6 Petition, light. kraft
A=(.5,5.68,6.62,3.78,-.5);B=(7.92,.42,6.66,4.5,.6);C=(8.05,4.98,6.5,4.42,-.6)
kr=T_('fibre',.06)+T_('fleck',.1)+T_('tooth',.35,'soft-light')+T_('crumple',.6,'soft-light')
def kraft(s,**k): return sheet(*s,fill=k.pop('fill','#c39e72'),tex=kr,rim=.3,**k)
hx,hy=A[0]*100,A[1]*100
holes=''.join(f'<rect x="{x}" y="{y}" width="{w}" height="3.4" fill="#4a2f17"/>' for x,y,w in [(92,543,9),(112,548,9),(132,553,9),(152,558,9),(172,563,17),(214,548,5),(228,548,5),(243,543,9),(262,548,9),(281,553,9),(300,558,9),(319,563,17)])
St=(.74,5.86,3.0,.44,-1.5)
strip=sheet(*St,fill='#ded8c6',tex=P_(.3),ed=('cut',)*4,lift=(.004,.01,.015,.004),rim=.5,inner=f'<g transform="translate(-5 59)">{holes}</g>'+fold(188,585,188,650,.8))
base3=bd('salt2')+boardshadow(2.55,-1,4.9,7.2)+paint('organ.jpg',1599,2000,2.55,-.08,2000/6.3,extra='clip-path:inset(0 .087in 0 0);')+kraft(A,ed=('hacked','cut','torn','cut'),inner=fold(hx-10,hy+190,hx+680,hy+190,.6)+fold(hx+331,hy-10,hx+331,hy+400,.5))+kraft(C,fill='#bd976b',ed=('hacked','cut','cut','torn'),inner=fold(1130,480,1130,950,.6)+fold(790,720,1470,720,.5))+kraft(B,fill='#c6a277',ed=('cut','torn','hacked','cut'),inner=fold(780,265,1470,265,.6)+fold(1125,30,1125,515,.5))
left3=tx(*A,f'<div class="rusk" style="left:.26in;top:.68in;width:6.14in;transform:rotate(-.4deg)">{hand(t1,.45,.7)}</div>')+strip+cap(.5,.5,1.95,'Petition<br>of a<br>Licensed<br>Organ','Tobit Rusk, street organ, licence 209, to the Licensing Bench at Saffron Market. Fourteen years before the sale, with the war still on.')+note(.5,4.95,1.95,'Somebody at every window. Nobody paid.')
right3=tx(*B,f'<div class="rusk" style="left:.26in;top:.27in;width:6.14in;transform:rotate(-.5deg)">{hand(t2,.45,.7)}</div>')+tx(*C,f'<div class="rusk" style="left:.28in;top:.34in;width:4.72in;transform:rotate(-.6deg)">{hand(t3,.45,.7)}</div>')+tx(*C,f'<div class="bench" style="left:3.86in;top:1.72in;width:3.8in;height:.95in;transform:rotate(-90deg)">{hand(ref,.2,.4)}</div>')
spread('light',base3,left3,right3)

# ---------------------------------------------------------------- 7-8 Special Meeting, dark. minute-book leaves
A=(.5,1.4,6.55,3.12,-.45);B=(.6,4.58,6.5,4.92,.4);C=(7.98,.42,6.5,4.14,.6)
def minute(s,seed,**k):
    x,y,w,h,r=s;rl=random.Random(seed)
    rules=''.join(f'<path d="M{x*100} {y*100+49.6+i*21.67:.1f}H{(x+w)*100}" stroke="#5a7890" stroke-opacity=".32" stroke-width=".7"/>' for i in range(int((h*100-52)/21.67)))
    sew=''
    for t in(.12,.31,.5,.69,.88):
        cx,cy=x*100+13+rl.uniform(-.6,.6),y*100+h*100*t
        sew+=f'<path d="M{cx:.1f} {cy:.1f}l{-11-rl.random()*4:.1f} {rl.uniform(-2.2,2.2):.1f}" stroke="#3a2c1c" stroke-width=".9" stroke-opacity=".55"/><ellipse cx="{cx:.1f}" cy="{cy:.1f}" rx="1.5" ry="1.9" fill="#0e0906"/><path d="M{cx+.6:.1f} {cy+2.1:.1f}a2 2.4 0 0 0 1.6-2" stroke="#fff" stroke-opacity=".6" stroke-width=".6" fill="none"/>'
    return sheet(*s,fill='#d6d1c1',dark=True,rim=.55,ed=('cut','worn','worn','torn'),tex=T_('mottle',.05)+P_(.3),
      inner=rules+f'<path d="M{x*100+44} {y*100}V{(y+h)*100}" stroke="#93422f" stroke-opacity=".5" stroke-width=".9"/>'+foldshade(x*100,y*100,30,h*100,'l',.16)+sew,**k)
base4=bd('tar2')+paint('sexton.jpg',1599,2000,7.5,2.42,1599/7.5,mask='linear-gradient(to bottom,transparent .05in,#000 1.2in,#000 6.7in,transparent 7.35in)')+minute(B,2)+minute(A,1)+minute(C,3)
D=lambda s,t:tx(*s,f'<div class="dow" style="left:.58in;top:.29in;width:{s[2]-.95}in">{hand(t,.25,.4,.015)}</div>')
left4=cap(.55,.42,6.6,'Special Meeting, Sarn Cross','Lettice Dow, clerk to the vestry of Sarn Cross, for the parish record. Twelve years before the sale.')+D(A,m1)+D(B,m2)
right4=D(C,m3)
left4+=tx(*B,'<div class="cpt" style="left:3.3in;top:4.0in;width:2.8in;transform:rotate(-3.5deg)">CAPTURED PAPERS.<br>NO MILITARY INTEREST.</div>')
spread('dark',base4,left4,right4)

# ---------------------------------------------------------------- 9-10 Fish Book, light. one fish across the gutter, the open book under it
Cv=(.34,4.74,14.32,4.84,0);Lg=(.46,4.83,14.08,4.66,0);Nt=(10.95,8.4,3.4,1.26,-1.6)
lx,ly=Lg[0]*100,Lg[1]*100
r0=ly+63
rows=''.join(f'<path d="M{lx-5} {r0+i*19.17:.1f}H{lx+1415}" stroke="#4f7a6b" stroke-opacity=".24" stroke-width=".7"/>' for i in range(21))
V=lambda x,o=.55:f'<path d="M{x} {ly+44}V{ly+475}" stroke="#93422f" stroke-opacity="{o}" stroke-width=".9"/>'
lrul=f'<path d="M{lx-5} {ly+44}H{lx+1415}" stroke="#93422f" stroke-opacity=".55" stroke-width=".9"/>'+V(144)+V(534)+V(810)+V(1211)
hole=f'<circle cx="{lx+22}" cy="{ly+21}" r="7.5" fill="#120e0a"/><circle cx="{lx+22}" cy="{ly+21}" r="9" fill="none" stroke="#6d5a34" stroke-width="2.6"/><circle cx="{lx+22}" cy="{ly+21}" r="10.4" fill="none" stroke="#2a2013" stroke-opacity=".5" stroke-width=".6"/>'
spine=foldshade(716,ly-5,34,480,'r',.42)+foldshade(750,ly-5,34,480,'l',.34)+f'<path d="M750 {ly-5}V{ly+475}" stroke="#120c07" stroke-opacity=".75" stroke-width="1"/>'
FP=209;FXo,FYo=2.62,-.52
fpx=lambda px,py:(100*(FXo+px/FP),100*(FYo+py/FP))
ld='<path d="M926 66V238"/><path d="M1230 181L1099 222"/><path d="M1230 387L1083 377"/><path d="M553 58L512 74"/>'
leads=f'<g fill="none" stroke-linecap="round"><g stroke="#efeadd" stroke-width="2.6">{ld}</g><g stroke="#16110c" stroke-width="1">{ld}</g></g>'
base5=bd('salt3')+paint('@/board/shad_faded.jpg',2000,1333,FXo,FYo,FP,extra='mix-blend-mode:multiply;')+f'<svg class="fx" viewBox="0 0 1500 1000">{leads}</svg>'+sheet(*Cv,fill='#1d211d',tex=T_('tooth',.7,'soft-light'),ed=('worn',)*4,lift=(.03,.04,.06,.04),rim=.3)+sheet(*Lg,fill='#d3d2bd',tex=T_('mottle',.05)+P_(.3),ed=('worn',)*4,lift=(.005,.008,.012,.008),inner=rows+lrul+spine+hole)
def row(n,a,b,cls='',first=False):
    return f'<div class="row {cls}"><p class="dk k">{hand(("Watch " if first else "")+n,.4,.8,.02)}</p><p class="dk">{hand(a,.6,1.1,.04)}</p><p class="sl">{hand(b,.2,.4,.015)}</p></div>'
trL=''.join(row(n,a,b,'',i==0) for i,(n,a,b) in enumerate(fb[:4]));trR=''.join(row(n,a,b,'n') for n,a,b in fb[4:])
left5=cap(.5,.46,2.5,'Fish Book:<br>Sarn Cross<br>214','Nell Dunnock and T. Sallow, keepers, Boiler 61, Vey, to each other; they have never met. Eleven years before the sale, the week of the peace.')+tx(*Lg,f'<div class="fbh" style="left:.5in;top:.045in;width:6.4in">Working keeper enters the watch. Resting keeper enters the feed.<br>Fish are retired at ninety watches. Fish are numbered. <b>FISH ARE NOT NAMED.</b></div><div style="left:-.03in;top:.52in;width:6.9in">{trL}</div>')
slip=sheet(*Nt,fill='#ddd9ca',tex=P_(.3),ed=('torn','cut','cut','cut'),lift=(.02,.03,.055,.03),inner='')
right5=tx(*Lg,f'<div style="left:7.27in;top:.52in;width:6.7in">{trR}</div><div class="closed" style="left:7.42in;top:3.52in;width:2.8in;transform:rotate(-3deg)"><b>CLOSED AT WATCH 90<br>BY ORDER OF THE HOUSE.</b><span>To Gann, fishmonger, 3 coppers.<br>Pouches returned, 2.</span></div>')+slip+tx(*Nt,f'<div class="sl n" style="left:.18in;top:.15in;width:3.1in">{hand(note5,.2,.4,.015)}</div>')
labs=note(8.62,.36,1.7,'Cheek marks. Hers.')+note(12.35,1.62,1.8,'Holes, in a row, where eyes would be.')+note(12.35,3.72,1.9,'Pouches, two, clear. Counted.')
labl=note(5.58,.36,1.6,'Tail, eel.')
spread('light',base5,left5+labl,right5+labs)

# ---------------------------------------------------------------- 11-12 To Alter a Name, dark. registry form
Fm=(7.98,.34,6.56,9.12,.4);fx,fy=Fm[0]*100,Fm[1]*100
def box(x,y,w,h,sw=1.3): return f'<rect x="{fx+x*100:.1f}" y="{fy+y*100:.1f}" width="{w*100:.1f}" height="{h*100:.1f}" fill="none" stroke="#25282a" stroke-width="{sw}" stroke-opacity=".9"/>'
boxes=box(.3,.28,5.3,1.82,2)+box(.3,2.18,3.3,.55)+box(3.7,2.18,1.9,.55)+box(.3,2.83,5.3,1.035)+box(.3,6.95,5.3,1.0)
dots=''.join(f'<path d="M{fx+42} {fy+y}H{fx+548}" stroke="#25282a" stroke-width=".8" stroke-dasharray="1 2.6" stroke-opacity=".6"/>' for y in (319.5,340.3,361.1))
base6=bd('tar3')+paint('pantry.jpg',1599,2000,-.32,0,200,mask='linear-gradient(to right,#000 6.9in,transparent 7.8in)')+sheet(*Fm,fill='#c6c8c1',dark=True,rim=.55,tex=T_('fleck',.09)+P_(.28),ed=('cut','cut','cut','torn'),inner=boxes+dots+fold(780,fy+459,1470,fy+459,.6))
def child(t,x,y,size,ang):
    o=''
    for c,(dx,dy,a,sxx,syy) in zip(t,ang):
        o+=f'<i style="left:{x+dx:.2f}in;top:{y+dy:.2f}in;font-size:{size}pt;transform:rotate({a}deg) scale({sxx},{syy})">{c}</i>'
    return o
kid='<span>'+child('I',0,0,78,[(.42,.1,-3,1,1)])+'</span> <span>'+child('AM',0,0,78,[(1.05,.14,4,1.05,1.02),(1.85,.1,-3,1,1.04)])+'</span> <span>'+child('MAUD',0,0,164,[(.08,.6,-3,1.12,.98),(1.76,.54,3,1.16,1.04),(3.36,.62,-2,1.12,.96),(4.8,.54,4,1.16,1.02)])+'</span>'
form=f'''<div class="lab" style="left:.4in;top:.35in">OFFICE USE.</div>
<div class="grant" style="left:.63in;top:.5in;width:4.95in;transform:rotate(-1.8deg)"><b>GRANTED.</b><span>One person, one name, one cup.<br>The cup of Maud Abbs is void from midnight.<br>The cup of Kitty Abbs will follow in 28 days. Fee, 2 silver.</span></div>
<div class="lab" style="left:.38in;top:2.24in">Name now held:</div><div class="corin" style="left:.45in;top:2.42in;width:3.2in">{hand("Maud Abbs, aged seven, one cup",.3,.6)}</div>
<div class="lab" style="left:3.78in;top:2.24in">Name wanted:</div><div class="corin" style="left:4.0in;top:2.42in;width:1.6in">{hand("Kitty Abbs",.3,.6)}</div>
<div class="lab" style="left:.38in;top:2.89in">Reason (be brief):</div>
<div class="corin" style="left:.36in;top:3.03in;width:5.24in">{hand(c1,.3,.5)}</div>
<div class="corin side" style="left:2.95in;top:3.26in;width:6.3in;height:.68in;transform:rotate(-90deg)">{hand(c2,.3,.5)}</div>
<div class="lab" style="left:.34in;top:6.78in">Statement of the child (if over six):</div>
<div class="maud" style="left:0;top:6.62in;width:6.5in;height:2.4in">{kid}</div>'''
left6=cap(5.05,.55,2.2,'To Alter<br>a Name','Corin Abbs, reed tuner, to the Registry of Names, Vey. Four years before the sale.')
right6=tx(*Fm,form)
spread('dark',base6,left6,right6)

# ---------------------------------------------------------------- 13-14 evidence and the Twenty-Fourth Coupon, light
Lt=(7.95,.36,6.58,9.1,-.4)
def obj(k,x,y,ppi,rot):
    from PIL import Image
    w,h=Image.open(f'board/ev_{k}.jpg').size
    return f'<img class="obj" src="board/ev_{k}.jpg" alt="" style="left:{x}in;top:{y}in;width:{w/ppi:.3f}in;transform:rotate({rot}deg)">'
P=112
objs=obj('coupon',.2,2.05,P,-7)+obj('key',.02,5.7,P,20)+obj('tag',2.72,2.45,P,-12)+obj('spoon',5.0,1.7,P,-3)+obj('jar',3.08,5.55,P,0)
pin=lambda x,y:f'<circle cx="{x}" cy="{y}" r="4.2" fill="#8f4a1f" opacity=".28" filter="url(#b05)"/><circle cx="{x}" cy="{y}" r="1.5" fill="#160d07"/>'
lx0=Lt[0]*100
base7=bd('salt4')+objs+sheet(*Lt,fill='#e2dfd4',tex=T_('mottle',.03)+T_('tooth',.22,'soft-light')+T_('wave',.28,'soft-light'),ed=('cut','cut','deckle','cut'),inner=''.join(f'<path d="M{lx0-5+i*7.5} 25V965" stroke="#8d8061" stroke-opacity=".11" stroke-width=".7"/>' for i in range(92))+pin(lx0+42,72)+pin(lx0+58,71)+fold(lx0-10,342,1470,342,.45)+fold(lx0-10,650,1470,650,.45))
base7+='<div class="gate" style="left:10.12in;top:.5in;width:2.2in;height:1.06in"></div>'
left7=cap(.5,.46,6.3,'The Twenty-Fourth Coupon','Josiah Hebble, town clerk of Sarn Cross, to the Dry Loan Office in Vey. Eleven years before the sale, in the week the war ended.')+note(.62,5.1,1.9,'Coupon, clipped.')+note(.62,9.02,1.8,'Key. Still turns.')+note(2.85,5.5,2.2,'Fish tag, number rubbed off.')+note(5.62,8.98,1.75,'Spoon, from the headwater. Will not wash.')+note(3.4,9.32,2.3,'Jar, empty. Two coppers back.')
right7=tx(*Lt,f'<div class="hebble" style="left:.42in;top:1.24in;width:5.8in">{hand(h1,.35,.5,.02)}</div><div class="dom" style="left:.7in;top:8.4in;width:2.85in;transform:rotate(-5deg)">DOMESTIC. LESS DUTY.</div>')
spread('light',base7,left7,right7)
