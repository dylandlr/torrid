# four pages of the weekly list called Refusals, and two grants
from lib import *
K='#1c1a22';OS,OI,OB='old-standard-tt','old-standard-tt-i','old-standard-tt-b'
R=random.Random(4)
def P(d,w=1.6,f='none',c=K,ex=''): return f'<path d="{d}" fill="{f}" stroke="{c}" stroke-width="{w}" stroke-linejoin="round" stroke-linecap="round" {ex}/>'
def C(x,y,r,w=1.6,f='none'): return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{f}" stroke="{K}" stroke-width="{w}"/>'
def E(x,y,rx,ry,w=1.6,f='none'): return f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" fill="{f}" stroke="{K}" stroke-width="{w}"/>'
n_=[0]
def hat(d,ang=45,gap=4,w=.7):
    n_[0]+=1;i=f'h{n_[0]}'
    return f'<pattern id="{i}" width="{gap}" height="{gap}" patternUnits="userSpaceOnUse" patternTransform="rotate({ang})"><path d="M0 0V{gap}" stroke="{K}" stroke-width="{w*2}"/></pattern><path d="{d}" fill="url(#{i})"/>'
def cyl(x,y,w,h,s=0): # shaded upright cylinder
    o=P(f'M{x} {y}h{w}v{h}h{-w}z',1.6,'#efe8d6')
    for i in range(9):
        t=1-(i/9)**2*.0-i/9;o+=P(f'M{x+w-w*.42*(i/9)**1.4-1} {y+2}V{y+h-2}',.7)
    return o
def ref(l,x,y,tx,ty): return P(f'M{x} {y}Q{(x+tx)/2+6} {(y+ty)/2-8} {tx} {ty}',.8)+T(x+(-5 if tx>x else 5),y+5,l,OI,17,K,'end' if tx>x else 'start')
def gear(x,y,r,n,t=5,hole=6,spokes=0):
    p=[]
    for i in range(n):
        a=2*math.pi*i/n;q=math.pi/n
        for da,rr in((-q*.55,r),(-q*.3,r+t),(q*.3,r+t),(q*.55,r)): p.append((x+rr*math.cos(a+da),y+rr*math.sin(a+da)))
    o=P(pth(p,1),1.4,'#efe8d6')+C(x,y,r-t,.8)+C(x,y,hole)
    for i in range(spokes):
        a=2*math.pi*i/spokes+.3;o+=P(f'M{x+hole*math.cos(a):.1f} {y+hole*math.sin(a):.1f}L{x+(r-t)*math.cos(a):.1f} {y+(r-t)*math.sin(a):.1f}',2.4)
    return o
def spring(x,y,w,h,n): return P('M'+' '.join(f'{x+(w if i%2 else 0)} {y+h*i/n:.1f}' for i in range(n+1)),1.8)
W,H=590,860
def page(n,no,title,who,verdict,why,fig,notes,seal=False,mark=''):
    col='#9c2a1d' if verdict=='REFUSED' else '#25543f'
    b=T(40,48,'THE PATENT ROOM',OB,15,K,'start',2)+T(W-40,48,f'Sheet {no}',OI,16,K,'end')+f'<path d="M40 60H{W-40}M40 63.5H{W-40}" stroke="{K}" stroke-width="1"/>'
    b+=T(W/2,96,title,OB,25,K,'middle')+T(W/2,120,who,OI,17,K,'middle')+fig
    b+=f'<path d="M40 712H{W-40}" stroke="{K}" stroke-width="1"/>'+L(40,736,notes,OS,15.6,20)
    b+=f'<g transform="translate(445 772) rotate(-7)" opacity=".86"><rect x="-108" y="-38" width="216" height="76" rx="5" fill="none" stroke="{col}" stroke-width="4"/>'+T(0,5,verdict,'league-gothic',45,col,'middle',3)+T(0,27,why,'zilla-slab-b',12.5,col,'middle')+'</g>'
    if seal: b+=''.join(f'<path d="M{95+30*math.cos(a/20*6.283):.1f} {800+30*math.sin(a/20*6.283):.1f}" />' for a in range(0))
    sheet(n,W,H,f'<svg width="{W}" height="{H}"><rect width="{W}" height="{H}" fill="#ece3cd"/>{b}{mark}</svg>')
