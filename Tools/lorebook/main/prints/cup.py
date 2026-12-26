from lib import *
R=random.Random(11);OS,OI,OB='old-standard-tt','old-standard-tt-i','old-standard-tt-b';K='#1d1712';RD='#8e2b1f'
W,H=1420,920;b=''
b+=f'<rect width="{W}" height="{H}" fill="#e6dfcb"/><rect x="22" y="22" width="{W-44}" height="{H-44}" fill="none" stroke="{K}" stroke-width="1.6"/><rect x="28" y="28" width="{W-56}" height="{H-56}" fill="none" stroke="{K}" stroke-width=".6"/>'
b+=T(60,86,'One Tin Cup, Unrolled',OB,42)+T(60,113,'Drawn half as big again as life, at the lost cups counter, Water Office. The owner waited.',OI,19)
# the tin: x0..x1, rim y0, foot y1
x0,x1,y0,y1=70,1350,300,640
notch=[(R.uniform(9,24),R.uniform(12,30)) for _ in range(23)]
p=[(x0,y0),(x1,y0),(x1,y1)];x=x1-26
ns=[]
gaps=[R.uniform(24,44) for _ in notch];s=(x1-x0-60)/(sum(a for a,_ in notch)+sum(gaps));
for (nw,nh),g in zip(notch,gaps):
    x-=g*s;a,bb=x,x-nw*s;p+=[(a,y1),(a-1.5,y1-nh),(bb+1.5,y1-nh),(bb,y1)];ns.append(((a+bb)/2,y1-nh));x=bb
p.append((x0,y1));tin=pth(p,1)
defs=f'''<defs><linearGradient id="m" x1="0" x2="1" y1="0" y2="0">{''.join(f'<stop offset="{i/12}" stop-color="{c}"/>' for i,c in enumerate(['#8f8f8a','#c4c4bd','#a9a9a3','#d6d5cd','#b3b2ab','#9a9994','#cfcec6','#bab9b2','#a2a19b','#d2d1c9','#afaea7','#9d9c96','#8b8a85']))}</linearGradient>
<filter id="scr" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency=".004 .55" numOctaves="3" seed="4"/><feColorMatrix values="0 0 0 0 .15  0 0 0 0 .13  0 0 0 0 .1  1.6 0 0 0 -.72"/><feComposite in2="SourceAlpha" operator="in"/></filter>
<filter id="pat" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency=".011" numOctaves="4" seed="9"/><feColorMatrix values="0 0 0 0 .30  0 0 0 0 .22  0 0 0 0 .13  2.4 0 0 0 -1.2"/><feComposite in2="SourceAlpha" operator="in"/></filter>
<filter id="bl" x="-40%" y="-60%" width="180%" height="220%"><feGaussianBlur stdDeviation="6"/></filter><clipPath id="c"><path d="{tin}"/></clipPath></defs>'''
b+=f'<path d="{tin}" fill="#000" opacity=".28" transform="translate(4 6)"/><path d="{tin}" fill="url(#m)"/><path d="{tin}" filter="url(#scr)" opacity=".75"/><path d="{tin}" filter="url(#pat)" opacity=".6"/><g clip-path="url(#c)">'
# rolled rim, worn bright where one mouth has drunk
b+=f'<rect x="{x0}" y="{y0}" width="{x1-x0}" height="22" fill="#6d6c67"/><rect x="{x0}" y="{y0+3}" width="{x1-x0}" height="7" fill="#e8e7e0" opacity=".85"/><rect x="{x0}" y="{y0+22}" width="{x1-x0}" height="3" fill="#33312c" opacity=".6"/>'
b+='<g filter="url(#bl)">'+f'<ellipse cx="960" cy="{y0+6}" rx="76" ry="25" fill="#f3efe2" opacity=".8"/><ellipse cx="960" cy="{y0+4}" rx="52" ry="16" fill="#c39a5e" opacity=".55"/></g>'
# seam at both ends
for xx in(x0,x1-16): b+=f'<rect x="{xx}" y="{y0}" width="16" height="400" fill="#55534d" opacity=".55"/><path d="M{xx+(16 if xx==x0 else 0)} {y0}V{y1}" stroke="#f0eee6" stroke-width="1.6" opacity=".8"/>'
# water line inside, showing as a faint ring; dents
for q in range(40): b+=f'<path d="M{x0} {y0+52+R.gauss(0,3):.1f}H{x1}" stroke="#4d6d78" stroke-width=".5" opacity=".18"/>'
for cx,cy,rx,ry in((250,560,34,22),(725,585,46,18),(1235,392,28,34),(1090,600,24,15)): b+=f'<g filter="url(#bl)"><ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="#3a3832" opacity=".38"/><ellipse cx="{cx+rx*.22}" cy="{cy+ry*.3}" rx="{rx*.72}" ry="{ry*.62}" fill="#eceae1" opacity=".6"/></g>'
# handle: two seats and the ghost of the strap
hx=208
for hy in(372,520): b+=f'<ellipse cx="{hx}" cy="{hy}" rx="32" ry="19" fill="#4b4943" opacity=".7"/><ellipse cx="{hx}" cy="{hy-2}" rx="25" ry="13" fill="#c9c7be"/>'+''.join(f'<circle cx="{hx+q}" cy="{hy-1}" r="4.4" fill="#5b5953"/><circle cx="{hx+q-1.2}" cy="{hy-2.4}" r="1.7" fill="#fff"/>' for q in(-12,12))
b+='</g>'
# the hole the Hanging Court makes, plugged with nothing: hers was never hung. The name:
def stamp(x,y,t,f,s,rot,dy=0,op=1):
    g=f'transform="rotate({rot} {x} {y})"';return f'<g {g} opacity="{op}">'+T(x+1.8,y+2.2,t,f,s,'#f6f4ec','middle')+T(x-1.2,y-1.4,t,f,s,'#141210','middle')+T(x,y,t,f,s,'#39352f','middle')+'</g>'
