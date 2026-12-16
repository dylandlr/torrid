"""Compare the procedural metal with the game's oxide scan on a moving eye-level approach."""
from pathlib import Path
root=Path(__file__).resolve().parents[1]
bench=root/'Saved/Studio/AquiferStudy/gauge.py'
program=bench.read_text(encoding='utf-8-sig').split('for view,eye,target in')[0]
# The UE camera looking along +Y sees increasing X to its left. Model the
# matching hand of the mechanism as seen from the front of the Blender rig.
program=program.replace('a=2*pi*.664','a=pi-2*pi*.65625').replace('a=2*pi*j/9','a=pi-2*pi*j/9')
dictscope=dict(__file__=str(bench))
exec(compile(program,str(bench),'exec'),dictscope)
globals().update({key:val for key,val in dictscope.items() if not key.startswith('__')})
out=root/'Saved/Studio/frames/Blender'
for o in ctrl:o.hide_render=True
for o in craft:o.hide_render=False
cam.data.lens=18/math.tan(math.radians(33))
sc.render.resolution_x=1280;sc.render.resolution_y=720
sc.cycles.samples=10
def coat(material,ratio):
    graph=material.node_tree;node=graph.nodes.new;wire=graph.links.new
    bs=graph.nodes['Principled BSDF'];col=bs.inputs['Base Color']
    prev=col.links[0].from_socket if col.links else None
    # Project along the case axes, with a blended box at the rolled rim.
    pos=node('ShaderNodeNewGeometry').outputs['Position']
    scale=node('ShaderNodeVectorMath');scale.operation='SCALE';scale.inputs['Scale'].default_value=1/1.22
    wire(pos,scale.inputs[0])
    tex=node('ShaderNodeTexImage');tex.projection='BOX';tex.projection_blend=.17
    tex.image=bpy.data.images.load(str(root/'Art/Sirocco/T_Dust_Oxide_B.png'),check_existing=True)
    wire(scale.outputs[0],tex.inputs['Vector'])
    mix=node('ShaderNodeMixRGB');mix.inputs[0].default_value=ratio
    if prev:wire(prev,mix.inputs[1])
    else:mix.inputs[1].default_value=col.default_value
    wire(tex.outputs[0],mix.inputs[2]);wire(mix.outputs[0],col)
for v in ['Bench','Oxide']:
    if v=='Oxide':
        coat(pat,.34);coat(gold,.13)
    for frame in (0,40,71):
        e=frame/71;e=e*e*(3-2*e)
        cam.location=(-.84+1.26*e,-3.05+2.16*e-.346,-.47+.016*sin(17*e))
        point(cam,(.23-.37*e,-.346,-.18+.11*e))
        f=out/f'Chase_{v}_{frame:02d}.png'
        sc.render.filepath=str(f)
        if not f.exists():bpy.ops.render.render(write_still=True)
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(bench.parent/'Chase.blend'),compress=True)
