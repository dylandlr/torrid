"""Check that the hand bends at the wrist, and that the wrist keeps its shape in every clip.

The skin is cut into 5 mm slices along the forearm. In each frame the tool finds how far each slice has turned away from
the forearm bone and compares that with the hand bone's own turn. Heights are bind centimetres past the wrist joint, so the
forearm is negative. The bind shape is compared with Art/Rill/ThenarBefore, the hand as it was before the wrist was fixed.
Without that folder the comparison is skipped with a note, and the slice area must stay at or above 0.75 of bind.
With --sleeve, the Tessera garment is posed in every frame too. It must hold no hand weight and stay with the forearm.
Needs numpy. Run with Blender 5.3 or the bpy wheel. The last two numbers are optional and split the frames into parts:

    python3 Tools/wrist_check.py -- Art/Rill/Thenar/Hands.blend [--sleeve Art/Tessera/Thenar/Tailor.blend] [part parts]
"""
from pathlib import Path
import bpy,numpy as np,sys
R=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(R/'Tools'))
from wrist_shape import fuller
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:]
sleeve=None
if '--sleeve' in args:
    i=args.index('--sleeve');sleeve=Path(args[i+1]).resolve();del args[i:i+2]
blend=Path(args[0]).resolve();part,parts=map(int,args[1:3]) if len(args)>2 else (0,1)
BEFORE=R/'Art/Rill/ThenarBefore/Hands.blend'
WRIST=np.array((18.,32.,-40.));STILL=-3.5              # hand weight is zero from here down, on skin and sleeve
CUTS=np.arange(-7,3,.5)                               # lower edge of each slice
EVERY=('A_Rigger_','listen_','seed','toll','slip','bell_rest')
faults=[]
def mark(ok,*words):
    if not ok:faults.append(' '.join(map(str,words)))

def weights(obj):
    """Bind positions, weights and group names of a skinned mesh."""
    mesh=obj.data
    assert not any(m.type=='ARMATURE' and m.use_deform_preserve_volume for m in obj.modifiers)
    v=np.array([q.co[:] for q in mesh.vertices]);group=[g.name for g in obj.vertex_groups];W=np.zeros((len(v),len(group)))
    for q in mesh.vertices:
        for g in q.groups:W[q.index,g.group]=g.weight
    return v,W,group

def skin():
    """Bind positions, weights and triangles of the hand in the open file."""
    obj=next(o for o in bpy.data.objects if o.name in ('SK_Thenar','SK_Nacre'));mesh=obj.data
    return *weights(obj),np.array([p.vertices[:] for p in mesh.polygons]),np.array([l.uv[:] for l in mesh.uv_layers[0].data])

def ring(v,f,dy,height):
    """The closed loop where the skin crosses one height, as pairs of vertices and the mix between them."""
    up=dy>height;after={};pair={}
    for t in f[up[f].any(1)&~up[f].all(1)]:
        a,b=[(t[i],t[(i+1)%3]) for i in range(3) if up[t[i]]!=up[t[(i+1)%3]]]
        if up[a[0]]:a,b=b,a                             # one direction around the arm
        a,b=tuple(sorted(a)),tuple(sorted(b));after[a]=b
    loops=[]
    while after:
        loop=[next(iter(after))]
        while loop[-1] in after:loop.append(after.pop(loop[-1]))
        loops.append(loop[:-1])
    i,j=np.array(max(loops,key=len)).T
    return i,j,((height-dy[i])/(dy[j]-dy[i]))[:,None]

def area(p,loop):
    i,j,k=loop;q=p[i]*(1-k)+p[j]*k;q=q-q.mean(0)
    return np.linalg.norm(np.cross(q,np.roll(q,-1,0)).sum(0))/2

def depths(v,right):
    """Depth of each slice of the right hand, and of the thinner little-finger half of either hand."""
    dy=v[:,1]-WRIST[1];at=np.arange(-3.25,3.26,.25);whole=[];little=[]
    for c in at:
        m=abs(dy-c)<=.25;whole.append(np.ptp(v[right&m,2]));half=[]
        for s in (right,~right):
            x=abs(v[s&m,0])                              # the thumbs are on the outer side of both hands
            half.append(np.ptp(v[s&m,2][x<(x.min()+x.max())/2]))
        little.append(min(half))
    return at,np.array(whole),np.array(little)

