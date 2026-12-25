"""Prove that -VeyStreets changes only what it says it changes.

Draws the city four ways: switch off and on, each with the normal and the -AshStairs
layout. Usage: python3 Tools/streets/preview/check_lane.py [--base REV]
With --base, switch off must also equal that revision, triangle for triangle.
"""
import argparse, hashlib, re, math, subprocess, sys, tempfile
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
a=argparse.ArgumentParser(); a.add_argument('--base'); a=a.parse_args()
HERE=Path(__file__).resolve().parent; ROOT=HERE.parents[2]
LANE={(0,0),(0,1),(-1,1)}; bad=[]
def ok(name,good,note=''):
    print(('ok    ' if good else 'FAIL  ')+name+(f'  ({note})' if note else ''))
    if not good: bad.append(name)
def load(f):
    lots=defaultdict(list); solid=defaultdict(list); kerb={}
    for l in Path(f).read_text().split('\n'):
        k,i,j,*v=l.split(); b=(int(i),int(j)); v=[float(x) for x in v]
        if k=='lot': lots[b].append(tuple(v))
        elif k=='solid': solid[b].append(tuple(v))
        else: kerb[b]=list(zip(v[::2],v[1::2]))
    return lots,solid,kerb
def corners(L,grow=0.):
    (fx,fy,xx,xy,w,d)=L[:6]; mx,my=fx-xy*d/2,fy+xx*d/2
    return [(mx+xx*s*(w/2+grow)-xy*t*(d/2+grow),my+xy*s*(w/2+grow)+xx*t*(d/2+grow)) for s,t in((-1,-1),(1,-1),(1,1),(-1,1))]
def depth(p,q):
    """How far two rectangles overlap, in metres. Below zero they are clear."""
    best=1e9
    for poly in(p,q):
        for k in range(2):
            ax,ay=poly[k+1][0]-poly[k][0],poly[k+1][1]-poly[k][1]; n=math.hypot(ax,ay); ax/=n; ay/=n
            u=[x*ax+y*ay for x,y in p]; v=[x*ax+y*ay for x,y in q]; best=min(best,min(max(u),max(v))-max(min(u),min(v)))
    return best
def inside(p,poly):
    """Distance from a point to the nearest edge, below zero when it is outside."""
    area=sum(poly[i][0]*poly[(i+1)%len(poly)][1]-poly[(i+1)%len(poly)][0]*poly[i][1] for i in range(len(poly))); s=1 if area>0 else -1
    return min(s*((b[0]-a[0])*(p[1]-a[1])-(b[1]-a[1])*(p[0]-a[0]))/max(math.dist(a,b),1e-9) for a,b in zip(poly,poly[1:]+poly[:1]))
with tempfile.TemporaryDirectory() as t:
    def run(key):
        name,on,tool=key; f=f'{t}/{name}.bin'
        subprocess.run([sys.executable,tool,f,'--lots','--on',*on],check=True,capture_output=True)
        return hashlib.sha256(Path(f).read_bytes()).hexdigest(),load(f+'.lots')
    tool=str(HERE/'draw_street.py'); jobs=[('off',[],tool),('on',['VeyStreets'],tool),('ash',['AshStairs'],tool),('ashon',['AshStairs','VeyStreets'],tool)]
    if a.base:
        subprocess.run(['git','-C',str(ROOT),'worktree','add','--detach',t+'/base',a.base],check=True,capture_output=True)
        # The base has no preview tool of its own, so today's is laid over it.
        subprocess.run(['cp','-r',str(HERE.parent),t+'/base/Tools/'],check=True)
        b=Path(t,'base/Source/Torrid/Borough.cpp'); x=b.read_text(encoding='utf-8-sig')
        lane='FirstStreet.inl' in x     # a base that already has the lane must match with the switch on too
        if not lane: Path(t,'base/Source/Torrid/FirstStreet.inl').unlink(missing_ok=True)
        more='' if 'int Lane=0;' in x else '    int Lane=0;\n'
        if 'int Row=0;' not in x: more+='    int Row=0;double Arm=0.,Turn=0.;\n'
        b.write_text(x.replace('    int Arcade=0;\n','    int Arcade=0;\n'+more,1))
        jobs+=[('b_off',[],t+'/base/Tools/streets/preview/draw_street.py'),('b_ash',['AshStairs'],t+'/base/Tools/streets/preview/draw_street.py')]
        if lane: jobs+=[('b_on',['VeyStreets'],t+'/base/Tools/streets/preview/draw_street.py'),('b_ashon',['AshStairs','VeyStreets'],t+'/base/Tools/streets/preview/draw_street.py')]
    try:
        with ThreadPoolExecutor(3) as pool: got=dict(zip([j[0] for j in jobs],pool.map(run,jobs)))
    finally:
        if a.base: subprocess.run(['git','-C',str(ROOT),'worktree','remove','--force',t+'/base'],capture_output=True)
if a.base:
    for n in('off','ash'): ok(f'switch off is the same mesh as {a.base} ({n})',got[n][0]==got['b_'+n][0])
    for n in('on','ashon'):
        if 'b_'+n in got: ok(f'-VeyStreets is the same mesh as {a.base} ({n})',got[n][0]==got['b_'+n][0])
