"""Reconstruct the actual simultaneous Unreal facial curves on the exported head.
Checks the Blender source driven by engine weights. GPU pixels are reviewed separately.
"""
import bpy,numpy as np,json,re,sys,hashlib
from mathutils.bvhtree import BVHTree
from pathlib import Path
R=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(R/'Tools'))
from kohl_validate import read,components,aperture
release='Ochre' if '--ochre' in sys.argv else 'Sienna' if '--sienna' in sys.argv else 'Patina' if '--patina' in sys.argv else 'Glaze' if '--glaze' in sys.argv else 'Umber'
def replay(ed):
    d=R/'Previews'/release/ed
    edition=release if release in ('Sienna','Patina','Ochre') else 'Umber'
    src=R/'Art/Player'/edition/ed/'Sculpt.blend'
    bpy.ops.wm.open_mainfile(filepath=str(src),load_ui=False)
    m=bpy.data.objects['SK_Rigger_'+edition].data;keys=m.shape_keys.key_blocks
    log=R/'Saved/Logs'/(release+ed+'Portrait.log')
    rows=re.findall(r'IRIS curves (\d+) ([^\r\n]+)',log.read_text(errors='replace'))
    assert [int(i) for i,s in rows]==list(range(558))
    fields=[{k:float(v) for k,v in re.findall(r'(\w+)=([0-9.]+)',s)} for i,s in rows]
    names=list(keys.keys())[1:]
    assert all(set(c)==set(names) for c in fields)
    weights=np.array([[c[k] for k in names] for c in fields],'f')
    assert np.isfinite(weights).all() and weights.min()>=0 and weights.max()<=1.
    p=read(keys[0].data,'co')
    t=read(m.polygons,'vertices',3,'i');mat=read(m.polygons,'material_index',1,'i').ravel()
    x,y,z=p.T
    region=(y<-2)&(z>156.)&(z<169.)&(abs(x)<6.75)
    subset=region[t].any(1)
    vis=t[subset];label=mat[subset]
    tags=[v.name for v in m.materials]
    slots=np.array([dict(Head=1,Fold=2,Iris=3,Sclera=4,Cornea=5,Enamel=7).get(n,6) for n in tags],'B')[label]
    ids,idx=np.unique(vis,return_inverse=True)
    tris=idx.reshape(-1,3)
    root=p[ids];deltas=np.array([read(k.data,'co')[ids]-root for k in keys[1:]])
    rings=sorted((g.reshape(15,96) for g in components(tris[slots==2]) if len(g)==1440),key=lambda g:root[g,0].mean())
    assert len(rings)==2
    result={'log_sha256':hashlib.sha256(log.read_bytes()).hexdigest(),'frames':len(rows),'head':hashlib.sha256(src.read_bytes()).hexdigest(),'eyelids':{},'rays':{}}
    # Sample centre-line opening at every frame, including the offset right lid.
    for side,g in zip('LR',rings):
        a,b=g[0,[24,72]]
        gap=(root[a,2]-root[b,2]+weights@(deltas[:,a,2]-deltas[:,b,2]))*10.
        blinks=weights[:,names.index('Lid'+side)]>.999
        assert blinks.any() and gap[blinks].max()<=0 and gap.min()>-2.
        result['eyelids'][side]=dict(rest_mm=float(gap[1]),max_mm=float(gap.max()),min_mm=float(gap.min()),closed_frames=np.flatnonzero(blinks).tolist())
    shots=json.loads((d/'Portrait.json').read_text())['stills']
    for mode in ('Quiet','Blink','Jaw','Round','Answer','Signal'):
        f=shots[mode]
        q=root.copy()
        for w,delta in zip(weights[f],deltas):
            if w:q+=w*delta
        assert np.all(np.isfinite(q))
        view=BVHTree.FromPolygons(q.tolist(),tris.tolist(),all_triangles=True)
        hits=sum(1 for z in np.arange(157.96,159.66,.028) for x in np.arange(-2.42,2.42,.028)
                 if (i:=view.ray_cast((x,-25.,z),(0,1,0))[2]) is not None and slots[i]==7)
        rec={'frame':f,'visible_enamel_samples':hits,'eye_mm2':{}}
        for side,g in zip('LR',rings):
            cx,_,cz=root[g[0]].mean(0)
            a,_=aperture(view,slots,cx,cz,False)
            rec['eye_mm2'][side]=a['open_mm2']
        result['rays'][mode]=rec
        if mode=='Blink':assert max(rec['eye_mm2'].values())==0,rec
        if mode=='Quiet':assert hits==0,rec
        if mode=='Jaw':assert hits>0,rec
    print(ed,result,flush=True)
    return result
report={ed:replay(ed) for ed in ('Brine','Marl')}
(R/'Previews'/release/'Replay.json').write_text(json.dumps(report,indent=2))
