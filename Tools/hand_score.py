"""Score the first-person hands against measurements of real hands: 87 readings, each with a source in Docs/HandStudy.md.

    python hand_score.py Hands.blend [-v] [--old-angles]      (Blender's Python module, numpy and scipy, about 3 s)

A reading scores 1 inside its band and falls to 0 three steps outside it. Lengths are in mm for a hand 178 mm long, which is ours.
Set before the hand was changed, so change the hand and not the bands. Works on the plain Thenar hand and on ThenarFlex.
"""
import sys,numpy as np
from pathlib import Path
from scipy.spatial import ConvexHull,cKDTree
sys.path.insert(0,str(Path(__file__).resolve().parent))
from hand_flex import DIGITS,FINGERS,Sheet,nail_roll,normals,unit
# The targets stand on their own here, so that a change in hand_flex.py cannot move them.
PIP_B=dict(index=19.4,middle=19.6,ring=18.2,pinky=15.9);PIP_D=dict(index=17.8,middle=18.3,ring=17.3,pinky=15.3)
DIP_B=dict(index=17.0,middle=17.0,ring=15.8,pinky=14.5);DIP_D=dict(index=14.0,middle=14.4,ring=13.6,pinky=12.3)
LEN=dict(index=68.0,middle=77.4,ring=72.2,pinky=55.4)     # crotch to tip
# Flex, turn and lean of every joint, as in ViewHands.h. OLD is fitted to the plain hand, NEW to ThenarFlex.
OLD=dict(fist=dict(thumb=[(-5,10,-31),(24,0,-7),(12,24,-13)],index=[(83,0,-17),(111,0,1),(54,0,0)],middle=[(85,0,-11),(115,0,2),(56,0,0)],ring=[(84,0,-1),(113,0,4),(50,0,0)],pinky=[(75,0,11),(108,0,-1),(45,0,0)]),
    grip=dict(thumb=[(4,1,-34),(28,-5,-9),(11,26,-13)],index=[(52,0,-14),(68,0,1),(35,0,0)],middle=[(64,0,-8),(82,0,2),(35,0,0)],ring=[(66,0,-1),(80,0,4),(34,0,0)],pinky=[(60,0,9),(69,0,-1),(30,0,0)]))
NEW=dict(fist=dict(thumb=[(-3,9,-31),(25,-1,-7),(12,23,-13)],index=[(81,-2,-15),(109,0,2),(53,0,0)],middle=[(84,-1,-10),(118,0,2),(56,0,0)],ring=[(84,-1,-3),(114,0,3),(51,0,0)],pinky=[(75,-2,9),(109,0,-2),(45,0,0)]),
    grip=dict(thumb=[(7,1,-48),(33,-6,-9),(11,24,-12)],index=[(53,2,-14),(66,0,2),(43,0,0)],middle=[(67,1,-7),(81,0,3),(40,0,0)],ring=[(67,0,-1),(78,0,4),(34,0,0)],pinky=[(59,0,10),(63,0,-1),(30,0,0)]))