def bind(v,W,group,f,uv,old):
    """The rules for the bind pose. old is the hand before the wrist was fixed, or None."""
    v0,W0,group0,f0,uv0=old or (v,W,group,f,uv);dy=v0[:,1]-WRIST[1];right=v0[:,0]>0;moved=np.linalg.norm(v-v0,axis=1) if len(v)==len(v0) else None
    same=moved is not None and np.array_equal(f,f0) and np.array_equal(uv,uv0) and group==group0
    mark(same,'mesh: vertices, triangles, UVs or groups changed')
    if not same:return False
    at,z,little=depths(v,right);_,_,was=depths(v0,right)
    print('DEPTH cm',' '.join(f'{a:+.2f}:{d:.2f}' for a,d in zip(at,z)))
    if old:print('LITTLE before cm',' '.join(f'{a:+.2f}:{d:.2f}' for a,d in zip(at,was)))
    print('LITTLE after  cm',' '.join(f'{a:+.2f}:{d:.2f}' for a,d in zip(at,little)))
    # Both halves get the same marks. The slices at the ends are 3.66 to 3.72 cm deep, so the wrist between them should be too.
    for name,d in (('depth',z),('little-finger depth',little)):
        line=d[0]+(d[-1]-d[0])*(at-at[0])/(at[-1]-at[0])
        mark(d.min()>=3.45,f'{name}: {d.min():.2f} cm at dy {at[d.argmin()]:+.2f}, needs 3.45')
        mark((line-d).max()<=.2,f'{name}: {(line-d).max():.2f} cm under the line at dy {at[(line-d).argmax()]:+.2f}, limit 0.20')
    low,high=moved[dy<=STILL].max(),moved[dy>=4].max()
    side=0
    for c in np.arange(-7,4,.5):
        for s in (right,~right):
            m=s&(dy>=c)&(dy<c+.5);side=max(side,abs(v[m,0].min()-v0[m,0].min()),abs(v[m,0].max()-v0[m,0].max()))
    held=W[:,[group.index('hand.R'),group.index('hand.L')]].sum(1)[dy<=STILL].max()
    kept=[i for i,g in enumerate(group) if g[:-2] not in ('hand','twist_02')];other=abs(W[:,kept]-W0[:,kept]).max()
    print(f'BIND influences {(W>0).sum(1).max()}, weight sum error {abs(W.sum(1)-1).max():.1e}, hand weight below {held:.4f}')
    mark((W>0).sum(1).max()<=4,'weights: more than 4 bones on a vertex')
    mark(abs(W.sum(1)-1).max()<1e-5,'weights: not normalized');mark(held==0,f'weights: hand holds {held:.3f} at dy <= {STILL}')
    if old:
        print(f'AGAINST BEFORE moved below {low*10:.4f} mm, moved past +4 {high*10:.3f} mm, moved most {moved.max()*10:.2f} mm, '
              f'outline {side*10:.3f} mm, other groups moved {other:.4f}')
        mark(low<=1e-5,f'bind: skin moved {low*10:.3f} mm at dy <= {STILL}');mark(high<=.03,f'bind: skin moved {high*10:.2f} mm at dy >= 4')
        mark(side<=.05,f'bind: outline from above moved {side*10:.2f} mm')
    return True

def swing(M):
    """Degrees between the forearm bone and the same line after the turn M. Roll about the bone does not count."""
    return np.degrees(np.arctan2(np.hypot(M[0,1],M[2,1]),M[1,1]))

def turn(a,b):
    """Best-fit rotation from points a to points b (Kabsch)."""
    u,_,vt=np.linalg.svd((a-a.mean(0)).T@(b-b.mean(0)));d=np.sign(np.linalg.det(u@vt))
    return (u@np.diag([1,1,d])@vt).T

