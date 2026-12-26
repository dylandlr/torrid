# python3 PL/mkdiv.py (run after PL/build.py): the two dividers, as DV/index.html
import re,os
src=open('P1/index.html').read();head=re.sub('<title>.*?</title>','<title>Dividers</title>',src[:src.index('<section')]);os.makedirs('DV',exist_ok=True)
def pg(kind,bd,side,body): return f'<section class="page {kind} {side}"><div class="sp"><img class="bd" src="../PL/board/{bd}.jpg">{body}<div class="shade {kind}"></div></div></section>'
def pic(i,x,y,w,h,m,pos='50% 50%'):
    m=f'url(../PL/board/m{m}.png)';return f'<div class="pic" style="left:{x}in;top:{y}in;width:{w}in;height:{h}in;background-image:url(../PL/art/{i}.jpg);background-position:{pos};-webkit-mask-image:{m};mask-image:{m}"></div>'
st='position:absolute;font-family:goudy;font-weight:400;letter-spacing:-.022em;line-height:.9;filter:url(#tarink);font-size:104pt'
A=pic('c4_belltower',7.3,0,7.7,10,'l2')+f'<h1 style="{st};left:.5in;top:.55in;width:6.6in">Vey, Told Plainly</h1><div class="open"><div class="in" style="left:.58in;top:7.7in;width:4.6in">This half is told by somebody who knows how all of it was done and has no reason to be polite about it.</div></div>'
B=pic('c2_truce_flags',0,0,15,7.0,'b3','50% 60%')+f'<h1 style="{st};left:.5in;top:7.45in;width:9in;color:#ece7da">The Papers</h1><div class="open"><div class="in" style="left:9.6in;top:7.6in;width:4.6in;color:#e8e2d3">Notices, letters, lists, bills and one hem. The people who wrote them each knew one piece. You have read the other half, so read what they leave out.</div></div>'
open('DV/index.html','w').write(head+pg('light','salt2','l',A)+pg('light','salt2','r',A)+pg('dark','tar1','l',B)+pg('dark','tar1','r',B)+'</body></html>')
