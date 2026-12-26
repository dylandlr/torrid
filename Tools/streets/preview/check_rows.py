"""Prove what -VeyRows does to the twelve blocks, and that it touches nothing else.

Usage: python3 Tools/streets/preview/check_rows.py
Draws the city with -VeyStreets alone and with -VeyRows added, in both layouts.
"""
import hashlib, math, re, subprocess, sys, tempfile
from collections import defaultdict, deque
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
HERE=Path(__file__).resolve().parent; ROWS={(i,j) for i in(-1,0,1) for j in range(4)}; bad=[]
def ok(name,good,note=''):
    print(('ok    ' if good else 'FAIL  ')+name+(f'  ({note})' if note else ''))
    if not good: bad.append(name)
def load(f):
    lots=defaultdict(list); solid=defaultdict(list); kerb={}
    for l in Path(f).read_text().split('\n'):
        k,i,j,*v=l.split(); b=(int(i),int(j)); v=[float(x) for x in v]
        if k=='lot': lots[b].append(tuple(v))
        elif k=='solid': solid[b].append(tuple(v))
        elif k=='kerb': kerb[b]=list(zip(v[::2],v[1::2]))
    return lots,solid,kerb
kind=lambda L:int(L[13])&7
def ring(L):
    """A house's ground in world metres, the bent plan of a corner house included."""
    fx,fy,xx,xy,w,d=L[:6]; put=lambda x,y:(fx+xx*x-xy*y,fy+xy*x+xx*y)
    if kind(L)!=5: return [put(-w/2,0),put(w/2,0),put(w/2,d),put(-w/2,d)]
    arm,t=L[14:16]; s,c=math.sin(t),math.cos(t); cut=w/2/c; y=-cut*s; deep=arm*c/s
    p=[(-c*arm,y+s*arm),(-c*cut,0),(c*cut,0),(c*arm,y+s*arm)]
    p+=[(0,y+s*arm+deep*c)] if deep<10.4 else [(c*arm-s*10,y+s*arm+c*10),(-c*arm+s*10,y+s*arm+c*10)]
    return [put(*q) for q in p]
def depth(p,q):
    best=1e9
    for poly in(p,q):
        for k in range(len(poly)):
            a,b=poly[k],poly[(k+1)%len(poly)]; n=math.dist(a,b); ax,ay=(b[0]-a[0])/n,(b[1]-a[1])/n; ax,ay=-ay,ax
            u=[x*ax+y*ay for x,y in p]; v=[x*ax+y*ay for x,y in q]; best=min(best,min(max(u),max(v))-max(min(u),min(v)))
    return best
def inside(p,poly):
    return min(((b[0]-a[0])*(p[1]-a[1])-(b[1]-a[1])*(p[0]-a[0]))/max(math.dist(a,b),1e-9) for a,b in zip(poly,poly[1:]+poly[:1]))
def hit(p,S): return any(abs((p[0]-o[0])*o[4]+(p[1]-o[1])*o[5])<o[2] and abs(-(p[0]-o[0])*o[5]+(p[1]-o[1])*o[4])<o[3] for o in S)
with tempfile.TemporaryDirectory() as t:
    def run(key):
        name,on=key; f=f'{t}/{name}.bin'
        subprocess.run([sys.executable,str(HERE/'draw_street.py'),f,'--lots','--on',*on],check=True,capture_output=True)
        return hashlib.sha256(Path(f).read_bytes()).hexdigest(),load(f+'.lots')
    jobs=[('lane',['VeyStreets']),('rows',['VeyStreets','VeyRows']),('alone',['VeyRows']),('off',[]),('ash',['VeyStreets','AshStairs']),('ashrows',['VeyStreets','VeyRows','AshStairs'])]
    with ThreadPoolExecutor(3) as pool: got=dict(zip([j[0] for j in jobs],pool.map(run,jobs)))
