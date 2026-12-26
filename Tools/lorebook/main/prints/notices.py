# the "moved to safety" notice and the family's form; the sale catalogue
from lib import *
K='#191512';OS,OI,OB='old-standard-tt','old-standard-tt-i','old-standard-tt-b';ZB,Z='zilla-slab-b','zilla-slab';LG='league-gothic';HD='gochi-hand';BL='#23406b'
R=random.Random(3)
# ---- notice, 6.3 x 8.9
W,H=640,890;b=f'<rect width="{W}" height="{H}" fill="#dfe4dc"/><rect x="24" y="24" width="{W-48}" height="{H-48}" fill="none" stroke="#2c5a50" stroke-width="7"/>'
G2='#1f4a41'
b+=T(320,82,'RELIEF OFFICE, NET WHARF',ZB,21,G2,'middle',2.5)+f'<path d="M60 100H580" stroke="{G2}" stroke-width="2"/>'
b+=T(320,222,'MOVED',LG,150,G2,'middle',w=520)+T(320,290,'TO','old-standard-tt-i',52,G2,'middle')+T(320,424,'SAFETY',LG,150,G2,'middle',w=520)
b+=f'<path d="M60 452H580" stroke="{G2}" stroke-width="2"/>'
b+=L(320,492,['One seat to a household.','New houses inland, by the wall. No stairs.'],ZB,24,32,K,'middle')
b+=L(320,566,['The household chooses who goes. If it can’t agree by six,','the Office will choose. The rest should wait with relations.','A letter will come.'],OS,20,27,K,'middle')
b+=f'<rect x="60" y="654" width="520" height="130" fill="{G2}"/>'+L(84,690,['BRING','one cup, with your name on it','LEAVE','blankets, lamps, kettles, keys'],ZB,19,26,'#e8ebe2')
b+=T(320,824,'Carts at five in the morning. Please have the children quiet.',OI,20,K,'middle')
b+=T(320,851,'By order of the President',OI,17,K,'middle')
sheet('safety1',W,H,f'<svg width="{W}" height="{H}">{b}</svg>')
# ---- form filled in, 6.2 x 7.6
W,H=620,760;b=f'<rect width="{W}" height="{H}" fill="#d9d2bd"/>'+T(44,58,'Form of Household Choice',OB,30,K)+T(576,58,'R.O. 12',Z,15,K,'end')+f'<path d="M44 72H576" stroke="{K}" stroke-width="1.4"/>'
hand=lambda x,y,t,s=27,r=0,c=BL: T(x,y,t,HD,s,c,ex=f'transform="rotate({r} {x} {y})"')
def field(y,l,v,x=230,r=-.6): return T(44,y,l,OS,18,K)+f'<path d="M{x-8} {y+5}H576" stroke="{K}" stroke-width=".7" stroke-dasharray="1.5 3"/>'+hand(x,y-1,v,27,r)
b+=field(112,'Street and house','Hawser St, 9, top')+field(150,'Number in household','six. five with papers',r=.4)+field(188,'Seat to be taken by','')
b+=hand(230,186,'Nan',27,-1)+f'<path d="M226 177l54 -4M228 184l50 -3" stroke="{BL}" stroke-width="2.2"/>'+hand(300,187,'Peter',27,.5)+f'<path d="M296 181l70 -3" stroke="{BL}" stroke-width="2.2"/>'+hand(385,186,'Nan',30,-1)
b+=T(44,238,'Reason for choice (tick one)',OS,18,K)
for i,(t,v) in enumerate([('Eldest',0),('Youngest',0),('In poor health',0),('Volunteered',1),('Drawn by lot',0),('Eats most',0)]):
    x=44+(i%2)*270;y=272+(i//2)*34;b+=f'<rect x="{x}" y="{y-14}" width="16" height="16" fill="none" stroke="{K}" stroke-width="1.2"/>'+T(x+26,y,t,OS,18,K)
    if v: b+=f'<path d="M{x+2} {y-6}l6 9 14 -24" fill="none" stroke="{BL}" stroke-width="2.6"/>'
b+=T(44,392,'Does the person cough?',OS,18,K)+hand(252,391,'no. she used to',27,-.5)+f'<path d="M244 397H576" stroke="{K}" stroke-width=".7" stroke-dasharray="1.5 3"/>'
b+=T(44,430,'Anything the person cannot do without',OS,18,K)
for i,t in enumerate(['her own pillow. she wont say so','she is deaf on the left so sit her on the right','she thinks it is only for the week']): b+=f'<path d="M44 {466+i*34}H576" stroke="{K}" stroke-width=".7" stroke-dasharray="1.5 3"/>'+hand(48,461+i*34,t,26,R.uniform(-.5,.4))
b+=T(44,576,'Signed for the household',OS,18,K)+hand(260,574,'D. Mercer',30,-2)+f'<path d="M252 581H576" stroke="{K}" stroke-width=".7" stroke-dasharray="1.5 3"/>'
b+=f'<rect x="44" y="606" width="532" height="112" fill="none" stroke="{K}" stroke-width="1"/>'+T(56,628,'Office use',OI,16,K)
b+=f'<g transform="rotate(-3 400 672)" opacity=".78">'+f'<rect x="250" y="636" width="306" height="62" fill="none" stroke="#7b1f1a" stroke-width="4"/>'+T(403,682,'COUGHED','big-shoulders-stencil-display-b',44,'#7b1f1a','middle',3)+'</g>'+hand(62,668,'take her',29,-2,'#2b2320')+hand(62,700,'first cart',29,1,'#2b2320')
sheet('safety2',W,H,f'<svg width="{W}" height="{H}">{b}</svg>')
# ---- catalogue cover 5.9 x 8.6, buff card
W,H=600,870;cr='#7a231c';b=f'<rect width="{W}" height="{H}" fill="#cdb489"/><rect x="26" y="26" width="{W-52}" height="{H-52}" fill="none" stroke="{cr}" stroke-width="3"/><rect x="34" y="34" width="{W-68}" height="{H-68}" fill="none" stroke="{cr}" stroke-width="1"/>'
b+=T(300,92,'THE EXCHANGE, VEY',OB,25,K,'middle',4)+T(300,122,'Sale by weight, on the great beam',OI,20,K,'middle')
# engraving: beam scale, pans level, one with coin stacks; under it a tank with a float
def coins(cx,y,n,w,h): 
    o=''
    for k in range(n): o+=f'<path d="M{cx-w} {y-k*h}q{w} {h*.9} {w*2} 0v{-h*.72}q{-w} {h*.9} {-w*2} 0z" fill="#cdb489" stroke="{K}" stroke-width="1.1"/>'
    return o+f'<ellipse cx="{cx}" cy="{y-n*h+h*.28}" rx="{w}" ry="{h*.45}" fill="#e2cfa6" stroke="{K}" stroke-width="1.1"/>'
e=f'<g stroke="{K}" fill="none" stroke-width="2">'
e+=f'<path d="M294 200h12l8 250h-28z" fill="{K}"/><circle cx="300" cy="196" r="13" fill="{cr}"/><path d="M96 204Q300 178 504 204L504 210Q300 190 96 210Z" fill="{K}"/>'
for cx in(100,500): e+=f'<path d="M{cx} 208L{cx-66} 352M{cx} 208L{cx+66} 352M{cx} 208L{cx} 348" stroke-width="1.3"/><path d="M{cx-74} 352h148q-14 34 -74 34t-74 -34z" fill="{K}"/>'
e+='</g>'+coins(74,350,7,19,8)+coins(114,350,10,19,8)+coins(462,350,14,13,6)+coins(492,350,17,13,6)+coins(522,350,15,13,6)+coins(547,350,9,12,6)
e+=f'<path d="M238 450h124l16 26h-156z" fill="{K}"/>'
for i in range(26): e+=f'<path d="M{222+i*6.2:.0f} 482l-4 10" stroke="{K}" stroke-width="1"/>'
b+=e+T(300,416,'SILVER',OB,0,K)+T(100,412,'silver',OI,18,K,'middle')+T(500,412,'copper',OI,18,K,'middle')
b+=T(300,572,'ONE RAIN','rozha-one',92,cr,'middle',w=500)+T(300,616,'entire, with its seed and stock',OI,33,K,'middle')
b+=f'<path d="M210 642H390" stroke="{K}" stroke-width="1.4"/>'+L(300,676,['10,000 tons, sweet, undosed, in one lot.','The last to fall on Vey, and saved the same day.'],OS,21,28,K,'middle')
b+=L(300,752,['To be weighed three days and sold on the fourth,','at noon, whatever the sky is doing.'],OI,20,26,K,'middle')+T(300,818,'Catalogue, 2 coppers. Not returnable if it rains.',OS,17,K,'middle')
sheet('cat1',W,H,f'<svg width="{W}" height="{H}">{b}</svg>')
# ---- open page 5.9 x 8.6
b=f'<rect width="{W}" height="{H}" fill="#e6dec9"/>'+T(48,70,'LOT 1, AND ONLY',OB,24,K,sp=2)+T(552,70,'3',OS,20,K,'end')+f'<path d="M48 84H552" stroke="{K}" stroke-width="1.6"/>'
y=118
def row(a,t,n=1):
    global b,y
    b+=T(48,y,a,OI,19,cr)+L(196,y,t,OS,19,25,K);y+=25*len(t)+13
row('Description',['Rain water, fallen seventeen years ago','on roofs in the Bell Street district,','gathered in one afternoon.'])
row('Quantity',['10,000 tons by the float. The Exchange','sells the reading and does not','warrant the water.'])
row('Condition',['Clear. Tastes faintly of pears.','Contains no bluestone.'])
row('With the lot',['Its seed.','Its stock, numbering forty-three, with','treads, bunks, one awning and one boat.'])
row('Not included',['Kerbstones, bells, and other matter','found on the floor of the basin.'])
row('Trial',['One hour, at the covering of the sun,','over a district the seller will choose.','Bidders may watch from the steps.'])
row('Ties',['“When two claim the wet, the last hand','upon it shall say where it goes.”'])
b+=f'<path d="M48 {y-4}H552" stroke="{K}" stroke-width=".8"/>'+T(48,y+22,'Umbrellas may be left at the door.',OI,19,K)
pn='#4a4a4c';h2=lambda x,yy,t,r=0,s=30:T(x,yy,t,'reenie-beanie',s,pn,ex=f'transform="rotate({r} {x} {yy})"')
b+=f'<path d="M196 361q130 -22 300 -4q34 20 -20 30q-140 12 -276 0q-34 -14 6 -28" fill="none" stroke="{pn}" stroke-width="2"/>'+h2(300,343,'stock of WHAT',-3,34)+h2(48,y+72,'asked twice. told it is an old form',-1.5,34)+f'<path d="M296 446h62" stroke="{pn}" stroke-width="1.8" transform="translate(0 4)"/>'+h2(478,474,'bells?',-3,32)
sheet('cat2',W,H,f'<svg width="{W}" height="{H}">{b}</svg>')
render()
lay('safety','salt2',[('safety1',3.75,5,6.35,0,dict(gap=2.7,fold=(('h',.5),))),('safety2',11.3,5.1,6.1,.8,dict(fold=(('v',.5),('h',.5))))])
lay('catalogue','tar1',[('cat1',3.75,5,6.0,-.5,dict(gap=2.7)),('cat2',11.25,5,6.0,.4,dict(fold=(('v',.03),)))])
