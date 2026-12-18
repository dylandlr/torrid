"""Bistre: Brine's Ochre head re-expressed through the hair pipeline, with a clean bind.

Blender 5.3 -b --factory-startup --disable-autoexec --python-exit-code 1 -P Tools/bistre.py -- [Brine]

Input is Art/Player/Bistre/<Ed>/Hair.blend from Tools/pipeline/hair.py (strands re-combed from the
Brine config, mass shell tucked under the strands by measured coverage). This stage:
- applies object transforms on the head and its armature so the FBX carries an identity bind
  (the "incomplete bind pose" warning on the heads came from unapplied transforms);
- closes the medial canthus: the lid Fold shell stood ~0.19 cm proud of the skin at each inner corner and the gap
  behind it rendered as the inner-corner shadow wedge, so Fold vertices within CANTHUS cm of the inner corner are laid
  onto the Head surface (smooth falloff, every shape key moved by the same delta);
- renames the head SK_Rigger_Bistre and exports it with the Ochre settings;
- writes Sculpt.json (sha, shapes, slots) and saves Sculpt.blend for the importer.
Ochre stays as the fallback edition. The Iris material change (pupil response) is on the Unreal side.
"""
from pathlib import Path
import sys,bpy,hashlib,json
import numpy as np
R=Path(__file__).resolve().parents[1]
ed=(sys.argv[sys.argv.index('--')+1:] or ['Brine'])[0]
d=R/'Art/Player/Bistre'/ed
prior=json.loads((R/'Art/Player/Ochre'/ed/'Sculpt.json').read_text())
hair=json.loads((d/'Hair.json').read_text())
bpy.ops.wm.open_mainfile(filepath=str(d/'Hair.blend'),load_ui=False)
bpy.context.preferences.filepaths.save_version=0
face=bpy.data.objects['SK_Rigger_Ochre'];rig=face.parent;mesh=face.data
# Bind pose: identity transforms on both objects; the armature keeps its rest.
bpy.ops.object.select_all(action='DESELECT')
for o in (rig,face):o.hide_set(False);o.hide_render=False;o.select_set(True)
bpy.context.view_layer.objects.active=rig
before=dict(rig=[list(r) for r in rig.matrix_world],face=[list(r) for r in face.matrix_world])
bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
assert all(abs(v-(1. if i==j else 0.))<1e-6 for i,row in enumerate(face.matrix_world) for j,v in enumerate(row))
CANTHUS=dict(radius=.5,lift=.012,eye_z=.4)
def canthus(mesh):
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    keys=mesh.shape_keys.key_blocks
    co=np.zeros(len(mesh.vertices)*3,'f');keys[0].data.foreach_get('co',co);co=co.reshape(-1,3)
    slot=np.zeros(len(mesh.polygons),'i');mesh.polygons.foreach_get('material_index',slot)
    head=mesh.materials.find('Head');fold=mesh.materials.find('Fold');iris=mesh.materials.find('Iris')
    tris=[tuple(p.vertices) for p in mesh.polygons if p.material_index==head]
    tree=BVHTree.FromPolygons([tuple(v) for v in co],tris,all_triangles=False)
    fv=np.array(sorted({v for p in mesh.polygons if p.material_index==fold for v in p.vertices}))
    eye_z=float(co[sorted({v for p in mesh.polygons if p.material_index==iris for v in p.vertices})][:,2].mean())
    new=co.copy();moved=0;gap=[]
    for side in (1,-1):
        band=fv[(np.sign(co[fv,0])==side)&(np.abs(co[fv,2]-eye_z)<CANTHUS['eye_z'])]
        corner=co[band[np.argmin(np.abs(co[band,0]))]]
        near=fv[(np.sign(co[fv,0])==side)&(np.hypot(co[fv,0]-corner[0],co[fv,2]-corner[2])<CANTHUS['radius'])]
        for v in near:
            hit=tree.find_nearest(Vector(co[v]))
            if hit[0] is None:continue
            target=np.array(hit[0])+np.array(hit[1])*CANTHUS['lift']
            if co[v,1]>=target[1]:continue                       # already behind the skin surface: leave it
            t=1.-np.hypot(co[v,0]-corner[0],co[v,2]-corner[2])/CANTHUS['radius'];w=t*t*(3-2*t)
            gap.append(float(target[1]-co[v,1]))
            new[v]=co[v]+(target-co[v])*w;moved+=1
    delta=new-co;changed=np.any(delta!=0,axis=1)
    for key in keys:
        xyz=np.zeros(len(mesh.vertices)*3,'f');key.data.foreach_get('co',xyz);xyz=xyz.reshape(-1,3)
        xyz[changed]+=delta[changed];key.data.foreach_set('co',xyz.ravel())
    mesh.vertices.foreach_set('co',new.ravel());mesh.update()
    return dict(moved=moved,max_gap_cm=round(max(gap,default=0.),4))