def garment():
    """The sleeve's bind weights, checked, and its slices along each forearm."""
    bpy.ops.wm.open_mainfile(filepath=str(sleeve),load_ui=False,use_scripts=False)
    v,W,group=weights(bpy.data.objects['SK_Tessera']);dy=v[:,1]-WRIST[1];sides={}
    held=W[:,[i for i,g in enumerate(group) if g.startswith('hand.')]].sum(1)
    print(f'SLEEVE {len(v)} vertices, {(held>0).sum()} with hand weight (most {held.max():.4f}), influences {(W>0).sum(1).max()}, '
          f'weight sum error {abs(W.sum(1)-1).max():.1e}')
    mark(held.max()==0,f'sleeve: {(held>0).sum()} vertices hold hand weight, up to {held.max():.3f}')
    mark((W>0).sum(1).max()<=4,'sleeve: more than 4 bones on a vertex');mark(abs(W.sum(1)-1).max()<1e-5,'sleeve: weights not normalized')
    for s in 'RL':
        mine=np.flatnonzero((v[:,0]>0)==(s=='R'));mine=mine[np.argsort(dy[mine])];slices=[[]]
        if len(mine)<12:mark(False,f'sleeve {s}: {len(mine)} vertices, too few for a slice');continue
        for i in mine:                                   # 5 mm or more and at least 12 vertices, so none is left out
            if len(slices[-1])>=12 and dy[i]-dy[slices[-1][0]]>=.5:slices.append([])
            slices[-1].append(i)
        if len(slices[-1])<12:slices[-2:]=[slices[-2]+slices[-1]]
        cols=[i for i,b in enumerate(group) if b.endswith('.'+s)]
        assert abs(W[np.ix_(mine,cols)].sum(1)-1).max()<1e-5,'sleeve: a vertex follows the other arm'
        print(f'SLEEVE {s} {len(slices)} slices from dy {dy[mine[0]]:+.2f} to {dy[mine[-1]]:+.2f}')
        sides[s]=([group[i] for i in cols],v,W[:,cols],[np.array(m) for m in slices])
    return sides

def posed(rig,side,bones,p,w):
    """Linear skinning in the open rig, and the turn that takes the posed arm back to the bind forearm."""
    arm=rig.pose.bones['lowerarm.'+side];rest=np.array(rig.data.bones['lowerarm.'+side].matrix_local);home=rest@np.linalg.inv(np.array(arm.matrix))
    T=np.array([home@np.array(rig.pose.bones[b].matrix)@np.linalg.inv(np.array(rig.data.bones[b].matrix_local)) for b in bones])
    return np.einsum('vb,bij,vj->vi',w,T[:,:3,:3],p)+w@T[:,:3,3],T,rest[:3,:3]

def clips():
    for action in sorted(bpy.data.actions,key=lambda a:a.name):
        lo,hi=map(int,action.frame_range);step=1 if action.name.startswith(EVERY) else 3
        yield action,sorted({*range(lo,hi+1,step),hi})[part::parts],list(range(lo,hi+1))[part::parts]

