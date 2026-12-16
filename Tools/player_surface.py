"""Blender surface assembly matching the Unreal color, dermis and micro-normal inputs."""
from pathlib import Path
import bpy

ROOT=Path(__file__).resolve().parents[1]/'Art/Player'

def assemble(face,ed):
    head=face.data.materials['Head']
    tree=head.node_tree
    nodes=tree.nodes
    nodes.clear()
    def node(kind,x,y,name):
        obj=nodes.new('ShaderNode'+kind)
        obj.location=(x,y)
        obj.name=obj.label=name
        return obj
    def feed(src,obj,key):
        tree.links.new(src,obj.inputs[key])
    def image(path,x,y,name,data):
        tex=node('TexImage',x,y,name)
        tex.image=bpy.data.images.load(str(path),check_existing=True)
        tex.image.colorspace_settings.name='Non-Color' if data else 'sRGB'
        tex.image.pack()
        return tex
    def scale(a,b,x,y,label):
        mul=node('Math',x,y,label)
        mul.operation='MULTIPLY'
        feed(a,mul,0)
        mul.inputs[1].default_value=b
        return mul.outputs[0]
    out=node('OutputMaterial',800,150,'Skin surface')
    bs=node('BsdfPrincipled',420,150,'Epidermis and hair')
    feed(bs.outputs[0],out,'Surface')
    albedo=image(ROOT/ed/'T_Rigger_Head_Base.png',-1080,760,'Painted skin and hair',False)
    packed=image(ROOT/ed/'T_Orbit_Dermis.png',-1080,385,'Skin coverage, roughness and metal',True)
    pores=image(ROOT/'Weave/T_Orbit_Pores_NDX.png',-1080,-100,'Pore relief (DirectX)',True)
    split=node('SeparateColor',-665,360,'Skin channels')
    feed(packed.outputs['Color'],split,0)
    feed(albedo.outputs['Color'],bs,'Base Color')
    feed(split.outputs['Green'],bs,'Roughness')
    feed(split.outputs['Blue'],bs,'Metallic')
    skin=split.outputs['Red']
    feed(scale(skin,.14,-50,85,'Skin scatter mask'),bs,'Subsurface Weight')
    bs.inputs['Subsurface Scale'].default_value=.11
    spec=node('MapRange',-50,418,'Oil response')
    spec.inputs['To Min'].default_value=.5
    spec.inputs['To Max'].default_value=.345
    feed(skin,spec,'Value')
    feed(spec.outputs[0],bs,'Specular IOR Level')
    uv=node('TexCoord',-1920,-90,'Original UV islands')
    repeat=node('VectorMath',-1580,-100,'4.5 pore tiles')
    repeat.operation='SCALE'
    repeat.inputs['Scale'].default_value=4.5
    feed(uv.outputs['UV'],repeat,0)
    feed(repeat.outputs[0],pores,'Vector')
    # Convert DirectX tangent Y to the Blender convention without altering source files.
    channels=node('SeparateColor',-685,-254,'DirectX channels')
    feed(pores.outputs['Color'],channels,0)
    inv=node('Math',-472,-349,'Invert tangent Y')
    inv.operation='SUBTRACT'
    inv.inputs[0].default_value=1.
    feed(channels.outputs[1],inv,1)
    rgb=node('CombineColor',-240,-241,'Blender normal')
    for i,src in enumerate((channels.outputs[0],inv.outputs[0],channels.outputs[2])):feed(src,rgb,i)
    normal=node('NormalMap',85,-165,'Masked pores')
    feed(rgb.outputs[0],normal,'Color')
    feed(scale(skin,.73,-418,35,'Fade detail off hair and metal'),normal,'Strength')
    feed(normal.outputs[0],bs,'Normal')
    assert all(t.image.packed_file for t in (albedo,pores,packed))
    print('BLENDED SURFACE',ed,len(nodes),'nodes',len(tree.links),'links',flush=True)