def pocket(mesh,strength,radius=.4,iters=6,push=.02):
    """Relax the Head-slot pocket at each medial canthus: Laplacian smoothing plus a small outward push along
    the normal, smooth falloff from the corner, lid margin pinned (Head vertices shared with other slots or
    on open edges). The basis delta is added to every shape key."""
    if strength<=0:return dict(moved=0)
    keys=mesh.shape_keys.key_blocks
    co=np.zeros(len(mesh.vertices)*3,'f');keys[0].data.foreach_get('co',co);co=co.reshape(-1,3).astype('d')
    head=mesh.materials.find('Head');fold=mesh.materials.find('Fold');iris=mesh.materials.find('Iris')
    hv=set();other=set()
    for p in mesh.polygons:(hv if p.material_index==head else other).update(p.vertices)
    edges=np.zeros(len(mesh.edges)*2,'i');mesh.edges.foreach_get('vertices',edges);edges=edges.reshape(-1,2)
    use=np.zeros(len(mesh.edges),'i')
    for p in mesh.polygons:
        if p.material_index==head:
            for k in p.edge_keys:pass
    nb={}
    for a,b in edges:
        if a in hv and b in hv:nb.setdefault(a,[]).append(b);nb.setdefault(b,[]).append(a)
    # open-edge vertices of the head shell
    from collections import Counter
    cnt=Counter()
    for p in mesh.polygons:
        if p.material_index==head:cnt.update(tuple(sorted(k)) for k in p.edge_keys)
    open_v={v for e,n in cnt.items() if n==1 for v in e}
    pinned=(hv&other)|open_v
    eye_z=float(co[sorted({v for p in mesh.polygons if p.material_index==iris for v in p.vertices})][:,2].mean())
    fv=np.array(sorted({v for p in mesh.polygons if p.material_index==fold for v in p.vertices}))
    nrm=np.zeros(len(mesh.vertices)*3,'f');mesh.vertices.foreach_get('normal',nrm);nrm=nrm.reshape(-1,3)
    w=np.zeros(len(co));region=[]
    for side in (1,-1):
        band=fv[(np.sign(co[fv,0])==side)&(np.abs(co[fv,2]-eye_z)<.4)]
        corner=co[band[np.argmin(np.abs(co[band,0]))]]
        for v in hv:
            if v in pinned:continue
            d=np.hypot(co[v,0]-corner[0],co[v,2]-corner[2]) if abs(co[v,1]-corner[1])<.8 else 9
            if d<radius:
                t=1-d/radius;w[v]=max(w[v],strength*t*t*(3-2*t));region.append(v)
    region=sorted(set(region));new=co.copy()
    for _ in range(iters):
        nxt=new.copy()
        for v in region:
            n=nb.get(v)
            if n:nxt[v]=new[v]+w[v]*.5*(new[n].mean(0)-new[v])
        new=nxt
    for v in region:new[v]+=nrm[v]*push*w[v]
    delta=(new-co).astype('f');changed=np.any(delta!=0,axis=1)
    for key in keys:
        xyz=np.zeros(len(mesh.vertices)*3,'f');key.data.foreach_get('co',xyz);xyz=xyz.reshape(-1,3)
        xyz[changed]+=delta[changed];key.data.foreach_set('co',xyz.ravel())
    mesh.vertices.foreach_set('co',new.astype('f').ravel());mesh.update()
    return dict(moved=int(changed.sum()),pinned=len(pinned),max_cm=round(float(np.abs(delta).max()),4),strength=strength)