def box(u):h=u[ConvexHull(u).vertices];return h,np.linalg.norm(h-np.roll(h,1,0),axis=1).sum()
def volume(v,f):a,b,c=v[f[:,0]],v[f[:,1]],v[f[:,2]];return (np.cross(a,b)*c).sum()/6
def score(H,FIST,HILT):
    S=Sheet(H);r=[]
    def add(group,name,val,lo,hi,unit_,w=1.):r.append((group,name,float(val),lo,hi,unit_,w))
    for d in FINGERS:
        roll=nail_roll(H,d);P=H.P[d];add('joint',f'{d} nail turned from the hinge',abs(roll),0,10,5)
        for j,B,D,nm in((1,PIP_B,PIP_D,'PIP'),(2,DIP_B,DIP_D,'DIP')):
            a=unit(P[j+1]-P[j-1]);x=unit(np.array((1.,0,0))-a*a[0]);z=np.cross(x,a);c=S.cut(P[j],a,S.fing[d]>.5);q=S.at(c)-P[j];u=np.array((q@x,q@z)).T*10
            X,Z=np.eye(2);h,per=box(u);b,e=np.ptp(h@X),np.ptp(h@Z)
            add('size',f'{d} {nm} breadth',b,B[d]-.7,B[d]+.7,1.);add('size',f'{d} {nm} depth',e,D[d]-.7,D[d]+.7,1.)
            up=(h@Z).max();dn=-(h@Z).min();add('joint',f'{d} {nm} joint depth from back',dn/(up+dn),.42,.56,.06)
            add('joint',f'{d} {nm} joint off centre',abs((h@X).max()+(h@X).min())/2,0,1.,1.,.5)
    P=H.P['thumb'];a=unit(P[3]-P[1]);x=unit(np.cross(a,(0,0,1)));z=np.cross(x,a);q=S.at(S.cut(P[2],a,S.fing['thumb']>.5))-P[2];h,per=box(np.array((q@x,q@z)).T*10)
    th=np.radians(np.arange(0,180,2));w=np.array([np.ptp(h@(np.cos(t),np.sin(t))) for t in th]);add('size','thumb IP breadth',w.max(),20.8,23.4,1.,2);add('size','thumb IP depth over breadth',w[(w.argmax()+45)%90]/w.max(),.72,.92,.05)
    # palm at the knuckles
    m=(S.fing['thumb']<.2);k0=np.mean([H.P[d][0] for d in FINGERS],0);lat=unit(H.P['index'][0]-H.P['pinky'][0]);ax=np.array((-lat[1],lat[0],0.));ax*=np.sign(ax[1])
    q=S.at(S.cut(H.P['index'][0]-ax*.3,ax,m))*10;h,per=box(np.array((q@lat,q[:,2])).T);add('size','hand breadth at knuckles',np.ptp(h[:,0]),81.5,86.5,2.,2);add('size','hand girth at knuckles',per,190,200,4.,2)
    p=H.P['middle'][0];q=q[np.abs((q/10-p)@lat)<.35];add('size','thickness at middle knuckle',np.ptp(q[:,2]),28.2,31.2,1.5,2)
    # webs
    web={}
    for a_,b_ in zip(FINGERS,FINGERS[1:]):
        A,B=H.P[a_],H.P[b_];mid=(A+B)/2;dr=unit(mid[1]-mid[0]);no=unit(np.cross(dr,(0,0,1)));q=S.at(S.cut(mid[0],no,np.ones(len(H.v),bool)));t=(q-mid[0])@dr;web[a_,b_]=mid[0]+dr*t[(t>0)&(t<3.4)].max()
    tip={d:H.v[(H.W[:,H.g.index(f'{d}_03.R')]>.9)] for d in FINGERS}
    W4=list(web.values());cr=dict(index=[W4[0]],middle=W4[:2],ring=W4[1:],pinky=[W4[2]])
    for d in FINGERS:
        a=unit(H.P[d][3]-H.P[d][0]);add('size',f'{d} crotch to tip',10*((tip[d]@a).max()-np.mean([c@a for c in cr[d]])),LEN[d]*.95,LEN[d]*1.05,2.)
    # deformation
    V0=volume(H.v,H.f);N0=normals(H.v,H.f);full=H.pose(FIST);hold=H.pose(HILT)
    for nm,A,vp in(('fist',FIST,full),('grip',HILT,hold)):
        Bn=H.bones(A)
        for d in FINGERS:
            Q=H.P[d];one={k:([(0,0,0)]*3 if k!=d else A[d]) for k in DIGITS};v1=H.pose(one);root=(H.v-Q[0])@unit(Q[1]-Q[0])
            fv=fingvol(H,S,d);add('bend',f'{nm} {d} volume kept',1+(volume(v1,H.f)-V0)/fv,.94,1.06,.06)
            for j,jn in((0,'MCP'),(1,'PIP'),(2,'DIP')):
                R,t=Bn[f'{d}_0{j+1}.R'];c=R@Q[j]+t;hin=H.hinge(d);al=unit(Q[j+1]-Q[j]);back=np.array((0,0,-1.));rel=H.v-Q[j]
                k=(rel@back>.15)&(np.abs(rel@hin)<.33)&(np.abs(rel@al)<(.9 if j==0 else .7))&(S.fing[d]>(0. if j==0 else .5))&(N0@back>.5)
                ra=np.linalg.norm(vp[k]-c,axis=1)/np.linalg.norm(rel[k],axis=1);add('bend',f'{nm} {d} {jn} back of the joint held out',np.quantile(ra,.03),.94,1.12,.05)
        # skin over the back of the finger
        for d in FINGERS:
            Q=H.P[d];hin=H.hinge(d);c=S.cut(Q[0],hin,(H.W[:,H.g.index('hand.R')]<.5));p=S.at(c);a=unit(Q[3]-Q[0]);t=(p-Q[0])@a;e=(Q[2]-Q[0])@a+.6;bk=(p[:,2]-Q[0][2]<0)&(t>0)&(t<e);o=np.argsort(t[bk]);line=lambda q:np.linalg.norm(np.diff(q[bk][o],axis=0),axis=1).sum()
            if nm=='fist':add('bend',f'{nm} {d} skin over the back, growth',line(S.at(c,vp))/line(p)-1,.12,.42,.05,.5)
    # neighbours in the fist: they touch and do not cross
    nf=normals(full,H.f)
    for a_,b_ in zip(FINGERS,FINGERS[1:]):
        for j in(1,2):
            A_=H.W[:,H.g.index(f'{a_}_0{j+1}.R')]>.6;B_=S.fing[b_]>.9;T=cKDTree(full[B_]);dd,i=T.query(full[A_]);s=((full[A_]-full[B_][i])*nf[B_][i]).sum(1);g=np.sort(np.where(s<0,-dd,dd))[:8].mean()*10
            add('touch',f'fist {a_} and {b_} bone {j+1} gap',g,-1.2,.8,.7)
    return r
