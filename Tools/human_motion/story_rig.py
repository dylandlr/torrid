"""Read a story person's body (Sef or Mara) and present clips, in the form on_body.py and on_body_stand.py know from Oakum.
    python story_rig.py BODY.fbx OUT.npz NAME=CLIP.fbx [NAME=CLIP.fbx ...]
They have no toe or kneecap bones, so each foot gets a stand-in for both; `real` marks the bones that exist. Their boots don't bend."""
import sys
import numpy as np
FPS=60
def load(path):
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True);bpy.context.scene.render.fps=FPS;bpy.ops.import_scene.fbx(filepath=path)
    return next(o for o in bpy.data.objects if o.type=='ARMATURE')
def cm(M):
    """a bone's world matrix without the file's scale, in centimetres"""
    M=np.array(M);M[:3,:3]/=np.linalg.norm(M[:3,:3],axis=0);M[:3,3]*=100;return M
def free_hands(o):
    """Sef's and Mara's gloves are tied to the thighs by up to half their weight, so walking drags and shrinks the fingers. A point
    that follows the arm by two fifths or more follows only the arm. ImportStoryClips.py applies the same rule in Unreal."""
    g={x.index:x.name for x in o.vertex_groups};n=0
    for p in o.data.vertices:
        arm=sum(q.weight for q in p.groups if g[q.group].startswith(('upper','lower','hand','digit')));leg=[q for q in p.groups if g[q.group].startswith(('pelvis','thigh','shin','foot')) and q.weight>0]
        if arm<.4 or not leg:continue
        n+=1;all_=sum(q.weight for q in p.groups);left=all_-sum(q.weight for q in leg)
        for q in p.groups:q.weight=0 if q in leg else q.weight*all_/left
    return n
def body(path):
    import bpy
    A=load(path);B=A.data.bones;names=[b.name for b in B];out=dict(parents=[b.parent.name if b.parent else '' for b in B],rest=np.array([cm(A.matrix_world@b.matrix_local) for b in B]))
    v,w=[],[]
    for o in bpy.data.objects:
        if o.type!='MESH':continue
        g={x.index:x.name for x in o.vertex_groups}
        for p in o.data.vertices:
            k=sum(q.weight for q in p.groups if g[q.group].startswith('foot_'))
            if k>.98:v.append(np.array(o.matrix_world@p.co)*100);w.append(k)
    return names,out,np.array(v),np.array(w)
def main(path,dest,clips):
    import bpy
    names,out,v,w=body(path);n0=len(names);rest=list(out['rest']);par=out['parents'];real=[1]*n0
    for s in'_L','_R':
        f=rest[names.index('foot'+s)][:3,3];k=rest[names.index('shin'+s)][:3,3]
        for n,q,p in(('toe','foot',f*[1,1,0]+[0,-10,3]),('patella','thigh',k)):
            M=np.eye(4);M[:3,3]=p;names.append(n+s);par.append(q+s);rest.append(M);real.append(0)
    rest=np.array(rest);out.update(names=names,parents=par,rest=rest,real=np.array(real,bool),boots=v if len(v) else np.zeros((0,3)),bootw=np.eye(4),boottoe=np.stack([w,0*w],1) if len(v) else np.zeros((0,2)))
    for c in clips:
        t,f=c.split('=');A=load(f);a,b=map(int,A.animation_data.action.frame_range);G=[]
        assert [x.name for x in A.data.bones]==names[:n0],'another skeleton'
        for k in range(a,b+1):
            bpy.context.scene.frame_set(k);G.append([cm(A.matrix_world@A.pose.bones[n].matrix) for n in names[:n0]])
        G=np.array(G);E=np.stack([G[:,names.index(q)]@np.linalg.inv(rest[names.index(q)])@rest[n0+i] for i,q in enumerate(par[n0:])],1);out[t]=np.concatenate([G,E],1)
        # a bone keeps its place on its parent in both files; if not, the two don't share axes
        far=max(np.linalg.norm((np.linalg.inv(out[t][:,names.index(q)])@out[t][:,k])[:,:3,3]-(np.linalg.inv(rest[names.index(q)])@rest[k])[:3,3],axis=1).max() for k,q in enumerate(par) if q and q!='root' and names[k][:4] in('thig','shin','foot','uppe','lowe','hand','ches','neck'))
        print(t,out[t].shape,'bones off their place by at most %.2f cm'%far)
    print('points on the boots',len(v),'lowest',v[:,2].min() if len(v) else None);np.savez(dest,**out)
if __name__=='__main__':main(sys.argv[1],sys.argv[2],sys.argv[3:])
