"""Helmet hill-climb rounds in one Blender session (the scene is 595 MB). Each variant sets HSV adjustments on the
base colour of chosen materials (leather, metals, lenses), renders the four matched views into its own folder.
blender -b scene.blend -P render_rounds.py -- <out_dir> <variants.json> [res]"""
import bpy,sys,json,math
from mathutils import Vector
a=sys.argv[sys.argv.index('--')+1:];out=a[0];variants=json.load(open(a[1]));res=int(a[2]) if len(a)>2 else 512
exec(open(__file__.replace('render_rounds.py','render_setup.py')).read())   # scene, camera, helm, views()
GROUPS={'leather':['Oxhide • midnight teal','Oxhide • saddle piping','Oxhide • suede backing'],
        'metal':['Antique bronze • main plate','Pale brass • burnished edge','Mercury gilding • bright trim','Fire copper • tubing','Blackened brass • shadow'],
        'lens':['Laminated quartz • clear','Instrument glass • polished']}
def hsv_node(mat):
    nt=mat.node_tree;b=next((n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'),None)
    if b is None:return None
    h=nt.nodes.get('HC_hsv')
    if h is None:
        h=nt.nodes.new('ShaderNodeHueSaturation');h.name='HC_hsv'
        inp=b.inputs['Base Color']
        if inp.is_linked:
            src=inp.links[0].from_socket;nt.links.new(src,h.inputs['Color'])
        else:
            h.inputs['Color'].default_value=inp.default_value
        nt.links.new(h.outputs['Color'],inp)
    return h
# Geometry operations (round 2 on). Transforms are recorded and undone between variants.
import random
SAVED={}
def remember(o):
    SAVED.setdefault(o.name,(o.matrix_world.copy(),o.scale.copy()))
def restore():
    for n,(mw,sc) in SAVED.items():
        o=bpy.data.objects.get(n)
        if o:o.matrix_world=mw
    for o in [o for o in bpy.data.objects if o.name.startswith('HC_gear')]:bpy.data.objects.remove(o)
def objs(prefix):return [o for o in helm if o.name.startswith(prefix)]
def scale_group(prefixes,f):
    grp=[o for p in prefixes for o in objs(p)]
    if not grp:return 0
    pts=[o.matrix_world.translation for o in grp];cen=sum(pts,Vector())/len(pts)
    for o in grp:
        remember(o);M=o.matrix_world.copy();t=M.translation.copy()
        o.matrix_world=Matrix.Translation(cen+(t-cen)*f)@Matrix.Diagonal((f,f,f,1))@Matrix.Translation(-t)@M
    return len(grp)
def round_optics(f):
    n=0
    for e in (bpy.data.objects.get('Optic L | optical cell'),bpy.data.objects.get('Optic R | optical cell')):
        if e:remember(e);e.scale=(e.scale[0],e.scale[1],e.scale[2]*f);n+=1
    return n
def scatter_gears(n,seed,scale):
    src=[o for o in helm if o.type=='MESH' and ('24T' in o.name or '16T' in o.name)]
    shell=bpy.data.objects.get('A   | Crown and pressure vessel')
    shells=[o for o in helm if o.type=='MESH' and o.parent==shell and 'Crown' in o.name] or [shell]
    if not src or not shell:return 0
    from mathutils.bvhtree import BVHTree
    dg=bpy.context.evaluated_depsgraph_get();trees=[]
    for sh in [x for x in shells if x and x.type=='MESH']:
        trees.append((BVHTree.FromObject(sh,dg),sh.matrix_world))
    if not trees:return 0
    rnd=random.Random(seed);made=0
    for i in range(n*4):
        if made>=n:break
        az=rnd.uniform(-160,160);el=rnd.uniform(15,70)
        d=Vector((math.sin(math.radians(az))*math.cos(math.radians(el)),-math.cos(math.radians(az))*math.cos(math.radians(el)),math.sin(math.radians(el))))
        if az>-35 and az<35 and el<35:continue          # keep the face clear
        for tr,mw in trees:
            inv=mw.inverted();o_=inv@(c+d*size);dl=(inv.to_3x3()@(-d)).normalized()
            hit=tr.ray_cast(o_,dl)
            if hit[0] is None:continue
            p=mw@hit[0];nrm=(mw.to_3x3()@hit[1]).normalized()
            g=rnd.choice(src).copy();g.name=f'HC_gear{i}';s.collection.objects.link(g)
            g.matrix_world=Matrix.Translation(p+nrm*.05)@nrm.to_track_quat('Z','Y').to_matrix().to_4x4()@Matrix.Rotation(rnd.uniform(0,6.28),4,'Z')@Matrix.Diagonal((scale,scale,scale,1))
            helm.add(g);made+=1;break
    return made
from mathutils import Matrix
for v in variants:
    restore()
    ops=v.get('ops',{})
    info={}
    if 'speaker' in ops:info['speaker']=scale_group(['Voice |'],ops['speaker'])
    if 'gauges' in ops:info['gauges']=scale_group(['Brow L | Exhaust'],ops['gauges'])+scale_group(['Brow R | Pressure'],ops['gauges'])
    if 'round_eyes' in ops:info['eyes']=round_optics(ops['round_eyes'])
    if 'gears' in ops:info['gears']=scatter_gears(ops['gears'],ops.get('seed',1),ops.get('gear_scale',1.))
    bpy.context.view_layer.update()
    print('ROUND_OPS',v['name'],json.dumps(info),flush=True)
    for g,names in GROUPS.items():
        p=v.get(g,{})
        for n in names:
            m=bpy.data.materials.get(n)
            if not m or not m.use_nodes:continue
            h=hsv_node(m)
            if h is None:continue
            h.inputs['Hue'].default_value=.5+p.get('hue',0.);h.inputs['Saturation'].default_value=p.get('sat',1.);h.inputs['Value'].default_value=p.get('val',1.)
    views(f"{out}/{v['name']}")
    print('ROUND_VARIANT',v['name'],flush=True)
