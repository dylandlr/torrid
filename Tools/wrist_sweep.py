"""Run the game's own wrist solver on the authored frames, then look for contacts on the deformed meshes.

    python3 Tools/wrist_sweep.py -- <part> <parts>

Counts skin through skin and skin through each Thenar sleeve, and the wrist's smallest cross-section against rest.
Walk, run and breath are sampled at every third frame.
The examine clip runs twice, the second time with the pitch that InspectWrist adds in the game.
"""
from pathlib import Path
from math import radians
import sys,tempfile,bpy,numpy as np
from mathutils.bvhtree import BVHTree
from scipy.spatial import ConvexHull
from scipy.spatial.transform import Rotation
sys.path.insert(0,str(Path(__file__).resolve().parent))
import test_wrist_twist as wrist
R=wrist.R
part,parts=map(int,sys.argv[sys.argv.index('--')+1:]) if '--' in sys.argv else (0,1)
bpy.ops.wm.open_mainfile(filepath=str(wrist.BLEND),load_ui=False,use_scripts=False)
S=bpy.context.scene;rig=bpy.data.objects['Armature'];rig.data.pose_position='POSE';P=rig.pose.bones;B=rig.data.bones
clips=[a.name for a in bpy.data.actions]   # the sleeve files bring copies of the examine clip
SLEEVES=[('Tessera/Thenar/Tailor.blend','SK_Tessera'),('Cuffs/Thenar/Cuffs.blend','SK_CuffsThenar')]
for f,n in SLEEVES:
    with bpy.data.libraries.load(str(R/'Art'/f)) as (_,into):into.objects=[n]
    assert into.objects[0],f
def arrays(o):
    me=o.data;me.calc_loop_triangles();v=np.array([p.co[:] for p in me.vertices]);g=[x.name for x in o.vertex_groups];W=np.zeros((len(v),len(g)))
    for p in me.vertices:
        for e in p.groups:W[p.index,e.group]=e.weight
    used=W.sum(0)>0
    return v,[x for x,u in zip(g,used) if u],(W/W.sum(1,keepdims=True))[:,used],np.array([t.vertices[:] for t in me.loop_triangles])
A=[arrays(bpy.data.objects[n]) for n in ['SK_Thenar']+[n for _,n in SLEEVES]]
tri=[a[3].tolist() for a in A];mine=list(map(set,tri[0]))
names=[n if n=='root' else n[:-2]+'.'+n[-1] for n in wrist.NAMES]
def rows(m):
    out=np.ones((len(names),10))
    for i,n in enumerate(names):
        k=wrist.PARENTS[i];q=m[n] if k<0 else np.linalg.inv(m[names[k]])@m[n]
        out[i,:3]=q[:3,3];out[i,3:7]=Rotation.from_matrix(q[:3,:3]).as_quat()
    return out
bind={b.name:np.array(b.matrix_local) for b in B};undo={n:np.linalg.inv(m) for n,m in bind.items()};ref=rows(bind)
ease=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
kids={b.name for b in B['hand.L'].children_recursive}|{'hand.L'}
def inspect(m,key):
    """HandStudy.inl InspectWrist, with the view it is given: the body raised by 38 and 22 degrees and turned by 27."""
    sec=(key-1)/60;w=ease(95,121,key)*ease(0,23,157-key);end=174/60
    lift=ease(.04,.67,sec)*ease(0,.58,end-sec);turn=ease(1.53,2.01,sec)*ease(0,.56,end-sec)
    view=Rotation.from_rotvec([0,0,radians(27*turn)])*Rotation.from_rotvec([radians(38*lift+22*turn),0,0])
    tip=np.eye(4);tip[:3,:3]=(view.inv()*Rotation.from_rotvec([radians(30*w),0,0])*view).as_matrix()
    pivot=np.eye(4);pivot[:3,3]=m['hand.L'][:3,3]
    turn=pivot@tip@np.linalg.inv(pivot)
    return {n:turn@x if n in kids else x for n,x in m.items()}
jobs=[(a,f,0) for a in clips for f in range(int(bpy.data.actions[a].frame_range[0]),int(bpy.data.actions[a].frame_range[1])+1) if a not in('walk','run','breath') or f%3==0]
jobs+=[('A_Rigger_examine',f,1) for f in range(95,158)]
jobs=jobs[part::parts];poses=[]
for a,f,pitch in jobs:
    if rig.animation_data.action!=bpy.data.actions[a]:rig.animation_data.action=bpy.data.actions[a]
    S.frame_set(f);m={b.name:np.array(b.matrix) for b in P}
    poses.append(inspect(m,f) if pitch else m)
before=[rows(m) for m in poses]
with tempfile.TemporaryDirectory() as folder:
    ok,after=wrist.run(wrist.build(folder),wrist.NAMES,wrist.PARENTS,ref,before)
assert ok
slices={}
for t in('.R','.L'):
    v,g,W,_=A[0];w=W[:,g.index('hand'+t)]+W[:,g.index('twist_02'+t)]
    slices[t]=[np.flatnonzero((w>.95)&(abs(v[:,1]-32-y)<.3)) for y in np.arange(-3,.6,.5)]
def area(p):
    q=p-p.mean(0);vt=np.linalg.svd(q,full_matrices=False)[2];return ConvexHull(q@vt[:2].T).volume
full={t:[area(A[0][0][i]) for i in slices[t]] for t in slices}
bad=0;least=(9,);roll=0;worst={}
for (a,f,pitch),m,was,now in zip(jobs,poses,before,after):
    wrist.check_result(ref,was,now)
    m=dict(m)
    for n in names:
        r,t=wrist.world(now,n.replace('.','_'));x=np.eye(4);x[:3,:3]=r.as_matrix();x[:3,3]=t;m[n]=x
    for t in '_L','_R':
        roll=max(roll,abs(wrist.roll_of(ref,now,t)));worst[t]=np.maximum(worst.get(t,0),np.abs(wrist.bend_of(ref,was,t)))
    D={n:m[n]@undo[n] for n in m};skins=[]
    for v,g,W,_ in A:
        T=np.array([D[x] for x in g]);skins.append(np.einsum('vb,bij,vj->vi',W,T[:,:3,:3],v)+W@T[:,:3,3])
    trees=[BVHTree.FromPolygons(v.tolist(),t,all_triangles=True) for v,t in zip(skins,tri)]
    hits=[sum(1 for i,j in trees[0].overlap(trees[0]) if i<j and mine[i].isdisjoint(mine[j]))]+[len(s.overlap(trees[0])) for s in trees[1:]]
    if any(hits):bad+=1;print('CONTACT',a,f,'pitched' if pitch else '','skin, gauge sleeve, corduroy sleeve:',hits)
    for t in slices:
        for i,b in zip(slices[t],full[t]):least=min(least,(round(area(skins[0][i])/b,3),a,f,t,pitch))
print('DONE',len(jobs),'frames,',bad,'with contacts, smallest slice',least,'largest roll',round(roll),'largest bend asked for',{k:v.round(1).tolist() for k,v in worst.items()})
