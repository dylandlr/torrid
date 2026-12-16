"""Blender headless. Validate evaluated bind-space eye geometry without changing it.

blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P Tools/kohl_validate.py -- Loom
Replace Loom by Kohl for the new eyes. Numeric distances in mm unless marked.
"""
import bpy, numpy as np
from mathutils.bvhtree import BVHTree
from pathlib import Path
import sys,json,hashlib,struct,zlib
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'Previews/Kohl/Checks'

def read(data,k,d=3,typ='f'):
    a=np.empty((len(data),d),typ)
    data.foreach_get(k,a.ravel())
    return a

def png(path,rgb):
    def pack(tag,d):
        return struct.pack('>I',len(d))+tag+d+struct.pack('>I',zlib.crc32(tag+d))
    h,w=rgb.shape[:2]
    path.write_bytes(b'\x89PNG\r\n\x1a\n'+pack(b'IHDR',struct.pack('>IIBBBBB',w,h,8,2,0,0,0))+
                    pack(b'IDAT',zlib.compress(b''.join(b'\0'+r.tobytes() for r in rgb)))+pack(b'IEND',b''))

def norm(a):return np.linalg.norm(a,axis=-1)
def unit(a):return a/np.maximum(norm(a)[...,None],1.e-12)
def cross(p,t):
    a,b,c=p[t].transpose(1,0,2)
    return np.cross(b-a,c-a)
def summary(a):
    return [round(float(v),4) for v in np.percentile(a,[50,95,100])]

def components(t):
    adj={}
    for a,b,c in t.tolist():
        for i,j,k in ((a,b,c),(b,c,a),(c,a,b)):adj.setdefault(i,set()).update((j,k))
    seen=set()
    for i in adj:
        if i in seen:continue
        comp=set()
        todo=[i]
        while todo:
            j=todo.pop()
            if j in comp:continue
            comp.add(j)
            todo.extend(adj[j]-comp)
        seen.update(comp)
        yield np.array(sorted(comp))

def aperture(bvh,labels,cx,cz,small,angle=0.,front=-8.):
    # Front view over 46 x 31 mm around each orbit. Hit only the front head
    # section. Empty rays reveal an actual opening into the shell.
    w,h=(92,62) if small else (184,124)
    xx=cx+((np.arange(w)+.5)/w-.5)*4.6
    zz=cz-((np.arange(h)+.5)/h-.5)*3.1
    sx,sy=np.sin(angle),np.cos(angle)
    origins=[(cx+(x-cx)*sy+sx*18,front+(x-cx)*sx-sy*18) for x in xx]
    rays=np.fromiter((bvh.ray_cast((x,y,z),(-sx,sy,0))[2] for z in zz for x,y in origins),dtype='f')
    present=np.isfinite(rays)
    indices=np.zeros(len(rays),'B')
    indices[present]=labels[rays[present].astype('i')]
    indices=indices.reshape(h,w)
    counts=np.bincount(indices.ravel(),minlength=7)
    area=46*31/(w*h)
    result=dict(open_mm2=round(float(sum(counts[3:6]))*area,3),
                iris_mm2=round(float(counts[3])*area,3),cornea_mm2=round(float(counts[5])*area,3),
                holes=int(counts[0]),globe_pixels=int(sum(counts[3:6])))
    if result['holes'] and not small:
        z,x=np.nonzero(indices==0)
        result['miss_rays_xz_cm']=np.column_stack([xx[x],zz[z]]).round(4).tolist()
    pal=np.array([[255,0,66],[102,57,41],[201,143,94],[80,156,124],
                  [239,224,194],[45,118,164],[28,21,19]],dtype='B')
    return result,pal[indices]

