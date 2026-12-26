# python3 build_me.py: the main edition. Writes M0..M8/index.html, ME/order.json (page by page) and ME/numbers.json
import json,re,os,sys
sys.path[:0]=['PL','ME']
from build import ent,defs,faces
from plan import M
import intro
R='/home/user/lorebook/main/'
FIRST=4 # half title is 1, title 2 and 3
SP={'map':'map/map_spread.png','section':'cut/cut_spread.png'}
POST={'water':('post/posters_1.png',0),'lock':('post/posters_1.png',1),'swim':('post/posters_2.png',0),'orme':('post/posters_2.png',1),'umbrella':('post/posters_3.png',0),'lozenge':('post/posters_3.png',1)}
C={};E={}
def entry(k):
    n,i=k
    if n not in C: C[n]=json.load(open(f'../plain/c{n}.json'))
    return ent(n,i,intro.fix(k,C[n]['entries'][i]))
def skind(s,p): return re.findall(r'<section class="page (\w+)',open(f'{s}/index.html').read())[p-1]
def gfile(i):
    f=R+(SP.get(i) or f'prints/{i}.png');return f if os.path.exists(f) else None
ORDER=[];TOC={};START={};MISS=[];chap={}
pg=FIRST
for n,(name,spreads) in M.items():
    START[n]=pg;local=[];kinds=[];files=0;toc=[]
    fixed=[]
    for s in spreads:
        if isinstance(s,tuple) and s[0]=='G' and not gfile(s[1]): MISS.append(s[1]);continue
        fixed.append(s)
    def kf(s):
        if isinstance(s,tuple) and s[0]=='S': return skind(s[1],s[2])
        if isinstance(s,tuple) and s[0] in ('G','X'): return intro.KIND.get(s[1],'light')
        if isinstance(s,tuple) and s[0]=='CON': return 'light'
        if isinstance(s,tuple) and s[0]=='O': return 'light'
        return None
    prev=chap.get('last','dark');ks=[]
    for i,s in enumerate(fixed):
        k=kf(s) or ('light' if prev=='dark' else 'dark');ks.append(k);prev=k
    chap['last']=prev
    # a free spread between two equal neighbours turns over
    for i in range(1,len(ks)-1):
        if not kf(fixed[i]) and ks[i]==ks[i+1]==ks[i-1]: ks[i]='dark' if ks[i]=='light' else 'light'
    plan=[];html=[];data={};opn=None;m=0
    for s,k in zip(fixed,ks):
        if isinstance(s,tuple) and s[0]=='S': ORDER.append([pg,s[1],s[2]]);ORDER.append([pg+1,s[1],s[2]+1]);t=intro.PAPERS.get((s[1],s[2]));toc+= [(t,pg)] if t else [];pg+=2;continue
        if isinstance(s,tuple) and s[0] in ('G','X'):
            for h in (0,1): ORDER.append([pg+h,'IMG',gfile(s[1]),h])
            t=intro.PRINTS.get(s[1]);toc+=[(t,pg)] if t else [];pg+=2;continue
        a,b=m,m+1;img={}
        if isinstance(s,list):
            for i,x in enumerate(s):
                if x[0]=='I': f,h=POST[x[1]];img[i]=(R+f,h);plan.append(dict(e=[],l='Z',p=[a+i]));toc.append((intro.PRINTS[x[1]],pg+i))
                elif x[0]=='BL': data['COL']=dict(id=990,title='How This Book Was Made',text=intro.COL,cap='',facts='',table='',labels=[],nums=[]);plan.append(dict(e=['COL'],l='N',p=[a+i],r=i))
                else:
                    for q in x[:-1]: data[f'{q[0]}:{q[1]}']=d=entry(q);toc.append((d['title'],pg+i))
                    plan.append(dict(e=[f'{q[0]}:{q[1]}' for q in x[:-1]],l=x[-1],p=[a+i],r=i))
        elif s[0]=='O': opn=dict(title=intro.CH[n][0],intro=intro.CH[n][1],src='../../main/open/'+s[1]+'.jpg',pos='50% 50%',id=n);plan.append(dict(e=['O'],l='V',p=[a,b]))
        elif s[0]=='CON': plan.append(dict(e=['CON'],l='Y',p=[a,b]));data['CON']=dict(id=3,title='Contents',src='../../main/open/contents.jpg',list='@@LIST@@')
        elif s[0]=='K':
            d=entry(s[1]);w=s[2];data[f'{s[1][0]}:{s[1][1]}']=d;g=R+'castart/'+w
            for z,ph in (('heads','ph_32'),('fig','ph_23')): f=f'{g}_{z}.jpg';d[z]='../'+os.path.relpath(f,'.') if os.path.exists(f) else f'../ME/{ph}.jpg'
            d['fpos']=intro.FPOS.get(w);plan.append(dict(e=[f'{s[1][0]}:{s[1][1]}'],l='K',p=[a,b],v=s[3]));toc.append((d['title'],pg))
        else:
            d=entry(s[0]);l=s[1];data[f'{s[0][0]}:{s[0][1]}']=d;v=int(l[1:]) if l[0]=='W' else l[1:] if l[0]=='F' else None
            p=dict(e=[f'{s[0][0]}:{s[0][1]}'],l=l if l=='TT' else l[0],p=[a,b]);toc.append((d['title'],pg))
            if v is not None: p['v']=v
            plan.append(p)
        dk='';di=0
        if s[0]=='K':
            from PIL import Image,ImageStat
            di=0 if s[3]=='L' else 1;q=R+f'castart/{s[2]}_fig.jpg'
            if os.path.exists(q):
                im=Image.open(q).convert('L');W,H=im.size;x0=.85 if di else .06
                if ImageStat.Stat(im.crop((int(x0*W),int(.955*H),int((x0+.09)*W),int(.99*H)))).mean[0]>105: dk=' dk'
        j=(pg//2);bd=f'salt{j%4+1}' if k=='light' else f'tar{j%3+1}'
        for i,side in enumerate('lr'):
            html.append(f'<section class="page {k} {side}"><div class="sp"><img class="bd" src="../PL/board/{bd}.jpg"><div class="shade {k}"></div></div><span class="no{dk if i==di else ''}">{pg+i}</span></section>')
            ORDER.append([pg+i,'IMG',*img[i]] if i in img else [pg+i,f'M{n}',m+i+1])
        m+=2;pg+=2
    TOC[n]=toc
    if opn:
        opn['toc']=''.join(f'<li><span>{t}</span><span>{p}</span></li>' for t,p in toc)
    if html:
        os.makedirs(f'M{n}',exist_ok=True);src=json.dumps(dict(big=1,plan=plan,E=data,open=opn or {}),ensure_ascii=False).replace('</','<\\/')
        open(f'M{n}/index.html','w').write(f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>…</title><style>\n{faces}{open("PL/style.css").read()}</style></head><body>{defs}\n'+'\n'.join(html)+f'\n<script type="application/json" id="src">{src}</script><script src="../PL/fit.js"></script></body></html>')
    print(name,pg-START[n],'pages',''.join(k[0] for k in ks))
L=''.join(f'<div class="c s"><b>{t}</b><span>{p}</span></div>' for t,p in TOC[0])+'<div style="height:12pt"></div>'+''.join(f'<div class="c"><b>{intro.CH[n][0]}</b><span>{START[n]}</span><i>{intro.SUB[n]}</i></div>' for n in range(1,8))+''.join(f'<div class="c s"><b>{t}</b><span>{p}</span></div>' for t,p in TOC[8])
f='M0/index.html';h=open(f).read().replace('@@LIST@@',json.dumps(L,ensure_ascii=False)[1:-1].replace('</','<\\/'));open(f,'w').write(h)
N={}
for o in ORDER:
    if o[1]!='IMG': N.setdefault(o[1],{})[str(o[2])]=str(o[0])
json.dump(N,open('ME/numbers.json','w'));json.dump(dict(order=ORDER,toc=TOC,start=START,ch={n:v[0] for n,v in intro.CH.items()}),open('ME/order.json','w'),ensure_ascii=False,indent=0)
print('last page',pg-1,'still to draw',MISS)
