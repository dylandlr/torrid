"""Play every clip through the game's wrist and cloth solvers and look for skin that comes out of the sleeve.

    python3 Tools/sleeve_sweep.py -- <part> <parts> [look]

The cloth is stepped on every frame, at 60 a second, and the meshes are checked on every third. With look, the player also
looks 70 degrees up and down, swings from side to side, bobs as in a run, and the frames are of uneven length.
Bare: skin that has come level with the cloth or out of it. A hole over skin that lies deeper is not reported: arm_fit.py looks for holes. Through: hand or arm triangles that cut the cloth.
"""
from pathlib import Path
import sys,tempfile,bpy,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy.spatial.transform import Rotation
sys.path.insert(0,str(Path(__file__).resolve().parent))
import test_wrist_twist as wrist
import sleeve_cloth as sc
BLEND=wrist.R/'Art/Cuffs/Arm/Arm.blend'
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else ['0','1'];part,parts=map(int,args[:2]);look='look' in args[2:];rng=np.random.default_rng(7)
bpy.ops.wm.open_mainfile(filepath=str(BLEND),load_ui=False,use_scripts=False)
S=bpy.context.scene;rig=bpy.data.objects['Armature'];rig.data.pose_position='POSE';P=rig.pose.bones;B=rig.data.bones
names=[n if n=='root' else n[:-2]+'.'+n[-1] for n in wrist.NAMES]
bind={b.name:np.array(b.matrix_local) for b in B};undo={n:np.linalg.inv(m) for n,m in bind.items()}
def rows(m):
    out=np.ones((len(names),10))
    for i,n in enumerate(names):
        k=wrist.PARENTS[i];q=m[n] if k<0 else np.linalg.inv(m[names[k]])@m[n];out[i,:3]=q[:3,3];out[i,3:7]=Rotation.from_matrix(q[:3,:3]).as_quat()
    return out
ref=rows(bind)
class Skinned:
    def __init__(s,o):
        me=o.data;me.calc_loop_triangles();s.v=np.array([p.co[:] for p in me.vertices]);s.g=[x.name for x in o.vertex_groups];s.t=np.array([t.vertices[:] for t in me.loop_triangles]);s.m=np.array([t.material_index for t in me.loop_triangles])
        s.i=np.zeros((len(s.v),8),int);s.w=np.zeros((len(s.v),8))
        for p in me.vertices:
            for k,e in enumerate(sorted(p.groups,key=lambda e:-e.weight)[:8]):s.i[p.index,k]=e.group;s.w[p.index,k]=e.weight
        s.w/=s.w.sum(1,keepdims=True)
    def at(s,D):
        T=np.array([D.get(x,np.eye(4)) for x in s.g])[:,:3];o=np.zeros_like(s.v)
        for k in range(8):o+=s.w[:,k,None]*(np.einsum('vij,vj->vi',T[s.i[:,k],:,:3],s.v)+T[s.i[:,k],:,3])
        return o
sleeve,hand=Skinned(bpy.data.objects['SK_CuffsArm']),Skinned(bpy.data.objects['SK_Thenar']);s0,h0=sleeve.v,hand.v
arm=sleeve.m==7;cloth_t=sleeve.t[(sleeve.m!=7)&(sleeve.m!=2)];arm_t=sleeve.t[arm];leg=np.array(wrist.world(ref,'hand_R')[1])[1]
# Where each piece of skin sits along the arm in the bind pose. The hand's own end cap is inside the arm.
def rest(sd):return np.array([[*bind[n+sd][:3,3],*Rotation.from_matrix(bind[n+sd][:3,:3]).as_quat()] for n in sc.NAMES])
elbow=bind['lowerarm.R'][1,3];solver={sd:sc.Sleeve(rest(sd),sd=='.R') for sd in('.R','.L')};shift=sc.L.from_joint(solver['.R'].h,0.)
along=lambda v:v[:,1]-elbow+shift
used=np.unique(arm_t);straight=used[(sleeve.v[used][:,1]>elbow+4)];cover_arm=used[np.isin(used,np.unique(arm_t))]
hs=along(hand.v);cover_hand=np.flatnonzero((hs>21.2)&(hs<23.9))   # the cuff slides, and may ride up the wrist by 2 cm
palm_t=hand.t[(hs[hand.t].min(1)>21.2)]
# The sleeve's open shoulder end, which the player never sees: a lid over it, so a ray that leaves that way can be told apart
# The rim is slanted, so it is taken from the mesh itself: the edges that only one piece of cloth uses, nearest the shoulder
_,weld=np.unique(s0.round(3),axis=0,return_inverse=True);weld=weld.ravel();uses={}
for f in cloth_t:
    for x,y in zip(f,(*f[1:],f[0])):
        if weld[x]!=weld[y]:uses.setdefault((min(weld[x],weld[y]),max(weld[x],weld[y])),[]).append((x,y))
rim=np.array([e[0] for e in uses.values() if len(e)==1]);rim=rim[along(s0[rim].mean(1))<4];lids=[rim[s0[rim[:,0]][:,0]*q>0] for q in(1,-1)]
for e in lids:
    ends=np.bincount(np.unique(weld[e],return_inverse=True)[1].ravel());assert len(e)>40 and (ends%2==0).all(),'the shoulder rim is not a closed loop'
