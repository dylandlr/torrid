# tram tickets and enamel stop signs, on tar
from lib import *
K='#1a1512';OS,OI,OB='old-standard-tt','old-standard-tt-i','old-standard-tt-b';ZB='zilla-slab-b';LG='league-gothic';BS='big-shoulders-display-b'
R=random.Random(8);I=[]
def tick(n,W,H,bg,body,punch=(),stub=0):
    m=f'<mask id="k"><rect width="{W}" height="{H}" fill="#fff"/>'+''.join({'o':f'<circle cx="{x}" cy="{y}" r="7.5"/>','d':f'<path d="M{x} {y-9}l8 9 -8 9 -8 -9z"/>','h':f'<path d="M{x-8} {y+9}v-11l5 -8 3 5 6 -2 3 6 -2 4v6z"/>'}[s] for s,x,y in punch)
    if stub: m+=''.join(f'<circle cx="{stub}" cy="{q}" r="1.7"/>' for q in range(4,H,8))
    sheet(n,W,H,f'<svg width="{W}" height="{H}">{m}</mask><g mask="url(#k)"><rect width="{W}" height="{H}" fill="{bg}"/>{body}</g></svg>',scale=4)
def bars(W,y,c): return f'<path d="M12 {y}H{W-12}" stroke="{c}" stroke-width="1.2"/>'
# day, 1 copper
W,H=190,330;b=f'<rect x="10" y="10" width="{W-20}" height="{H-20}" fill="none" stroke="{K}" stroke-width="1.4"/>'+T(95,38,'STEAM OFFICE TRAMS',OB,12.5,K,'middle',.6)+T(95,150,'1',"rozha-one",130,'#8c2a20','middle')+T(95,176,'COPPER',OB,18,K,'middle',2)+bars(W,190,K)
st=['Net Wharf','Saffron Mkt','City Hall','Bell Street','Kettle Mile','Glass Hill','Old Chimes']
b+=''.join(T(22,208+i*15.5,s,OS,13,K)+T(168,208+i*15.5,str(i+1),OS,13,K,'end') for i,s in enumerate(st))
tick('t1',W,H,'#d9c79d',b,[('d',140,250)])
# night, 2 coppers
b=f'<rect x="10" y="10" width="{W-20}" height="{H-20}" fill="none" stroke="#d9d2bb" stroke-width="1.4"/>'+T(95,42,'NIGHT CAR',OB,21,'#e2dcc6','middle',1.5)+f'<circle cx="95" cy="112" r="46" fill="#e2dcc6"/><circle cx="112" cy="104" r="42" fill="#243a52"/>'+T(80,130,'2','rozha-one',52,'#243a52','middle')+T(95,188,'COPPERS',OB,17,'#e2dcc6','middle',2)
b+=L(95,218,['Last car 12.40.','First bell, ten past five.','If you wake at the depot','you have been charged','for the depot.'],OI,14,17,'#e2dcc6','middle')
tick('t2',W,H,'#243a52',b,[('o',40,60)])
# wall tram, tall
W,H=170,430;b=f'<rect x="9" y="9" width="{W-18}" height="{H-18}" fill="none" stroke="{K}" stroke-width="1.4"/>'+T(85,38,'THE WALL TRAM',OB,16.5,K,'middle')+T(85,57,'seventy metres, upright',OI,13,K,'middle')
b+=f'<rect x="96" y="70" width="52" height="250" fill="#6d4a2c"/>'+''.join(f'<path d="M96 {70+i*10}h52M{96+(i%2)*13+8} {70+i*10}v10m20 -10v10" stroke="#e3b04a" stroke-width=".8"/>' for i in range(25))+f'<path d="M92 70V320" stroke="{K}" stroke-width="3"/>'+''.join(f'<path d="M88 {74+i*7}h5" stroke="{K}" stroke-width="2"/>' for i in range(35))
b+=f'<g transform="translate(86 176) rotate(-90)"><rect x="-32" y="-34" width="64" height="30" rx="4" fill="#8c2a20"/>'+''.join(f'<rect x="{-26+i*14}" y="-29" width="10" height="12" fill="#f0dda6"/>' for i in range(4))+f'<circle cx="-18" cy="-2" r="6" fill="{K}"/><circle cx="18" cy="-2" r="6" fill="{K}"/></g>'
b+=T(28,100,'UP',LG,40,K)+T(28,300,'DOWN',LG,0,K)+L(85,346,['Sit still when it stops.','It is admiring the view.'],OI,13.5,16,K,'middle')+T(85,398,'1c. by day, 2c. by night',OB,12.5,K,'middle')
tick('t3',W,H,'#e3b04a',b,[('o',46,140)],0)
# funeral return
W,H=330,180;b=f'<rect x="10" y="10" width="{W-20}" height="{H-20}" fill="none" stroke="#e7e0cf" stroke-width="3"/><path d="M225 14V166" stroke="#e7e0cf" stroke-width="1" stroke-dasharray="4 3"/>'+T(118,46,'FUNERAL PARTIES',OB,17,'#e7e0cf','middle',1)+T(118,96,'SINGLE',LG,50,'#e7e0cf','middle',3)+L(118,121,['The deceased travels free','if carried upright.'],OI,15,18,'#e7e0cf','middle')+T(272,80,'RETURN',LG,30,'#e7e0cf','middle',1)+L(272,104,['mourners','only'],OI,15,17,'#e7e0cf','middle')
tick('t4',W,H,'#1d1a19',b,[('o',300,38)])
# standing
W,H=250,140;b=T(125,56,'STANDING',LG,54,'#f0e6cc','middle',2,w=214)+L(125,82,['No seat was promised.','One was available. This is a record of that.'],OI,12.2,16,'#f0e6cc','middle')+T(125,124,'1c.   No 40718',OB,14,'#f0e6cc','middle')
tick('t5',W,H,'#9a3a25',b,[('h',30,116)])
# dryhand errand pass
W,H=250,170;b=f'<rect x="9" y="9" width="{W-18}" height="{H-18}" fill="none" stroke="#1f4a41" stroke-width="2"/>'+T(125,42,'DRYHAND, ON ERRAND',ZB,17,'#1f4a41','middle')+bars(W,54,'#1f4a41')+L(20,76,['Owner','Wound at','Steps left'],OS,14.5,24,K)+T(96,76,'Crewe &amp; Daughter','cutive-mono',14.5,'#22201c')+T(96,100,'6.05','cutive-mono',14.5,'#22201c')+T(96,124,'5,200','cutive-mono',14.5,'#22201c')+T(125,152,'If it stops, do not sit on it.',OI,14,K,'middle')
tick('t6',W,H,'#cfd8c6',b,[('o',226,30),('o',206,30),('o',186,30)] and [('o',224,76)])
# season, child
W,H=230,150;b=f'<rect width="{W}" height="42" fill="#2f6f86"/>'+T(115,30,'CHILD',LG,32,'#efe6cf','middle',5)+L(115,68,['under the brass line on the pole.','Bent knees will be straightened.'],OI,14,18,K,'middle')+T(115,128,'HALF A COPPER',OB,16,K,'middle',1)
tick('t7',W,H,'#efe0b4',b,[('d',26,122)])
# transfer
W,H=150,300;b=T(75,34,'CHANGE HERE',OB,15,K,'middle')+bars(W,44,K)
for i in range(12):
    a=math.radians(i*30-90);b+=T(75+48*math.cos(a),110+48*math.sin(a)+5,str(i or 12),OB,15,K,'middle')
