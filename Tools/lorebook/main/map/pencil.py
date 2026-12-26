import math,random
random.seed(3)
B='/home/user/lorebook/book/'
o=[]
def wob(pts,j=1.0): return 'M'+'L'.join(f'{x+random.uniform(-j,j):.1f} {y+random.uniform(-j,j):.1f}' for x,y in pts)
def ring(x,y,rx,ry,t=1.12):
    p=[(x+rx*(1+.05*math.sin(3*a))*math.cos(a+2),y+ry*math.sin(a+2)) for a in [2*math.pi*t*i/50 for i in range(51)]]
    o.append(f'<path d="{wob(p,.35)}" stroke-width="2.1"/>')
def ln(pts,w=2.0,j=.5): o.append(f'<path d="{wob(pts,j)}" stroke-width="{w}"/>')
def cross(x,y,r=6): ln([(x-r,y-r),(x,y),(x+r,y+r*.9)],2.6);ln([(x+r,y-r),(x,y+.5),(x-r*.9,y+r)],2.6)
def tx(x,y,t,sz=19,rot=0,a='start'): o.append(f'<text x="{x}" y="{y}" font-size="{sz}" text-anchor="{a}" transform="rotate({rot} {x} {y})" stroke="none" fill="#2a2829">{t}</text>')
CX,CY,Z=905,470,.93;Q=lambda x,y:(CX+(x-CX)*Z,CY+(y-CY)*Z+30)
# morning panel
ring(134,163,46,12);tx(58,226,'ALL GONE',25,-3);ln([(92,206),(104,178)],2.2);ln([(97,185),(104,177),(108,187)],2.2)
cross(343,152,8);cross(154,283,8);tx(148,322,'chapel says YES',21,-2)
cross(322,268,8);cross(136,394,8);cross(368,384,8)
# afternoon
cross(116,650,8);cross(116,726,8);cross(330,726,8);cross(330,802,8);cross(116,802,8)
ring(232,640,11,11,1.2);ln([(243,634),(296,610),(318,600)],2);tx(322,601,'FEET. down there',18,-4)
# city: the stops she has tried
S={'oc':(908,482),'te':(989,675),'hn':(1138,767),'cb':(672,755),'nc':(833,583),'gh':(843,462),'tl':(774,329),'wy':(674,171),'tg':(929,186),'bh':(1138,175),'kb':(1048,300),'ru':(918,497),'ws':(927,438)}
for k in 'oc te cb nc gh tl wy tg ru ws'.split():
    x,y=Q(*S[k]);cross(x,y,8)
x,y=Q(955,592);ln([(x-1,y-3),(x+33,y-5)],3);ln([(x+20,y-10),(1040,790),(1262,806)],0) if 0 else None
tx(1262,590,'Foundry is NOT SHUT',21,-3) if 0 else None
CW=(905,500);R=45*8.9*.93
for a in range(92,142,5):
    q=math.radians(a);x,y=CW[0]+(R+11)*math.cos(q),CW[1]+(R+11)*math.sin(q)
    u,v=math.cos(q)*5,math.sin(q)*5
    ln([(x+u-v,y+v+u),(x+u+v,y+v-u),(x-u+v,y-v-u),(x-u-v,y-v+u),(x+u-v,y+v+u)],2.1,.4)
tx(456,836,'new houses all along here',25,-3);tx(470,862,'only holes yet. 90 man says',23,-3)
x,y=Q(1288,508);ring(x-26,y-3,39,12);tx(1280,466,'same wind',25,-5);tx(1276,490,'on the quarter',22,-5);tx(1282,515,'NO CLOCK',25,-5);ln([(1272,522),(1254,528)],2)
tx(470,214,'he is 8. brown cap',27,-5);tx(478,242,'has not got papers',25,-5)
x,y=Q(1138,767);tx(1262,672,'to do',24,-6);ln([(1262,680),(x+10,y-6)],2.2)
x,y=Q(1138,175);tx(1232,214,'to do',24,-6);ln([(1228,214),(x+9,y+1)],2.2)
x,y=Q(955,592);tx(1276,592,'NOT SHUT',24,-3);tx(1276,614,'I packed there',21,-3);ln([(1272,596),(1120,606),(x+44,y-3)],2)
open('pencil.html','w').write(f"<meta charset=utf8><style>@font-face{{font-family:pk;src:url('file://{B}fonts/caveat-brush-latin-400-normal.woff2')}}body{{margin:0;background:#fff}}svg{{display:block;font-family:pk}}text{{font-style:oblique;word-spacing:.1em}}</style><svg viewBox='0 0 1420 924' width=1420 height=924 fill=none stroke='#2a2829' stroke-linecap=round stroke-linejoin=round>{''.join(o)}</svg>")
