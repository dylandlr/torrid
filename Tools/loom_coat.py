"""Rebuild UV0 on non-twill panels of the two Livery garments without changing the bind."""
from pathlib import Path
import json,sys,bpy,hashlib,itertools
import numpy as np
R=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(R/'Tools'))
import player_layers as cutter
from player_layers import Cut
TILE=12.
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def lengths(p):return np.linalg.norm(p,axis=-1)
def distances(x):return np.r_[0.,np.cumsum(lengths(np.diff(x,axis=0)))]
def metrics(xyz,uv):
    edge=np.diff(xyz[:,[0,1,2,0]],axis=1)
    surf=np.diff(uv[:,[0,1,2,0]],axis=1)*TILE
    scale=lengths(surf)/lengths(edge)
    area=np.abs(surf[:,0,0]*surf[:,1,1]-surf[:,0,1]*surf[:,1,0])/lengths(np.cross(edge[:,0],edge[:,1]))
    return dict(edge_p05_med_p95=np.percentile(scale,[5,50,95]).round(4).tolist(),area_p05_med_p95=np.percentile(area,[5,50,95]).round(4).tolist(),min_area=float(area.min()))
class Layout(Cut):
    def __init__(self):
        super().__init__()
        self.coords={}
        self.charts=0
    def make(self,rig):
        return self
    def atlas(self,grid,uv):
        # Keep component offsets uncorrelated when the same dye is used repeatedly.
        offset=np.array([self.charts*.318309886%1.,self.charts*.618033989%1.])
        self.charts+=1
        uv=uv/TILE+offset
        for i in range(len(grid)-1):
            for j in range(grid.shape[1]-1):
                q=grid[i:i+2,j:j+2].ravel()
                c=uv[i:i+2,j:j+2].reshape(4,2)
                lut=dict(zip(q,c))
                for tri in itertools.combinations(q,3):
                    self.coords[tuple(sorted(tri))]=lut

    def panel(self,fn,slot,c,n,m,scale=(1,1),thick=.22):
        start=len(self.xyz)
        super().panel(fn,slot,c,n,m,scale,thick)
        ids=np.arange(start,len(self.xyz)).reshape(2,n+1,m+1)
        if slot:
            for g in ids:self.plane(g)
        for grids in (ids,ids.transpose(0,2,1)):
            for i in (0,-1):
                self.plane(grids[:,:,i].T)
    def plane(self,g):
        x=np.array([self.xyz[i] for i in g.ravel()]).reshape(*g.shape,3)
        # Follow the longer axis, preserve placket bias by projecting crosswise
        # displacements onto its arc-length tangent before flattening.
        if g.shape[0]<g.shape[1]:
            g=g.T;x=x.transpose(1,0,2)
        spine=x.mean(1)
        der=np.gradient(spine,axis=0)
        der/=lengths(der)[:,None]
        u=distances(spine)[:,None]+((x-spine[:,None,:])*der[:,None,:]).sum(2)
        v=np.zeros_like(u)
        dv=np.sqrt(np.maximum(1e-12,lengths(np.diff(x,axis=1))**2-np.diff(u,axis=1)**2))
        v[:,1:]=np.cumsum(dv,axis=1)
        v-=v.mean(axis=1,keepdims=True)
        self.atlas(g,np.stack((u,v),axis=2))
    def cord(self,path,r,slot=3,c=cutter.BONE,n=6):
        start=len(self.xyz)
        super().cord(path,r,slot,c,n)
        self.sleeve(np.arange(start,len(self.xyz)).reshape(-1,n))
    def sleeve(self,g):
        ring=np.c_[g,g[:,0]]
        xyz=np.array([self.xyz[i] for i in g.ravel()]).reshape(*g.shape,3)
        circumference=distances(np.vstack((xyz[0],xyz[0,0])))
        uv=np.stack(np.meshgrid(distances(xyz.mean(1)),circumference,indexing='ij'),axis=2)
        self.atlas(ring,uv)
    def stud(self,fn,r):
        start=len(self.xyz)
        super().stud(fn,r)
        g=np.arange(start,start+8*20).reshape(8,20)
        self.sleeve(g[:2]);self.sleeve(g[2:4])
        # Project raised cap and flange radially. Keep the stem as a cylinder.
        for row in (g[1:3],g[3:]):
            ring=np.c_[row,row[:,0]]
            xyz=np.array([self.xyz[i] for i in ring.ravel()]).reshape(*ring.shape,3)
            center=xyz[:,:-1].mean(axis=1)
            a=xyz[0,0]-center[0];b=xyz[0,5]-center[0]
            self.atlas(ring,(xyz-center[:,None,:])@np.stack((a/lengths(a),b/lengths(b)),axis=1))