def lid(s):
    v=[];f=[]
    for e in lids:
        o=len(v);c=s[e].mean((0,1));v+=[c]
        for x,y in e:v+=[s[x],s[y]];f.append((o,len(v)-2,len(v)-1))
    return BVHTree.FromPolygons([tuple(x) for x in v],f,all_triangles=True)
clips=[a for a in bpy.data.actions];jobs=clips[part::parts];total=0;seen_out=dict(inside=0,shoulder=0);worst=[];seen=set()
for a in jobs:
    f0,f1=map(int,a.frame_range);rig.animation_data.action=a;poses=[]
    for f in range(f0,f1+1):S.frame_set(f);poses.append({b.name:np.array(b.matrix) for b in P if not b.name.startswith('cloth')})
    key=round(sum(float(np.abs(m['hand.R']).sum()+np.abs(m['hand.L']).sum()) for m in poses),2)
    if key in seen:continue
    seen.add(key);before=[rows(m) for m in poses]
    with tempfile.TemporaryDirectory() as folder:ok,after=wrist.run(wrist.build(folder),wrist.NAMES,wrist.PARENTS,ref,before)
    assert ok;bare=through=0;jump=0;last=None
    for sd in solver:solver[sd]=sc.Sleeve(rest(sd),sd=='.R')
    clock=0.;was=None
    for k,now in enumerate(after):
        dt=(1+rng.uniform(-.2,.2))/60 if look else 1/60;clock+=dt
        view=Rotation.from_euler('zx',[60*np.sin(3.1*clock),70*np.sin(1.7*clock)],degrees=True) if look else Rotation.identity()
        at=np.array([4*np.sin(5*clock),300*clock,5*np.sin(17*clock)]) if look else np.zeros(3)
        carry=None if was is None else [*(view.inv()*was[0]).as_quat(),*view.inv().apply(was[1]-at)];was=(view,at);down=view.inv().apply([0,0,-1])
        m={n:x for n,x in poses[k].items()}   # the solver leaves the fingers alone, and the hand where it was
        for n in names:
            r,t=wrist.world(now,n.replace('.','_'));x=np.eye(4);x[:3,:3]=r.as_matrix();x[:3,3]=t;m[n]=x
        D={n:m[n]@undo[n] for n in m};pts=[]
        for sd in solver:
            solver[sd].step(np.array([[*m[n+sd][:3,3],*Rotation.from_matrix(m[n+sd][:3,:3]).as_quat()] for n in sc.NAMES]),down,dt,carry);g=solver[sd].get();pts.append(g[:,:3])
            for q in range(sc.RN):
                if q in sc.FIRM:continue
                for c in range(sc.AN):
                    n=f'cloth_{q:02d}_{c:02d}{sd}';v=g[q*sc.AN+c];x=np.eye(4);x[:3,:3]=Rotation.from_quat(v[3:]).as_matrix();x[:3,3]=v[:3]-x[:3,:3]@bind[n][:3,3];D[n]=x
        if k%3:continue
        s,h=sleeve.at(D),hand.at(D);tree=BVHTree.FromPolygons(s.tolist(),cloth_t.tolist(),all_triangles=True);shut=lid(s)
        def out(v,t,which,what):
            n=np.zeros_like(v);c=np.cross(v[t[:,1]]-v[t[:,0]],v[t[:,2]]-v[t[:,0]])
            for i in range(3):np.add.at(n,t[:,i],c)
            found=[]
            for i in which:
                if tree.ray_cast(Vector(v[i]),Vector(n[i]/max(np.linalg.norm(n[i]),1e-9)),6.)[0] is not None:continue
                # Deep in a bent elbow the skin faces along the sleeve and sees out of its end. Being under the cloth is what counts.
                p,q,_,d=tree.find_nearest(Vector(v[i]))
                if (Vector(v[i])-p).dot(q)<=-.3 or d>=4:continue
                u=Vector(n[i]).normalized();far=tree.ray_cast(Vector(v[i]),u,80.);end=shut.ray_cast(Vector(v[i]),u,80.)
                if far[0] is not None and far[1].dot(u)>0:seen_out['inside']+=1;continue   # the far wall of the same sleeve, from within
                if far[0] is None and end[0] is not None:seen_out['shoulder']+=1;continue
                found.append(i);r0=s0 if what=='arm' else h0
                print('BARE',a.name,k,what,'R' if r0[i,0]>0 else 'L','along',round(float(along(r0[i:i+1])[0]),2),'nearest cloth',round(d,2),flush=True)
            return found
        b=out(s,arm_t,cover_arm,'arm')+out(h,hand.t,cover_hand,'hand');t=len(tree.overlap(BVHTree.FromPolygons(h.tolist(),palm_t.tolist(),all_triangles=True)))
        skin=tree.overlap(BVHTree.FromPolygons(s.tolist(),arm_t.tolist(),all_triangles=True))
        total+=1;bare=max(bare,len(b));through=max(through,t);worst.append((len(b),t,len(skin),a.name,k))
    print('CLIP',a.name,len(after),'frames, most bare points',bare,'most hand triangles through the cloth',through,'arm triangles',max(w[2] for w in worst if w[3]==a.name),flush=True)
print('Skin that only sees along the inside of the sleeve:',seen_out)
print('DONE',total,'checked, worst',sorted(worst,reverse=True)[:4])
