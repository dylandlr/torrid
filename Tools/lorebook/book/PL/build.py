# python3 PL/build.py [chapters]: writes P1..P12/index.html from ../plain/c*.json
import json,re,os,sys
from PIL import Image
sys.path.insert(0,'PL')
from plans import PLAN,POS,NUMS,XP,WIDE
src=open('S5a/index.html').read()
defs=re.search(r'<svg width="0" height="0".*?</defs></svg>',src,re.S)[0]
faces=''.join(m[0]+'\n' for m in re.finditer(r"@font-face\{font-family:'(goudy|garam|garami|garamb)';[^}]*\}",src))
PG=json.load(open('pages.json')) if os.path.exists('pages.json') else {}
def art(p):
    i=p.get('id') or p.get('reuse');i=WIDE.get(i,i)
    f=f'PL/art/{i}.jpg'
    if not os.path.exists(f):
        a={'4:5':.8,'3:2':1.5,'16:9':1.78,'1:1':1}[p.get('aspect','4:5')];f=f'PL/art/ph_{p.get("aspect","4:5").replace(":","")}.jpg'
        if not os.path.exists(f): Image.new('RGB',(int(800*a),800),(150,90,30)).save(f)
    s=Image.open(f).size;return '../'+f,s[0]/s[1],i
def table(t,cls):
    h='<tr>'+''.join(f'<th>{c}</th>' for c in t[0])+'</tr>'+''.join('<tr>'+''.join(f'<td>{c}</td>' for c in r)+'</tr>' for r in t[1:])
    return f'<table class="tb {cls}">{h}</table>'
def ent(n,k,e,raw=0):
    d=dict(id=n*40+k,title=e['title'],text=e.get('text',[]),cap=e.get('caption') or '',facts=''.join(f'<div class="fx"><i>{a}</i><span>{b[:1].upper()+b[1:]}</span></div>' for a,b in e.get('facts') or []),table='',labels=[re.sub(r'^(\d+)\. ',r'<b>\1</b> ',l) for l in e.get('labels') or []] or None)
    t=e.get('table') or []
    if t: d['table']=table(t,'sm');d['tablew']=table(t,'big' if len(t)<9 and len(t[0])<4 else '');d['rows']=len(t)-1
    if not raw and (n,k) in XP: e=dict(e,pic={'reuse':XP[n,k][0]});d['cap']=XP[n,k][1]
    if e.get('pic'):
        d['src'],d['ar'],i=art(e['pic']);d['pos']=POS.get(i,'50% 50%');d['nums']=NUMS.get(i,[])
    return d
def build(n):
    c=json.load(open(f'../plain/c{n}.json'));E={str(k):ent(n,k,e) for k,e in enumerate(c['entries'])}
    plan=[];pages=[];pos=0;where={}
    def add(e,l,ps,**k): plan.append(dict(e=[str(x) for x in e],l=l,p=ps,**k));[where.setdefault(x,ps[0]) for x in e]
    for s in PLAN[n]:
        a,b=pos,pos+1
        if s[0]=='O': add(['O'],'O',[a,b]);op=s
        elif len(s)==2 and isinstance(s[1],str): 
            l=s[1];v=int(l[1:]) if l[0]=='W' else l[1:] if l[0]=='F' else None
            add([s[0]],l if l=='TT' else l[0],[a,b],v=v)
        else:
            for i,x in enumerate(s):
                add(x[:-1],x[-1],[pos+i],r=i)
        pos+=2
    for p in plan:
        if 'v' in p and p['v'] is None: del p['v']
    j=op[1];q=ent(n,j,dict(c['entries'][j],xp=0),1) if isinstance(j,int) else None
    o=dict(id=n*40+39,title=c['title'],intro=c['intro'],open=op[2])
    if q: o.update(src=q['src'],ar=q['ar'],pos=POS.get(('open',n),'50% 50%'),nums=[])
    else: o['src'],o['ar'],_=art({'reuse':j});o['pos']=POS.get(('open',n),'50% 50%')
    order=sorted(where,key=lambda k:where[k]) 
    o['toc']=''.join(f"<li><span>{E[str(k)]['title']}</span><span>{PG.get(f'P{n}:{k}','00')}</span></li>" for k in order if k!='O')
    miss=set(range(len(c['entries'])))-set(k for k in where if k!='O')
    if miss: print('NOT PLACED',n,miss)
    base=lambda s:('light',f'salt{(s//2+n)%4+1}') if (s+n)%2==0 else ('dark',f'tar{(s//2+n)%3+1}')
    # chapters open on salt
    for s in range(pos//2):
        kind,bd=(('light',f'salt{(s//2+n)%4+1}') if s%2==0 else ('dark',f'tar{(s//2+n)%3+1}'))
        for side in 'lr': pages.append(f'<section class="page {kind} {side}"><div class="sp"><img class="bd" src="../PL/board/{bd}.jpg"><div class="shade {kind}"></div></div><span class="no">{len(pages)+1}</span></section>')
    os.makedirs(f'P{n}',exist_ok=True)
    o=dict(o,title=o['title'].replace(' to the ',' to\u00a0the '))
    data=json.dumps(dict(plan=plan,E=E,open=o),ensure_ascii=False).replace('</','<\\/')
    open(f'P{n}/index.html','w').write(f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>…</title><style>\n{faces}{open("PL/style.css").read()}</style></head><body>{defs}\n'+'\n'.join(pages)+f'\n<script type="application/json" id="src">{data}</script><script src="../PL/fit.js"></script></body></html>')
    return pos,{k:w+1 for k,w in where.items()},[e['title'] for e in c['entries']],c['title']
if __name__=='__main__':
    m={}
    for n in (map(int,sys.argv[1:]) if len(sys.argv)>1 else sorted(PLAN)):
        p,w,t,ti=build(n);print(n,p,'pages')
        m[n]=dict(pages=p,where={str(k):v for k,v in w.items()},titles=t,title=ti)
    f='PL/where.json';o=json.load(open(f)) if os.path.exists(f) else {};o.update({str(k):v for k,v in m.items()});json.dump(o,open(f,'w'),ensure_ascii=False)