def carry(mesh,co,new):
    """Write a basis change and add the same delta to every shape key."""
    keys=mesh.shape_keys.key_blocks;delta=(new-co).astype('f');changed=np.any(delta!=0,axis=1)
    for key in keys:
        xyz=np.zeros(len(mesh.vertices)*3,'f');key.data.foreach_get('co',xyz);xyz=xyz.reshape(-1,3)
        xyz[changed]+=delta[changed];key.data.foreach_set('co',xyz.ravel())
    mesh.vertices.foreach_set('co',new.astype('f').ravel());mesh.update()
    return int(changed.sum()),round(float(np.abs(delta).max()) if changed.any() else 0.,4)
def basis(mesh):
    co=np.zeros(len(mesh.vertices)*3,'f');mesh.shape_keys.key_blocks[0].data.foreach_get('co',co);return co.reshape(-1,3).astype('d')
def fin(mesh,centre=(-.85,165.95),radius=.45,iters=40,rate=1.):
    """Smooth the thin Head-shell fin at the right inner brow crease (seen as a pointed sliver under raking light)."""
    co=basis(mesh);head=mesh.materials.find('Head')
    hv=set(v for p in mesh.polygons if p.material_index==head for v in p.vertices)
    e=np.zeros(len(mesh.edges)*2,'i');mesh.edges.foreach_get('vertices',e);e=e.reshape(-1,2)
    nb={}
    for a,b in e:
        if a in hv and b in hv:nb.setdefault(a,[]).append(b);nb.setdefault(b,[]).append(a)
    reg=[v for v in hv if np.hypot(co[v,0]-centre[0],co[v,2]-centre[1])<radius and co[v,1]<-8.]
    w={v:(lambda t:t*t*(3-2*t))(1-np.hypot(co[v,0]-centre[0],co[v,2]-centre[1])/radius) for v in reg}
    new=co.copy()
    for _ in range(iters):
        nxt=new.copy()
        for v in reg:nxt[v]=new[v]+.5*rate*w[v]*(new[nb[v]].mean(0)-new[v])
        new=nxt
    moved,mx=carry(mesh,co,new);return dict(moved=moved,max_cm=mx)