ok('-VeyRows without -VeyStreets does nothing',got['alone'][0]==got['off'][0])
for n,m in(('lane','rows'),('ash','ashrows')):
    A,SA,_=got[n][1]; B,SB,K=got[m][1]; print(f'-- {n} against {m}')
    ok('outside the twelve blocks every building and solid is the same',all(A[b]==B[b] and SA[b]==SB[b] for b in A if b not in ROWS))
    worst=(0,); shut=[]; thin=[]; soft=0; trade=roof=0; far=[]; fill=total=0.; sealed=[]; count=[]; names=[]; heights=[]
    for b in sorted(ROWS):
        named=lambda L:L[11] or L[12] or L[6]>7
        for L in A[b]:
            if named(L) and L not in B[b]: names.append((b,int(L[9])))
        count.append(len(B[b])); R=[ring(L) for L in B[b]]; new=[L for L in B[b] if L[13]]; heights+=[int(L[6]) for L in new]
        for x in range(len(R)):
            for y in range(x): worst=max(worst,(depth(R[x],R[y]),b,int(B[b][x][9]),int(B[b][y][9])))
        for L,r in zip(B[b],R):
            if not L[13]: continue
            thin.append(min(inside(p,K[b]) for p in r))
            # Every point half a metre inside a house has to stop a walker.
            xs,ys=zip(*r)
            for u in range(int(max(xs)-min(xs))*2):
                for v in range(int(max(ys)-min(ys))*2):
                    p=(min(xs)+u/2,min(ys)+v/2)
                    if inside(p,r)>.5 and not hit(p,SB[b]): soft+=1
        for L in B[b]:
            # Homes and workshops are locked and their drawn door stands to one side.
            half=L[4]/2; side=1 if int(L[8])%997%2 else -1; mid=side*(half-(1.55 if kind(L)==2 else 2.6)) if kind(L) in(2,3) else 0
            # As RowHome draws it: the other side when a porch column stands before the door.
            if kind(L)==2 and hit((L[0]+L[2]*mid+L[3]*1.6,L[1]+L[3]*mid-L[2]*1.6),SB[b]): mid=-mid
            for off in(.86,1.41,1.72):
                p=(L[0]+L[2]*mid+L[3]*off,L[1]+L[3]*mid-L[2]*off)
                # What stood in the way before the rows is not theirs.
                if hit(p,SB[b]) and not(L in A[b] and hit(p,SA[b])): shut.append((b,int(L[9]),off))
        # Order round the block, for repeats among five neighbours.
        k=K[b]; cx,cy=sum(p[0] for p in k)/len(k),sum(p[1] for p in k)/len(k); o=sorted(new,key=lambda L:math.atan2(L[1]-cy,L[0]-cx))
        # The pavement line, walked in steps of a quarter metre: is there a building within five metres?
        for a,c in zip(k,k[1:]+k[:1]):
            n=int(math.dist(a,c)*4)
            for q in range(n):
                p=(a[0]+(c[0]-a[0])*q/n,a[1]+(c[1]-a[1])*q/n); total+=1; far_=min(max(0,-inside(p,r)) for r in R) if R else 99; fill+=far_<5+1e-6
        # Flood the open ground from the kerb. A door behind the row has to be reached.
        S=SB[b]; x0,y0=min(p[0] for p in k),min(p[1] for p in k); G=.35; free=lambda c:(lambda p:inside(p,k)>0 and not hit(p,S))((x0+c[0]*G,y0+c[1]*G)); seen=set(); todo=deque()
        for a,c in zip(k,k[1:]+k[:1]):
            for q in range(1,20):
                m=(a[0]+(c[0]-a[0])*q/20,a[1]+(c[1]-a[1])*q/20); c0=(round((m[0]+(cx-m[0])*.012-x0)/G),round((m[1]+(cy-m[1])*.012-y0)/G))
                if c0 not in seen and free(c0): seen.add(c0); todo.append(c0)
        while todo:
            c=todo.popleft()
            for d in((1,0),(-1,0),(0,1),(0,-1)):
                e=(c[0]+d[0],c[1]+d[1])
                if e not in seen and free(e): seen.add(e); todo.append(e)
        for L in B[b]:
            g=(round((L[0]+L[3]*1.41-x0)/G),round((L[1]-L[2]*1.41-y0)/G))
            if inside((L[0]+L[3]*1.41,L[1]-L[2]*1.41),k)>0 and not any((g[0]+u,g[1]+v) in seen for u in(-1,0,1) for v in(-1,0,1)): sealed.append((b,int(L[9])))
    ok('halls, hand-made fronts and landmarks stay',not names,str(names))
    ok('no block has more than 48 doors',max(count)<=48,f'{min(count)} to {max(count)}')
    ok('new houses are three to seven storeys',min(heights)>=3 and max(heights)<=7,f'{len(heights)} houses, average {sum(heights)/len(heights):.1f}')
    ok('no house stands inside another',worst[0]<.05,f'worst {worst[0]:.2f} m, {worst[1:]}')
    ok('at least 1.2 m of pavement everywhere',min(thin)>=1.2,f'least {min(thin):.2f} m')
    ok('no soft walls',soft==0,f'{soft} open points'); ok('every door can be walked up to',not shut,str(shut[:6]))
    ok('every door can be reached from the street',not sealed,str(sealed[:8]))
    ok('a building within 5 m of the kerb line along 90%',fill/total>=.9,f'{fill/total:.0%}')
# Whoever films the rows has to be able to stand there with the rows and without them.
text=(HERE.parents[2]/'Source/Torrid/StreetViews.inl').read_text().split('RowViews()')[1]; spots=re.findall(r'\{TEXT\("(\w+)"\),([-\d.]+),([-\d.]+),',text)
walls=[n for n,x,y in spots for k in('off','lane','rows') if any(hit((float(x),float(y)),s) for s in got[k][1][1].values())]
ok('eight filmed places on open ground',len(spots)==8 and not walls,str(walls))
# -LaneWalk goes nine metres straight ahead from three of the filmed places.
import math
source=(HERE.parents[2]/'Source/Torrid/StreetViews.inl').read_text(); all_=[(n,float(x),float(y),float(w)) for n,x,y,_,w in re.findall(r'\{TEXT\("(\w+)"\),([-\d.]+),([-\d.]+),([-\d.]+),([-\d.]+)\}',source)]
walks=[v for v in all_ if v[0] in('RowTwo','RowOne','LaneFromHall')]; ran=[]
for n,x,y,w in walks:
    for q in range(181):
        at=(x+math.cos(math.radians(w))*q*.05,y+math.sin(math.radians(w))*q*.05)
        if any(hit(at,s) for s in got['rows'][1][1].values()): ran.append(f'{n} at {q*.05:.1f} m'); break
ok('three walks of nine metres run into nothing',len(walks)==3 and not ran,str(ran))
print('all passed' if not bad else f'{len(bad)} failed'); sys.exit(bool(bad))