def produce(ed):
    src=R/'Previews/Iris'/ed/'Livery.blend'
    out=R/'Art/Player/Loom'/ed
    bpy.ops.wm.open_mainfile(filepath=str(src),load_ui=False)
    scene=bpy.context.scene
    obj=scene.objects['SK_Rigger_Livery']
    rig=obj.parent;rig.data.pose_position='REST'
    m=obj.data
    cutter.Cut=Layout
    layout=cutter.tailor(ed,rig)
    xyz=np.array([v.co[:] for v in m.vertices])
    assert np.max(np.abs(xyz-np.array(layout.xyz)))<1e-5
    uv=m.uv_layers.active
    tri=np.array([p.vertices[:] for p in m.polygons])
    ids=np.array([p.material_index for p in m.polygons])
    old=np.empty((len(m.loops),2),'f')
    uv.data.foreach_get('uv',old.ravel())
    old=old.reshape(-1,3,2)
    new=old.copy()
    for i in np.nonzero(ids)[0]:
        lut=layout.coords[tuple(sorted(tri[i]))]
        new[i]=[lut[v] for v in tri[i]]
    assert np.array_equal(old[ids==0],new[ids==0])
    uv.data.foreach_set('uv',new.ravel());m.update();m.calc_tangents()
    stats={}
    for k in (1,2,3):
        mask=ids==k
        stats[m.materials[k].name]=dict(before=metrics(xyz[tri[mask]],old[mask]),after=metrics(xyz[tri[mask]],new[mask]))
    print('UV',ed,stats,flush=True)
    assert all(s['after']['min_area']>.001 for s in stats.values())
    obj.name=m.name='SK_Rigger_LoomCoat'
    bpy.ops.object.select_all(action='DESELECT')
    for o in (obj,rig):o.hide_set(False);o.select_set(True)
    bpy.context.view_layer.objects.active=rig
    dst=out/'SK_Rigger_LoomCoat.fbx'
    bpy.ops.export_scene.fbx(filepath=str(dst),check_existing=False,use_selection=True,
        apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',axis_forward='Y',axis_up='Z',
        object_types={'ARMATURE','MESH'},primary_bone_axis='Y',secondary_bone_axis='X',
        add_leaf_bones=False,use_armature_deform_only=True,armature_nodetype='NULL',
        use_mesh_modifiers=False,mesh_smooth_type='FACE',use_triangles=True,use_tspace=True,
        prioritize_active_color=True,colors_type='SRGB',embed_textures=False,path_mode='STRIP',bake_anim=False)
    meta=dict(vertices=len(m.vertices),triangles=len(m.polygons),slots=[x.name for x in m.materials],bones=len(rig.data.bones),
              sha256=sha(dst),livery_sha256=sha(R/'Art/Player'/ed/'SK_Rigger_Livery.fbx'),uv_metrics=stats,tile_cm=TILE,charts=layout.charts)
    (out/'LoomCoat.json').write_text(json.dumps(meta,indent=2))
    print('UV PASS',ed,dst,flush=True)
def check(ed):
    out=R/'Art/Player/Loom'/ed
    src=R/'Art/Player'/ed/'SK_Rigger_Livery.fbx'
    dst=out/'SK_Rigger_LoomCoat.fbx'
    meta=json.loads((out/'LoomCoat.json').read_text())
    assert sha(src)==meta['livery_sha256'] and sha(dst)==meta['sha256']
    def read(file):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.fbx(filepath=str(file),use_anim=False,colors_type='SRGB')
        rig,=[x for x in bpy.context.scene.objects if x.type=='ARMATURE']
        ob,=[x for x in bpy.context.scene.objects if x.type=='MESH']
        mesh=ob.data
        assert len(rig.data.bones)==64 and ob.parent==rig
        assert [x.name for x in mesh.materials]==meta['slots']
        assert len(mesh.polygons)==meta['triangles']
        assert len(mesh.uv_layers)==1 and len(mesh.color_attributes)==1
        mask=np.array([p.material_index for p in mesh.polygons])==0
        uv=np.empty((len(mesh.loops),2),'f')
        mesh.uv_layers.active.data.foreach_get('uv',uv.ravel())
        color=np.empty((len(mesh.color_attributes[0].data),4),'f')
        mesh.color_attributes[0].data.foreach_get('color',color.ravel())
        return dict(bind={b.name:np.asarray(rig.matrix_world@b.matrix_local).tolist() for b in rig.data.bones},
                    xyz=[v.co[:] for v in mesh.vertices],
                    faces=[(p.material_index,p.vertices[:]) for p in mesh.polygons],
                    weights=[[(ob.vertex_groups[w.group].name,w.weight) for w in v.groups] for v in mesh.vertices],
                    color=color.tobytes(),twill=uv.reshape(-1,3,2)[mask].tobytes())
    old=read(src)
    new=read(dst)
    for k in old:assert old[k]==new[k],k
    print('COAT ROUNDTRIP PASS',ed,list(old.keys()),flush=True)