b+=f'<circle cx="75" cy="110" r="62" fill="none" stroke="{K}" stroke-width="1.2"/><path d="M75 110V72" stroke="{K}" stroke-width="2"/>'+L(75,200,['Good for one hour','by the great clock.','The clock has stopped.','See an inspector.'],OI,13.5,18,'#8c2a20','middle')+T(75,284,'T 9116',OB,13,K,'middle')
tick('t8',W,H,'#dfe0d6',b,[('d',118,144)])
# enamel stop signs
def sign(n,W,H,bg,fg,main,sub,shape='r',f=LG,s=80,chips=9,arrow=0):
    d={'r':f'<rect x="3" y="3" width="{W-6}" height="{H-6}" rx="9"','c':f'<circle cx="{W/2}" cy="{H/2}" r="{W/2-3}"'}[shape];i={'r':f'<rect x="13" y="13" width="{W-26}" height="{H-26}" rx="5"','c':f'<circle cx="{W/2}" cy="{H/2}" r="{W/2-14}"'}[shape]
    b=f'<defs><clipPath id="s">{d}/></clipPath><radialGradient id="g" cx=".3" cy=".15" r="1.1"><stop offset="0" stop-color="#fff" stop-opacity=".30"/><stop offset=".4" stop-color="#fff" stop-opacity=".04"/><stop offset="1" stop-color="#000" stop-opacity=".34"/></radialGradient><filter id="ru" x="-20%" y="-20%" width="140%" height="140%"><feTurbulence type="fractalNoise" baseFrequency=".09" numOctaves="3" seed="{len(n)+chips}"/><feDisplacementMap in="SourceGraphic" scale="15"/></filter></defs>{d} fill="{bg}"/>{i} fill="none" stroke="{fg}" stroke-width="4"/>'
    b+=T(W/2,H/2+(s*.36 if not sub else s*.24),main,f,s,fg,'middle',2,w=(W*.74 if shape=='r' else W*.7))+(T(W/2,H/2+s*.24+30,sub,ZB,19,fg,'middle') if sub else '')
    rr=random.Random(n);g='';H2=[(24,H/2),(W-24,H/2)] if shape=='r' else [(W/2,26),(W/2,H-26)]
    for hx,hy in H2: g+=f'<circle cx="{hx}" cy="{hy}" r="15" fill="#5a2c18"/><circle cx="{hx+3}" cy="{hy+4}" r="11" fill="#2a1a12"/>'
    for _ in range(chips):
        if shape=='r': x,y=rr.choice([(rr.uniform(0,W),rr.choice([3,H-3])),(rr.choice([3,W-3]),rr.uniform(0,H))])
        else: a=rr.uniform(0,6.28);x,y=W/2+(W/2-4)*math.cos(a),H/2+(W/2-4)*math.sin(a)
        q=rr.uniform(6,17);g+=f'<ellipse cx="{x:.0f}" cy="{y:.0f}" rx="{q*1.35:.0f}" ry="{q:.0f}" fill="#6b3418"/><ellipse cx="{x+1:.0f}" cy="{y+1:.0f}" rx="{q*.95:.0f}" ry="{q*.7:.0f}" fill="#241711"/>'
    b+=f'<g clip-path="url(#s)"><g filter="url(#ru)">{g}</g>'+''.join(f'<path d="M{hx} {hy+12}q{rr.uniform(-3,3):.1f} 26 {rr.uniform(-2,2):.1f} {rr.uniform(34,60):.0f}" stroke="#6b3418" stroke-width="5" opacity=".32" fill="none"/>' for hx,hy in H2)+f'{d} fill="url(#g)"/></g>'+''.join(f'<circle cx="{hx}" cy="{hy}" r="6.5" fill="#8d8677"/><path d="M{hx-4} {hy+3}l8 -6" stroke="#2a2620" stroke-width="1.8"/>' for hx,hy in H2)
    sheet(n,W,H,f'<svg width="{W}" height="{H}">{b}</svg>')
