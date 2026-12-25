R4=random.Random(43)
def strokes(n,col,x0,y0,gap=None,per=11,dx=.5,dy=1.5,h=1.05):
    s='';k=0;i=0
    while k<n:
        if i!=gap:
            x=(x0+(i%per)*dx)*100+R4.gauss(0,3);y=(y0+(i//per)*dy)*100+R4.gauss(0,4);L=h*100*R4.uniform(.88,1.1);a=R4.gauss(2,2.2);w=R4.uniform(7,13)
            b=R4.gauss(0,3)
            s+=f'<path transform="rotate({a:.1f} {x:.0f} {y:.0f})" d="M{x-w/2:.1f} {y:.1f}Q{x-w*.62+b:.1f} {y+L*.5:.1f} {x-w*.3+b:.1f} {y+L:.1f}L{x+w*.24+b:.1f} {y+L*1.02:.1f}Q{x+w*.7+b:.1f} {y+L*.4:.1f} {x+w*.55:.1f} {y-2:.1f}Z" fill="{col}"/>';k+=1
        i+=1
    return f'<svg class="fx" viewBox="0 0 1500 1000"><g filter="url(#shake)">{s}</g></svg>'
def tt(x,y,w,size,t,extra=''): return f'<div class="tt" style="left:{x}in;top:{y}in;width:{w}in;font-size:{size}pt;{extra}">{t}</div>'
def one(kind,side,base,body,cls=''):
    pages.append(f'<section class="page {kind} {side} {cls}"><div class="sp">{base}{body}{LIGHT.format(k=kind)}</div></section>')
# 1 front cover
one('dark','l',paint('c0_cover_eclipse.jpg',1752,2336,0,0,233.6),tt(0,3.04,7.5,62,'TORRID','text-align:center;letter-spacing:.012em')+tt(0,4.1,7.5,19,'The Last Rain Papers','text-align:center'))
# 2 half title: forty-three strokes, and room for one more
one('light','r',bd('salt2')+strokes(43,'#15110d',8.5,2.0),'')
# 3-4 title
spread('dark',bd('tar1')+paint('f_crowd.jpg',3120,2080,0,.55,208,'linear-gradient(to bottom,transparent 0,#000 22%)'),tt(.5,.2,14.4,240,'TORRID','letter-spacing:.055em;white-space:nowrap'),tt(.5,.2,14.4,240,'TORRID','letter-spacing:.055em;white-space:nowrap')+tt(10.6,3.72,4.0,25,'The Last Rain Papers','text-align:right'))
# 5-6 contents
CH=['The Lot','The War, the Fish and the Water','People and Their Papers','The City by the Cup','Machines, Animals and Arms','The Last Hand']
ro=''.join(f'<li><span>{t}</span><span>{pg("ch%d"%(i+1))}</span></li>' for i,t in enumerate(CH))
cr=['These are papers from the city of Vey, set out in the order a stranger would need them. Most were never meant to be kept.',
'The pictures were painted by machine, to a written brief for each one, in a single manner: black tar over a white salt board, with the colour laid under the tar and the tar scraped away. The papers, stamps and handwriting were built in code.',
'Titles are set in Goudy Bookletter 1911. More than a hundred people write in this book, and each keeps one hand throughout.']
spread('light',bd('salt3')+paint('f_street.jpg',2237,2800,-.85,-.12,268),'',f'<ol class="big" style="left:8.15in;top:.62in;width:6.2in">{ro}</ol><div class="cr" style="left:8.15in;top:7.0in;width:4.9in">'+''.join(f'<p>{x}</p>' for x in cr)+'</div>')
# 7 end paper
one('dark','l',bd('tar2')+strokes(44,'#e9e4d6',1.0,2.0),'')
# 8 back cover
one('dark','l',paint('c0_cover_cup.jpg',1752,2336,0,0,233.6),tt(.55,.62,2.6,23,'When two claim the wet, the last hand upon it shall say where it goes.','line-height:1.16'))
# 9 and 10 insides of the covers
one('dark','r',bd('tar3'),'')
one('dark','l',bd('tar1'),'')
pages=[re.sub(r'<span class="no[^>]*>.*?</span>','',p) for p in pages]
