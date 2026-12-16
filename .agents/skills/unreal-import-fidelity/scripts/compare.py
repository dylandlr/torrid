"""Compare matched triangle corners after an Unreal FBX round trip. Requires numpy and scipy."""
import argparse,json
import numpy as np
from scipy.spatial import cKDTree
from pathlib import Path

def summary(x):
    if not np.isfinite(x).all():return None
    return dict(zip(('median','p95','max'),map(float,np.percentile(x,[50,95,100]))))

def compare(a,b,size):
    report={'triangles':[len(a)//3,len(b)//3],'texture_size':size}
    if len(a)!=len(b):
        return dict(report,review='Triangle count changed. Check LOD, collision, filtering and topology.')
    a,b=[x.reshape(-1,3,12) for x in (a,b)]
    # Centroids avoid pairing UV seams across adjacent triangles. Refuse ambiguous matches.
    def centers(x):return x[:,:,:3].mean(1)
    d,j=cKDTree(centers(b)).query(centers(a))
    if len(np.unique(j))!=len(j):
        return dict(report,review='Ambiguous pairing. Check duplicate faces, axes, units or modifiers.')
    b=b[j]
    perms=np.array([[0,1,2],[1,2,0],[2,0,1],[0,2,1],[2,1,0],[1,0,2]])
    perm=np.argmin([np.sum((a[:,:,:3]-b[:,order,:3])**2,axis=(1,2)) for order in perms],axis=0)
    b=b[np.arange(len(j))[:,None],perms[perm]]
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
    args=p.parse_args()
    result=compare(np.load(args.source),np.load(args.returned),args.size)
    s=json.dumps(result,indent=2,allow_nan=False)
    print(s)
    if args.report:args.report.write_text(s+'\n')
    if 'review' in result:raise SystemExit(2)
