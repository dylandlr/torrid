# builds index.html. inches everywhere; svg units are 1/100 in
import random,math,re,html
R=random.Random(7)
F={'goudy':'goudy-bookletter-1911-latin-400-normal','sorts':'sorts-mill-goudy-latin-400-normal','sortsi':'sorts-mill-goudy-latin-400-italic',
'nurse':'just-me-again-down-here-latin-400-normal','crewe':'nothing-you-could-do-latin-400-normal','arden':'la-belle-aurore-latin-400-normal',
'rusk':'covered-by-your-grace-latin-400-normal','bench':'dawning-of-a-new-day-latin-400-normal','dow':'cedarville-cursive-latin-400-normal',
'dunnock':'reenie-beanie-latin-400-normal','sallow':'waiting-for-the-sunrise-latin-400-normal','corin':'over-the-rainbow-latin-400-normal',
'maud':'gaegu-latin-700-normal','hebble':'pinyon-script-latin-400-normal','alfa':'alfa-slab-one-latin-400-normal','gothic':'league-gothic-latin-400-normal',
'old':'old-standard-tt-latin-400-normal','oldb':'old-standard-tt-latin-700-normal','oldi':'old-standard-tt-latin-400-italic','zilla':'zilla-slab-latin-400-normal','zillab':'zilla-slab-latin-700-normal',
'bigsh':'big-shoulders-display-latin-700-normal','six':'six-caps-latin-400-normal',
# ---- cast for the whole book, see HANDS.md ----
'homemade':'homemade-apple-latin-400-normal', 'archit':'architects-daughter-latin-400-normal', 'petit':'petit-formal-script-latin-400-normal',
'shadows':'shadows-into-light-latin-400-normal', 'bilbo':'bilbo-latin-400-normal', 'girlnext':'the-girl-next-door-latin-400-normal',
'school':'schoolbell-latin-400-normal', 'annie':'annie-use-your-telescope-latin-400-normal', 'qwigley':'qwigley-latin-400-normal',
'npen':'nanum-pen-script-latin-400-normal', 'nbrush':'nanum-brush-script-latin-400-normal', 'swanky':'swanky-and-moo-moo-latin-400-normal',
'kolker':'kolker-brush-latin-400-normal', 'bedfort':'mr-bedfort-latin-400-normal', 'kristi':'kristi-latin-400-normal',
'coming':'coming-soon-latin-400-normal', 'sueellen':'sue-ellen-francisco-latin-400-normal', 'gochi':'gochi-hand-latin-400-normal',
'vibur':'vibur-latin-400-normal', 'mynerve':'mynerve-latin-400-normal', 'almhand':'almendra-latin-400-italic',
'sqpeg':'square-peg-latin-400-normal', 'haviland':'mr-de-haviland-latin-400-normal', 'licorice':'licorice-latin-400-normal',
'zeyada':'zeyada-latin-400-normal', 'italianno':'italianno-latin-400-normal', 'beth':'beth-ellen-latin-400-normal',
'fuggles':'fuggles-latin-400-normal', 'himelody':'hi-melody-latin-400-normal', 'marker':'permanent-marker-latin-400-normal',
'loved':'loved-by-the-king-latin-400-normal', 'rocksalt':'rock-salt-latin-400-normal', 'cavbrush':'caveat-brush-latin-400-normal',
'stalemate':'stalemate-latin-400-normal', 'giveglory':'give-you-glory-latin-400-normal', 'gaegu':'gaegu-latin-400-normal',
'walter':'walter-turncoat-latin-400-normal', 'meddon':'meddon-latin-400-normal', 'patrick':'patrick-hand-latin-400-normal',
'shortst':'short-stack-latin-400-normal', 'rouge':'rouge-script-latin-400-normal', 'ruthie':'ruthie-latin-400-normal',
'vonm':'herr-von-muellerhoff-latin-400-normal', 'delafield':'mrs-saint-delafield-latin-400-normal', 'bodoni':'libre-bodoni-latin-400-normal',
'bodonii':'libre-bodoni-latin-400-italic', 'bodonib':'libre-bodoni-latin-700-normal', 'abril':'abril-fatface-latin-400-normal',
'unna':'unna-latin-400-normal', 'unnai':'unna-latin-400-italic', 'unnab':'unna-latin-700-normal',
'didot':'gfs-didot-latin-400-normal', 'playsc':'playfair-display-sc-latin-400-normal', 'playsci':'playfair-display-sc-latin-400-italic',
'playscb':'playfair-display-sc-latin-700-normal', 'corm':'cormorant-garamond-latin-400-normal', 'cormi':'cormorant-garamond-latin-400-italic',
'cormb':'cormorant-garamond-latin-700-normal', 'caslon':'libre-caslon-text-latin-400-normal', 'casloni':'libre-caslon-text-latin-400-italic',
'caslonb':'libre-caslon-text-latin-700-normal', 'garam':'eb-garamond-latin-400-normal', 'garami':'eb-garamond-latin-400-italic',
'garamb':'eb-garamond-latin-700-normal', 'fell':'im-fell-english-latin-400-normal', 'felli':'im-fell-english-latin-400-italic',
'fellsc':'im-fell-great-primer-sc-latin-400-normal', 'pica':'im-fell-dw-pica-latin-400-normal', 'picai':'im-fell-dw-pica-latin-400-italic',
'anton':'anton-latin-400-normal', 'bevan':'bevan-latin-400-normal', 'bevani':'bevan-latin-400-italic',
'rozha':'rozha-one-latin-400-normal', 'chon':'chonburi-latin-400-normal', 'mincho':'sawarabi-mincho-latin-400-normal',
'stint':'stint-ultra-condensed-latin-400-normal', 'oldenb':'oldenburg-latin-400-normal', 'fred':'fredericka-the-great-latin-400-normal',
'almen':'almendra-latin-400-normal', 'almenb':'almendra-latin-700-normal', 'limel':'limelight-latin-400-normal',
'ultra':'ultra-latin-400-normal', 'gravitas':'gravitas-one-latin-400-normal', 'vast':'vast-shadow-latin-400-normal',
'holt':'holtwood-one-sc-latin-400-normal', 'bowlby':'bowlby-one-latin-400-normal', 'sancr':'sancreek-latin-400-normal',
'courier':'courier-prime-latin-400-normal', 'cutive':'cutive-mono-latin-400-normal', 'elite':'special-elite-latin-400-normal',
'anon':'anonymous-pro-latin-400-normal', 'anonb':'anonymous-pro-latin-700-normal', 'sharet':'share-tech-mono-latin-400-normal',
'zillai':'zilla-slab-latin-400-italic'}
faces=''.join(f"@font-face{{font-family:'{k}';src:url(../fonts/{v}.woff2) format('woff2')}}\n" for k,v in F.items())
# the old faces cut 1 like a small I; take lining figures from elsewhere
faces+=''.join(f"@font-face{{font-family:'{k}';src:url(../fonts/{v}.woff2) format('woff2');unicode-range:U+30-39}}\n" for k,v in {'goudy':'libre-caslon-text-latin-400-normal','sorts':'eb-garamond-latin-400-normal','sortsi':'eb-garamond-latin-400-italic'}.items())

