"""Build a continuous, rigged tailoring form. The source assets remain untouched."""
from pathlib import Path
import sys, re, json, bpy, bmesh
import numpy as np
R=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(R/'Tools'))
from player_anatomy import Form, foundation, portrait
from player_lod import to_metres, unpack

class Fit(Form):
    # Retain the major body lofts and toe pockets. Leave out seams, rolled collars,
    # buttons and the hair. Close the ends so each volume contributes to the union.
    def oval(self,center,r,*args,**kw):
        if r[0]==.97:super().oval(center,r,*args,**kw)
    def add(self,n,m,fn,w,*args,**kw):
        if fn.__name__ not in ('mask','neck','sole','toe') and (n,m) not in {(24,14),(76,16),(76,73),(44,48),(48,88)}:return
        start=len(self.xyz)
        super().add(n,m,fn,w,*args,**kw)
        if (n,m) in {(44,48),(48,88),(76,73)}:
            rings=np.array(self.xyz[start:]).reshape(m+1,n,3)
            # Relax the transverse wrinkles used on the thermal layer.
            for _ in range(5):
                rings[1:-1,:,:2]=.25*(rings[:-2,:,:2]+2*rings[1:-1,:,:2]+rings[2:,:,:2])
            if n==44:
                # Taper beneath the captured forearm. A hard sleeve cut at
                # 104.5 cm would otherwise survive the volume union.
                for ring in rings:
                    z=ring[0,2]
                    u=np.clip((z-104.5)/10,0.,1.)
                    scale=.51+.45*(1-(1-u)**2.8)+.04*np.clip((z-114.5)/11,0.,1.)
                    mid=ring[:,:2].mean(0)
                    ring[:,:2]=mid+scale*(ring[:,:2]-mid)
            self.xyz[start:]=rings.reshape(-1,3).tolist()
        self.polys.extend([list(range(start,start+n))[::-1],list(range(start+n*m,start+n*(m+1)))])

def active(o):
    bpy.ops.object.select_all(action='DESELECT')
    o.hide_set(False);o.hide_viewport=False;o.select_set(True)
    bpy.context.view_layer.objects.active=o

def mesh(name,pts,faces):
    m=bpy.data.meshes.new(name)
    m.from_pydata(pts,[],faces);m.update()
    ob=bpy.data.objects.new(name,m)
    bpy.context.scene.collection.objects.link(ob)
    active(ob)
    return ob

def edit(ob,fn):
    bm=bmesh.new();bm.from_mesh(ob.data)
    fn(bm)
    bm.to_mesh(ob.data);bm.free();ob.data.update()

def close(b):
    bmesh.ops.holes_fill(b,edges=[e for e in b.edges if e.is_boundary],sides=0)
    bmesh.ops.recalc_face_normals(b,faces=list(b.faces))

def largest(b):
    remaining=set(b.verts);shells=[]
    while remaining:
        start=remaining.pop();curr=[start];island=[start]
        while curr:
            v=curr.pop()
            for e in v.link_edges:
                w=e.other_vert(v)
                if w in remaining:
                    curr.append(w);remaining.remove(w);island.append(w)
        shells.append(island)
    shells.sort(key=len,reverse=True)
    print('SHELLS',list(map(len,shells[:15])),flush=True)
    if len(shells)>1:bmesh.ops.delete(b,geom=[v for s in shells[1:] for v in s],context='VERTS')
    close(b)