X=360;xs=[]
for i,(t,f,s,r,dy) in enumerate([('W','zilla-slab-b',112,0,0),('I','zilla-slab-b',112,0,0),('L','zilla-slab-b',112,0,0),('H','zilla-slab-b',110,-2.5,5),('E','alfa-slab-one',86,1.5,-3),('L','zilla-slab-b',114,3,2),('M','zilla-slab-b',104,-1,8),('I','alfa-slab-one',88,-4,-4),('N','zilla-slab-b',108,2,4),('A','old-standard-tt-b',122,-3,2)]):
    w={'W':108,'I':52,'L':78,'H':92,'E':80,'M':112,'N':92,'A':90}[t];X+=w/2+(10 if i>2 else 0);b+=stamp(X,512+dy,t,f,s,r);xs.append(X);X+=w/2
b+=f'<path d="{tin}" fill="none" stroke="#26231e" stroke-width="1.4"/>'
# clerk's callouts
def call(x,y,x2,y2,lines,a='start',c=K):
    up=y2<y;b=f'<path d="M{x} {y}L{x2} {y2}" stroke="{c}" stroke-width="1"/><circle cx="{x}" cy="{y}" r="2.6" fill="{c}"/>';h=21
    ty=(y2-8-(len(lines)-1)*h) if up else y2+20
    return b+L(x2+(0 if a!='start' else -2),ty,lines,OI,18.5,h,c,a)
b+=call(xs[1],400,xs[1],226,['The first three letters,','free, struck in one blow'],'middle')
b+=call(960,y0+4,960,226,['The rim, worn bright','where she drinks'],'middle')
b+=call(hx,356,hx,250,['Handle, taken off to draw it'],'middle')
for i,o in enumerate(['1st','2nd','3rd','4th','5th','6th','7th']):
    q=xs[3+i];b+=f'<path d="M{q:.0f} 526V{560 if i%2 else 545}" stroke="{RD}" stroke-width="1"/>'+T(q,(577 if i%2 else 562),o,OI,17,'#5d160d','middle')
b+=call(1235,392,1290,226,['Dent, thumb size.','A guard’s thumb'],'middle')
b+=call(ns[12][0],y1-6,ns[12][0],712,['Notches, which the tap reads. No two cups','are cut alike. Hers has twenty-three.'],'middle')
b+=call(xs[6],y1-60,1090,712,['Seven letters, one each August, a copper a letter.','Paid for by T. Askey, coke porter, husband. The Office','strikes one a year and no more, or the tin splits.'],'middle')
# small standing cup, and his
def small(x,y,k,name,sub):
    o=f'<g transform="translate({x} {y}) scale({k})" fill="none" stroke="{K}" stroke-width="{1.5/k}"><path d="M-46 0L-38 96Q0 112 38 96L46 0" fill="#cfcabb"/><ellipse rx="46" ry="12" fill="#b2ad9f"/><ellipse rx="40" ry="8.5" fill="#6d675b"/><path d="M45 16C84 8 84 74 40 72M45 26C68 22 68 62 41 61"/><path d="M-37 86l5 13M-26 91l3 12M-12 94l1 11M4 94v12M18 92l-2 12M30 88l-4 12"/>'
    o+='</g>'+T(x,y+62*k,name,'zilla-slab-b',25*k,K,'middle')+L(x+86*k,y+22*k,sub,OI,18.5,21)
    return o
b+=small(150,716,1,'WIL..',['The same cup, standing.','Quarter of a litre to the','lower edge of the rim.'])
b+=f'<path d="M60 842H1360" stroke="{K}" stroke-width=".7"/>'+T(60,872,'His own cup said THO. He had one letter bought, THOM, when he died. She asked to pay for the last two. The Office doesn’t add to the dead.',OI,19.5,RD)
sheet('cup',W,H,f'<svg width="{W}" height="{H}">{defs}{b}</svg>');render()
lay('cup','salt1',[('cup',7.5,5,14.2,0,dict(fold=(('v',.5),('v',.25),('v',.75)),gap=2.9))])