sign('s1',560,200,'#1c3f66','#f1ead6','BELL STREET','for the great clock and the Exchange',s=88)
sign('s2',300,300,'#a52f22','#f3e9d0','STOP','and be counted','c',s=100,chips=12)
sign('s3',470,165,'#1f4a41','#efe7cf','NET WHARF','at low water',s=72,chips=12)
sign('s4',330,210,'#e8dfc6','#1b1714','TEN RINGS','leave your boots on',s=66,chips=14)
sign('s5',400,150,'#d79a2b','#1b1714','WET PAVING','',s=74,chips=9)
render()
o=lambda **k:dict(k)
lay('tickets','tar3',[('s1',3.55,1.65,5.6,-.6,o(paper=.006)),('s2',6.05,4.3,2.55,2,o(paper=.006)),('s3',11.35,8.55,4.9,.5,o(paper=.006)),('s4',9.95,1.75,3.5,1.2,o(paper=.006)),('s5',2.75,8.75,3.9,-1.3,o(paper=.006)),
 ('t1',1.55,4.75,1.9,-4,o(gap=2.6)),('t2',3.75,4.95,1.95,3,o(gap=2.5)),('t3',13.45,2.75,1.8,2.5,o(gap=2.6)),('t4',5.6,7.45,3.2,-2.5,o(gap=2.5)),('t5',9.45,4.05,2.55,-3,o(gap=2.5)),('t6',11.95,5.75,2.7,2,o(gap=2.7)),('t7',9.1,6.15,2.4,3.5,o(gap=2.6)),('t8',13.95,6.95,1.45,-3,o(gap=2.7))])