# 1 the wooden leg that pays out line: knee of a wooden leg (refused)
f=''
f+=P('M150 160q-14 70 6 140h108q18 -70 4 -140',1.8,'#efe8d6')+hat('M222 160q20 70 6 140h36q18 -70 4 -140z',80,4.2)            # thigh socket
f+=''.join(P(f'M{150+(1 if y<230 else 0)} {y}H268',5,c='#5d5a5e') for y in(186,268))+P('M196 178h18v16h-18zM196 260h18v16h-18z',1.4,'#efe8d6')
f+=P('M172 300h76v22h-76z',1.6,'#efe8d6')
f+=gear(210,352,30,18,5,7,5)+gear(258,378,15,10,5,4)
f+=P('M166 322L186 398M254 322L234 398',3)
f+=cyl(188,398,44,196)+P('M196 594h28l-4 28h-20z',1.6,'#efe8d6')+P('M176 622h72q10 0 10 12h-94q0 -12 12 -12z',1.6,'#c9bfa6')
f+=spring(204,440,12,88,12)
f+=ref('a',120,222,152,232)+ref('b',306,316,247,342)+ref('c',306,396,273,382)+ref('d',138,470,204,478)+ref('e',138,640,166,630)
# right: the bend, dotted, and the enlarged catch
f+=f'<g transform="translate(424 170)">'+P('M-34 0h68v104h-68z',1.6,'#efe8d6')+hat('M10 0h24v104h-24z',80)+gear(0,128,20,14,4,5)+f'<g transform="rotate(-58 0 128)">'+cyl(-14,146,28,120)+P('M-20 266h40v10h-40z',1.6,'#c9bfa6')+'</g>'+P('M0 150V282',1,ex='stroke-dasharray="5 5"')+P('M14 270A142 142 0 0 0 96 232',1.2,ex='stroke-dasharray="2 4"')+'</g>'
f+=T(430,470,'Fig. 2',OB,14,K,'middle')+T(430,488,'sitting down',OI,15.5,K,'middle')+T(210,668,'Fig. 1',OB,14,K,'middle')+T(210,686,'standing on it',OI,15.5,K,'middle')
f+=L(340,528,['<tspan font-style="italic">a</tspan>  socket, padded','b  knee wheel, 18 teeth','c  catch: lets go when','     the heel is lifted','d  spring','e  shoe'],OS,14.6,19)
page('pa1','114','A Knee for a Wooden Leg','A. Rusk, joiner, two legs of his own',"REFUSED",'IT WORKS',f,['Weight on the heel locks it. A lifted heel','frees it. Tried by eleven men on stairs.','Cost in tin and ash: 7 silver.'],mark='')
# 2 kitchen still
f=P('M70 640H520',2)+hat('M70 640H520v12H70z',45,6)
f+=P('M112 520h170v120h-170z',1.8,'#efe8d6')+hat('M236 520h46v120h-46z',80)+P('M136 574h72v44h-72z',1.8,'#2a262c')+''.join(P(f'M{144+i*12} 574v44',2,c='#efe8d6') for i in range(6))
f+=P('M124 420h146v92q0 8 -10 8h-126q-10 0 -10 -8z',1.8,'#efe8d6')+hat('M222 420h48v92q0 8 -10 8h-46z',80,4.2)+P('M270 440h64v11h-64z',1.6,'#efe8d6')
f+=P('M116 420q0 -10 8 -12q72 -26 146 0q8 2 8 12z',1.8,'#efe8d6')
f+=P('M186 396V320Q186 262 246 262H372Q424 262 424 316V348',13)+P('M186 396V320Q186 262 246 262H372Q424 262 424 316V348',9.6,c='#efe8d6')
f+=P('M340 368L506 348l3 13L343 381z',1.8,'#d9d0ba')+P('M352 452v-74M498 452v-96',2)+P('M350 381q-3 9 0 12q4 -3 0 -12z',1.2,K)+P('M349 410q-3 9 0 12q4 -3 0 -12z',1.2,K)
f+=P('M322 520h58l-5 120h-48z',1.8,'#efe8d6')+hat('M358 520h22l-5 120h-14z',80)+E(351,520,29,6,1.6,'#d9d0ba')+P('M380 540q26 4 22 34q-3 24 -25 26',2.4)
f+=P('M352 452H498',2)
f+=P('M132 505h130v12h-130z',1,'#6d86a5')
f+=ref('a',76,602,136,596)+ref('b',84,456,126,462)+ref('c',90,398,130,406)+ref('d',300,226,300,256)+ref('e',540,388,502,354)+ref('f',428,618,374,606)+ref('g',84,510,134,511)
f+=L(100,160,['a  stove','b  any pan','c  its own lid, holed'],OS,15,20)+L(262,160,['d  pipe','e  a cold tin plate','f  a cup, clean'],OS,15,20)+L(414,160,['g  what stays','    in the pan'],OS,15,20)+T(295,690,'The only illustration.',OI,15.5,K,'middle')
page('pa2','209','Pan Lid with a Bent Pipe','Joan Pickard, washerwoman, Tallow Steps',"REFUSED",'IT WORKS',f,['Boils tap water. The blue stays in the pan.','What drips in the cup is water.','Cost: one lid, one pipe, 3 coppers of coke.'],
 mark=f'<g transform="translate(295 430) rotate(-24)" opacity=".9"><rect x="-245" y="-42" width="490" height="84" fill="none" stroke="#1f3f8c" stroke-width="5"/>'+T(0,8,'WITHDRAWN 6 P.M.','league-gothic',56,'#1f3f8c','middle',2)+T(0,32,'FIRE RISK. POSSESSION, NINE DAYS.','zilla-slab-b',17,'#1f3f8c','middle',1)+'</g>')