for n,m in(('off','on'),('ash','ashon')):
    (A,SA,_),(B,SB,K)=got[n][1],got[m][1]; print(f'-- {n} against {m}')
    other=[b for b in A if b not in LANE]
    ok('outside the lane blocks only heights change',all(len(A[b])==len(B[b]) and all(x[:6]+x[7:]==y[:6]+y[7:] for x,y in zip(A[b],B[b])) for b in other))
    low=sum(x[6]!=y[6] for b in other for x,y in zip(A[b],B[b])); ok('no building there gets taller',all(y[6]<=x[6] for b in other for x,y in zip(A[b],B[b])),f'{low} lowered')
    new=[(b,L) for b in LANE for L in B[b] if L[12]]; ok('nine hand-made fronts',sorted(L[12] for _,L in new)==list(range(1,10)),str(sorted(int(L[12]) for _,L in new)))
    for b in sorted(LANE):
        kept=[L for L in B[b] if not L[12]]; same=[L for L in kept if any(L[:6]+L[7:10]==M[:6]+M[7:10] for M in A[b])]; gone=[int(M[9]) for M in A[b] if not any(L[:6]==M[:6] for L in B[b])]
        ok(f'{b}: every other building keeps place, number and seed',len(same)==len(kept),f'{len(kept)} kept, replaced {gone}')
        shift=[L for L in kept if not any(L[:6]==M[:6] and L[10]==M[10] for M in A[b])]; ok(f'{b}: and its place in the Directory',not shift,f'{len(shift)} moved')
        ok(f'{b}: one solid for each building',len(SB[b])-len(SA[b])==len(B[b])-len(A[b]),f'{len(SA[b])} to {len(SB[b])}, lots {len(A[b])} to {len(B[b])}')
    worst=max(((depth(corners(L),corners(M)),int(L[9]),int(M[9])) for b,L in new for M in B[b] if M is not L and not(L[12]==M[12])),default=(0,)); ok('no front stands inside another building',worst[0]<.05,f'worst {worst[0]:.2f} m, numbers {worst[1:]}')
    cut={5:2.,8:1.8}; room=[]
    for b,L in sorted(new,key=lambda x:x[1][12]):
        if L[12]==9: continue       # the Playhouse stands on the ground of the building it replaces
        q=corners(L)[:2]; c=cut.get(int(L[12]),0.); pts=[]
        for k in(0,1):              # a cut corner counts at the two ends of the cut
            s=1 if k else -1; out=inside(q[k],K[b])
            pts+=[inside((q[k][0]-L[2]*s*c,q[k][1]-L[3]*s*c),K[b]),inside((q[k][0]-L[3]*c,q[k][1]+L[2]*c),K[b])] if c and out==min(inside(z,K[b]) for z in q) else [out]
        room.append(min(pts)); print(f'      number {int(L[9])}: at least {min(pts):.2f} m of pavement in front')
    ok('at least 1.2 m of pavement before every front',min(room)>=1.2,f'least {min(room):.2f} m')
# The sixteen filmed places have to be open ground in every layout.
print('-- the filmed places'); spots=re.findall(r'\{TEXT\("(\w+)"\),([-\d.]+),([-\d.]+),',(ROOT/'Source/Torrid/StreetViews.inl').read_text().split('RowViews()')[0])
ok('sixteen places',len(spots)==16)
def stands(x,y,solid): return all(not(abs((x-m[0])*c+(y-m[1])*s)<=m[2] and abs(-(x-m[0])*s+(y-m[1])*c)<=m[3]) for v in solid.values() for m in v for c,s in[m[4:6]])
for n,x,y in spots[:-1]:
    wall=[k for k in('off','on','ash','ashon') if not stands(float(x),float(y),got[k][1][1])]; ok(f'{n} is open ground',not wall,' '.join(wall))
# The tea shop: walk it on a 5 cm grid with the game's own walls.
with tempfile.TemporaryDirectory() as t:
    said=subprocess.run([sys.executable,tool,t+'/r.bin','--room'],check=True,capture_output=True,text=True).stdout.split('\n')
walls=[tuple(map(float,x.split()[1:])) for x in said if x.startswith('wall')]; x0,y0,x1,y1=[tuple(map(float,x.split()[1:])) for x in said if x.startswith('bounds')][0]
free=lambda x,y: x0<=x<=x1 and y0<=y<=y1 and not any(a<=x<=c and b<=y<=d for a,b,c,d in walls)
G=.05; seen={(0,30)}; todo=[(0,30)]; print('-- the tea shop'); ok('you arrive on free floor',free(0,1.5))
while todo:
    i,j=todo.pop()
    for p in((i+1,j),(i-1,j),(i,j+1),(i,j-1)):
        if p not in seen and free(p[0]*G,p[1]*G): seen.add(p); todo.append(p)
near=lambda x,y,r: any(math.hypot(i*G-x,j*G-y)<=r for i,j in seen)
for n,x,y,r in(('the door',0,.13,.3),('the counter at the urns',1.3,5.2,.3),('the till',1.3,7.5,.3),('the bench tables',-2.4,2.9,.3),('the notice',-3.2,5.3,.6),('the chained stair',-3.0,5.4,.5),('the boiler',1.6,11.3,.5),('the locked tap',.7,12.6,.5)): ok(f'you can reach {n}',near(x,y,r))
with tempfile.TemporaryDirectory() as t:     # the queue and the shop's people
    subprocess.run(['g++','-std=c++20','-w','-O1','-I',str(HERE),'-I',str(ROOT/'Source/Torrid'),str(HERE/'people.cpp'),'-o',t+'/people'],check=True)
    said=subprocess.run([t+'/people'],capture_output=True,text=True); print('-- the people'); ok('nobody jumps, spins, overlaps or leaves the pavement',not said.returncode,said.stdout.replace('\n','  '))
print('FAILED '+'; '.join(bad) if bad else 'all passed'); sys.exit(bool(bad))
