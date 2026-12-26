# from S3b/spreads.py: a sheet of any shape
ln=lambda a,b,c,d,col='#25282a',o=.5,w=.8:f'<path d="M{a:.1f} {b:.1f}L{c:.1f} {d:.1f}" stroke="{col}" stroke-opacity="{o}" stroke-width="{w}" fill="none"/>'
g_=lambda s:f'<svg class="fx" viewBox="0 0 1500 1000">{s}</svg>'
def psheet(pts,kinds='cut',rot=0,fill='#ccc',tex='',lift=(.02,.03,.055,.03),inner='',dark=False,holes=(),rim=.35,box=None):
    "a sheet of any shape: pts clockwise in inches, one edge kind per side; holes (x,y,r) in inches"
    if isinstance(kinds,str): kinds=[kinds]*len(pts)
    xs=[a for a,b in pts];ys=[b for a,b in pts];x,y,w,h=box or (min(xs),min(ys),max(xs)-min(xs),max(ys)-min(ys))
    core=[];top=[]
    for i,(a,k) in enumerate(zip(pts,kinds)):
        b=pts[(i+1)%len(pts)];L=math.hypot(b[0]-a[0],b[1]-a[1])*100;n=max(1,int(L/2.2))
        if k=='line': e=([0]*(n+1),[0]*(n+1))
        else: e=edge(n,k)
        nx,ny=-(b[1]-a[1])*100/L,(b[0]-a[0])*100/L
        for j in range(n):
            px,py=(a[0]+(b[0]-a[0])*j/n)*100,(a[1]+(b[1]-a[1])*j/n)*100;q=e[0][j];r=q+e[1][j]
            core.append((px+nx*q,py+ny*q));top.append((px+nx*r,py+ny*r))
    def hp(dx=0,dy=0): return ''.join(f'M{hx*100-hr*100+dx:.1f} {hy*100+dy:.1f}a{hr*100:.1f} {hr*100:.1f} 0 1 0 {hr*200:.1f} 0a{hr*100:.1f} {hr*100:.1f} 0 1 0 {-hr*200:.1f} 0Z' for hx,hy,hr in holes)
    UID[0]+=1;u=f's{UID[0]}';d0=path(core)+hp();d=path(top)+hp();sh=[]
    for a,b in core:
        s=(a/100-x)/w;t=(b/100-y)/h;l=(1-s)*(1-t)*lift[0]+s*(1-t)*lift[1]+s*t*lift[2]+(1-s)*t*lift[3];sh.append((a+l*80,b+l*100))
    ml=sum(lift)*25;ds=path(sh)+hp(ml*.8,ml);o=.85 if dark else .46;c=f'{(x+w/2)*100:.1f} {(y+h/2)*100:.1f}'
    hr=''.join(f'<path d="M{hx*100-q*100:.1f} {hy*100:.1f}a{q*100:.1f} {q*100:.1f} 0 0 1 {q*200:.1f} 0" fill="none" stroke="#1a120a" stroke-opacity=".5" stroke-width="1" transform="rotate(-45 {hx*100:.1f} {hy*100:.1f})"/>' for hx,hy,q in holes)
    return f'''<svg class="fx" viewBox="0 0 1500 1000"><defs><clipPath id="{u}"><path d="{d}" clip-rule="evenodd"/></clipPath></defs><g transform="rotate({rot} {c})" fill-rule="evenodd">
<path d="{ds}" fill="#120d08" opacity="{o}" filter="url(#b2)"/><path d="{ds}" fill="#120d08" opacity="{o*.3}" filter="url(#b6)"/>
<path d="{d0}" fill="{fill}"/><path d="{d0}" fill="#fff" opacity=".38"/><g clip-path="url(#{u})" style="isolation:isolate"><path d="{d}" fill="{fill}"/>{tex.replace('@',f'x="{x*100-10}" y="{y*100-10}" width="{w*100+20}" height="{h*100+20}"')}{inner}</g>
<path d="{d}" fill="none" stroke="#fff" stroke-opacity="{rim}" stroke-width=".9" transform="translate(.5 .6)" clip-path="url(#{u})"/>
<path d="{d0}" fill="none" stroke="#1a120a" stroke-opacity=".3" stroke-width=".6"/>{hr}</g></svg>'''
