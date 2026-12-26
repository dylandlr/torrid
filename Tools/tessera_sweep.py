"""Sweep visible garment/skin contact and the mechanical pivot through six player clips, then through the deepest bends.

The hand is the one Tailor.blend was fitted with: SK_Nacre from Art/Tessera, or SK_Thenar from Art/Tessera/Thenar when
TORRID_PALM=Thenar is set. The Thenar reports carry the hand in their names. The last two numbers are optional and split the
frames into parts, and a split run removes that hand's combined reports:

    python3 Tools/tessera_sweep.py [-- part parts]
"""
import bpy,json, numpy as np,os,sys
from pathlib import Path
from mathutils.bvhtree import BVHTree
R=Path(__file__).resolve().parents[1];D=R/'Art/Tessera'
palm=os.environ.get('TORRID_PALM','Nacre')
assert palm in ('Nacre','Thenar')
if palm=='Thenar':D=D/'Thenar'
hand='Thenar' if palm=='Thenar' else ''              # tessera_review.py reads the Nacre name
part,parts=map(int,sys.argv[sys.argv.index('--')+1:]) if '--' in sys.argv else (0,1)
if parts>1:                                          # an older combined report would pass for this run's
    for stem in ('Clearance','ClearanceExtra'):(R/f'Saved/ImportReview/{stem}{hand}.json').unlink(missing_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(D/'Tailor.blend'),load_ui=False,use_scripts=False)
rig=bpy.data.objects['Armature'];S=bpy.context.scene
obj=bpy.data.objects['SK_Tessera'];skin=bpy.data.objects['SK_'+palm]
meta=json.loads((D/'Gauge.json').read_text())
first,last=meta['pointer']
def triangles(o):
    m=o.data;m.calc_loop_triangles()
    return [tuple(t.vertices) for t in m.loop_triangles]
cloth,dermis=triangles(obj),triangles(skin)
def positions(o):
    m=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    arr=np.empty(3*len(m.vertices),dtype=np.float32);m.vertices.foreach_get('co',arr)
    return arr.reshape(-1,3).tolist()
def tree(verts,faces):return BVHTree.FromPolygons(verts,faces,all_triangles=True)
needle=[p for p in cloth if all(first<=i<last for i in p)]
# The arbor intentionally passes through the needle. Check clearance at the printed scale.
dial=[tuple(t.vertices) for t in obj.data.loop_triangles if t.material_index==4]
def frames(action):
    lo,hi=map(int,action.frame_range)
    return range(lo,hi+1)
six=[a for a in bpy.data.actions if a.name.startswith('A_Rigger_') or a.name=='seed']
assert sum(len(frames(a)) for a in six)==632
# Saved apart from the six, which tessera_review.py counts.
extra=[bpy.data.actions[n] for n in ('listen_open','listen_wait','listen_release','toll','slip','bell_rest')]
jobs=[(a,f) for a in six+extra for f in frames(a)]
results={}
for action,frame in jobs[part::parts]:
    rig.animation_data.action=action
    j=abs((frame%48)/2-12)
    for i in range(13):
        if i!=6:obj.data.shape_keys.key_blocks['Pace%02d'%i].value=max(0,1-abs(i-j))
    S.frame_set(frame)
    c=positions(obj);a=positions(skin)
    contacts=tree(c,cloth).overlap(tree(a,dermis))
    strikes=tree(c,dial).overlap(tree(c,needle))
    results.setdefault(action.name,[]).append([len(contacts),len(strikes)])
for name,vals in results.items():
    print('CLEARANCE',name,len(vals),np.max(vals,axis=0),'frames with contact',sum(any(v) for v in vals),flush=True)
tail='' if parts==1 else f'.{part}of{parts}'
for stem,group in (('Clearance',six),('ClearanceExtra',extra)):
    (R/f'Saved/ImportReview/{stem}{hand}{tail}.json').write_text(json.dumps({a.name:results[a.name] for a in group if a.name in results}))
bad=sum(any(v) for seq in results.values() for v in seq)
print('CONTACT FRAMES',bad,'of',sum(map(len,results.values())))
assert not bad
