"""Sweep a hand over the authored first-person clips: where digits pass through each other or the palm, and by how much.

    python flex_sweep.py Hands.blend out.json [step] [clip names]

Works on the plain Thenar hand and on ThenarFlex. A contact counts when a vertex of one digit is more than 1 mm inside another part.
"""
import bpy,sys,json,numpy as np
from pathlib import Path
from scipy.spatial import cKDTree
sys.path.insert(0,str(Path(__file__).resolve().parent))
from flex_fit import read,solve,amounts
from hand_flex import DIGITS,normals
def inside(a,b,n):
    """depth of points a under the skin b, cm"""
    d,i=cKDTree(b).query(a,k=4,distance_upper_bound=.8);ok=np.isfinite(d).all(1);out=np.zeros(len(a))
    if ok.any():q=np.median(((a[ok][:,None]-b[i[ok]])*n[i[ok]]).sum(2),1);out[ok]=np.where(q<0,np.minimum(-q,d[ok][:,0]+.05),0)
    return out
if __name__=='__main__':
    src,out=sys.argv[1:3];step=int(sys.argv[3]) if len(sys.argv)>3 else 4;only=sys.argv[4:]
    bpy.ops.wm.open_mainfile(filepath=src,load_ui=False,use_scripts=False);rig=bpy.data.objects['Armature'];obj=next(o for o in bpy.data.objects if o.name in('SK_Thenar','SK_ThenarFlex'));flex=obj.name.endswith('Flex')
    rig.data.pose_position='POSE';H=read(rig,obj);S=bpy.context.scene;part=np.full(len(H.v),5)
    for k,d in enumerate(DIGITS):part[(H.W[:,[i for i,g in enumerate(H.g) if g.startswith((d,'mid_'+d))]].sum(1)>.9)&((H.v-H.P[d][0])@H.along(d,0)>(1.7 if k else 1.))]=k
    part[(part==5)&(H.W[:,[i for i,g in enumerate(H.g) if g.startswith(DIGITS) or g.startswith('mid_')]].sum(1)>.1)]=6   # the webs are both digits' skin, leave them out
    worst={}
    for clip in sorted(bpy.data.actions,key=lambda a:a.name):
        if only and clip.name not in only:continue
        rig.animation_data.action=clip;lo,hi=map(int,clip.frame_range);w={}
        for frame in sorted({*range(lo,hi+1,step),hi}):
            S.frame_set(frame)
            if flex:solve(rig,H);bpy.context.view_layer.update()
            B={b.name:np.array(b.matrix@b.bone.matrix_local.inverted()) for b in rig.pose.bones}
            more=amounts(rig,H) if H.extra else {}
            for side,flip in(('R',np.ones(3)),('L',np.array((-1.,1,1)))):
                v=np.zeros_like(H.v);r=(H.v+sum(more[k,side]*D for k,D in H.extra.items()))*flip
                for k,g in enumerate(H.g):
                    q=H.W[:,k]>0
                    if q.any():M=B[g[:-1]+side];v[q]+=H.W[q,k,None]*(r[q]@M[:3,:3].T+M[:3,3])
                n=normals(v,H.f)*(1 if side=='R' else -1)
                for a in range(5):
                    for b in(*range(a+1,5),5):
                        i=part==a;j=part==b
                        if b==5 and a==0:continue
                        m=float(inside(v[i],v[j],n[j]).max())*10
                        if m>1:k=f'{DIGITS[a]} in {DIGITS[b] if b<5 else "palm"} {side}';w[k]=max(w.get(k,(0,0)),(round(m,1),frame))
        worst[clip.name]=w
        print(clip.name,w,flush=True)
    Path(out).write_text(json.dumps(worst,indent=1))