# two hands whose own full stops and commas sit badly take them from elsewhere
faces+=''.join(f"@font-face{{font-family:'{k}';src:url(../fonts/{v}.woff2) format('woff2');unicode-range:U+2C,U+2E,U+3A,U+3B}}\n" for k,v in {'nbrush': 'nanum-pen-script-latin-400-normal', 'himelody': 'coming-soon-latin-400-normal'}.items())

def hand(t,dy=.35,rot=.7,sz=.03,cls=''):
    out=[]
    for tok in re.findall(r'<[^>]+>|\s+|[^\s<]+',t):
        if tok[0]=='<' or tok.isspace(): out.append(tok)
        else: out.append(f'<i class="w" style="transform:translateY({R.gauss(0,dy):.2f}pt) rotate({R.gauss(0,rot):.2f}deg) scale({1+R.gauss(0,sz):.3f})">{tok}</i>')
    return ''.join(out)

def fbm(n,H,seedf=1):
    "midpoint displacement noise, n+1 values, about -1..1"
    m=1
    while m<n: m*=2
    v=[0.0]*(m+1);v[0],v[m]=R.gauss(0,.4),R.gauss(0,.4);st,a=m,.6
    while st>1:
        for k in range(st//2,m,st): v[k]=(v[k-st//2]+v[k+st//2])/2+R.gauss(0,a)
        st//=2;a*=H
    return v[:n+1]
def edge(n,kind):
    "offsets along one side, in svg units, positive = into the sheet; second list = extra inset of the top surface"
    z=[0]*(n+1)
    if kind=='cut': f=fbm(n,.35);return [.5*v for v in f],z
    if kind=='worn': f=fbm(n,.55);return [1.0*v+max(0,-(k*(n-k))/n+3)*.45 for k,v in enumerate(f)],z
    if kind=='deckle': f=fbm(n,.72);return [1.6*v+1 for v in f],[.4+abs(v)*.8 for v in fbm(n,.8)]
    if kind=='hacked':
        f=fbm(n,.3);t=R.uniform(-3,3);return [1.2*v+t*k/n for k,v in enumerate(f)],z
    f=fbm(n,.66);g=fbm(n,.78);return [4.2*v+3.5 for v in f],[.7+abs(v)*2.6 for v in g]
def outline(x,y,w,h,ed=('cut',)*4,chew=None):
    X,Y,W,H=[v*100 for v in(x,y,w,h)];nt,nr=int(W/2.2),int(H/2.2)
    E=[edge(n,k) for n,k in zip((nt,nr,nt,nr),ed)]
    def ring(s):
        (t,r,b,l)=[[a+(c if s else 0) for a,c in zip(*e)] for e in E];pts=[]
        for i in range(nt): pts.append((X+W*i/nt+(l[nr] if i==0 else 0),Y+t[i]))
        for i in range(nr): pts.append((X+W-r[i],Y+H*i/nr))
        for i in range(nt): pts.append((X+W-W*i/nt,Y+H-b[i]))
        for i in range(nr): pts.append((X+l[i],Y+H-H*i/nr))
        return pts
    core,top=ring(0),ring(1)
    if chew:
        c=chew*100;nz=fbm(4096,.7)
        def bite(pts,ex):
            q=[]
            for k,(px,py) in enumerate(pts):
                u,v=(X+W-px)/c,(Y+H-py)/c
                if u<1 and v<1 and (1-u)**2.2+(1-v)**2.2>.0:
                    # distance to a concave bite
                    d=(1-min(1,u+v))
                    a=(d**.8)*c*.42+(nz[(k*3)%4096]*5+ex)*min(1,d*4)
                    px-=max(0,a);py-=max(0,a)
                q.append((px,py))
            return q
        core,top=bite(core,0),bite(top,4)
    return core,top
def path(p): return 'M'+'L'.join(f'{a:.1f} {b:.1f}' for a,b in p)+'Z'
UID=[0]
def sheet(x,y,w,h,rot=0,fill='#ccc',tex='',ed=('cut',)*4,lift=(.02,.03,.055,.03),inner='',dark=False,chew=None,rim=.35):
    """one sheet of stock with its own cast shadow; lift = height of each corner tl,tr,br,bl in inches"""
    UID[0]+=1;u=f's{UID[0]}';p,q=outline(x,y,w,h,ed,chew);d0=path(p);d=path(q)
    sh=[]
    for a,b in p:
        s=(a/100-x)/w;t=(b/100-y)/h;L=(1-s)*(1-t)*lift[0]+s*(1-t)*lift[1]+s*t*lift[2]+(1-s)*t*lift[3]
        sh.append((a+L*100*.8,b+L*100))
    o=.85 if dark else .46
    c=f'{(x+w/2)*100:.1f} {(y+h/2)*100:.1f}'
    return f'''<svg class="fx" viewBox="0 0 1500 1000"><defs><clipPath id="{u}"><path d="{d}"/></clipPath></defs><g transform="rotate({rot} {c})">
<path d="{path(sh)}" fill="#120d08" opacity="{o}" filter="url(#b2)"/><path d="{path(sh)}" fill="#120d08" opacity="{o*.3}" filter="url(#b6)"/>
<path d="{d0}" fill="{fill}"/><path d="{d0}" fill="#fff" opacity=".38"/><path d="{d}" fill="{fill}"/><g clip-path="url(#{u})" style="isolation:isolate"><path d="{d}" fill="{fill}"/>{tex.replace('@',f'x="{x*100-10}" y="{y*100-10}" width="{w*100+20}" height="{h*100+20}"')}{inner}</g>
<path d="{d}" fill="none" stroke="#fff" stroke-opacity="{rim}" stroke-width=".9" transform="translate(.5 .6)" clip-path="url(#{u})"/>
<path d="{d0}" fill="none" stroke="#1a120a" stroke-opacity=".3" stroke-width=".6"/></g></svg>'''
def tx(x,y,w,h,rot,body,cls=''):
    return f'<div class="tx {cls}" style="left:{x}in;top:{y}in;width:{w}in;height:{h}in;transform:rotate({rot}deg)">{body}</div>'
def bd(n): return f'<img class="bd" src="board/{n}.jpg" alt="">'
def dust(x,y,w,h):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="url(#gF)" filter="url(#flour)" opacity=".5"/>'
def paint(img,W,H,x,y,ppi,mask='',extra=''):
    m=f'-webkit-mask-image:{mask};mask-image:{mask};-webkit-mask-composite:source-in;mask-composite:intersect;' if mask else ''
    return f'<img class="pt" src="{img[2:] if img[0]=='@' else '../art/'+img}" alt="" style="left:{x}in;top:{y}in;width:{W/ppi:.3f}in;height:{H/ppi:.3f}in;{m}{extra}">'
def boardshadow(x,y,w,h):
    return f'<div class="bs" style="left:{x}in;top:{y}in;width:{w}in;height:{h}in"></div>'
def fold(x1,y1,x2,y2,s=.5):
    vert=abs(x1-x2)<abs(y1-y2);dx,dy=(1.1,0) if vert else (0,1.1)
    return f'<g filter="url(#b05)"><path d="M{x1} {y1}L{x2} {y2}" stroke="#20160c" stroke-opacity="{.38*s}" stroke-width="1.6"/><path d="M{x1+dx} {y1+dy}L{x2+dx} {y2+dy}" stroke="#fff" stroke-opacity="{.6*s}" stroke-width="1.2"/></g>'
def foldshade(x,y,w,h,side,o=.12):
    g={'t':'gT','b':'gB','l':'gL','r':'gR'}[side]
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="url(#{g})" opacity="{o}"/>'
def tide(cx,cy,rx,ry,col='#6b4a22',o=.35,seed=1,fillo=.1):
    r=random.Random(seed);n=40;ph=[(k,r.random()*6.28,r.uniform(.03,.1)/k**.4) for k in (2,3,5,8,13)]
    p=[(cx+rx*(1+sum(a*math.sin(k*2*math.pi*i/n+h) for k,h,a in ph))*math.cos(2*math.pi*i/n),cy+ry*(1+sum(a*math.sin(k*2*math.pi*i/n+h) for k,h,a in ph))*math.sin(2*math.pi*i/n)) for i in range(n)]
    d='M'+' '.join(f'{(p[i][0]+p[i-1][0])/2:.1f} {(p[i][1]+p[i-1][1])/2:.1f} Q{p[i][0]:.1f} {p[i][1]:.1f}' for i in range(n))
    d=f'M{(p[0][0]+p[-1][0])/2:.1f} {(p[0][1]+p[-1][1])/2:.1f}'+''.join(f'Q{p[i][0]:.1f} {p[i][1]:.1f} {(p[i][0]+p[(i+1)%n][0])/2:.1f} {(p[i][1]+p[(i+1)%n][1])/2:.1f}' for i in range(n))+'Z'
    return f'<g filter="url(#wob)" style="mix-blend-mode:multiply"><path d="{d}" fill="{col}" fill-opacity="{fillo}"/><path d="{d}" fill="none" stroke="{col}" stroke-opacity="{o}" stroke-width="1.6"/><path d="{d}" fill="none" stroke="{col}" stroke-opacity="{o*.35}" stroke-width="7"/></g>'
def cap(x,y,w,title,frm,cls=''):
    h=f'<h2>{title}</h2>' if title else ''
    return f'<div class="cap {cls}" style="left:{x}in;top:{y}in;width:{w}in">{h}<p class="frm">{frm}</p></div>'
def note(x,y,w,t,cls=''): return f'<p class="ob {cls}" style="left:{x}in;top:{y}in;width:{w}in">{t}</p>'
def grain(x,y,w,h,rot,col,o=.8,f='grain'):
    c=f'{(x+w/2)*100:.1f} {(y+h/2)*100:.1f}'
    return f'<svg class="fx" viewBox="0 0 1500 1000"><g transform="rotate({rot} {c})"><rect x="{x*100+3}" y="{y*100+3}" width="{w*100-6}" height="{h*100-6}" fill="{col}" opacity="{o}" filter="url(#{f})"/></g></svg>'

T_=lambda f,o,mode='multiply':f'<rect @ filter="url(#{f})" opacity="{o}" style="mix-blend-mode:{mode}"/>'
LIGHT='<div class="shade {k}"></div>'
import os,json
pages=[];N=[int(os.environ.get('START','0'))]  # page numbers are set when the whole book is put together
PG=json.load(open('../pages.json')) if os.path.exists('../pages.json') else {}
def pg(title): return PG.get(title,'00')  # for contents lists
def spread(kind,base,left,right,top=''):
    for i,body in enumerate((left,right)):
        N[0]+=1;side='l' if i==0 else 'r'
        pages.append(f'<section class="page {kind} {side}"><div class="sp">{uniq(base,i)}{body}{uniq(top,i)}{LIGHT.format(k=kind)}</div><span class="no {FOL.get(N[0],"")}">{N[0]}</span></section>')
FOL={2:'pale'}
def uniq(s,i):
    return re.sub(r'(id="|url\(#)(s\d+)',lambda m:m[1]+m[2]+'ab'[i],s)

exec(open('spreads.py').read())

defs='''<svg width="0" height="0" style="position:absolute" aria-hidden="true"><defs>
<filter color-interpolation-filters="sRGB" id="b05" x="-20%" y="-20%" width="140%" height="140%" filterUnits="userSpaceOnUse"><feGaussianBlur stdDeviation=".5"/></filter>
<filter color-interpolation-filters="sRGB" id="b2" filterUnits="userSpaceOnUse" x="-50" y="-50" width="1600" height="1100"><feGaussianBlur stdDeviation="1.3"/></filter>
<filter color-interpolation-filters="sRGB" id="b6" filterUnits="userSpaceOnUse" x="-50" y="-50" width="1600" height="1100"><feGaussianBlur stdDeviation="6"/></filter>
<filter color-interpolation-filters="sRGB" id="wob" filterUnits="userSpaceOnUse" x="-50" y="-50" width="1600" height="1100"><feTurbulence type="fractalNoise" baseFrequency=".03" numOctaves="4" seed="4"/><feDisplacementMap in="SourceGraphic" scale="14" xChannelSelector="R" yChannelSelector="G"/><feGaussianBlur stdDeviation=".5"/></filter>
<filter color-interpolation-filters="sRGB" id="flat"><feOffset dx="0" dy="0"/></filter>
<filter color-interpolation-filters="sRGB" id="rough"><feTurbulence type="fractalNoise" baseFrequency=".09" numOctaves="3" seed="3"/><feDisplacementMap in="SourceGraphic" scale="1.8" xChannelSelector="R" yChannelSelector="G"/></filter>
<filter color-interpolation-filters="sRGB" id="tarink" x="-5%" y="-10%" width="110%" height="125%"><feTurbulence type="fractalNoise" baseFrequency=".05" numOctaves="5" seed="8" result="n"/><feDisplacementMap in="SourceGraphic" in2="n" scale="3.2" xChannelSelector="R" yChannelSelector="G" result="d"/><feTurbulence type="fractalNoise" baseFrequency=".16" numOctaves="3" seed="5"/><feColorMatrix values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 -9 0 0 6.6"/><feComposite in="d" operator="in"/></filter>
<filter color-interpolation-filters="sRGB" id="stamp" x="-10%" y="-20%" width="120%" height="140%"><feTurbulence type="fractalNoise" baseFrequency=".12" numOctaves="3" seed="21" result="n"/><feDisplacementMap in="SourceGraphic" in2="n" scale="1.2" xChannelSelector="R" yChannelSelector="G" result="d"/><feTurbulence type="fractalNoise" baseFrequency=".22" numOctaves="4" seed="9"/><feColorMatrix values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 -4 0 0 3.3"/><feComposite in="d" operator="in"/></filter>
<filter color-interpolation-filters="sRGB" id="crayon" x="-4%" y="-6%" width="108%" height="112%"><feTurbulence type="fractalNoise" baseFrequency=".12" numOctaves="4" seed="6" result="n"/><feDisplacementMap in="SourceGraphic" in2="n" scale="5" xChannelSelector="R" yChannelSelector="G"/></filter>
<filter color-interpolation-filters="sRGB" id="wt0" x="-6%" y="-6%" width="112%" height="112%"><feTurbulence type="fractalNoise" baseFrequency=".04" numOctaves="3" seed="3" result="n"/><feDisplacementMap in="SourceGraphic" in2="n" scale="2" xChannelSelector="R" yChannelSelector="G" result="d"/><feTurbulence type="fractalNoise" baseFrequency=".32 .012" numOctaves="4" seed="12"/><feColorMatrix values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 -8 0 0 5.7"/><feComposite in="d" operator="in"/></filter>
<filter color-interpolation-filters="sRGB" id="wt1" x="-6%" y="-6%" width="112%" height="112%"><feTurbulence type="fractalNoise" baseFrequency=".04" numOctaves="3" seed="14" result="n"/><feDisplacementMap in="SourceGraphic" in2="n" scale="2" xChannelSelector="R" yChannelSelector="G" result="d"/><feTurbulence type="fractalNoise" baseFrequency=".26 .016" numOctaves="4" seed="23"/><feColorMatrix values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 -8 0 0 5.9"/><feComposite in="d" operator="in"/></filter>
<filter color-interpolation-filters="sRGB" id="wt2" x="-6%" y="-6%" width="112%" height="112%"><feTurbulence type="fractalNoise" baseFrequency=".04" numOctaves="3" seed="25" result="n"/><feDisplacementMap in="SourceGraphic" in2="n" scale="2" xChannelSelector="R" yChannelSelector="G" result="d"/><feTurbulence type="fractalNoise" baseFrequency=".36 .010" numOctaves="4" seed="34"/><feColorMatrix values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 -8 0 0 5.6"/><feComposite in="d" operator="in"/></filter>
<filter color-interpolation-filters="sRGB" id="wt3" x="-6%" y="-6%" width="112%" height="112%"><feTurbulence type="fractalNoise" baseFrequency=".04" numOctaves="3" seed="36" result="n"/><feDisplacementMap in="SourceGraphic" in2="n" scale="2" xChannelSelector="R" yChannelSelector="G" result="d"/><feTurbulence type="fractalNoise" baseFrequency=".28 .02" numOctaves="4" seed="45"/><feColorMatrix values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 -8 0 0 5.8"/><feComposite in="d" operator="in"/></filter>
<filter color-interpolation-filters="sRGB" id="wt4" x="-6%" y="-6%" width="112%" height="112%"><feTurbulence type="fractalNoise" baseFrequency=".04" numOctaves="3" seed="47" result="n"/><feDisplacementMap in="SourceGraphic" in2="n" scale="2" xChannelSelector="R" yChannelSelector="G" result="d"/><feTurbulence type="fractalNoise" baseFrequency=".4 .014" numOctaves="4" seed="56"/><feColorMatrix values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 -8 0 0 5.7"/><feComposite in="d" operator="in"/></filter>
<filter color-interpolation-filters="sRGB" id="wt5" x="-6%" y="-6%" width="112%" height="112%"><feTurbulence type="fractalNoise" baseFrequency=".04" numOctaves="3" seed="58" result="n"/><feDisplacementMap in="SourceGraphic" in2="n" scale="2" xChannelSelector="R" yChannelSelector="G" result="d"/><feTurbulence type="fractalNoise" baseFrequency=".24 .012" numOctaves="4" seed="67"/><feColorMatrix values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 -8 0 0 5.85"/><feComposite in="d" operator="in"/></filter>

<filter color-interpolation-filters="sRGB" id="tarsm" x="-3%" y="-8%" width="106%" height="116%"><feTurbulence type="fractalNoise" baseFrequency=".09" numOctaves="3" seed="8" result="n"/><feDisplacementMap in="SourceGraphic" in2="n" scale="1.5" xChannelSelector="R" yChannelSelector="G" result="d"/><feTurbulence type="fractalNoise" baseFrequency=".35" numOctaves="3" seed="5"/><feColorMatrix values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 -6 0 0 5.1"/><feComposite in="d" operator="in"/></filter>
<filter color-interpolation-filters="sRGB" id="shake" x="-5%" y="-5%" width="110%" height="110%"><feTurbulence type="fractalNoise" baseFrequency=".05" numOctaves="2" seed="6"/><feDisplacementMap in="SourceGraphic" scale="2.6" xChannelSelector="R" yChannelSelector="G"/></filter>
<filter color-interpolation-filters="sRGB" id="grain" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency=".62" numOctaves="2" seed="12"/><feColorMatrix values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 -11 0 0 5.0"/><feComposite in="SourceGraphic" operator="in"/></filter>
<filter color-interpolation-filters="sRGB" id="fleck" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency=".85" numOctaves="2" seed="5"/><feColorMatrix values="0 0 0 0 .12  0 0 0 0 .09  0 0 0 0 .05  0 -12 0 0 3.5"/></filter>
<filter color-interpolation-filters="sRGB" id="fibre" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency=".016 .55" numOctaves="4" seed="7"/><feColorMatrix values="0 0 0 0 .16  0 0 0 0 .1  0 0 0 0 .04  0 -4 0 0 2.2"/></filter>
<filter color-interpolation-filters="sRGB" id="mottle" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency=".008" numOctaves="5" seed="17"/><feColorMatrix values="0 0 0 0 .35  0 0 0 0 .23  0 0 0 0 .1  0 -2.4 0 0 1.35"/></filter>
<filter color-interpolation-filters="sRGB" id="tooth" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency=".5" numOctaves="3" seed="3"/><feDiffuseLighting surfaceScale="1.1" lighting-color="#fff"><feDistantLight azimuth="225" elevation="52"/></feDiffuseLighting><feColorMatrix values=".635 0 0 0 0  0 .635 0 0 0  0 0 .635 0 0  0 0 0 1 0"/></filter>
<filter color-interpolation-filters="sRGB" id="crumple" x="0" y="0" width="100%" height="100%"><feTurbulence type="turbulence" baseFrequency=".0075" numOctaves="4" seed="31"/><feDiffuseLighting surfaceScale="13" lighting-color="#fff"><feDistantLight azimuth="225" elevation="50"/></feDiffuseLighting><feColorMatrix values=".65 0 0 0 0  0 .65 0 0 0  0 0 .65 0 0  0 0 0 1 0"/><feGaussianBlur stdDeviation=".6"/></filter>
<filter color-interpolation-filters="sRGB" id="wave" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency=".0035 .006" numOctaves="2" seed="23"/><feDiffuseLighting surfaceScale="38" lighting-color="#fff"><feDistantLight azimuth="225" elevation="50"/></feDiffuseLighting><feColorMatrix values=".65 0 0 0 0  0 .65 0 0 0  0 0 .65 0 0  0 0 0 1 0"/></filter>
<filter color-interpolation-filters="sRGB" id="flour" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency=".045" numOctaves="7" seed="14"/><feColorMatrix values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  0 5 0 0 -2.45"/><feComposite in="SourceGraphic" operator="in"/></filter>
<filter color-interpolation-filters="sRGB" id="dab" filterUnits="userSpaceOnUse" x="-50" y="-50" width="1600" height="1100"><feTurbulence type="fractalNoise" baseFrequency=".045" numOctaves="4" seed="9" result="n"/><feDisplacementMap in="SourceGraphic" in2="n" scale="16" xChannelSelector="R" yChannelSelector="G"/><feGaussianBlur stdDeviation="2.6"/></filter>
<filter color-interpolation-filters="sRGB" id="dye" filterUnits="userSpaceOnUse" x="-50" y="-50" width="1600" height="1100"><feTurbulence type="fractalNoise" baseFrequency=".035" numOctaves="4" seed="9" result="n"/><feDisplacementMap in="SourceGraphic" in2="n" scale="19" xChannelSelector="R" yChannelSelector="G"/><feGaussianBlur stdDeviation="1.3" result="d"/><feTurbulence type="fractalNoise" baseFrequency=".07 .11" numOctaves="4" seed="27"/><feColorMatrix values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 -2.2 0 0 1.95"/><feComposite in="d" operator="in"/></filter>
<filter color-interpolation-filters="sRGB" id="grease" filterUnits="userSpaceOnUse" x="-50" y="-50" width="1600" height="1100"><feTurbulence type="fractalNoise" baseFrequency=".014" numOctaves="5" seed="19" result="n"/><feDisplacementMap in="SourceGraphic" in2="n" scale="60" xChannelSelector="R" yChannelSelector="G"/><feGaussianBlur stdDeviation="5"/></filter>
<filter color-interpolation-filters="sRGB" id="stampsm" x="-5%" y="-10%" width="110%" height="120%"><feTurbulence type="fractalNoise" baseFrequency=".12" numOctaves="3" seed="21" result="n"/><feDisplacementMap in="SourceGraphic" in2="n" scale=".7" xChannelSelector="R" yChannelSelector="G" result="d"/><feTurbulence type="fractalNoise" baseFrequency=".16" numOctaves="4" seed="9"/><feColorMatrix values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 -3.2 0 0 3.05"/><feComposite in="d" operator="in"/></filter>
<filter color-interpolation-filters="sRGB" id="stick" x="-3%" y="-10%" width="106%" height="120%"><feTurbulence type="fractalNoise" baseFrequency=".07" numOctaves="3" seed="6" result="n"/><feDisplacementMap in="SourceGraphic" in2="n" scale="2.2" xChannelSelector="R" yChannelSelector="G"/></filter>
<filter color-interpolation-filters="sRGB" id="fibre2" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency=".02 .5" numOctaves="3" seed="7"/><feColorMatrix values="0 0 0 0 .1  0 0 0 0 .06  0 0 0 0 .03  0 -8 0 0 4.4"/><feComposite in2="SourceGraphic" operator="in"/></filter>
<filter color-interpolation-filters="sRGB" id="blister" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency=".036 .044" numOctaves="2" seed="44" result="a"/><feColorMatrix in="a" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 7 0 0 -4.1" result="b"/><feTurbulence type="fractalNoise" baseFrequency=".006" numOctaves="2" seed="5"/><feColorMatrix values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 9 0 0 -4.3"/><feComposite in="b" operator="in"/><feGaussianBlur stdDeviation="2.2"/><feDiffuseLighting surfaceScale="1.35" lighting-color="#fff"><feDistantLight azimuth="225" elevation="50"/></feDiffuseLighting><feColorMatrix values=".653 0 0 0 0  0 .653 0 0 0  0 0 .653 0 0  0 0 0 1 0"/></filter>
<filter color-interpolation-filters="sRGB" id="smudge" filterUnits="userSpaceOnUse" x="-50" y="-50" width="1600" height="1100"><feTurbulence type="fractalNoise" baseFrequency=".05" numOctaves="4" seed="9" result="n"/><feDisplacementMap in="SourceGraphic" in2="n" scale="22" xChannelSelector="R" yChannelSelector="G"/><feGaussianBlur stdDeviation="3.4" result="d"/><feTurbulence type="fractalNoise" baseFrequency=".09 .16" numOctaves="4" seed="27"/><feColorMatrix values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 -4.6 0 0 2.9"/><feComposite in="d" operator="in"/></filter>
<filter color-interpolation-filters="sRGB" id="chalk" x="-3%" y="-6%" width="106%" height="112%"><feTurbulence type="fractalNoise" baseFrequency=".07" numOctaves="3" seed="6" result="n"/><feDisplacementMap in="SourceGraphic" in2="n" scale="2.4" xChannelSelector="R" yChannelSelector="G" result="d"/><feTurbulence type="fractalNoise" baseFrequency=".42" numOctaves="3" seed="15"/><feColorMatrix values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 -6 0 0 4.55"/><feComposite in="d" operator="in"/></filter>
<filter color-interpolation-filters="sRGB" id="cake" filterUnits="userSpaceOnUse" x="-50" y="-50" width="1600" height="1100"><feTurbulence type="fractalNoise" baseFrequency=".03" numOctaves="5" seed="19" result="n"/><feDisplacementMap in="SourceGraphic" in2="n" scale="34" xChannelSelector="R" yChannelSelector="G"/><feGaussianBlur stdDeviation="1.6"/></filter>
<linearGradient id="gF" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#fffdf3"/><stop offset=".35" stop-color="#fffdf3" stop-opacity=".75"/><stop offset="1" stop-color="#fffdf3" stop-opacity="0"/></linearGradient>
<linearGradient id="gT" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1a1008"/><stop offset="1" stop-color="#1a1008" stop-opacity="0"/></linearGradient>
<linearGradient id="gB" x1="0" y1="1" x2="0" y2="0"><stop offset="0" stop-color="#1a1008"/><stop offset="1" stop-color="#1a1008" stop-opacity="0"/></linearGradient>
<linearGradient id="gL" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#1a1008"/><stop offset="1" stop-color="#1a1008" stop-opacity="0"/></linearGradient>
<linearGradient id="gR" x1="1" y1="0" x2="0" y2="0"><stop offset="0" stop-color="#1a1008"/><stop offset="1" stop-color="#1a1008" stop-opacity="0"/></linearGradient>
</defs></svg>'''
css=open('style.css').read()
open('index.html','w').write(f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>The City by the Cup</title><style>\n{faces}{css}</style></head><body>{defs}\n'+'\n'.join(pages)+'</body></html>')