# 3 rain machine (granted)
f=P('M60 652H530',2)+hat('M60 652H530v10H60z',45,6)
f+=P('M150 652l40 -150h210l40 150',2.4)+P('M172 570H418M190 502L430 652M400 502L160 652',1.8)
f+=P('M180 470h230v32h-230z',1.8,'#efe8d6')+hat('M180 486h230v16h-230z',45,5)
for i,(x,h) in enumerate([(212,150),(258,190),(304,220),(350,170),(388,130)]):
    f+=P(f'M{x-8} 470V{470-h}h16V470z',1.6,'#efe8d6')+hat(f'M{x+1} 470V{470-h}h7V470z',80,3.5)+P(f'M{x-8} {470-h}q-22 -8 -28 -30h72q-6 22 -28 30z',1.6,'#efe8d6')+hat(f'M{x+4} {470-h}q16 -8 32 -30h-24z',80,4)
f+=gear(136,520,42,22,6,8,6)+gear(208,540,20,12,5,5)+P('M136 520L92 476M92 476h-20',4)+C(70,476,5,1.6,K)
f+=P('M470 652V400',3)+P('M448 400h44l-6 -22h-32z',1.8,'#efe8d6')+P('M470 378v-26M470 352q26 -10 40 6',2)+E(470,392,0,0)
f+=P('M432 520q30 -20 60 0v44q-30 14 -60 0z',1.8,'#efe8d6')+''.join(P(f'M{440+i*9} 530v26',1) for i in range(6))
for i in range(26):
    x=R.uniform(110,500);y=R.uniform(200,262);f+=P(f'M{x:.0f} {y:.0f}l-4 12',1,ex='stroke-dasharray="3 3"')
f+=ref('a',60,520,96,522)+ref('b',250,560,226,546)+ref('c',160,250,190,292)+ref('d',540,470,490,528)+ref('e',540,350,508,358)
f+=L(82,160,['a  crank, for four men','b  small wheel, turns large wheel'],OS,14.6,19)+L(330,160,['c  horns, to speak to the sky','d  bag of wet sand','e  hook, for hat'],OS,14.6,19)
page('pa3','31','Engine for the Raising of Rain','Col. E. Thripp, retired, his ninth',"GRANTED",'PASSED THE SAME DAY',f,['Blows a chord at any cloud within reach.','No cloud has been within reach.','Nobody else may build it for ten years.'])
# 4 hat stand
f=P('M150 652H440',2)+hat('M150 652H440v10H150z',45,6)
f+=P('M286 610V210q0 -14 9 -14q9 0 9 14V610z',1.8,'#efe8d6')+hat('M296 200h8V610h-8z',80,3.2)+C(295,186,12,1.8,'#efe8d6')
f+=''.join(P(f'M286 {y}h18v10h-18z',1.6,'#d9d0ba') for y in(248,338,428,560))
f+=P('M295 606Q250 612 224 650M295 606Q340 612 366 650M295 610V650',7)+P('M295 606Q250 612 224 650M295 606Q340 612 366 650M295 610V650',3.8,c='#efe8d6')
for y,l in((254,70),(344,86),(434,70)):
    f+=P(f'M286 {y}Q{286-l*.7} {y+6} {286-l} {y-26}',7)+P(f'M286 {y}Q{286-l*.7} {y+6} {286-l} {y-26}',3.8,c='#efe8d6')+C(286-l,y-30,6,1.8,'#efe8d6')
f+=P('M168 206q-4 -44 30 -46h38q32 2 28 46z',1.8,'#3a3539')+P('M146 206h142q6 0 4 8q-74 14 -150 0q-2 -8 4 -8z',1.8,'#3a3539')+P('M168 194h95',6,c='#efe8d6')
for y in(254,344,434): f+=P(f'M304 {y}Q{304+50} {y+6} {304+74} {y-26}',1.2,ex='stroke-dasharray="4 5"')
f+=T(420,300,'old position',OI,16,K)+T(420,319,'of hooks',OI,16,K)+P('M414 304L384 316',.8)
f+=T(70,548,'hooks are',OI,16,K)+T(70,567,'on the left',OI,16,K)+P('M116 540L198 416',.8)
f+=T(295,690,'Fig. 1. There is no Fig. 2.',OI,15.5,K,'middle')
page('pa4','32','Hat Stand for the Left-Handed','Percy Oadby, clerk, Glass Hill',"GRANTED",'NO OBJECTION',f,['A hat stand with the hooks on one side.','A right-handed person may use it','by walking round to the other side.'])
render()
o=lambda **k:dict(k)
lay('patents1','salt1',[('pa1',3.75,5,6.25,-.5,o()),('pa2',11.25,5,6.25,.6,o())])
lay('patents2','salt2',[('pa3',3.75,5,6.25,.4,o()),('pa4',11.25,5,6.25,-.6,o())])