def stray(mesh,centre=(3.3,166.33),radius=.18,behind=.05,proud=.05):
    """Tuck the Fold spike above the left eye (the test ray that missed) behind the Head surface."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    co=basis(mesh);head=mesh.materials.find('Head');fold=mesh.materials.find('Fold')
    tree=BVHTree.FromPolygons([tuple(v) for v in co],[tuple(p.vertices) for p in mesh.polygons if p.material_index==head],all_triangles=False)
    fv=sorted({v for p in mesh.polygons if p.material_index==fold for v in p.vertices})
    new=co.copy();out=0
    for v in fv:
        if np.hypot(co[v,0]-centre[0],co[v,2]-centre[1])>radius:continue
        hit=tree.find_nearest(Vector(co[v]))
        if hit[0] is None:continue
        surf=np.array(hit[0]);n=np.array(hit[1])
        if np.dot(co[v]-surf,n)>proud:new[v]=surf-n*behind;out+=1     # only vertices standing proud of the skin
    moved,mx=carry(mesh,co,new);return dict(proud=out,moved=moved,max_cm=mx)
import os
closed=canthus(mesh)
def flap(mesh,box=(-1.6,-.2,165.4,166.5),passes=30):
    """Fold-over flap at the right inner brow: Head faces whose normal points >90 deg from the area-weighted mean
    normal of their 2-ring are taken with a 1-ring margin and shrinkwrapped onto a 30-pass smoothed copy of the
    surrounding shell (margin at half weight). Deltas go to every shape key."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    co=basis(mesh);head=mesh.materials.find('Head')
    faces=[p for p in mesh.polygons if p.material_index==head]
    def inbox(v,pad=0.):return box[0]-pad<co[v,0]<box[1]+pad and box[2]-pad<co[v,2]<box[3]+pad and co[v,1]<-7.
    local=[p for p in faces if all(inbox(v,.6) for v in p.vertices)]
    fn={};fa={};vf={}
    for p in local:
        q=co[list(p.vertices)];n=np.zeros(3)
        for i in range(1,len(q)-1):n+=np.cross(q[i]-q[0],q[i+1]-q[0])
        a=np.linalg.norm(n);fa[p.index]=a/2;fn[p.index]=n/max(a,1e-12)
        for v in p.vertices:vf.setdefault(v,[]).append(p.index)
    verts={p.index:list(p.vertices) for p in local}
    flipped=[]
    for p in local:
        if not all(inbox(v) for v in p.vertices):continue
        ring1={f for v in verts[p.index] for f in vf[v]}
        ring2={f for g in ring1 for v in verts[g] for f in vf[v]}-{p.index}
        avg=sum(fn[f]*fa[f] for f in ring2)
        if np.dot(fn[p.index],avg)<0:flipped.append(p.index)
    core={v for f in flipped for v in verts[f]}
    margin={u for v in core for f in vf[v] for u in verts[f]}-core
    if not core:return dict(flipped=0)
    nb={}
    for p in local:
        vs=verts[p.index]
        for i,a in enumerate(vs):
            b=vs[(i+1)%len(vs)];nb.setdefault(a,set()).add(b);nb.setdefault(b,set()).add(a)
    sm=co.copy();patch=list(nb)
    for _ in range(passes):
        nxt=sm.copy()
        for v in patch:nxt[v]=.5*sm[v]+.5*sm[list(nb[v])].mean(0)
        sm=nxt
    tree=BVHTree.FromPolygons([tuple(x) for x in sm],[tuple(verts[f]) for f in fn if f not in flipped],all_triangles=False)
    new=co.copy()
    for v,w in [(v,1.) for v in core]+[(v,.5) for v in margin]:
        hit=tree.find_nearest(Vector(co[v]))
        if hit[0] is not None:new[v]=co[v]+(np.array(hit[0])-co[v])*w
    moved,mx=carry(mesh,co,new);return dict(flipped=len(flipped),core=len(core),margin=len(margin),moved=moved,max_cm=mx)
if os.getenv('TORRID_BROW_FLAP','1')=='1':closed['flap']=flap(mesh)
# fin(): Laplacian on the Head shell does not flatten the inner-brow flap (an open-edge fold); needs a hand sculpt, left off.
closed['stray']=stray(mesh)
# hill-climbed: 0.4/0.8/1.2 gave +2.6/+5.8/+8.8 and +5.9/+8.3/+9.2 corner mean)
closed['pocket']=pocket(mesh,float(os.getenv('TORRID_CANTHUS_RELAX','1.2')))
print('BISTRE canthus',closed,flush=True)
face.name=mesh.name='SK_Rigger_Bistre'
mesh.color_attributes.active_color=mesh.color_attributes['Base']
keys=mesh.shape_keys.key_blocks
assert list(keys.keys())[1:]==prior['shapes']
assert set(m.name for m in mesh.materials)==set(prior['slots'])
bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=str(d/'Sculpt.blend'),compress=True)
bpy.ops.export_scene.fbx(filepath=str(d/'SK_Rigger_Bistre.fbx'),check_existing=False,use_selection=True,
    apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',axis_forward='Y',axis_up='Z',
    object_types={'ARMATURE','MESH'},primary_bone_axis='Y',secondary_bone_axis='X',
    add_leaf_bones=False,use_armature_deform_only=True,armature_nodetype='NULL',
    use_mesh_modifiers=False,mesh_smooth_type='FACE',use_triangles=True,use_tspace=True,
    prioritize_active_color=True,colors_type='SRGB',embed_textures=False,path_mode='STRIP',bake_anim=False)
report=dict(ochre=prior.get('ochre'),hair=hair,canthus=closed,bind_before=before,sha256=hashlib.sha256((d/'SK_Rigger_Bistre.fbx').read_bytes()).hexdigest(),
            vertices=len(mesh.vertices),triangles=len(mesh.polygons),shapes=list(keys.keys())[1:],slots=[m.name for m in mesh.materials])
(d/'Sculpt.json').write_text(json.dumps(report,indent=2,default=str))
print('BISTRE_OK',ed,report['vertices'],report['triangles'],flush=True)