def proof(ed):
    from mathutils import Vector as V
    out=R/'Art/Player/Loom'/ed
    bpy.ops.wm.open_mainfile(filepath=str(R/'Previews/Iris'/ed/'Livery.blend'),load_ui=False)
    scene=bpy.context.scene
    for ob in list(scene.objects):
        if ob.type not in ('LIGHT','CAMERA'):bpy.data.objects.remove(ob,do_unlink=True)
    bpy.ops.outliner.orphans_purge(do_recursive=True)
    for name in ('SK_Rigger_LoomCoat','SK_Fiber'):
        bpy.ops.import_scene.fbx(filepath=str(out/(name+'.fbx')),use_anim=False,colors_type='SRGB')
    assert len([ob for ob in scene.objects if ob.type=='MESH'])==2
    for ob in scene.objects:
        if ob.type!='MESH':continue
        print(ob.name,ob.matrix_world,ob.dimensions)
        for mat in ob.data.materials:
            key=mat.name.split('.')[0]
            mat.use_nodes=True
            g=mat.node_tree;g.nodes.clear()
            def node(t):return g.nodes.new('ShaderNode'+t)
            link=g.links.new
            outmat=node('OutputMaterial')
            bs=node('BsdfPrincipled')
            link(bs.outputs[0],outmat.inputs['Surface'])
            dye=node('VertexColor')
            dye.layer_name=ob.data.color_attributes[0].name
            albedo=dye.outputs[0]
            if key in ('Twill','Leather'):
                pattern='Weft' if key=='Twill' else 'Grain'
                def texture(tag):
                    nd=node('TexImage')
                    nd.image=bpy.data.images.load(str(out.parent/(pattern+tag+'.png')),check_existing=True)
                    if tag!='Base':nd.image.colorspace_settings.name='Non-Color'
                    return nd.outputs[0]
                def product(a,b):
                    mix=node('MixRGB');mix.blend_type='MULTIPLY';mix.inputs[0].default_value=1
                    link(a,mix.inputs[1]);link(b,mix.inputs[2])
                    return mix.outputs[0]
                masks=node('SeparateColor');link(texture('Masks'),masks.inputs[0])
                albedo=product(product(albedo,texture('Base')),masks.outputs[0])
                link(masks.outputs[1],bs.inputs['Roughness']);link(masks.outputs[2],bs.inputs['Metallic'])
                # The authoring PNGs store DirectX tangent Y. Cycles consumes positive Y.
                split=node('SeparateColor');link(texture('Normal'),split.inputs[0])
                neg=node('Math');neg.operation='SUBTRACT';neg.inputs[0].default_value=1
                link(split.outputs[1],neg.inputs[1])
                join=node('CombineColor')
                for k,src in enumerate([split.outputs[0],neg.outputs[0],split.outputs[2]]):link(src,join.inputs[k])
                norm=node('NormalMap');link(join.outputs[0],norm.inputs['Color'])
                link(norm.outputs[0],bs.inputs['Normal'])
            else:
                bs.inputs['Roughness'].default_value=.34 if key=='Brass' else .71
                bs.inputs['Metallic'].default_value=.83 if key=='Brass' else 0.
            link(albedo,bs.inputs['Base Color'])
    camera=scene.camera
    camera.data.type='ORTHO';camera.data.ortho_scale=17.
    target=V((0,-13.7,152.45))
    camera.location=V((7,-69,166))
    camera.rotation_euler=(target-camera.location).to_track_quat('-Z','Y').to_euler()
    scene.render.resolution_x=1536;scene.render.resolution_y=900;scene.render.resolution_percentage=100
    scene.cycles.samples=10
    scene.render.filepath=str(out/'FiberPBR.png')
    bpy.ops.render.render(write_still=True)

if __name__=='__main__':
    for ed in ('Brine','Marl'):
        if '--check' in sys.argv:check(ed)
        elif '--proof' in sys.argv:proof(ed)
        else:produce(ed)