def build(ed):
    dest=R/'Previews'/ed
    bpy.ops.wm.open_mainfile(filepath=str(dest/'Foundation_Studio.blend'),load_ui=False)
    sc=bpy.context.scene;rig=sc.objects['Armature'];rig.data.pose_position='REST'
    hand=sc.objects['SK_Rigger_Gloves']
    f=Fit()
    spec=json.loads((R/'Art/Player'/ed/'Cut.json').read_text(encoding='utf-8-sig'))
    sex=int(spec['anatomy']=='female')
    foundation(f,sex);portrait(f,sex)
    src=mesh('Pattern',f.xyz,f.polys)
    vg={k:src.vertex_groups.new(name=k) for k in rig.data.bones.keys()}
    for i,wt in enumerate(f.weights):
        for k,val in wt.items():
            if val>1e-6:vg[k].add([i],val,'REPLACE')
    hand.hide_set(False);hand.select_set(True)
    bpy.ops.object.join()
    edit(src,close)
    form=mesh('Tailor_'+ed,[],[])
    form.data=src.data.copy();form.data.name=form.name
    form.data.materials.clear()
    for k in rig.data.bones.keys():form.vertex_groups.new(name=k)
    form.data.remesh_voxel_size=.24
    form.data.use_remesh_preserve_volume=True
    bpy.ops.object.voxel_remesh()
    edit(form,largest)
    # Blend adjoining masses while preserving hands, nose, foot arch and toes.
    relax=form.vertex_groups.new(name='BlendSeams')
    relax.add([v.index for v in form.data.vertices if 78<v.co.z<99 and abs(v.co.x)<20 or 99<=v.co.z<154 or 42<v.co.z<58],1.,'REPLACE')
    mod=form.modifiers.new('Transitions','SMOOTH')
    mod.vertex_group=relax.name;mod.iterations=27;mod.factor=.81
    bpy.ops.object.modifier_apply(modifier=mod.name)
    form.vertex_groups.remove(form.vertex_groups['BlendSeams'])
    for kind,params in [('SMOOTH',dict(iterations=5,factor=.67)),('DECIMATE',dict(ratio=.245))]:
        mod=form.modifiers.new(kind,kind)
        for k,v in params.items():setattr(mod,k,v)
        bpy.ops.object.modifier_apply(modifier=mod.name)
    mod=form.modifiers.new('Surface','DATA_TRANSFER')
    mod.object=src;mod.use_vert_data=True;mod.data_types_verts={'VGROUP_WEIGHTS'}
    mod.vert_mapping='POLYINTERP_NEAREST'
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.object.vertex_group_smooth(group_select_mode='ALL',factor=.67,repeat=3)
    bpy.ops.object.vertex_group_limit_total(group_select_mode='ALL',limit=4)
    bpy.ops.object.vertex_group_normalize_all(lock_active=False)
    bpy.ops.object.mode_set(mode='OBJECT')
    coords=np.array([v.co[:] for v in form.data.vertices])
    lo=coords.min(0);hi=coords.max(0)
    bm=bmesh.new();bm.from_mesh(form.data)
    boundary=sum(not e.is_manifold for e in bm.edges)
    singular=sum(not v.is_manifold for v in bm.verts)
    info=dict(vertices=len(bm.verts),edges=len(bm.edges),faces=len(bm.faces),nonmanifold_edges=boundary,nonmanifold_vertices=singular,
              volume_litres=bm.calc_volume()/1000,bounds_cm=[lo.tolist(),hi.tolist()],euler=len(bm.verts)-len(bm.edges)+len(bm.faces))
    bm.free()
    used={form.vertex_groups[g.group].name for v in form.data.vertices for g in v.groups if g.weight>.01}
    info['weighted_bones']=sorted(used)
    info['weight_error']=max(abs(1.-sum(g.weight for g in v.groups)) for v in form.data.vertices)
    print(ed,info,flush=True)
    assert hi[2]>177 and lo[2]<1.7 and hi[0]>29 and lo[0]<-29 and boundary==singular==0 and info['weight_error']<.001
    assert sum(k.startswith('digit') for k in used)==30
    form.data.polygons.foreach_set('use_smooth',np.ones(len(form.data.polygons),bool))
    mat=bpy.data.materials.new('Blue biscuit porcelain')
    mat.diffuse_color=(.25,.41,.48,1.)
    mat.use_nodes=True
    mat.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=mat.diffuse_color
    form.data.materials.append(mat)
    for p in form.data.polygons:p.material_index=0
    for o in list(sc.objects):
        if o.type=='MESH' and o!=form:bpy.data.objects.remove(o,do_unlink=True)
    form.parent=rig
    form.modifiers.new('Skin','ARMATURE').object=rig
    rig.data.pose_position='POSE';rig.hide_set(False);rig.select_set(True)
    bpy.context.view_layer.objects.active=rig
    for a in bpy.data.actions:
        if a.name.startswith('A_Rigger_'):
            rig.animation_data.action=a
            spans=[]
            for frame in np.linspace(*a.frame_range,9):
                sc.frame_set(round(frame))
                posed=form.evaluated_get(bpy.context.evaluated_depsgraph_get())
                pts=np.empty(len(form.data.vertices)*3,np.float32)
                posed.data.vertices.foreach_get('co',pts)
                spans.append(pts.reshape(-1,3))
            spans=np.array(spans)
            assert np.isfinite(spans).all()
            info.setdefault('movement_cm',{})[a.name]=float(np.max(np.linalg.norm(spans-spans[0],axis=2)))
    assert len(info['movement_cm'])==5
    rig.animation_data.action=bpy.data.actions['A_Rigger_Stand'];sc.frame_set(1)
    sc.render.filepath=str(dest/'Tailor.png')
    from mathutils import Vector
    def look(obj):
        obj.rotation_euler=(Vector((0,0,89))-obj.location).to_track_quat('-Z','Y').to_euler()
    bpy.ops.object.camera_add(location=(120,-405,130))
    sc.camera=bpy.context.object;look(sc.camera)
    sc.camera.data.type='ORTHO';sc.camera.data.ortho_scale=194;sc.camera.data.clip_end=1500
    for pos,power,size,col in [((-98,-117,213),460000,114,(1,.81,.66)),((85,80,192),595000,88,(.55,.79,1)),((149,-86,73),165000,133,(.56,.77,1))]:
        bpy.ops.object.light_add(type='AREA',location=pos)
        light=bpy.context.object;look(light)
        light.data.energy=power;light.data.shape='DISK';light.data.size=size;light.data.color=col
    sc.world=bpy.data.worlds.new('Workshop')
    sc.world.color=(.041,.045,.051)
    sc.render.engine='CYCLES';sc.cycles.device='CPU'
    sc.render.resolution_x=594;sc.render.resolution_y=1080;sc.render.resolution_percentage=100
    sc.render.image_settings.file_format='PNG'
    sc.render.film_transparent=False;sc.cycles.use_denoising=True
    active(form);rig.select_set(True);bpy.context.view_layer.objects.active=rig
    bpy.ops.outliner.orphans_purge(do_recursive=True)
    sc.cycles.samples=4
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(dest/'Tailor.blend'),compress=True)
    path=dest/'Tailor.glb'
    bpy.ops.export_scene.gltf(filepath=str(path),export_format='GLB',use_selection=True,
        export_animations=True,export_animation_mode='ACTIONS',export_frame_range=False,
        export_force_sampling=True,export_yup=True,export_skins=True,export_def_bones=True)
    to_metres(path)
    doc,_=unpack(path)
    assert len(doc['skins'][0]['joints'])==64 and len(doc['meshes'])==1 and len(doc['animations'])==5
    bpy.ops.render.render(write_still=True)
    from player_lod import reimport
    info['joint_travel_m']=reimport(path,['Tailor_'+ed])
    assert info['euler']==2
    (dest/'Tailor.json').write_text(json.dumps(info,indent=2))
    print('PASS',ed,flush=True)
for ed in sys.argv[sys.argv.index('--')+1:]:
    if not re.fullmatch('[A-Za-z][A-Za-z0-9_]{1,31}',ed):raise ValueError('Invalid edition')
    build(ed)
