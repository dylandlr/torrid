"""Pack the same enamel, normal and masks in the metric Blender masters and GLB."""
import bpy,math,json,sys
from mathutils import Matrix,Vector
from pathlib import Path
A=Path(__file__).resolve().parents[1]/'Art/Copper'
dest=A/'Studio'
dest.mkdir(exist_ok=True)
ROWS={r['code']:r for r in json.loads((A/'Native/Index.json').read_text())}
def studio(code):
    from math import radians
    from mathutils import Vector
    d,w,h=[v*.01 for v in ROWS[code]['cm']]

    extent=max(d,w,h)
    scene.render.engine='CYCLES'
    scene.cycles.samples=12;scene.cycles.use_denoising=True
    scene.render.resolution_x=scene.render.resolution_y=1536
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG'
    scene.render.film_transparent=False
    scene.view_settings.view_transform='AgX'
    scene.view_settings.look='AgX - Medium High Contrast'
    scene.world=bpy.data.worlds.new('North light')
    scene.world.use_nodes=True
    scene.world.node_tree.nodes.get('Background').inputs[0].default_value=(.46,.54,.67,1.)
    scene.world.node_tree.nodes.get('Background').inputs[1].default_value=.168
    try:
        prefs=bpy.context.preferences.addons['cycles'].preferences
        prefs.compute_device_type='OPTIX';prefs.refresh_devices()
        for dev in prefs.devices:dev.use=dev.type=='OPTIX'
        if any(dev.use for dev in prefs.devices):scene.cycles.device='GPU'
    except Exception:pass
    deck=bpy.data.collections.new('03 / North light studio')
    scene.collection.children.link(deck)
    aim=Vector((0.,0.,h*.5))
    def look(o,at):o.rotation_euler=(Vector(at)-o.location).to_track_quat('-Z','Y').to_euler()
    def lamp(key,at,size,power,color):
        lamp=bpy.data.lights.new(key,'AREA')
        lamp.energy=power*extent**2;lamp.color=color;lamp.shape='DISK';lamp.size=size*extent
        o=bpy.data.objects.new(key,lamp);deck.objects.link(o)
        o.location=aim+Vector(at)*extent;look(o,aim)
    lamp('Silk',(-1.18,-1.55,1.95),1.07,49,(1.,.96,.92))
    lamp('Bounce',(1.65,-1.32,.96),1.04,15,(.78,.88,1.))
    lamp('Rim',(.75,1.08,1.58),1.02,47,(1.,.919,.79))
    lamp('Eye light',(-.45,-1.82,.18),.49,10,(1.,.97,.94))
    mat=bpy.data.materials.new('Limewash');mat.use_nodes=True
    # The stock is matte limewash but the keylight falls away on a
    # long orthographic floor. Put the seamless tone on camera rays
    # only, leaving glossy bounce and contact light independent.
    tree=mat.node_tree
    node=tree.nodes.new
    wire=tree.links.new
    sh=tree.nodes.get('Principled BSDF')
    sh.inputs['Base Color'].default_value=(.19,.18,.17,1.)
    occ=node('ShaderNodeAmbientOcclusion')
    occ.inputs['Distance'].default_value=extent*.36
    occ.samples=16
    power=node('ShaderNodeMath')
    power.operation='POWER'
    power.inputs[1].default_value=1.72
    wire(occ.outputs['AO'],power.inputs[0])
    paper=node('ShaderNodeEmission')
    tone=1.38
    paper.inputs['Color'].default_value=(tone,tone*.99,tone*.975,1.)
    wire(power.outputs[0],paper.inputs['Strength'])
    soft=node('ShaderNodeAddShader')
    wire(paper.outputs[0],soft.inputs[0])
    wire(sh.outputs[0],soft.inputs[1])
    mix=node('ShaderNodeMixShader')
    path=node('ShaderNodeLightPath')
    wire(path.outputs['Is Camera Ray'],mix.inputs[0])
    wire(sh.outputs[0],mix.inputs[1])
    wire(soft.outputs[0],mix.inputs[2])
    wire(mix.outputs[0],tree.nodes.get('Material Output').inputs['Surface'])
    me=bpy.data.meshes.new('Ground')
    me.from_pydata([(x*extent,y*extent,-.0008) for x,y in [(-200,-200),(200,-200),(200,200),(-200,200)]],[],[(0,1,2,3)])
    floor=bpy.data.objects.new('Limewash',me);deck.objects.link(floor);me.materials.append(mat)
    camera=bpy.data.cameras.new('Portrait');camera.type='ORTHO'
    o=bpy.data.objects.new('Portrait',camera);deck.objects.link(o)
    scene.camera=o
    def frame(az,el,centre,span):
        th,ph=radians(az),radians(el)
        o.location=Vector(centre)+Vector((math.sin(th)*math.cos(ph),-math.cos(th)*math.cos(ph),math.sin(ph)))*extent*5.
        look(o,centre);camera.ortho_scale=span

    az,el,fill={'Coach':(60,17,1.345),'Ornament':(0,0,1.24),'Font':(1,8,1.17),'Registry':(2,25,1.23)}[code]
    frame(az,el,aim,extent*fill)
    scene.render.filepath=str(dest/(code+'.png'))
    bpy.ops.wm.save_as_mainfile(filepath=str(dest/(code+'.blend')))
    bpy.ops.render.render(write_still=True)
for code,row in ROWS.items():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    bpy.ops.import_scene.gltf(filepath=str(A/(code+'.glb')))
    obj=next(x for x in scene.objects if x.type=='MESH')
    obj.name=code
    w=obj.matrix_world.copy()
    obj.parent=None
    obj.matrix_world=w
    bpy.context.view_layer.update()
    d,b,h=[v*.01 for v in row['cm']]
    obj.dimensions=(b,d,h)
    bpy.context.view_layer.update()
    box=[obj.matrix_world@Vector(p) for p in obj.bound_box]
    obj.location-=Vector([(max(p[i] for p in box)+min(p[i] for p in box))/2 if i<2 else min(p[i] for p in box) for i in range(3)])
    mat=obj.data.materials[0]
    mat.name='Foundry / '+code
    for node in mat.node_tree.nodes:
        if node.type!='TEX_IMAGE':continue
        target=node.outputs['Color'].links[0].to_node.type
        key={'NORMAL_MAP':'Normal','BSDF_PRINCIPLED':'Base','SEPARATE_COLOR':'MR','SEPRGB':'MR'}[target]
        im=bpy.data.images.load(str(A/'Native'/f'T_Cu_{code}_{key}.png'))
        im.colorspace_settings.name='sRGB' if key=='Base' else 'Non-Color'
        im.pack()
        node.image=im
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active=obj
    bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
    bpy.ops.export_scene.gltf(filepath=str(dest/(code+'.glb')),use_selection=True,export_format='GLB',export_tangents=True,export_image_format='AUTO')
    studio(code)
