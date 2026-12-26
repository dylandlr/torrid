import bpy, mathutils, math
def bbox(o):
    ws=[o.matrix_world@mathutils.Vector(c) for c in o.bound_box]
    return mathutils.Vector([min(v[i] for v in ws) for i in range(3)]), mathutils.Vector([max(v[i] for v in ws) for i in range(3)])
def load(hp_path):
    bpy.ops.wm.open_mainfile(filepath='/mnt/user-data/uploads/torrid/Art/Player/Oakum/Rigger.blend')
    for o in list(bpy.data.objects):
        if o.type=='MESH' and o.name!='SK_Rigger_Hood': bpy.data.objects.remove(o)
    hood=bpy.data.objects['SK_Rigger_Hood']
    bpy.ops.import_scene.gltf(filepath=hp_path)
    hp=[o for o in bpy.context.selected_objects if o.type=='MESH'][0]; hp.name='HP67'
    for o in bpy.context.selected_objects:
        if o.type!='MESH': o.select_set(False)
    hp.parent=None; bpy.context.view_layer.update()
    return hood,hp
def place(hood,hp,s=None,dz=0.0,dy=0.0,sz=1.0):
    hmn,hmx=bbox(hood); hp.matrix_world=mathutils.Matrix.Identity(4); bpy.context.view_layer.update()
    pmn,pmx=bbox(hp)
    if s is None: s=((hmx.x-hmn.x)/(pmx.x-pmn.x)+(hmx.y-hmn.y)/(pmx.y-pmn.y))/2
    S=mathutils.Matrix.Diagonal((s,s,s*sz,1))
    hp.matrix_world=S; bpy.context.view_layer.update(); pmn,pmx=bbox(hp)
    t=mathutils.Vector(((hmn.x+hmx.x)/2-(pmn.x+pmx.x)/2, (hmn.y+hmx.y)/2-(pmn.y+pmx.y)/2+dy, hmx.z-pmx.z+dz))
    hp.matrix_world=mathutils.Matrix.Translation(t)@S; bpy.context.view_layer.update()
    print('scale',s,'sz',sz,'hp bbox',bbox(hp)); return s
def render_views(objs,out,res=600,alpha=0.5):
    sc=bpy.context.scene
    for o in bpy.data.objects:
        if o.type=='LIGHT': bpy.data.objects.remove(o)
    w=bpy.data.worlds.new('W'); w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(0.8,0.8,0.82,1); w.node_tree.nodes['Background'].inputs[1].default_value=1.2; sc.world=w
    mats=[(0.9,0.35,0.2,1),(0.2,0.6,0.95,1)]
    for o,c in zip(objs,mats):
        m=bpy.data.materials.new('dbg'+o.name); m.use_nodes=True
        b=m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=c; b.inputs['Alpha'].default_value=alpha
        o.data.materials.clear(); o.data.materials.append(m)
    sc.render.engine='CYCLES'; sc.cycles.device='CPU'; sc.cycles.samples=12; sc.cycles.use_denoising=False
    sc.render.resolution_x=res; sc.render.resolution_y=res
    mn=mathutils.Vector((1e9,)*3); mx=-mn
    for o in objs:
        a,b=bbox(o); mn=mathutils.Vector([min(mn[i],a[i]) for i in range(3)]); mx=mathutils.Vector([max(mx[i],b[i]) for i in range(3)])
    c=(mn+mx)/2; r=max(mx-mn)*0.65
    cam=bpy.data.objects.get('CamDbg') or bpy.data.objects.new('CamDbg',bpy.data.cameras.new('CamDbg')); 
    if cam.name not in sc.collection.objects: sc.collection.objects.link(cam)
    cam.data.type='ORTHO'; cam.data.ortho_scale=r*2; cam.data.clip_end=10000; sc.camera=cam
    for name,d in [('front',(0,-1,0)),('side',(1,0,0)),('q',(0.7,-0.7,0))]:
        dv=mathutils.Vector(d).normalized(); cam.location=c+dv*r*4
        cam.rotation_euler=(-dv).to_track_quat('-Z','Y').to_euler()
        sc.render.filepath=f'{out}_{name}.png'; bpy.ops.render.render(write_still=True)
