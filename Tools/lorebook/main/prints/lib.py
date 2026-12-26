import os,subprocess,random,math,glob
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter as G
B='/home/user/lorebook/book/';D=300
F={os.path.basename(f).split('-latin')[0]+{'400-normal':'','400-italic':'-i','700-normal':'-b'}.get(f.split('latin-')[1][:-6],'-x'):f for f in glob.glob(B+'fonts/*.woff2')}
CSS=''.join(f"@font-face{{font-family:'{k}';src:url('file://{v}')}}" for k,v in F.items())+'*{box-sizing:border-box;margin:0;padding:0}html,body{background:transparent}body{position:relative;overflow:hidden}svg{display:block;position:absolute;left:0;top:0}.a{position:absolute}'
def T(x,y,t,f,s,c='#1a1410',a='start',sp=0,w=None,ex=''):
    fit=f' textLength="{w}" lengthAdjust="spacingAndGlyphs"' if w else ''
    return f'<text x="{x}" y="{y}" font-family="{f}" font-size="{s}" fill="{c}" text-anchor="{a}" letter-spacing="{sp}"{fit} {ex}>{t}</text>'
def L(x,y,lines,f,s,lh,c='#1a1410',a='start',ex=''): return ''.join(T(x,y+i*lh,t,f,s,c,a,ex=ex) for i,t in enumerate(lines))
def pth(p,close=False): return 'M'+'L'.join(f'{x:.1f} {y:.1f}' for x,y in p)+('Z' if close else '')
_p=[]
def sheet(n,W,H,body,css='',scale=3): # W,H in hundredths of an inch
    open(f'src/{n}.html','w').write(f'<meta charset=utf8><style>{CSS}body{{width:{W}px;height:{H}px}}{css}</style>{body}')
    _p.append((n,W,H,scale))
def render():
    js="const {chromium}=require('playwright');(async()=>{const b=await chromium.launch({args:['--allow-file-access-from-files']});await Promise.all(JSON.parse(process.argv[1]).map(async([n,w,h,s])=>{const p=await b.newPage({viewport:{width:Math.round(w),height:Math.round(h)},deviceScaleFactor:s});await p.goto('file://'+process.cwd()+'/src/'+n+'.html');await p.evaluate(()=>document.fonts.ready);await p.waitForTimeout(500);await p.screenshot({path:'src/'+n+'.png',omitBackground:true})}));await b.close()})()"
    import json;subprocess.run(['node','-e',js,json.dumps(_p)],check=True,env=dict(os.environ,NODE_PATH='/opt/node22/lib/node_modules'));_p.clear()
def nz(r,s,h,w):
    k=max(1,int(s/3));q=G(r.normal(size=(h//k+3,w//k+3)).astype(np.float32),s/k);q/=q.std()
    return np.asarray(Image.fromarray(q).resize((w,h),3)) if k>1 else q[:h,:w]
def tex(a,r,ink=.02,paper=.012,gap=0,fold=(),wave=.02):
    c,al=a[...,:3],a[...,3];h,w=al.shape;n1,n3,n40,n150=nz(r,1,h,w),nz(r,3.5,h,w),nz(r,40,h,w),nz(r,150,h,w)
    d=1-c.mean(-1);c=c*(1+paper*n1+ink*d*n3+wave*.5*n40+wave*.6*n150)[...,None]
    if gap: m=G(((n3>gap)&(d>.25)).astype(np.float32),.7)[...,None]*.7;c=c*(1-m)+m*np.array([.92,.88,.79])
    if fold:
        Y,X=np.mgrid[0:h,0:w].astype(np.float32);sh=np.ones((h,w),np.float32)
        for ax,f in fold:
            e=(X-f*w if ax=='v' else Y-f*h)+2*np.sin((X+Y)/330);sh+=.045*np.sign(e)*np.exp(-np.abs(e)/90)-.08*np.exp(-(e/2.6)**2)+.05*np.exp(-((e+5)/4)**2)
        c=c*sh[...,None]
    return np.clip(c,0,1),al
def lay(out,board,items): # (png, centre x in, centre y in, width in, turn, options)
    r=np.random.default_rng(5);bd=np.asarray(Image.open(f'{B}PL/board/{board}.jpg').convert('RGB').resize((15*D,10*D),3)).astype(np.float32)/255
    dark=board[0]=='t'
    if not dark: bd=np.clip(bd*1.06,0,1)
    for n,x,y,wd,rot,o in items:
        im=Image.open(f'src/{n}.png').convert('RGBA');im=im.resize((round(wd*D),round(im.height*wd*D/im.width)),3);lift=o.pop('lift',1)
        a,m=tex(np.asarray(im).astype(np.float32)/255,r,**o)
        A=np.asarray(Image.fromarray((np.dstack([a,m])*255).astype(np.uint8),'RGBA').rotate(rot,expand=True,resample=3)).astype(np.float32)/255
        h,w=A.shape[:2];X=int(x*D-w/2);Y=int(y*D-h/2);pad=90
        x0,y0,x1,y1=max(0,X-pad),max(0,Y-pad),min(15*D,X+w+pad),min(10*D,Y+h+pad);S=np.zeros((y1-y0,x1-x0),np.float32)
        ax0,ay0=max(0,-X),max(0,-Y);ax1,ay1=min(w,15*D-X),min(h,10*D-Y);C=A[ay0:ay1,ax0:ax1];py,px=Y+ay0-y0,X+ax0-x0;S[py:py+C.shape[0],px:px+C.shape[1]]=C[...,3]
        f=lambda dx,dy:np.roll(np.roll(S,dy,0),dx,1)
        sh=np.clip(.55*G(f(6,9),6)+.35*G(f(18,24),22),0,1)*(.8 if dark else .55)*lift;Rg=bd[y0:y1,x0:x1];Rg*=(1-sh)[...,None]
        M=C[...,3:];t=Rg[py:py+C.shape[0],px:px+C.shape[1]];t[:]=t*(1-M)+C[...,:3]*M
    o=Image.fromarray((np.clip(bd,0,1)*255).astype(np.uint8));o.save(out+'.png');o.resize((1500,1000),3).save(f'/tmp/{out}.jpg',quality=88)
