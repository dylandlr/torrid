"""Compare matched triangle corners after an Unreal FBX round trip. Requires numpy and scipy."""
import argparse,json,hashlib
from collections import Counter
import numpy as np
from scipy.spatial import cKDTree
from pathlib import Path

def summary(x):
    if not np.isfinite(x).all():return None
    return dict(zip(('median','p95','max'),map(float,np.percentile(x,[50,95,100]))))

def slots(path):
    record=json.loads(path.with_suffix('.slots.json').read_bytes())
    if record['digest']!=hashlib.sha256(path.read_bytes()).hexdigest():
        raise ValueError('Regenerate slot data for '+path.name)
    return record['faces']

def normalize_bones(names,parents):
    def ue(name):return name.replace('.','_')
    for_mapping=set(names)|set(parents)
    if len(set(map(ue,for_mapping)))!=len(for_mapping):
        raise ValueError('Bone name collision after replacing periods')
    return dict(zip(map(ue,names),map(ue,parents)))

def skin(path,ue_names=False):
    from scipy.sparse import csr_matrix
    with np.load(path.with_suffix('.skin.npz'),allow_pickle=False) as z:
        if z['digest'].item()!=hashlib.sha256(path.read_bytes()).hexdigest():
            raise ValueError('Regenerate weights for '+path.name)
        names=z['names'].tolist()
        w=csr_matrix((z['data'].astype(float),z['indices'],z['indptr']),
                     shape=(len(z['indptr'])-1,len(names)))
        parents=z['parents'].tolist()
        return w,normalize_bones(names,parents) if ue_names else dict(zip(names,parents))

def skin_error(first,second,corners):
    from scipy.sparse import csr_matrix
    names=sorted(set(first[1]) | set(second[1]))
    def aligned(record):
        weights,parents=record
        col=[names.index(k) for k in parents]
        convert=csr_matrix((np.ones(len(col)),(np.arange(len(col)),col)),shape=(len(col),len(names)))
        if weights.shape[0]!=len(corners):raise ValueError('Missing weight rows')
        return weights@convert
    a,b=aligned(first),aligned(second)[corners]
    def mass(w):return np.asarray(w.sum(axis=1)).ravel()
    active=[{names[i] for i in np.unique(w.indices)} for w in (a,b)]
    sums=[mass(w) for w in (a,b)]
    normalized=[w.multiply((1/np.maximum(v,1e-12))[:,None]) for w,v in zip([a,b],sums)]
    delta=abs(normalized[0]-normalized[1])
    return dict(weighted_bones=list(map(len,active)),lost=sorted(active[0]-active[1]),
                added=sorted(active[1]-active[0]),parent_changes=sorted(k for k in active[0]&active[1]
                if first[1][k]!=second[1][k]),unweighted_corners=[int(sum(v==0)) for v in sums],
                peak_influences=[int(np.diff(w.indptr).max()) for w in (a,b)],
                weight_sum_error=[summary(abs(v-1)) for v in sums],
                redistributed_mass=summary(mass(delta)*.5))

def compare(a,b,size,materials=None,weights=None):
    report={'triangles':[len(a)//3,len(b)//3],'texture_size':size}
    if len(a)!=len(b):
        return dict(report,review='Triangle count changed. Check LOD, collision, filtering and topology.')
    a,b=[x.reshape(-1,3,12) for x in (a,b)]
    # Centroids avoid pairing UV seams across adjacent triangles. Refuse ambiguous matches.
    def centers(x):return x[:,:,:3].mean(1)
    d,j=cKDTree(centers(b)).query(centers(a))
    if len(np.unique(j))!=len(j):
        return dict(report,review='Ambiguous pairing. Check duplicate faces, axes, units or modifiers.')
    if materials is not None:
        x,y=materials
        if len(x)!=len(j) or len(y)!=len(j):raise ValueError('Missing face assignments')
        pairs=Counter((src,y[k]) for src,k in zip(x,j))
        report['assignments']=[dict(source=s,returned=t,triangles=n) for (s,t),n in pairs.items()]
        changed=sum(n for (s,t),n in pairs.items() if s!=t)
        report['changed_material_faces']=changed
        if changed:report['review']='Check material renames, swaps or lost assignments by face.'
    b=b[j]
    perms=np.array([[0,1,2],[1,2,0],[2,0,1],[0,2,1],[2,1,0],[1,0,2]])
    perm=np.argmin([np.sum((a[:,:,:3]-b[:,order,:3])**2,axis=(1,2)) for order in perms],axis=0)
    b=b[np.arange(len(j))[:,None],perms[perm]]
    if weights is not None:
        rows=(3*j[:,None]+perms[perm]).ravel()
        info=skin_error(*weights,rows)
        report['skin']=info
        if info['lost'] or info['added'] or info['parent_changes'] or any(info['unweighted_corners']):
            report['review']='Review changed or missing skin influences, bone names and parents.'
    report['reversed_faces']=int(np.sum(perm>=3))
    a,b=a.reshape(-1,12),b.reshape(-1,12)
    report['position_mm']=summary(np.linalg.norm(a[:,:3]-b[:,:3],axis=1)*1000)
    report['uv0_texels']=summary(abs((a[:,3:5]-b[:,3:5])*size).max(axis=1))
    report['normal_degrees']=summary(np.degrees(np.arccos(np.clip((a[:,5:8]*b[:,5:8]).sum(1),-1,1))))
    report['rgba_available']=[bool(np.isfinite(x[:,8:]).all()) for x in (a,b)]
    report['vertex_rgba_linear']=summary(abs(a[:,8:]-b[:,8:]).max(axis=1))
    return report

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('source',type=Path);p.add_argument('returned',type=Path)
    p.add_argument('--size',type=int,nargs=2,required=True)
    p.add_argument('--report',type=Path)
    p.add_argument('--materials',action='store_true',help='Require the same material name on every matched triangle')
    p.add_argument('--skin',action='store_true',help='Check deforming bone names and matched corner weights')
    p.add_argument('--ue-bone-names',action='store_true',help='Match Blender dots with Unreal underscores')
    args=p.parse_args()
    if args.ue_bone_names and not args.skin:p.error('--ue-bone-names requires --skin')
    result=compare(np.load(args.source),np.load(args.returned),args.size,
                   [slots(p) for p in (args.source,args.returned)] if args.materials else None,
                   [skin(p,args.ue_bone_names) for p in (args.source,args.returned)] if args.skin else None)
    if args.skin:result['bone_names']='dots_to_underscores' if args.ue_bone_names else 'literal'
    s=json.dumps(result,indent=2,allow_nan=False)
    print(s)
    if args.report:args.report.write_text(s+'\n')
    if 'review' in result:raise SystemExit(2)
