import bpy,math,mathutils as M
def load(p):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=p)
    s=bpy.context.scene; s.render.engine='CYCLES'; s.cycles.device='CPU'; s.cycles.samples=40; s.cycles.use_denoising=True
    s.render.threads_mode='FIXED'; s.render.threads=2
    s.view_settings.view_transform='Khronos PBR Neutral'
    for m in bpy.data.materials: m.cycles.emission_sampling='NONE'
    w=bpy.data.worlds.new('w'); s.world=w; w.use_nodes=True
    w.node_tree.nodes['Background'].inputs[0].default_value=(.55,.56,.58,1); w.node_tree.nodes['Background'].inputs[1].default_value=.7
    return s
def light(c,h,fr=1):
    for loc,e,sz in [((-1.2,-1.8,1.2),60,1),((1.8,-1,.5),25,1.2),((.8,1.6,1.4),70,.8),((-1.6,.9,.6),30,.8)]:
        l=bpy.data.lights.new('l','AREA'); l.energy=e*h*h*fr; l.size=sz*h; o=bpy.data.objects.new('l',l); bpy.context.collection.objects.link(o)
        o.location=c+M.Vector(loc)*h; o.rotation_euler=(c-o.location).to_track_quat('-Z','Y').to_euler()
def shot(c,az,el,size,out,res=(700,700)):
    s=bpy.context.scene; a,e=math.radians(az),math.radians(el)
    d=M.Vector((math.sin(a)*math.cos(e),-math.cos(a)*math.cos(e),math.sin(e)))
    cam=bpy.data.cameras.new('c'); cam.lens=85; o=bpy.data.objects.new('c',cam); bpy.context.collection.objects.link(o)
    o.location=c+d*size*85/36*1.05; o.rotation_euler=d.to_track_quat('Z','Y').to_euler(); cam.clip_start=.001
    s.camera=o; s.render.resolution_x,s.render.resolution_y=res; s.render.filepath=out; bpy.ops.render.render(write_still=True)
def box():
    d=bpy.context.evaluated_depsgraph_get(); P=[]
    for o in bpy.data.objects:
        if o.type=='MESH' and not o.hide_render:
            e=o.evaluated_get(d); P+=[e.matrix_world@M.Vector(b) for b in e.bound_box]
    lo=M.Vector([min(p[i] for p in P) for i in range(3)]); hi=M.Vector([max(p[i] for p in P) for i in range(3)]); return lo,hi
def play(name):
    "make one glTF animation the only one heard"
    for o in bpy.data.objects:
        for ad in filter(None,[o.animation_data, o.data.shape_keys.animation_data if o.type=='MESH' and o.data.shape_keys else None]):
            ad.action=None
            for t in ad.nla_tracks: t.mute = t.name!=name

# her head is turned 5.7 degrees in the file: this puts it square to the front (cm)
SQUARE=M.Matrix.Translation((0,-3.2,0))@M.Matrix.Rotation(math.radians(5.72),4,'Z')@M.Matrix.Translation((.3,3.2,0))
