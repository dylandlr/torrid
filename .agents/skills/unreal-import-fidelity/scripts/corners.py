"""Extract triangle corners from two interchange meshes in Blender's common world space."""
import bpy,numpy as np,sys,json,hashlib
from pathlib import Path
class Weights:
    """Sparse rows per triangle corner. Ignore vertex groups unrelated to the armature."""
    def __init__(self):
        self.names={}
        self.parents={}
        self.indptr=[0]
        self.columns=[]
        self.values=[]

    def extend(self,ob,idx):
        rig=ob.find_armature()
        valid={}
        if rig:
            for group in ob.vertex_groups:
                bone=rig.data.bones.get(group.name)
                if bone is None:continue
                valid[group.index]=self.names.setdefault(group.name,len(self.names))
                parent=bone.parent.name if bone.parent else ''
                if self.parents.setdefault(group.name,parent)!=parent:
                    raise ValueError('Multiple rigs with conflicting bones. Export each rig separately.')
        rows=[[(valid[g.group],g.weight) for g in v.groups if g.group in valid and g.weight>0]
              for v in ob.data.vertices] if valid else []
        for i in idx:
            if rows:
                for col,value in rows[i]:
                    self.columns.append(col)
                    self.values.append(value)
            self.indptr.append(len(self.columns))

    def save(self,path,digest):
        np.savez_compressed(path.with_suffix('.skin.npz'),digest=digest,
            names=np.array(list(self.names),dtype=str),parents=np.array(list(self.parents.values()),dtype=str),
            indptr=np.array(self.indptr,dtype='i'),indices=np.array(self.columns,dtype='i'),
            data=np.array(self.values,dtype='f'))

args=sys.argv[sys.argv.index('--')+1:]
weighted='--weighted-root' in args
if weighted:
    args.remove('--weighted-root')
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    from weighted_root import root_as_bone
if not args or len(args)%2:raise ValueError('Supply source and destination pairs')
from contextlib import nullcontext
for source,out in zip(args[::2],args[1::2]):
    p=Path(source).resolve()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if p.suffix.lower()=='.fbx':
        with root_as_bone(p) if weighted else nullcontext():
            bpy.ops.import_scene.fbx(filepath=str(p),use_anim=False,use_image_search=False)
    elif p.suffix.lower() in ('.glb','.gltf'):
        bpy.ops.import_scene.gltf(filepath=str(p),import_pack_images=False)
    else:raise ValueError(p.suffix)
    data=[];materials=[];weights=Weights()
    for ob in bpy.context.scene.objects:
        if ob.type!='MESH' or ob.name.startswith(('UCX_','UBX_','UCP_','USP_')):continue
        m=ob.data
        if not m.polygons:continue
        m.calc_loop_triangles()
        names=[s.material.name if s.material else None for s in ob.material_slots]
        materials.extend(names[t.material_index] if names else None for t in m.loop_triangles)
        ids=np.array([t.loops[:] for t in m.loop_triangles]).ravel()
        idx=np.array([x.vertex_index for x in m.loops])[ids]
        weights.extend(ob,idx)
        tr=np.array(ob.matrix_world)
        xyz=np.array([v.co[:] for v in m.vertices])@tr[:3,:3].T+tr[:3,3]
        uv=np.array([x.uv[:] for x in m.uv_layers[0].data])[ids] if m.uv_layers else np.full((len(idx),2),np.nan)
        normals=np.array([x.vector[:] for x in m.corner_normals])[ids]@np.linalg.inv(tr[:3,:3])
        normals/=np.maximum(1.e-12,np.linalg.norm(normals,axis=1,keepdims=True))
        c=m.color_attributes[0] if m.color_attributes else None
        rgb=np.array([x.color[:] for x in c.data])[ids if c.domain=='CORNER' else idx] if c else np.full((len(idx),4),np.nan)
        print('CORNERS',p.name,ob.name,len(ids)//3,'min',xyz.min(0),'max',xyz.max(0),'rgb',rgb.mean(0),flush=True)
        data.append(np.column_stack([xyz[idx],uv,normals,rgb]))
    if not data:raise ValueError('No mesh in '+p.name)
    dest=Path(out)
    if dest.suffix!='.npy':raise ValueError('Use a .npy output path')
    np.save(dest,np.vstack(data))
    digest=hashlib.sha256(dest.read_bytes()).hexdigest()
    weights.save(dest,digest)
    dest.with_suffix('.slots.json').write_text(json.dumps(dict(
        digest=digest,faces=materials)))