def main():
    cloth=garment() if sleeve else {}
    old=None
    if BEFORE.exists():
        bpy.ops.wm.open_mainfile(filepath=str(BEFORE),load_ui=False,use_scripts=False);old=skin();old=(fuller(old[0]),*old[1:])   # with the girth it was given later
    else:print('NOTE Art/Rill/ThenarBefore is not here, so nothing is compared with the hand before the wrist was fixed')
    bpy.ops.wm.open_mainfile(filepath=str(blend),load_ui=False,use_scripts=False)
    new=v,W,group,f,uv=skin()
    if not bind(*new,old):return
    scene=bpy.context.scene;rig=bpy.data.objects['Armature'];rig.data.pose_position='POSE'
    for o in scene.objects:o.hide_viewport=o!=rig      # only the bones are read, which keeps this quick
    v0,W0=(old or new)[:2];sides={}
    for s in 'RL':
        dy=v[:,1]-WRIST[1];mine=(v[:,0]>0)==(s=='R');use=np.flatnonzero(mine&(dy>-8)&(dy<4))
        back=np.full(len(v),-1);back[use]=np.arange(len(use));g=f[(back[f]>=0).all(1)];cols=[i for i,b in enumerate(group) if b.endswith('.'+s)]
        wrist=W[:,[group.index('hand.'+s),group.index('twist_02.'+s)]].sum(1)[use]>.95;h=dy[use];slices=[]
        for c in CUTS:
            m=np.flatnonzero(wrist&(h>=c)&(h<c+.5))
            if len(m)>=12:slices.append((h[m].mean(),m))
        h0=v0[use,1]-WRIST[1];reach=[c for c in CUTS if (wrist&(h>=c)&(h<c+.5)).sum()>=12]
        if not slices:mark(False,f'slices {s}: none has 12 wrist vertices');continue
        low,high=reach[0],reach[-1]+.5
        print(f'SLICES {s} {len(slices)} from dy {low:+.2f} to {high:+.2f}, mean heights {slices[0][0]:+.2f} to {slices[-1][0]:+.2f}')
        mark(low<=-7 and high>=.5 and len(reach)==round((high-low)/.5),f'slices {s}: measured dy {low:+.2f} to {high:+.2f}, needs -7 to +0.5 with no gap')
        rings=[(ring(v[use],back[g],h,c+.25),ring(v0[use],back[g],h0,c+.25)) for c in CUTS]
        full=[(area(v[use],a),area(v0[use],b)) for a,b in rings]
        sides[s]=(use,[group[i] for i in cols],W[np.ix_(use,cols)],W0[np.ix_(use,cols)],slices,rings,full)
    measured=0;most=0
    for action,frames,every in clips():
        if rig.animation_data is None:rig.animation_data_create()
        rig.animation_data.action=action;note={s:dict(low=0,half=[],back=0,hand=[],area=(9,),was=9) for s in sides}
        worn={s:0 for s in cloth};measured+=len(frames)
        for frame in sorted({*frames,*(every if cloth else ())}):
            scene.frame_set(frame)
            for s,(bones,p,w,slices) in cloth.items() if frame in every else ():
                q,_,B=posed(rig,s,bones,p,w)
                worn[s]=max(worn[s],max(swing(B.T@turn(p[m],q[m])@B) for m in slices))
            if frame not in frames:continue
            for s,(use,bones,w,w0,slices,rings,full) in sides.items():
                p,T,B=posed(rig,s,bones,v[use],w);p0=posed(rig,s,bones,v0[use],w0)[0];note_=note[s];own=swing(B.T@T[bones.index('hand.'+s),:3,:3]@B)
                at=np.array([c for c,_ in slices]);deg=np.array([swing(B.T@turn(v[use][m],p[m])@B) for _,m in slices])
                note_['hand'].append(own);most=max(most,own);note_['low']=max(note_['low'],deg[at<=STILL].max(initial=0));note_['back']=max(note_['back'],(np.maximum.accumulate(deg)-deg).max())
                if own>=15:
                    i=np.argmax(deg>=own/2);note_['half'].append(np.interp(own/2,deg[i-1:i+1],at[i-1:i+1]) if i and deg[i]>=own/2 else np.nan)
                for c,(a,b),(x,y) in zip(CUTS,rings,full):
                    note_['area']=min(note_['area'],(area(p,a)/x,round(c+.25,2),frame));note_['was']=min(note_['was'],area(p0,b)/y) if old else 9
        for s,worst in worn.items():
            if not every:continue
            print(f"{'SLEEVE '+action.name+'.'+s:27} frames {len(every):3}  swing {worst:5.2f} deg",flush=True)
            mark(worst<=1,action.name+'.'+s,f'sleeve: swings {worst:.2f} deg against the forearm, limit 1')
        if not frames:continue
        for s,q in note.items():
            who=action.name+'.'+s;half=np.array(q['half']);limit=min(.75,q['was']-.02)
            print(f"{who:20} frames {len(frames):3}  hand {min(q['hand']):4.1f} to {max(q['hand']):4.1f} deg  forearm {q['low']:5.2f} deg  half at "
                  +(f"{half.min():+.2f} to {half.max():+.2f}" if len(half) else 'no bend       ')+f"  reversal {q['back']:.2f} deg  area {q['area'][0]:.3f} at {q['area'][1]:+.2f} frame {q['area'][2]}"
                  +(f" (before {q['was']:.3f})" if old else ''),flush=True)
            mark(q['low']<=1,who,f"forearm: skin at dy <= {STILL} swings {q['low']:.2f} deg, limit 1")
            mark(not len(half) or half.min()>=-1 and half.max()<=1.5,who,f"bend: half the swing at dy {half.min() if len(half) else 0:+.2f} to {half.max() if len(half) else 0:+.2f}, needs -1.0 to +1.5")
            mark(q['back']<=2,who,f"order: swing reverses by {q['back']:.2f} deg, limit 2")
            mark(q['area'][0]>=limit,who,f"area: {q['area'][0]:.3f} of bind at dy {q['area'][1]:+.2f} frame {q['area'][2]}, needs {limit:.3f}")
    print('FRAMES',measured)
    mark(measured>0,'frames: none measured, the file has no actions')
    mark(most>=15,f'frames: no clip bends the hand 15 degrees, the most is {most:.1f}')

main()
for line in faults:print('FAIL',line)
print('WRIST OK' if not faults else f'WRIST {len(faults)} failures',flush=True)
sys.exit(bool(faults))