def inspect(ed,version):
    source=ROOT/'Art/Player'/('Kohl' if version=='Fold' else version)/ed/('Fold.blend' if version=='Fold' else 'Sculpt.blend')
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False)
    mesh=next(o.data for o in bpy.context.scene.objects if o.type=='MESH' and o.data.shape_keys
              and 'LidL' in o.data.shape_keys.key_blocks and 'Cornea' in o.data.materials)
    keys=mesh.shape_keys.key_blocks
    assert len(keys)==39 and all(k.relative_key==keys[0] for k in keys[1:])
    basis=read(keys[0].data,'co')
    full=read(mesh.loops,'vertex_index',1,'i').reshape(-1,3)
    mat=read(mesh.polygons,'material_index',1,'i').ravel()
    slots=[m.name for m in mesh.materials]
    assert len(full)==len(mat)
    tags=np.array([dict(Head=1,Fold=2,Iris=3,Sclera=4,Cornea=5,Groom=7).get(s,6) for s in slots],'B')[mat]
    uv0=read(mesh.uv_layers.active.data,'uv',2).reshape(-1,3,2)
    norm0=read(mesh.corner_normals,'vector')
    normals=np.zeros_like(basis)
    np.add.at(normals,full.ravel(),norm0)
    normals=unit(normals)
    target=slots.index('Fold' if 'Fold' in slots else 'VeyFace')
    rings=[c for c in components(full[mat==target]) if len(c)==1440]
    assert len(rings)==2 and all((np.diff(c)==1).all() for c in rings)
    ordered=sorted(rings,key=lambda c:basis[c,0].mean())
    x,y,z=basis.T
    region=(y<-2)&(abs(z-165.4)<3.5)&(abs(x)<6.6)
    subset=(tags!=7)&region[full].any(1)
    ids,tri=np.unique(full[subset],return_inverse=True)
    tri=tri.reshape(-1,3)
    labels=tags[subset]
    root=basis[ids]
    keydelta={}
    for k in keys[1:]:
        all_points=read(k.data,'co')
        assert np.isfinite(all_points).all(), k.name
        keydelta[k.name]=all_points[ids]-root
    assert all(np.isfinite(v).all() for v in keydelta.values())
    ids_map=np.full(len(basis),-1,'i')
    ids_map[ids]=np.arange(len(ids))
    rest=(.121 if ed=='Brine' else .141) if version in ('Umber','Patina','Sienna','Ochre') else (.135 if ed=='Brine' else .112)
    if version in ('Sienna','Ochre'):rest=.159 if ed=='Brine' else .181
    focus=.058 if version in ('Umber','Patina','Sienna','Ochre') else .095
    def pose(lid,brow=0.,x=0.,down=0.,strain=0.):
        d={}
        for side,s in zip('LR',(1,-1)):
            d.update({'Lid'+side:lid,'Brow'+side:brow,'Knit'+side:.87*strain,
                      'Cheek'+side:.39*strain+.22*lid,
                      'LookX'+side:max(0.,x+focus*s),'LookNX'+side:max(0.,-x-focus*s),
                      'LookUp'+side:max(0.,-down),'LookDown'+side:max(0.,down)})
        return d
    poses={'Basis':{},'Rest':pose(rest,.08,-.04,-.028),'Quarter':pose(.25),
           'Half':pose(.5),'Late':pose(.75),'Blink':pose(1.),
           'LookUp':pose(rest,.81,.85,-.32,.69),'LookDown':pose(.27,.37,-.86,1.,.71),
           'BrowBlink':pose(1.,1.,.85,-.35,.76),'DownBlink':pose(1.,.46,-.86,1.,.71)}
    poses.update({'Key_'+k:{k:1.} for k in keydelta})
    record=dict(source=str(source.relative_to(ROOT)),sha256=hashlib.file_digest(source.open('rb'),'sha256').hexdigest(),
                columns='Left then right as seen from -Y, each at front, -35 and +35 degrees. Front 46 x 31 mm per orbit. Iris and transparent cornea both count as exposed.',
                color='Red indicates a ray missed the local anterior shell. Orange eyelid, blue cornea, ivory sclera, black lashes or ducts.',
                rows=list(poses)[:10],stats='Triplets report median, 95th percentile and max. Linear morph blends in rest space.',
                weights=poses,eyes={},custom_normals=mesh.has_custom_normals)
    sheets=[]
    for side,raw in zip('LR',ordered):
        ring=ids_map[raw].reshape(15,96)
        assert ring.min()>=0
        eye=np.sign(root[ring[0],0].mean())
        lid=np.isin(tri,ring).all(1)
        tris=tri[lid]
        assert len(tris)==2688
        labels[lid]=2
        local=(root[tri,0].mean(1)*eye>0)
        skin=tri[(labels==1)&local]
        n0=cross(root,tris)
        window=tri[local]
        semantic=labels[local]
        sx,_,sz=root[ring[0]].mean(0)
        front=root[np.unique(tri[local&(labels==5)]),1].min()
        # Isolate lash roots by topology and blink motion, not vertex colors.
        lash=[]
        use_tubes='Lash' in slots
        lash_tris=tri[(mat[subset]==slots.index('Lash'))&local] if use_tubes else tri[(labels==6)&local]
        for c in components(lash_tris):
            if len(c)>30 or norm(keydelta['Lid'+side][c]).max()<.002:continue
            lash.append(c[:3 if use_tubes else 2])
        assert lash or version=='Fold'
        scans={}
        rows=[]
        obliques=[]
        pre={}
        for label,weights in poses.items():
            pt=root.copy()
            for k,w in weights.items():
                if w:pt+=keydelta[k]*w
            isolated=label.startswith('Key_')
            digest=hashlib.sha256(pt[window.ravel()].tobytes()).hexdigest()
            if isolated and digest in pre:
                scans[label]=dict(scans[pre[digest]],same_geometry_as=pre[digest])
                continue
            pre[digest]=label
            xyz=pt.tolist()
            def tree(t):return BVHTree.FromPolygons(xyz,t.tolist(),all_triangles=True)
            view=tree(window)
            r,tile=aperture(view,semantic,sx,sz,False)
            if not isolated:
                rows.append(tile)
                r['angled_open_mm2']={}
                # Occlude the globe with the entire nose at three-quarter views.
                both=tree(tri)
                full_tags=labels.copy()
                full_tags[~local]=1
                plates=[]
                for deg in (-35,35):
                    angled,plate=aperture(both,full_tags,sx,sz,True,np.deg2rad(deg),front)
                    r['angled_open_mm2'][str(deg)]=angled['open_mm2']
                    plates.append(plate)
                obliques.append(np.hstack(plates))
                glass=semantic!=5
                clear,_=aperture(tree(window[glass]),semantic[glass],sx,sz,False)
                r['iris_under_glass_mm2']=clear['iris_mm2']
                r['opaque_eye_mm2']=clear['open_mm2']
            area=cross(pt,tris)
            r['degenerate']=int((norm(area)<1.e-9).sum())
            r['projected_backfaces']=int((area[:,1]>0).sum())
            r['reversed_vs_basis']=int(((area*n0).sum(1)<0).sum())
            rim=pt[ring[0]]
            r['vertical_opening_mm']=round(float((rim[24,2]-rim[72,2])*10),4)
            r['overlap_mm']=round(float((rim[49:,2]-rim[1:48,2][::-1]).max()*10),4)
            surface=tree(skin)
            contact=[surface.find_nearest(p) for p in pt[ring[-1]]]
            r['seam_distance_mm']=summary([d*10 for _,_,_,d in contact])
            if label=='Basis':
                corners=uv0[subset][lid]
                a,b,c=corners.transpose(1,0,2)
                areaUV=(b-a)[:,0]*(c-a)[:,1]-(b-a)[:,1]*(c-a)[:,0]
                r['uv_bounds']=[corners.min((0,1)).tolist(),corners.max((0,1)).tolist()]
                r['uv_reversed_relative_majority']=int(min((areaUV>0).sum(),(areaUV<0).sum()))
                r['uv_flat']=int((abs(areaUV)<1.e-10).sum())
                facing=unit(normals[ids[skin[[idx for _,_,idx,_ in contact]]]].mean(1))
                dot=(normals[raw[-96:]]*facing).sum(1)
                r['seam_custom_normal_degrees']=summary(np.degrees(np.arccos(dot.clip(-1,1))))
                r['seam_inverted_lid_indices']=np.where(normals[raw[-96:],1]>0)[0].tolist()
                r['seam_inverted_skin_indices']=np.where(facing[:,1]>0)[0].tolist()
                r['seam_opposed_indices']=np.where(dot<0)[0].tolist()
                r['lash_count']=len(lash)
            lidtree=tree(tris)
            r['lash_gap_mm']=None
            if lash:
                roots=pt[np.array(lash)].mean(1)
                nearest=[lidtree.find_nearest(p) for p in roots]
                r['lash_gap_mm']=summary([d*10 for _,_,_,d in nearest])
                # A buried root centre is deliberate. Test each of the
                # three root-to-second-ring edges for an actual lid crossing.
                if use_tubes:
                    roots=np.array(lash)
                    x0=pt[roots]
                    x1=pt[roots+3]
                    def hit(a,b):
                        vec=b-a
                        return lidtree.ray_cast(a,vec,float(norm(vec)))[0] is not None
                    roots_missing=[i for i,(a,b) in enumerate(zip(x0,x1)) if not any(hit(u,v) for u,v in zip(a,b))]
                    r['lashes_no_first_span_crossing']=len(roots_missing)
                    r['lashes_without_lid_contact']=[]
                    for i in roots_missing:
                        if not any(hit(pt[j+offset],pt[j+offset+3]) for j in roots[i] for offset in (3,6,9)):
                            # A near-tangent crossing may pierce a face instead of the long edges.
                            spans=lash_tris[np.isin(lash_tris,roots[i][0]+np.arange(15)).all(1)]
                            if not lidtree.overlap(tree(spans)):
                                r['lashes_without_lid_contact'].append(int(ids[roots[i,0]]))
                    r['degenerate_lash_triangles']=int((norm(cross(pt,lash_tris))<1.e-9).sum())
            intersections=[(i,j) for i,j in lidtree.overlap(lidtree) if i<j and set(tris[i]).isdisjoint(tris[j])]
            r['self_hit_pairs']=len(intersections)
            if intersections:
                r['self_hit_margin_pairs']=sum(int(np.isin(tris[i],ring[:2]).any() and np.isin(tris[j],ring[:2]).any())
                                               for i,j in intersections)
                band={int(v):i for i,row in enumerate(ring) for v in row}
                r['self_hit_outer_band']=max(band[int(v)] for pair in intersections for idx in pair for v in tris[idx])
            scans[label]=r
        sheets.append(np.hstack((np.vstack(rows),np.repeat(np.repeat(np.vstack(obliques),2,axis=0),2,axis=1))))
        record['eyes'][side]=scans
        print('CHECK',version,ed,side,'seam degrees',scans['Basis']['seam_custom_normal_degrees'],'opposed',scans['Basis']['seam_opposed_indices'],flush=True)
        for tag in ('Rest','Half','Blink','BrowBlink','DownBlink'):
            q=scans[tag]
            print(tag,*[q[k] for k in ('open_mm2','angled_open_mm2','holes','projected_backfaces','reversed_vs_basis','self_hit_pairs','seam_distance_mm','lash_gap_mm')],flush=True)
    prefix=OUT/(version+ed)
    png(prefix.with_suffix('.png'),np.hstack(sheets))
    prefix.with_suffix('.json').write_text(json.dumps(record,indent=2))
    if version in ('Enamel','Sable','Kohl','Silk','Flax','Umber','Patina','Sienna','Ochre'):
        for side,scans in record['eyes'].items():
            assert scans['Basis']['uv_reversed_relative_majority']==scans['Basis']['uv_flat']==0
            assert all(not q['degenerate'] and not q['degenerate_lash_triangles'] for q in scans.values())
            assert all(not q['lashes_without_lid_contact'] for q in scans.values()),(ed,side,'detached')
            assert all(q['lash_gap_mm'][2]<.121 for q in scans.values())
            progression=[scans[k]['open_mm2'] for k in ('Basis','Rest','Quarter','Half','Late','Blink')]
            assert np.all(np.diff(progression)<0),progression
            for key in ('Blink','BrowBlink','DownBlink'):
                r=scans[key]
                assert not r['globe_pixels'] and not r['opaque_eye_mm2'] and not any(r['angled_open_mm2'].values())
                assert r.get('self_hit_outer_band',0)<=4
            print(version,'closure and lash contact verified',ed,side,scans['Basis']['lash_count'],flush=True)

if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else ['Loom']
    OUT.mkdir(parents=True,exist_ok=True)
    assert args[0] in ('Loom','Kohl','Fold','Sable','Enamel','Silk','Flax','Umber','Patina','Sienna','Ochre')
    for ed in args[1:] or ('Brine','Marl'):
        assert ed in ('Brine','Marl')
        inspect(ed,args[0])