def fingvol(H,S,d):
    Q=H.P[d];a=unit(Q[3]-Q[0]);t=np.linspace(.8,np.dot(Q[3]-Q[0],a)+.35,24);ar=[]
    for k in t:
        q=S.at(S.cut(Q[0]+a*k,a,S.fing[d]>.5));
        if len(q)<8:ar.append(0);continue
        x=unit(np.cross(a,(0,0,1)));z=np.cross(x,a);ar.append(ConvexHull(np.array((q@x,q@z)).T).volume)
    return np.trapezoid(ar,t)
def points(r):                                           # 1 inside the band, falling to 0 three scales outside it
    e=lambda q:max(q[3]-q[2],q[2]-q[4],0)/q[5];return [max(0,1-e(q)/3) for q in r]
W=dict(size=35,joint=15,bend=40,touch=10)
def total(r):
    p=points(r);out={g:100*sum(q[6]*k for q,k in zip(r,p) if q[0]==g)/sum(q[6] for q in r if q[0]==g) for g in W};out['all']=sum(W[g]*out[g] for g in W)/100;return out
if __name__=='__main__':
    import bpy
    from flex_fit import read
    bpy.ops.wm.open_mainfile(filepath=sys.argv[1],load_ui=False,use_scripts=False);obj=next(o for o in bpy.data.objects if o.name in('SK_Thenar','SK_ThenarFlex'))
    A=NEW if obj.name.endswith('Flex') and '--old-angles' not in sys.argv else OLD;r=score(read(bpy.data.objects['Armature'],obj),A['fist'],A['grip'])
    if '-v' in sys.argv:
        for q,k in zip(r,points(r)):print(f'{q[0]:6}{q[1]:46}{q[2]:8.2f}  {q[3]:.2f} to {q[4]:.2f}  {k:.2f}')
    print(obj.name,{k:round(v,1) for k,v in total(r).items()},'in band',sum(k==1 for k in points(r)),'of',len(r))
